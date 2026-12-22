"""Handshake origin rule, against a running server of each backend."""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

import websocket

REPO = Path(__file__).resolve().parents[2]
BROWSER = "User-Agent: Mozilla/5.0"

ACCEPTED = [
    # (origin, Host header; None keeps 127.0.0.1:<port>)
    (None, None),
    ("http://localhost", None),
    ("http://LOCALHOST:8005", None),
    ("https://localhost:8443", None),
    ("http://127.0.0.1:8005", None),
    ("http://127.8.9.10", None),
    ("http://[::1]:8005", None),
    ("tauri://localhost", None),
    ("http://192.168.1.5:8005", "192.168.1.5:8181"),
    ("https://192.168.1.5", "192.168.1.5"),
    ("http://[fd00::5]:8005", "[fd00::5]:8181"),
    ("https://listed.example.com", None),
    ("https://listed.example.com:443", None),
    ("http://listed.example.org:3000", None),
]

REFUSED = [
    ("http://other.example.com", None),
    ("http://localhost.example.com", None),
    ("http://127.0.0.1.example.com", None),
    ("http://examplelocalhost", None),
    ("http://other.example.com:8181", "other.example.com:8181"),
    ("http://192.168.1.6", "192.168.1.5:8181"),
    ("http://192.168.1.5", "192.168.1.5.example.com"),
    ("http://listed.example.com", None),
    ("https://listed.example.com:8443", None),
    ("https://listed.example.com.other.example.com", None),
    ("http://listed.example.org", None),
    ("null", None),
    ("", None),
    ("file://", None),
    ("localhost", None),
    ("http://", None),
    ("http://localhost/path", None),
    ("http://user@localhost", None),
    ("http://other.example.com@localhost", None),
    ("http://localhost:port", None),
    ("http://localhost:99999", None),
    ("http://[::1", None),
    ("http://[::1]other.example.com", None),
    ("http://localhost,http://localhost", None),
]

