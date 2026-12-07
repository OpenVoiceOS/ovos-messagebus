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
"""Unit tests for ovos_messagebus.event_handler."""
import json
import pytest
from unittest.mock import patch, MagicMock, call


def _make_handler():
    """Create a MessageBusEventHandler without tornado's __init__."""
    from ovos_messagebus.event_handler import MessageBusEventHandler
    handler = object.__new__(MessageBusEventHandler)
    # Minimal EventEmitter init so .on() works
    from pyee import EventEmitter
    handler.emitter = EventEmitter()
    return handler


class TestMessageBusEventHandlerProperties:
    def test_filter_false_by_default(self):
        handler = _make_handler()
        ws_cfg = {"websocket": {}}
        with patch("ovos_messagebus.event_handler.Configuration",
                   return_value=ws_cfg):
            assert handler.filter is False

    def test_filter_true_when_configured(self):
        handler = _make_handler()
        ws_cfg = {"websocket": {"filter": True}}
        with patch("ovos_messagebus.event_handler.Configuration",
                   return_value=ws_cfg):
            assert handler.filter is True

    def test_max_message_size_default_10mb(self):
        handler = _make_handler()
        ws_cfg = {"websocket": {}}
        with patch("ovos_messagebus.event_handler.Configuration",
                   return_value=ws_cfg):
            assert handler.max_message_size == 10 * 1024 * 1024

    def test_max_message_size_custom(self):
        handler = _make_handler()
        ws_cfg = {"websocket": {"max_msg_size": 5}}
        with patch("ovos_messagebus.event_handler.Configuration",
                   return_value=ws_cfg):
            assert handler.max_message_size == 5 * 1024 * 1024

    def test_filter_logs_defaults(self):
        handler = _make_handler()
        ws_cfg = {"websocket": {}}
        with patch("ovos_messagebus.event_handler.Configuration",
                   return_value=ws_cfg):
            logs = handler.filter_logs
        assert "gui.status.request" in logs
        assert "gui.page.upload" in logs


class TestClientConnections:
    def test_open_adds_connection(self):
        from ovos_messagebus import event_handler
        handler = _make_handler()
        handler.write_message = MagicMock()
        original_connections = list(event_handler.client_connections)
        try:
            event_handler.client_connections.clear()
            handler.open()
            assert handler in event_handler.client_connections
        finally:
            event_handler.client_connections.clear()
            event_handler.client_connections.extend(original_connections)

    def test_on_close_removes_connection(self):
        from ovos_messagebus import event_handler
        handler = _make_handler()
        handler.write_message = MagicMock()
        original_connections = list(event_handler.client_connections)
        try:
            event_handler.client_connections.clear()
            event_handler.client_connections.append(handler)
            handler.on_close()
            assert handler not in event_handler.client_connections
        finally:
            event_handler.client_connections.clear()
            event_handler.client_connections.extend(original_connections)


class TestOnMessage:
    """Tests for MessageBusEventHandler.on_message broadcast behaviour."""

    def _make_handler_with_clients(self):
        from ovos_messagebus import event_handler
        handler = _make_handler()
        handler.write_message = MagicMock()
        # Register handler as the only subscriber
        original = list(event_handler.client_connections)
        event_handler.client_connections.clear()
        event_handler.client_connections.append(handler)
        return handler, event_handler, original

    def test_filter_false_broadcasts_valid_message(self):
        handler, event_handler, original = self._make_handler_with_clients()
        try:
            ws_cfg = {"websocket": {"filter": False}}
            with patch("ovos_messagebus.event_handler.Configuration", return_value=ws_cfg):
                handler.on_message('{"type":"test","data":{},"context":{}}')
            handler.write_message.assert_called_once()
        finally:
            event_handler.client_connections.clear()
            event_handler.client_connections.extend(original)

    def test_filter_true_broadcasts_valid_message(self):
        handler, event_handler, original = self._make_handler_with_clients()
        try:
            ws_cfg = {"websocket": {"filter": True, "filter_logs": []}}
            with patch("ovos_messagebus.event_handler.Configuration", return_value=ws_cfg):
                with patch("ovos_messagebus.event_handler.Message") as msg_mock:
                    with patch("ovos_messagebus.event_handler.SessionManager"):
                        fake_msg = MagicMock()
                        fake_msg.msg_type = "test.type"
                        msg_mock.deserialize.return_value = fake_msg
                        handler.on_message('{"type":"test.type","data":{},"context":{}}')
            handler.write_message.assert_called_once()
        finally:
            event_handler.client_connections.clear()
            event_handler.client_connections.extend(original)

    def test_filter_true_drops_non_json_frame(self):
        """A frame that is not JSON is dropped before filter-mode handling."""
        handler, event_handler, original = self._make_handler_with_clients()
        try:
            ws_cfg = {"websocket": {"filter": True, "filter_logs": []}}
            with patch("ovos_messagebus.event_handler.Configuration", return_value=ws_cfg):
                with patch("ovos_messagebus.event_handler.Message") as msg_mock:
                    handler.on_message("not-valid-json")
            handler.write_message.assert_not_called()
            msg_mock.deserialize.assert_not_called()
        finally:
            event_handler.client_connections.clear()
            event_handler.client_connections.extend(original)

    def test_filter_true_broadcasts_non_ovos_dict(self):
        """JSON that parses but lacks OVOS fields must still be broadcast."""
        handler, event_handler, original = self._make_handler_with_clients()
        try:
            ws_cfg = {"websocket": {"filter": True, "filter_logs": []}}
            payload = '{"hello": "world"}'
            with patch("ovos_messagebus.event_handler.Configuration", return_value=ws_cfg):
                handler.on_message(payload)
            handler.write_message.assert_called_once_with(payload)
        finally:
            event_handler.client_connections.clear()
            event_handler.client_connections.extend(original)


