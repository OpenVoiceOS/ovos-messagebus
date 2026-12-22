# Copyright 2017 Mycroft AI Inc.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#    http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
"""Define the web socket event handler for the message bus."""
from __future__ import annotations

import ipaddress
import json
import math
import re
import sys
import traceback
from functools import lru_cache
from urllib.parse import urlsplit

from ovos_bus_client.message import Message
from ovos_bus_client.session import SessionManager
from ovos_config import Configuration
from ovos_utils.log import LOG
from pyee import EventEmitter
from tornado.websocket import WebSocketHandler

client_connections = []


def _reject_constant(name: str):
    raise ValueError(f"non-finite number: {name}")


def _finite_float(text: str) -> float:
    value = float(text)
    if math.isinf(value):
        raise ValueError(f"number out of range: {text}")
    return value


_FINITE_DECODER = json.JSONDecoder(parse_constant=_reject_constant,
                                   parse_float=_finite_float)


def carrier_rejection(message: str) -> list[str] | None:
    """Apply the inbound frame guard shared by all backends.

    Returns None when `message` is to be relayed. Otherwise the message must
    be dropped, and the result lists the frames to broadcast to all clients
    (empty: drop silently).

    * a frame that does not parse as JSON is dropped (OVOS-MSG-1 §6.1); a
      number that is not finite (`NaN`, `Infinity`, `1e999`) is not JSON
    * valid JSON that is not an object is dropped (OVOS-MSG-1 §6.1)
    * a `context.session` that is present, not None and not an object is
      dropped with an `ovos.session.rejected` broadcast (OVOS-SESSION-1 §2.5)
    """
    try:
        if isinstance(message, (bytes, bytearray)):
            message = message.decode(json.detect_encoding(message), "surrogatepass")
        parsed = _FINITE_DECODER.decode(message)
    except (ValueError, RecursionError):  # RecursionError: deeply nested JSON
        LOG.warning("dropping a frame that is not JSON")
        return []
    if not isinstance(parsed, dict):
        LOG.warning("dropping a frame that is valid JSON but not an object")
        return []
    context = parsed.get("context")
    if not isinstance(context, dict):
        return None
    session = context.get("session")
    if session is None or isinstance(session, dict):
        return None

    msg_type = parsed.get("type")
    LOG.warning(f"dropping message with malformed session carrier: {msg_type}")
    rejection_context = {}
    if context.get("utterance_id"):
        rejection_context["utterance_id"] = context["utterance_id"]
    return [Message("ovos.session.rejected",
                    data={"msg_type": msg_type, "reason": "malformed_carrier"},
                    context=rejection_context).serialize()]


_AUTHORITY = re.compile(r"(\[[0-9a-fA-F:.]+\]|[^\[\]@:,\s]+)(:\d+)?")


def _parse_origin(origin: str) -> tuple[str, str, int | None] | None:
    """Split `scheme://host[:port]`; None for `null` and malformed values."""
    try:
        parts = urlsplit(origin)
        port = parts.port
    except ValueError:
        return None
    if (not parts.scheme or parts.path or parts.query or parts.fragment
            or not _AUTHORITY.fullmatch(parts.netloc)):
        return None
    return (parts.scheme, parts.hostname,
            port or {"http": 80, "https": 443}.get(parts.scheme))


def _ip_address(host: str):
    try:
        return ipaddress.ip_address(host)
    except ValueError:
        return None


def _is_local_origin(host: str, host_header: str) -> bool:
    """True for a loopback origin, or for the IP address the request names."""
    address = _ip_address(host)
    if host == "localhost" or (address is not None and address.is_loopback):
        return True
    # IP addresses only: a host name does not say which address was reached
    match = _AUTHORITY.fullmatch(host_header)
    return (address is not None and match is not None
            and address == _ip_address(match[1].strip("[]")))


@lru_cache(maxsize=None)
def _warn_bad_entry(entry: str) -> None:
    LOG.warning(f"Ignored websocket.allowed_origins entry {entry}")


