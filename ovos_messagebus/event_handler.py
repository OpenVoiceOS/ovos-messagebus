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

import json
import sys
import traceback

from ovos_bus_client.message import Message
from ovos_bus_client.session import SessionManager
from ovos_config import Configuration
from ovos_utils.log import LOG
from pyee import EventEmitter
from tornado.websocket import WebSocketHandler

client_connections = []


def carrier_rejection(message: str) -> list[str] | None:
    """Apply the inbound frame guard shared by all backends.

    Returns None when `message` is to be relayed. Otherwise the message must
    be dropped, and the result lists the frames to broadcast to all clients
    (empty: drop silently).

    * a frame that does not parse as JSON is dropped (OVOS-MSG-1 §6.1)
    * valid JSON that is not an object is dropped (OVOS-MSG-1 §6.1)
    * a `context.session` that is present, not None and not an object is
      dropped with an `ovos.session.rejected` broadcast (OVOS-SESSION-1 §2.5)
    """
    try:
        parsed = json.loads(message)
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


class MessageBusEventHandler(WebSocketHandler):
    def __init__(self, application, request, **kwargs):
        super().__init__(application, request, **kwargs)
        self.emitter = EventEmitter()

    def on(self, event_name, handler):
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
        if not self.filter:
            try:
                # deserialize only when a handler exists, to keep the frame path cheap
                if self.emitter.event_names():
                    deserialized_message = Message.deserialize(message)
                    if self.emitter.listeners(deserialized_message.msg_type):
                        self.emitter.emit(deserialized_message.msg_type, deserialized_message)
            except Exception as e:
                LOG.exception(e)
                traceback.print_exc(file=sys.stdout)
        else:
            try:
                deserialized_message = Message.deserialize(message)
            except Exception:
                LOG.debug("MessageBusEventHandler: failed to deserialize message for filtering")
                deserialized_message = None

            if deserialized_message is not None and deserialized_message.msg_type not in self.filter_logs:
                LOG.debug(deserialized_message.msg_type +
                          f' source: {deserialized_message.context.get("source", [])}' +
                          f' destination: {deserialized_message.context.get("destination", [])}\n'
                          f'SESSION: {SessionManager.get(deserialized_message).serialize()}')

            try:
                if deserialized_message is not None and self.emitter.listeners(deserialized_message.msg_type):
                    self.emitter.emit(deserialized_message.msg_type, deserialized_message)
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

    def check_origin(self, origin):
        return True