class TestRejectMalformedCarrier:
    """OVOS-SESSION-1 §2.5: a `session` value that is present but not a
    JSON object is a malformed carrier and must be dropped, not relayed."""

    def _make_handler_with_clients(self):
        from ovos_messagebus import event_handler
        handler = _make_handler()
        handler.write_message = MagicMock()
        original = list(event_handler.client_connections)
        event_handler.client_connections.clear()
        event_handler.client_connections.append(handler)
        return handler, event_handler, original

    def test_malformed_session_string_is_dropped_and_rejected(self):
        handler, event_handler, original = self._make_handler_with_clients()
        try:
            ws_cfg = {"websocket": {"filter": False}}
            payload = json.dumps({"type": "ovos.utterance.handle", "data": {},
                                   "context": {"session": "not-an-object"}})
            with patch("ovos_messagebus.event_handler.Configuration", return_value=ws_cfg):
                handler.on_message(payload)
            handler.write_message.assert_called_once()
            sent = json.loads(handler.write_message.call_args[0][0])
            assert sent["type"] == "ovos.session.rejected"
            assert sent["data"] == {"msg_type": "ovos.utterance.handle",
                                     "reason": "malformed_carrier"}
            assert "session" not in sent["context"]
        finally:
            event_handler.client_connections.clear()
            event_handler.client_connections.extend(original)

    def test_malformed_session_carries_utterance_id(self):
        handler, event_handler, original = self._make_handler_with_clients()
        try:
            ws_cfg = {"websocket": {"filter": False}}
            payload = json.dumps({"type": "recognizer_loop:utterance", "data": {},
                                   "context": {"session": 42,
                                               "utterance_id": "abc-123"}})
            with patch("ovos_messagebus.event_handler.Configuration", return_value=ws_cfg):
                handler.on_message(payload)
            sent = json.loads(handler.write_message.call_args[0][0])
            assert sent["context"]["utterance_id"] == "abc-123"
            assert "session" not in sent["context"]
        finally:
            event_handler.client_connections.clear()
            event_handler.client_connections.extend(original)

    def test_null_session_is_relayed_untouched(self):
        handler, event_handler, original = self._make_handler_with_clients()
        try:
            ws_cfg = {"websocket": {"filter": False}}
            payload = json.dumps({"type": "test", "data": {},
                                   "context": {"session": None}})
            with patch("ovos_messagebus.event_handler.Configuration", return_value=ws_cfg):
                handler.on_message(payload)
            handler.write_message.assert_called_once_with(payload)
        finally:
            event_handler.client_connections.clear()
            event_handler.client_connections.extend(original)

    def test_absent_session_is_relayed_untouched(self):
        handler, event_handler, original = self._make_handler_with_clients()
        try:
            ws_cfg = {"websocket": {"filter": False}}
            payload = json.dumps({"type": "test", "data": {}, "context": {}})
            with patch("ovos_messagebus.event_handler.Configuration", return_value=ws_cfg):
                handler.on_message(payload)
            handler.write_message.assert_called_once_with(payload)
        finally:
            event_handler.client_connections.clear()
            event_handler.client_connections.extend(original)

    def test_dict_session_is_relayed_untouched(self):
        handler, event_handler, original = self._make_handler_with_clients()
        try:
            ws_cfg = {"websocket": {"filter": False}}
            payload = json.dumps({"type": "test", "data": {},
                                   "context": {"session": {"session_id": "s1"}}})
            with patch("ovos_messagebus.event_handler.Configuration", return_value=ws_cfg):
                handler.on_message(payload)
            handler.write_message.assert_called_once_with(payload)
        finally:
            event_handler.client_connections.clear()
            event_handler.client_connections.extend(original)


