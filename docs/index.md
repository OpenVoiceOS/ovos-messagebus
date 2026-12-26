# ovos-messagebus documentation
<!-- agent-hint
covers: the list of documentation pages in reading order
source: docs/
generated: no
verify: python3 docs/check_examples.py
see: ../README.md
-->

`ovos-messagebus` sends each message of one WebSocket client to all the clients. The [README](../README.md) gives the install and start commands.

| Page | What you get there |
|---|---|
| [How the server works](server.md) | The path of a frame, the start sequence, startup faults and the Python entry points |
| [Configuration](configuration.md) | Each `websocket` key, how to serve `wss://` and how to log the traffic |
| [Frames](events.md) | The frames that the server makes, relays and drops |
| [Backends](backends.md) | The optional `webrockets` backend, its limits and the benchmark script |
