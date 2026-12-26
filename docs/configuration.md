# Configuration
<!-- agent-hint
covers: every websocket configuration key that the server reads, TLS setup and traffic logs
source: ovos_messagebus/load_config.py, ovos_messagebus/__main__.py, ovos_messagebus/event_handler.py, ovos_messagebus/ssl_utils.py
generated: no
verify: python3 docs/check_examples.py
see: server.md, backends.md
-->

The server reads the `websocket` section of `mycroft.conf`. This page shows how to set the address, TLS and traffic logs, then lists each key.

## Example

Put your changes in the user file, `~/.config/mycroft/mycroft.conf`, then restart the server.

```json
{
  "websocket": {
    "host": "127.0.0.1",
    "port": 8181,
    "route": "/core"
  }
}
```

`ovos-bus-client` reads `host`, `port` and `route` from the same section, so clients on the same configuration find the server.

## Serve wss://

1. Install the `ssl` extra, which adds `cryptography`:

   ```bash
   uv pip install --prerelease=allow "ovos-messagebus[ssl]"
   ```

2. Set `ssl` to `true`. To use your own certificate, set the paths of both PEM files:

   ```json
   {
     "websocket": {
       "ssl": true,
       "ssl_cert": "/etc/ssl/certs/bus.crt",
       "ssl_key": "/etc/ssl/private/bus.key"
     }
   }
   ```

3. Restart the server.

A client must also use `wss://`. In the stable release 1.5.0 of `ovos-bus-client`, `MessageBusClient` does not read `ssl` from the configuration. With that release, pass `ssl=True` to `MessageBusClient`, or install `ovos-bus-client` 2.11.31a1 or later.

When `ssl_cert` or `ssl_key` is not set, the server makes a self-signed certificate. You do not need your own files for this, but you need the `ssl` extra.

- Files: `ovos-messagebus.crt` and `ovos-messagebus.key` in `$XDG_DATA_HOME/OpenVoiceOS/ovos-messagebus/certs/`. The default of `XDG_DATA_HOME` is `~/.local/share`.
- Key: RSA 2048 bits, signed with SHA-256.
- Names: `localhost`, the host name of the machine and `127.0.0.1`.
- Life: 10 x 365 days. The server uses the files again while both exist. To replace them, delete them and restart.

A client that verifies certificates rejects a self-signed certificate. Add the certificate to the trust store of the client machine, or use a certificate that the clients trust. TLS encrypts the connection. It does not authenticate the client.

## Log the traffic

```json
{
  "logging": {"bus": {"log_level": "DEBUG"}},
  "websocket": {"filter": true}
}
```

With `filter` on, the server writes a `DEBUG` line for each message: the type, `context.source`, `context.destination` and the session. It writes no line for a type that is in `filter_logs`. A frame that is not a valid `Message` gets a "failed to deserialize" line, and the server relays it.

## Keys

| Key | Shipped value | Value in the code when the key is absent | Effect |
|---|---|---|---|
| `host` | `"127.0.0.1"` | none | Address that the server listens on |
| `port` | `8181` | none | TCP port |
| `route` | `"/core"` | none | URL path of the WebSocket |
| `ssl` | `false` | off | Serve `wss://` in place of `ws://` |
| `ssl_cert` | not set | none | PEM certificate file |
| `ssl_key` | not set | none | PEM private key file |
| `max_msg_size` | `25` | `10` | Largest frame from a client, in units of 1024 x 1024 bytes |
| `filter` | not set | `false` | Log each message |
| `filter_logs` | not set | `["gui.status.request", "gui.page.upload"]` | Message types that the log omits |

The "Shipped value" column is the `mycroft.conf` of the `ovos-config` package. `host`, `port` and `route` must have a value, or the server does not start. The server closes the connection of a client that sends a frame larger than `max_msg_size`. The [webrockets backend](backends.md) treats `max_msg_size` and `ssl` differently.

Do not set `host` to `0.0.0.0` unless you control the whole network: the bus has no authentication.

---
[← How the server works](server.md) · [Home](index.md) · [Frames →](events.md)
