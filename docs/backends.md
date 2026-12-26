# Backends
<!-- agent-hint
covers: the optional webrockets backend, how it differs from the Tornado server, and the benchmark script
source: ovos_messagebus/backends/webrockets_backend.py, benchmark/run_benchmark.py, pyproject.toml
generated: no
verify: python3 docs/check_examples.py
see: configuration.md
-->

The package has a second backend that uses [webrockets](https://github.com/ploMP4/webrockets), a WebSocket server written in Rust. This page shows how to run it, what it does not do and how to measure a backend.

## Run the webrockets backend

```bash
uv pip install --prerelease=allow "ovos-messagebus[webrockets]"
python -m ovos_messagebus.backends.webrockets_backend
```

Stop the Tornado server first. Both backends read the same `websocket` section, so they use the same port.

## Differences from the Tornado server

The two backends send the same greeting, relay each frame to every client and apply the same [frame guard](events.md).

| Feature | Tornado | webrockets |
|---|---|---|
| Start command | `ovos-messagebus` | `python -m ovos_messagebus.backends.webrockets_backend` |
| `host`, `port`, `route` | yes | yes |
| `filter`, `filter_logs` | read for each message | read once at start |
| `max_msg_size` | enforced | not read |
| `ssl` | serves `wss://` | refuses to start when `ssl` is on |
| In-process `on()` handlers | yes | no |

To serve `wss://` with webrockets, put a TLS reverse proxy in front of it and leave `ssl` off.

The `main()` function of the backend takes `ready_hook`, `error_hook` and `stopping_hook`. It calls `error_hook` when it cannot build the server, for example when `ssl` is on. It waits up to 5 seconds for the port. If the port does not answer, it logs a warning and calls `ready_hook`.

## Measure a backend

`benchmark/run_benchmark.py` connects a set of receivers and one sender to a running server. It reports the delivery rate, the latency percentiles, the lost messages and the connection errors. The script is in the repository, not in the installed package.

```bash
git clone https://github.com/OpenVoiceOS/ovos-messagebus
cd ovos-messagebus
uv venv
uv pip install --python .venv/bin/python --prerelease=allow -e ".[benchmark]"
```

Start a server, then run the script against it:

```bash
.venv/bin/python benchmark/run_benchmark.py --clients 20 --messages 1000
```

| Option | Default | Effect |
|---|---|---|
| `--url` | `ws://localhost:8181/core` | Server to measure |
| `--backend` | `tornado` | Label in the report |
| `--clients` | `20` | Number of receivers |
| `--messages` | `500` | Messages that the sender sends |
| `--warmup` | `10` | Messages sent before the measurement |
| `--timeout` | `5.0` | Seconds to wait for a connection or a message |
| `--json` | off | Print the results as JSON after the text report |
| `--compare` | off | Measure three running servers in turn |
| `--tornado-url` | `ws://localhost:8181/core` | Tornado server for `--compare` |
| `--webrockets-url` | `ws://localhost:8182/core` | webrockets server for `--compare` |
| `--rust-url` | `ws://localhost:8183/core` | Rust server for `--compare` |

For `--compare`, start each server on its own port. To give the two Python backends different ports, start each with its own `XDG_CONFIG_HOME` directory. The third URL is for [ovos-rust-messagebus](https://github.com/OscillateLabsLLC/ovos-rust-messagebus), which its own repository documents.

---
[← Frames](events.md) · [Home](index.md)