class TestNonDictContextIsRelayed:
    """A non-dict `context` must never crash on_message; it is relayed
    byte-for-byte, same as dev's pre-§2.5 behaviour."""

    def _make_handler_with_clients(self):
        from ovos_messagebus import event_handler
        handler = _make_handler()
        handler.write_message = MagicMock()
        original = list(event_handler.client_connections)
        event_handler.client_connections.clear()
        event_handler.client_connections.append(handler)
        return handler, event_handler, original

    def test_string_context_is_relayed(self):
        handler, event_handler, original = self._make_handler_with_clients()
        try:
            ws_cfg = {"websocket": {"filter": False}}
            payload = json.dumps({"type": "test", "data": {},
                                   "context": "session_data"})
            with patch("ovos_messagebus.event_handler.Configuration", return_value=ws_cfg):
                handler.on_message(payload)
            handler.write_message.assert_called_once_with(payload)
        finally:
            event_handler.client_connections.clear()
            event_handler.client_connections.extend(original)

    def test_list_context_is_relayed(self):
        handler, event_handler, original = self._make_handler_with_clients()
        try:
            ws_cfg = {"websocket": {"filter": False}}
            payload = json.dumps({"type": "test", "data": {},
                                   "context": ["session"]})
            with patch("ovos_messagebus.event_handler.Configuration", return_value=ws_cfg):
                handler.on_message(payload)
            handler.write_message.assert_called_once_with(payload)
        finally:
            event_handler.client_connections.clear()
            event_handler.client_connections.extend(original)

    def test_int_context_is_relayed(self):
        handler, event_handler, original = self._make_handler_with_clients()
        try:
            ws_cfg = {"websocket": {"filter": False}}
            payload = json.dumps({"type": "test", "data": {}, "context": 5})
            with patch("ovos_messagebus.event_handler.Configuration", return_value=ws_cfg):
                handler.on_message(payload)
            handler.write_message.assert_called_once_with(payload)
        finally:
            event_handler.client_connections.clear()
            event_handler.client_connections.extend(original)

    @pytest.mark.parametrize("payload", ["zzz", "{broken", "", "[" * 100000])
    def test_non_json_frame_is_dropped(self, payload):
        handler, event_handler, original = self._make_handler_with_clients()
        try:
            ws_cfg = {"websocket": {"filter": False}}
            emitted = []
            handler.emitter.on("zzz", lambda *a: emitted.append(a))
            with patch("ovos_messagebus.event_handler.Configuration", return_value=ws_cfg):
                handler.on_message(payload)
            handler.write_message.assert_not_called()
            assert emitted == []
            valid = json.dumps({"type": "test", "data": {}, "context": {}})
            with patch("ovos_messagebus.event_handler.Configuration", return_value=ws_cfg):
                handler.on_message(valid)
            handler.write_message.assert_called_once_with(valid)
        finally:
            event_handler.client_connections.clear()
            event_handler.client_connections.extend(original)


class TestEmit:
    def test_emit_serializable_object(self):
        from ovos_bus_client.message import Message
        handler = _make_handler()
        handler.write_message = MagicMock()
        msg = Message("test.msg", {"key": "value"})
        handler.emit(msg)
        handler.write_message.assert_called_once_with(msg.serialize())

    def test_emit_plain_dict(self):
        handler = _make_handler()
        handler.write_message = MagicMock()
        data = {"type": "test", "data": {}}
        handler.emit(data)
        handler.write_message.assert_called_once_with(json.dumps(data))

    def test_check_origin_always_true(self):
        handler = _make_handler()
        assert handler.check_origin("http://any.origin") is True
        assert handler.check_origin("") is True


