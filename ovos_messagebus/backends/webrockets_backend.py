"""Optional webrockets backend for ovos-messagebus.

Serves the bus with a webrockets server (https://github.com/ploMP4/webrockets)
in place of Tornado. Every client joins one room, ``_GLOBAL_ROOM``, and each
message a client sends is broadcast to that room, the sender included.

Needs the extra: ``pip install "ovos-messagebus[webrockets]"``. Run it with
``python -m ovos_messagebus.backends.webrockets_backend``, or call :func:`main`.

Limitations (``docs/backends.md`` has the full comparison with Tornado):

* ``max_msg_size`` is ignored; large messages are NOT capped.
* No TLS. To serve ``wss://``, run the Tornado backend or put a
  TLS-terminating reverse proxy in front of this backend.
* ``MessageBusEventHandler.on()`` / ``emitter`` have no equivalent.
"""

from __future__ import annotations

import socket
import threading
import time

from ovos_bus_client.message import Message
from ovos_bus_client.session import SessionManager
from ovos_config import Configuration
from ovos_messagebus.event_handler import carrier_rejection, origin_allowed
from ovos_messagebus.load_config import load_message_bus_config
from ovos_utils import wait_for_exit_signal
from ovos_utils.log import LOG, init_service_logger
from ovos_utils.process_utils import reset_sigint_handler

try:
    from webrockets import WebsocketServer  # type: ignore[import-untyped]
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "webrockets is not installed.  "
        "Run: pip install 'ovos-messagebus[webrockets]'"
    ) from exc

_GLOBAL_ROOM: str = "__ovos_bus__"


class _OriginCheck:
    """webrockets authentication class: the only hook that sees the headers
    and refuses a handshake. webrockets fixes the refusal status at 401."""

    def authenticate(self, conn) -> bool | None:  # noqa: ANN001
        allowed = origin_allowed(conn.headers.get("origin"),
                                 conn.headers.get("host", ""),
                                 conn.headers.get("user-agent"),
                                 conn.headers.get("accept-encoding"))
        return True if allowed else None


def _build_server(config) -> WebsocketServer:  # noqa: ANN001
    """Return a server for the ``MessageBusConfig`` *config*, not started.

    Raises RuntimeError when ``config.ssl`` is truthy.
    """
    ovos_cfg: dict = Configuration().get("websocket", {})
    filter_enabled: bool = ovos_cfg.get("filter", False)
    filter_logs: list = ovos_cfg.get(
        "filter_logs", ["gui.status.request", "gui.page.upload"]
    )

    if config.ssl:
        raise RuntimeError(
            "webrockets backend: SSL is configured (websocket.ssl is truthy) "
            "but this backend cannot terminate TLS itself — webrockets "
            "exposes no cert/key option. Refusing to start and silently "
            "serve plaintext ws:// while clients dial wss://. Use one of: "
            "(a) the Tornado backend (ovos_messagebus.__main__), which "
            "serves wss:// directly via websocket.ssl_cert/ssl_key, or "
            "(b) a TLS-terminating reverse proxy (nginx/traefik) in front "
            "of this backend, with websocket.ssl unset for this process."
        )

    server = WebsocketServer(host=config.host, port=config.port)

    # webrockets expects a route with no leading slash.
    route_path = config.route.lstrip("/")

    # default_group makes every new connection join _GLOBAL_ROOM.
    route = server.create_route(route_path, default_group=_GLOBAL_ROOM,
                                authentication_classes=[_OriginCheck()])

    @route.connect(when="after")  # type: ignore[arg-type]
    def _on_connect(conn) -> None:  # noqa: ANN001
        """Send the mandatory OVOS "connected" greeting."""
        greeting = Message(
            "connected",
            context={"session": {"session_id": "default"}},
        ).serialize()
        conn.send(greeting)
        LOG.debug("webrockets: client connected")

    @route.receive  # type: ignore[arg-type]
    def _on_message(conn, data: str) -> None:  # noqa: ANN001
        """Relay the raw frame to every client, the sender included.

        Frames that :func:`~ovos_messagebus.event_handler.carrier_rejection`
        refuses are not relayed.
        """
        rejection = carrier_rejection(data)
        if rejection is not None:
            for frame in rejection:
                conn.broadcast([_GLOBAL_ROOM], frame, exclude_self=False)
            return

        if filter_enabled:
            try:
                msg = Message.deserialize(data)
                if msg.msg_type not in filter_logs:
                    LOG.debug(
                        msg.msg_type
                        + f' source: {msg.context.get("source", [])}'
                        + f' destination: {msg.context.get("destination", [])}\n'
                        + f'SESSION: {SessionManager.get(msg).serialize()}'
                    )
            except Exception:
                LOG.debug("webrockets: failed to deserialize message for filtering")

        conn.broadcast([_GLOBAL_ROOM], data, exclude_self=False)

    @route.disconnect  # type: ignore[arg-type]
    def _on_disconnect(conn, code=None, reason=None) -> None:  # noqa: ANN001
        LOG.debug(f"webrockets: client disconnected (code={code})")

    return server


def _wait_for_server_ready(host: str, port: int, timeout: float = 5.0) -> None:
    """Poll until the server socket is accepting connections or timeout expires."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with socket.create_connection((host, port), timeout=0.1):
                return
        except OSError:
            time.sleep(0.05)
    LOG.warning("webrockets: server did not become ready within %.1fs", timeout)


def on_ready() -> None:
    LOG.info("Message bus service started! (webrockets backend)")


def on_error(e: str = "Unknown") -> None:
    LOG.info(f"Message bus failed to start ({e!r}) — webrockets backend")


def on_stopping() -> None:
    LOG.info("Message bus is shutting down... (webrockets backend)")


def main(
    ready_hook=on_ready,
    error_hook=on_error,
    stopping_hook=on_stopping,
) -> None:
    """Run the bus; takes the same hooks as :func:`ovos_messagebus.__main__.main`.

    ``error_hook`` gets the error text when the server cannot be built.
    """
    reset_sigint_handler()
    init_service_logger("bus")
    LOG.info("Starting message bus service (webrockets backend)...")

    config = load_message_bus_config()

    try:
        server = _build_server(config)
    except Exception as exc:
        error_hook(str(exc))
        raise

    t = threading.Thread(target=server.start, daemon=True)
    t.start()
    _wait_for_server_ready(config.host, config.port)
    ready_hook()
    wait_for_exit_signal()
    stopping_hook()


if __name__ == "__main__":
    main()
