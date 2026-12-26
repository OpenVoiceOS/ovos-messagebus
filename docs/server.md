# How the server works
<!-- agent-hint
covers: the path of a frame, start and stop, startup faults, and the Python entry points of the Tornado server
source: ovos_messagebus/__main__.py, ovos_messagebus/event_handler.py, ovos_messagebus/load_config.py
generated: no
verify: python3 docs/check_examples.py
see: configuration.md, events.md
-->

This page tells what the default (Tornado) server does with a connection and a frame. Read it to debug the bus or to start it from Python.

## The path of a frame

```mermaid
flowchart LR
    A[Client A sends a frame] --> G{Passes the frame guard?}
    G -- no --> D[Dropped]
    G -- yes --> L[Log line and in-process handlers, when in use]
    L --> B[Sent unchanged to every client, A included]
```

1. A client opens a WebSocket on `route`. The server sends the `connected` greeting to that client only, then adds the client to its list.
2. The client sends a frame. The [frame guard](events.md) reads it as JSON.
3. The server sends the frame, unchanged, to each client on the list. The sender receives its own message.
4. When the connection closes, the server removes the client from the list.

The server stores no messages and has no subscriptions. A client does not receive the frames that the bus relayed while the client was disconnected. A client selects the message types that it wants on its own side.

## Start and stop

1. The command reads `host`, `port`, `route` and `ssl` from the configuration.
2. It starts the Tornado I/O loop in a daemon thread. That thread opens the listener.
3. The main thread logs `Message bus service started!` and waits.
4. `SIGINT` or `SIGTERM` ends the wait. The process logs `Message bus is shutting down...` and exits.

The logger name of the service is `bus`.

## Startup faults

The `started` log line shows that the server thread started. It does not show that the listener is open. When the listener fails, the thread ends with a traceback and the process continues to run. Some causes are:

- another process uses the port,
- a configured `ssl_cert` or `ssl_key` file does not exist,
- `ssl` is `true`, no certificate is configured, and the `ssl` extra is not installed.

After a start, read the log for a traceback, or connect a client.

A configuration fault stops the process before the thread starts: an empty `host`, `port` or `route` raises `ValueError`, and a configuration with no `websocket` section raises `KeyError`.

## Start the server from Python

```python
from ovos_messagebus.__main__ import main

main(ready_hook=lambda: print("ready"), stopping_hook=lambda: print("stopping"))
```

`main()` blocks until a signal arrives. It also accepts `error_hook`, but the Tornado server does not call it.

`load_message_bus_config(**overrides)` in `ovos_messagebus.load_config` returns a named tuple with the fields `host`, `port`, `route` and `ssl`. A non-empty `host`, `port` or `route` argument replaces the configured value. An `ssl` argument replaces the configured value each time you pass it.

## In-process handlers

`MessageBusEventHandler` is a Tornado `WebSocketHandler`, and each connection has its own object. `handler.on(msg_type, callback)` registers a callback on one such object. The callback receives each `Message` of that type that arrives on that connection. The relay to the clients does not change.

---
[Home](index.md) · [Configuration →](configuration.md)