ALLOWED = ["https://listed.example.com/", "http://listed.example.org:3000"]


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class _Server:
    def __init__(self, module: str, allowed_origins: list):
        self.home = tempfile.TemporaryDirectory()
        self.port = _free_port()
        config = Path(self.home.name, "mycroft")
        config.mkdir()
        config.joinpath("mycroft.conf").write_text(json.dumps({"websocket": {
            "host": "127.0.0.1", "port": self.port, "route": "/core",
            "ssl": False, "allowed_origins": allowed_origins}}))
        env = dict(os.environ, HOME=self.home.name,
                   XDG_CONFIG_HOME=self.home.name,
                   XDG_STATE_HOME=self.home.name, PYTHONPATH=str(REPO))
        self.log = Path(self.home.name, "server.log")
        with self.log.open("w") as log:
            self.process = subprocess.Popen(
                [sys.executable, "-m", module], env=env, cwd=self.home.name,
                stdout=log, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + 30
        while True:
            try:
                socket.create_connection(("127.0.0.1", self.port), 0.2).close()
                return
            except OSError:
                if self.process.poll() is not None or time.monotonic() > deadline:
                    self.stop()
                    raise
                time.sleep(0.1)

    def handshake(self, origin, host=None, header=(BROWSER,)) -> int:
        """Return the HTTP status of the handshake."""
        # as a plain header, so that an empty Origin is sent as it is
        headers = list(header)
        if origin is not None:
            headers.append(f"Origin: {origin}")
        try:
            ws = websocket.create_connection(
                f"ws://127.0.0.1:{self.port}/core", timeout=5, host=host,
                header=headers, suppress_origin=True)
        except websocket.WebSocketBadStatusException as e:
            return e.status_code
        try:
            assert json.loads(ws.recv())["type"] == "connected"
            return ws.status
        finally:
            ws.close()

    def stop(self):
        self.process.terminate()
        try:
            self.process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        finally:
            self.home.cleanup()


class _OriginRule:
    module: str
    refusal: int

    @classmethod
    def setUpClass(cls):
        cls.server = _Server(cls.module, ALLOWED)
        cls.addClassCleanup(cls.server.stop)

    def test_accepted(self):
        for origin, host in ACCEPTED:
            with self.subTest(origin=origin, host=host):
                self.assertEqual(self.server.handshake(origin, host), 101)

    def test_refused(self):
        for origin, host in REFUSED:
            with self.subTest(origin=origin, host=host):
                self.assertEqual(self.server.handshake(origin, host),
                                 self.refusal)

    def test_fetch_metadata_does_not_skip_the_rule(self):
        status = self.server.handshake(
            "http://other.example.com", "other.example.com",
            header=[BROWSER, "Sec-Fetch-Site: same-origin"])
        self.assertEqual(status, self.refusal)

    def test_accept_encoding_without_user_agent(self):
        status = self.server.handshake(
            "http://other.example.com", header=["Accept-Encoding: gzip"])
        self.assertEqual(status, self.refusal)

    def test_accept_encoding_with_a_non_ascii_user_agent(self):
        status = self.server.handshake(
            "http://other.example.com",
            header=["User-Agent: Moz\u00e9", "Accept-Encoding: gzip"])
        self.assertEqual(status, self.refusal)

    def test_neither_header(self):
        status = self.server.handshake("http://other.example.com", header=())
        self.assertEqual(status, 101)

    def test_bad_entries_are_skipped(self):
        server = _Server(self.module, [
            None, 5, "listed.example.net", "https://listed.example.com"])
        self.addCleanup(server.stop)
        for _ in range(2):
            self.assertEqual(
                server.handshake("https://listed.example.com"), 101)
            self.assertEqual(server.handshake("http://localhost"), 101)
            self.assertEqual(
                server.handshake("http://other.example.com"), self.refusal)
        log = server.log.read_text().splitlines()
        for entry in ("None", "5", "'listed.example.net'"):
            with self.subTest(entry=entry):
                self.assertEqual(
                    len([line for line in log if line.endswith(
                        f"websocket.allowed_origins entry {entry}")]), 1)

    def test_value_of_a_wrong_type(self):
        for value in (5, True):
            with self.subTest(value=value):
                server = _Server(self.module, value)
                self.addCleanup(server.stop)
                for _ in range(2):
                    self.assertEqual(
                        server.handshake("http://localhost"), 101)
                    self.assertEqual(
                        server.handshake("http://other.example.com"),
                        self.refusal)
                self.assertEqual(
                    len([line for line in server.log.read_text().splitlines()
                         if line.endswith(
                             f"websocket.allowed_origins entry {value}")]), 1)

    def test_websocket_client_defaults_with_a_host_name(self):
        # websocket-client, as ovos-bus-client calls it: Origin mirrors Host
        ws = websocket.create_connection(
            f"ws://127.0.0.1:{self.server.port}/core", timeout=5,
            host="bus.example.com:8181", origin="http://bus.example.com:8181")
        self.addCleanup(ws.close)
        self.assertEqual(json.loads(ws.recv())["type"], "connected")

    def test_refusal_is_logged_once(self):
        origin = "http://logged.example.com"
        self.server.handshake(origin)
        lines = [line for line in self.server.log.read_text().splitlines()
                 if origin in line]
        self.assertEqual(len(lines), 1, lines)
        self.assertIn("websocket.allowed_origins", lines[0])

    def test_wildcard_accepts_every_origin(self):
        server = _Server(self.module, ["*"])
        self.addCleanup(server.stop)
        for origin in ("http://other.example.com", "null", "file://"):
            with self.subTest(origin=origin):
                self.assertEqual(server.handshake(origin), 101)


class TestTornadoOriginRule(_OriginRule, unittest.TestCase):
    module = "ovos_messagebus"
    refusal = 403


class TestWebrocketsOriginRule(_OriginRule, unittest.TestCase):
    module = "ovos_messagebus.backends.webrockets_backend"
    refusal = 401
