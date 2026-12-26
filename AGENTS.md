# ovos-messagebus agent hints

`ovos-messagebus` is the WebSocket bus server of OpenVoiceOS. It relays each accepted frame to every client.

## Map

| Path | Content |
|---|---|
| `ovos_messagebus/__main__.py` | `main()`, the `ovos-messagebus` command, TLS setup of the Tornado server |
| `ovos_messagebus/event_handler.py` | `MessageBusEventHandler`, the frame guard `carrier_rejection`, `client_connections` |
| `ovos_messagebus/load_config.py` | `load_message_bus_config()` |
| `ovos_messagebus/ssl_utils.py` | self-signed certificate, needs the `ssl` extra |
| `ovos_messagebus/backends/webrockets_backend.py` | optional second backend, needs the `webrockets` extra |
| `ovos_messagebus/version.py` | version block that the release workflows write |
| `benchmark/run_benchmark.py` | load test against a running server |
| `test/unittests/` | unit and socket tests |
| `docs/` | user pages, and `check_examples.py`, which compares their tables, code names and links with the repository |

## Setup and test

```bash
uv venv
uv pip install --python .venv/bin/python --prerelease=allow -e ".[test,ssl]"
.venv/bin/python -m pytest test/unittests
uvx ruff check .
python3 docs/check_examples.py
```

The `ssl` extra lets the certificate tests run. Without it, `test/unittests/test_ssl_utils.py` is skipped. The webrockets tests use a stub and need no extra.

## CI

| Workflow | What it runs |
|---|---|
| `.github/workflows/build_tests.yml` | build, install and `test/unittests` on the listed Python versions |
| `.github/workflows/coverage.yml` | `test/unittests` with coverage of `ovos_messagebus` |
| `.github/workflows/lint.yml` | ruff |
| `.github/workflows/license_tests.yml` | license check of the dependencies |
| `.github/workflows/pip_audit.yml` | pip-audit |

The jobs come from `OpenVoiceOS/gh-automations`.

## Rules

- Pull requests target `dev`. A merge that changes more than documentation publishes a prerelease (`release_workflow.yml`).
- Do not edit `ovos_messagebus/version.py` or `CHANGELOG.md` by hand: the release workflows write them.
- Both backends must call `carrier_rejection` for each inbound frame. A change to the frame rules changes `docs/events.md`.
- A change to a `websocket` key changes `docs/configuration.md`. `docs/check_examples.py` fails when the key tables and the code differ.
