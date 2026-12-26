# ovos-messagebus
<!-- agent-hint
covers: what the bus server does, install, start, the main configuration keys and the links into docs/
source: ovos_messagebus/__main__.py, ovos_messagebus/event_handler.py, ovos_messagebus/load_config.py, pyproject.toml
generated: no
verify: python3 docs/check_examples.py
see: docs/index.md
-->

`ovos-messagebus` is the WebSocket message bus server of [OpenVoiceOS](https://github.com/OpenVoiceOS). The OpenVoiceOS services connect to it and exchange `Message` objects. The server does not route: it sends each accepted frame to every connected client, the sender included.

## Install

```bash
uv pip install --prerelease=allow ovos-messagebus
```

`--prerelease=allow` is necessary: stable release 0.0.10 does not serve `wss://`, does not include the `webrockets` backend and does not have the [frame guard](docs/events.md).

## Start

```bash
ovos-messagebus
```

`python -m ovos_messagebus` does the same. The command takes no arguments. The server reads the `websocket` section of `mycroft.conf`.

The first frame that a client receives is this greeting:

```json
{"type": "connected", "data": {}, "context": {"session": {"session_id": "default"}}}
```

## Configuration

```json
{
  "websocket": {
    "host": "127.0.0.1",
    "port": 8181,
    "route": "/core",
    "ssl": false,
    "max_msg_size": 25
  }
}
```

These values are in the `mycroft.conf` that `ovos-config` ships. With them, the address is `ws://127.0.0.1:8181/core`. [Configuration](docs/configuration.md) lists all the keys.

**The bus has no authentication.** A client that connects can read and send every message. Keep `host` on `127.0.0.1`, and do not forward port 8181 to another network. For remote devices, use [HiveMind](https://github.com/JarbasHiveMind/HiveMind-core).

## Documentation

| Page | What you get there |
|---|---|
| [How the server works](docs/server.md) | Start sequence, relay, startup faults, Python entry points |
| [Configuration](docs/configuration.md) | All keys, TLS and debug logs |
| [Frames](docs/events.md) | What the server sends and what it drops |
| [Backends](docs/backends.md) | The optional `webrockets` backend and the benchmark script |
| [OVOS technical manual: Bus Service](https://openvoiceos.github.io/beta-technical-manual/bus-service/) | The bus in a complete OpenVoiceOS system |

## Other implementations

- [ovos-rust-messagebus](https://github.com/OscillateLabsLLC/ovos-rust-messagebus): a message bus server in Rust.
- [ovos-messagebus-cpp](https://github.com/OpenVoiceOS/ovos-messagebus-cpp): a message bus server in C++ (archived).

## Related projects

[ovos-bus-client](https://github.com/OpenVoiceOS/ovos-bus-client) is the Python client library for this bus. [ovos-core](https://github.com/OpenVoiceOS/ovos-core), [ovos-audio](https://github.com/OpenVoiceOS/ovos-audio), [ovos-gui](https://github.com/OpenVoiceOS/ovos-gui), [ovos-dinkum-listener](https://github.com/OpenVoiceOS/ovos-dinkum-listener) and [ovos-PHAL](https://github.com/OpenVoiceOS/ovos-PHAL) connect to it as clients.

## Credits

The source file headers carry the copyright of Mycroft AI Inc.

## License

Apache-2.0. See [LICENSE](LICENSE).