class TestHandlerDelivery:
    """MessageBusEventHandler.on() handlers run whatever `filter` is."""

    @pytest.mark.parametrize("filter_on", [False, True])
    def test_on_handler_receives_message(self, filter_on):
        from ovos_bus_client.message import Message
        from ovos_messagebus import event_handler
        handler = _make_handler()
        handler.write_message = MagicMock()
        got = []
        handler.on("foo.bar", got.append)
        raw = Message("foo.bar", {"x": 1}).serialize()
        original = list(event_handler.client_connections)
        event_handler.client_connections[:] = [handler]
        try:
            with patch("ovos_messagebus.event_handler.Configuration",
                       return_value={"websocket": {"filter": filter_on}}):
                handler.on_message(raw)
        finally:
            event_handler.client_connections[:] = original
        assert [(m.msg_type, m.data) for m in got] == [("foo.bar", {"x": 1})]
        handler.write_message.assert_called_once_with(raw)

    @pytest.mark.parametrize("filter_on", [False, True])
    def test_error_message_without_listener_logs_no_exception(self, filter_on):
        from ovos_bus_client.message import Message
        from ovos_messagebus import event_handler
        handler = _make_handler()
        handler.write_message = MagicMock()
        handler.on("other", lambda m: None)
        raw = Message("error", {"e": 1}).serialize()
        original = list(event_handler.client_connections)
        event_handler.client_connections[:] = [handler]
        try:
            with patch("ovos_messagebus.event_handler.Configuration",
                       return_value={"websocket": {"filter": filter_on}}), \
                    patch("ovos_messagebus.event_handler.LOG") as log:
                handler.on_message(raw)
        finally:
            event_handler.client_connections[:] = original
        log.exception.assert_not_called()
        handler.write_message.assert_called_once_with(raw)

    def test_error_message_reaches_error_listener(self):
        from ovos_bus_client.message import Message
        handler = _make_handler()
        got = []
        handler.on("error", got.append)
        raw = Message("error", {"e": 1}).serialize()
        with patch("ovos_messagebus.event_handler.Configuration",
                   return_value={"websocket": {"filter": True}}):
            handler.on_message(raw)
        assert [m.data for m in got] == [{"e": 1}]

    @pytest.mark.parametrize("filter_on", [False, True])
    def test_json_that_is_not_a_message_logs_no_exception(self, filter_on):
        from ovos_messagebus import event_handler
        handler = _make_handler()
        handler.write_message = MagicMock()
        handler.on("foo.bar", lambda m: None)
        original = list(event_handler.client_connections)
        event_handler.client_connections[:] = [handler]
        try:
            with patch("ovos_messagebus.event_handler.Configuration",
                       return_value={"websocket": {"filter": filter_on}}), \
                    patch("ovos_messagebus.event_handler.LOG") as log:
                handler.on_message("{}")
        finally:
            event_handler.client_connections[:] = original
        log.exception.assert_not_called()
        handler.write_message.assert_called_once_with("{}")


class TestNonFiniteNumbers:
    """OVOS-MSG-1 §6: a Message is JSON with finite numbers."""

    @pytest.mark.parametrize("frame", [
        '{"type":"a.b","data":{"x":NaN},"context":{}}',
        '{"type":"a.b","data":{},"context":{"x":Infinity}}',
        '{"type":"a.b","data":{"x":[1,[-Infinity]]},"context":{}}',
        '{"type":"a.b","data":{"x":1e999},"context":{}}',
        '{"type":"a.b","data":{"x":-1e999},"context":{}}',
        b'{"type":"a.b","data":{"x":NaN},"context":{}}',
        '{"type":"a.b","data":{"x":1E+0400},"context":{}}',
        '{"type":"a.b","data":{"x":1' + "0" * 400 + '.5},"context":{}}',
    ])
    def test_non_finite_frame_is_dropped_silently(self, frame):
        from ovos_messagebus.event_handler import carrier_rejection
        assert carrier_rejection(frame) == []

    @pytest.mark.parametrize("frame", [
        '{"type":"a.b","data":{"x":"NaN"},"context":{}}',
        '{"type":"a.b","data":{"Infinity":1},"context":{}}',
        '{"type":"a.b","data":{"x":1e308},"context":{}}',
        '{"type":"a.b","data":{"x":1e-400},"context":{}}',
        '{"type":"a.b","data":{"x":12345678901234567890},"context":{}}',
        '  \n{"type":"a.b","data":{},"context":{}}\t ',
        '{"type":"a.b","data":{},"context":{"session":null}}',
        b'{"type":"a.b","data":{},"context":{}}',
        '{"type":"a.b","data":{},"context":{}}'.encode("utf-16"),
    ])
    def test_finite_frame_is_relayed(self, frame):
        from ovos_messagebus.event_handler import carrier_rejection
        assert carrier_rejection(frame) is None

    @pytest.mark.parametrize("frame", ["zzz", "[1]", "[" * 100000, b"\xff\xfe\xfd"])
    def test_other_drops_are_unchanged(self, frame):
        from ovos_messagebus.event_handler import carrier_rejection
        assert carrier_rejection(frame) == []

    def test_malformed_session_still_rejected(self):
        from ovos_messagebus.event_handler import carrier_rejection
        frames = carrier_rejection('{"type":"a.b","data":{},"context":{"session":"x"}}')
        assert len(frames) == 1
        assert json.loads(frames[0])["type"] == "ovos.session.rejected"

    def test_handler_relays_to_no_client(self):
        from ovos_messagebus import event_handler
        handler = _make_handler()
        handler.write_message = MagicMock()
        original = list(event_handler.client_connections)
        event_handler.client_connections[:] = [handler]
        try:
            ws_cfg = {"websocket": {"filter": False}}
            with patch("ovos_messagebus.event_handler.Configuration", return_value=ws_cfg):
                handler.on_message('{"type":"a.b","data":{"x":NaN},"context":{}}')
            handler.write_message.assert_not_called()
        finally:
            event_handler.client_connections[:] = original
