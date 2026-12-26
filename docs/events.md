# Frames
<!-- agent-hint
covers: the frames that the bus server makes, relays and drops
source: ovos_messagebus/event_handler.py, ovos_messagebus/backends/webrockets_backend.py
generated: no
verify: python3 docs/check_examples.py
see: server.md
-->

This page lists the frames that the server makes itself and the frames that it refuses to relay. Both backends apply the same rules.

## Frames that the server makes

| Message type | Sent to | When |
|---|---|---|
| `connected` | the new client only | a client connects |
| `ovos.session.rejected` | every client | the server drops a message with a malformed session |

The greeting has this form:

```json
{"type": "connected", "data": {}, "context": {"session": {"session_id": "default"}}}
```

The rejection names the type of the dropped message:

```json
{"type": "ovos.session.rejected", "data": {"msg_type": "speak", "reason": "malformed_carrier"}, "context": {}}
```

When the dropped message has a `context.utterance_id`, the rejection carries it in its `context`.

## Frames that the server drops

| Frame | Result |
|---|---|
| Not JSON | dropped, warning in the log |
| `NaN`, `Infinity`, `-Infinity`, or a decimal number outside the float range, such as `1e999` | dropped as not JSON |
| JSON that is too deeply nested to parse | dropped as not JSON |
| Valid JSON that is not an object | dropped, warning in the log |
| `context.session` is present, is not `null` and is not an object | dropped, then `ovos.session.rejected` to every client |

The server relays all other frames unchanged. It does not check `type`, `data` or a `context` that is not an object.

## Application messages

The server gives no meaning to other message types: the clients define them. The manual lists them in the [Bus Events Reference](https://openvoiceos.github.io/beta-technical-manual/bus-events/).

---
[← Configuration](configuration.md) · [Home](index.md) · [Backends →](backends.md)