def _allowed_origins() -> set:
    """Return the configured parsed origins, and "*" when it is listed."""
    entries = Configuration().get("websocket", {}).get("allowed_origins")
    if entries is None:
        return set()
    if not isinstance(entries, list):
        entries = [entries]
    allowed = set()
    for entry in entries:
        parsed = entry
        if entry != "*":
            parsed = (_parse_origin(entry.rstrip("/"))
                      if isinstance(entry, str) else None)
        if parsed is None:
            _warn_bad_entry(repr(entry))
        else:
            allowed.add(parsed)
    return allowed


def origin_allowed(origin: str | None, host_header: str,
                   user_agent: str | None,
                   accept_encoding: str | None) -> bool:
    """Apply the handshake origin rule shared by all backends.

    A handshake with neither a User-Agent nor an Accept-Encoding header is
    not from a browser. `websocket-client` sends an Origin header and neither
    of the two. A browser with a changed configuration can send no
    User-Agent, but it still sends Accept-Encoding.
    """
    if origin is None or (user_agent is None and accept_encoding is None):
        return True
    allowed = _allowed_origins()
    if "*" in allowed:
        return True
    parsed = _parse_origin(origin)
    if parsed is not None and (
            _is_local_origin(parsed[1], host_header)
            or parsed in allowed):
        return True
    LOG.warning(f"Refused websocket handshake from origin {origin!r}, "
                "see websocket.allowed_origins")
    return False


class MessageBusEventHandler(WebSocketHandler):
    def __init__(self, application, request, **kwargs):
        super().__init__(application, request, **kwargs)
        self.emitter = EventEmitter()

    _has_handlers = False

    def on(self, event_name, handler):
        self._has_handlers = True
        self.emitter.on(event_name, handler)

    @property
    def filter(self) -> bool:
        return Configuration().get("websocket", {}).get("filter", False)

    @property
    def filter_logs(self) -> list:
        return Configuration().get("websocket", {}).get("filter_logs", ["gui.status.request", "gui.page.upload"])

    @property
    def max_message_size(self) -> int:
        return Configuration().get("websocket", {}).get("max_msg_size", 10) * 1024 * 1024

    def _reject_malformed_carrier(self, message: str) -> bool:
        """Return True if `message` was dropped by the carrier guard."""
        rejection = carrier_rejection(message)
        if rejection is None:
            return False
        for frame in rejection:
            for client in client_connections:
                client.write_message(frame)
        return True

    def on_message(self, message):
        if self._reject_malformed_carrier(message):
            return
        filtering = self.filter
        deserialized_message = None
        # with the filter off, deserialize only when a handler exists
        if filtering or self._has_handlers:
            try:
                deserialized_message = Message.deserialize(message)
            except Exception:
                LOG.debug("MessageBusEventHandler: failed to deserialize message")

        if deserialized_message is not None:
            msg_type = deserialized_message.msg_type
            if filtering and msg_type not in self.filter_logs:
                LOG.debug(msg_type +
                          f' source: {deserialized_message.context.get("source", [])}' +
                          f' destination: {deserialized_message.context.get("destination", [])}\n'
                          f'SESSION: {SessionManager.get(deserialized_message).serialize()}')
            try:
                # pyee raises on an "error" event that has no listener
                if self.emitter.listeners(msg_type):
                    self.emitter.emit(msg_type, deserialized_message)
            except Exception as e:
                LOG.exception(e)
                traceback.print_exc(file=sys.stdout)

        for client in client_connections:
            client.write_message(message)

    def open(self):
        self.write_message(Message("connected",
                                   context={"session": {"session_id": "default"}}).serialize())
        client_connections.append(self)

    def on_close(self):
        client_connections.remove(self)

    def emit(self, channel_message):
        if callable(getattr(channel_message, 'serialize', None)):
            self.write_message(channel_message.serialize())
        else:
            self.write_message(json.dumps(channel_message))

    def prepare(self):
        # not check_origin(): Tornado 6.6 skips it when Origin equals Host
        headers = self.request.headers
        if not origin_allowed(headers.get("Origin"), headers.get("Host", ""),
                              headers.get("User-Agent"),
                              headers.get("Accept-Encoding")):
            self.set_status(403)
            self.finish()

    def check_origin(self, origin):
        return True  # prepare() applies the rule
