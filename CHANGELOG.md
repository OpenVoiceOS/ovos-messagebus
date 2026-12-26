# Changelog

## [0.2.7a2](https://github.com/OpenVoiceOS/ovos-messagebus/tree/0.2.7a2) (2026-12-26)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-messagebus/compare/0.2.7a1...0.2.7a2)

**Merged pull requests:**

- docs: rewrite the README and add a docs folder [\#105](https://github.com/OpenVoiceOS/ovos-messagebus/pull/105) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [0.2.7a1](https://github.com/OpenVoiceOS/ovos-messagebus/tree/0.2.7a1) (2026-12-07)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-messagebus/compare/0.2.6a1...0.2.7a1)

**Closed issues:**

- The frame guard relays a frame with NaN, Infinity or an overflowing number \(OVOS-MSG-1 §6\) [\#101](https://github.com/OpenVoiceOS/ovos-messagebus/issues/101)

**Merged pull requests:**

- fix: drop a frame with NaN, Infinity or an overflowing number [\#102](https://github.com/OpenVoiceOS/ovos-messagebus/pull/102) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [0.2.6a1](https://github.com/OpenVoiceOS/ovos-messagebus/tree/0.2.6a1) (2026-12-07)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-messagebus/compare/0.2.5a1...0.2.6a1)

**Merged pull requests:**

- fix: no upper bound on our own packages [\#99](https://github.com/OpenVoiceOS/ovos-messagebus/pull/99) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [0.2.5a1](https://github.com/OpenVoiceOS/ovos-messagebus/tree/0.2.5a1) (2026-12-05)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-messagebus/compare/0.2.4a3...0.2.5a1)

**Closed issues:**

- fix: bus message of type error logs an exception for each frame in filter mode [\#94](https://github.com/OpenVoiceOS/ovos-messagebus/issues/94)
- fix: bus.on\(\) handlers fire only when websocket.filter is on [\#93](https://github.com/OpenVoiceOS/ovos-messagebus/issues/93)

**Merged pull requests:**

- fix: bus.on\(\) handlers run without filter; no exception log for error messages [\#97](https://github.com/OpenVoiceOS/ovos-messagebus/pull/97) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [0.2.4a3](https://github.com/OpenVoiceOS/ovos-messagebus/tree/0.2.4a3) (2026-12-05)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-messagebus/compare/0.2.4a2...0.2.4a3)

**Merged pull requests:**

- docs: make the max\_msg\_size default consistent [\#95](https://github.com/OpenVoiceOS/ovos-messagebus/pull/95) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [0.2.4a2](https://github.com/OpenVoiceOS/ovos-messagebus/tree/0.2.4a2) (2026-12-05)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-messagebus/compare/0.2.4a1...0.2.4a2)

**Merged pull requests:**

- refactor: shorter docstrings and simpler code [\#91](https://github.com/OpenVoiceOS/ovos-messagebus/pull/91) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [0.2.4a1](https://github.com/OpenVoiceOS/ovos-messagebus/tree/0.2.4a1) (2026-12-05)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-messagebus/compare/0.2.3a2...0.2.4a1)

**Merged pull requests:**

- fix: drop a frame that is not JSON instead of relaying it [\#89](https://github.com/OpenVoiceOS/ovos-messagebus/pull/89) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [0.2.3a2](https://github.com/OpenVoiceOS/ovos-messagebus/tree/0.2.3a2) (2026-12-05)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-messagebus/compare/0.2.3a1...0.2.3a2)

**Merged pull requests:**

- docs: the bus drops non-object frames and malformed session carriers [\#85](https://github.com/OpenVoiceOS/ovos-messagebus/pull/85) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [0.2.3a1](https://github.com/OpenVoiceOS/ovos-messagebus/tree/0.2.3a1) (2026-12-05)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-messagebus/compare/0.2.2a1...0.2.3a1)

**Merged pull requests:**

- fix: the webrockets backend drops malformed frames like the Tornado backend [\#86](https://github.com/OpenVoiceOS/ovos-messagebus/pull/86) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [0.2.2a1](https://github.com/OpenVoiceOS/ovos-messagebus/tree/0.2.2a1) (2026-12-04)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-messagebus/compare/0.2.1a7...0.2.2a1)

**Merged pull requests:**

- fix: drop a frame that is valid JSON but not an object [\#81](https://github.com/OpenVoiceOS/ovos-messagebus/pull/81) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [0.2.1a7](https://github.com/OpenVoiceOS/ovos-messagebus/tree/0.2.1a7) (2026-12-04)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-messagebus/compare/0.2.1a6...0.2.1a7)

**Merged pull requests:**

- ci: remove the unit\_tests workflow, which never starts [\#82](https://github.com/OpenVoiceOS/ovos-messagebus/pull/82) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [0.2.1a6](https://github.com/OpenVoiceOS/ovos-messagebus/tree/0.2.1a6) (2026-09-26)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-messagebus/compare/0.2.1a5...0.2.1a6)

**Merged pull requests:**

- Reject malformed session carriers on ingress \(OVOS-SESSION-1 §2.5\) [\#75](https://github.com/OpenVoiceOS/ovos-messagebus/pull/75) ([JarbasAl](https://github.com/JarbasAl))

## [0.2.1a5](https://github.com/OpenVoiceOS/ovos-messagebus/tree/0.2.1a5) (2026-09-18)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-messagebus/compare/0.2.1a4...0.2.1a5)

**Merged pull requests:**

- docs: point manual links at OpenVoiceOS/beta-technical-manual [\#76](https://github.com/OpenVoiceOS/ovos-messagebus/pull/76) ([JarbasAl](https://github.com/JarbasAl))

## [0.2.1a4](https://github.com/OpenVoiceOS/ovos-messagebus/tree/0.2.1a4) (2026-09-10)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-messagebus/compare/0.2.1a3...0.2.1a4)

**Merged pull requests:**

- build: allow ovos-config 3.x [\#77](https://github.com/OpenVoiceOS/ovos-messagebus/pull/77) ([JarbasAl](https://github.com/JarbasAl))

## [0.2.1a3](https://github.com/OpenVoiceOS/ovos-messagebus/tree/0.2.1a3) (2026-08-31)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-messagebus/compare/0.2.1a2...0.2.1a3)

**Merged pull requests:**

- docs: cross-link the technical manual [\#73](https://github.com/OpenVoiceOS/ovos-messagebus/pull/73) ([JarbasAl](https://github.com/JarbasAl))

## [0.2.1a2](https://github.com/OpenVoiceOS/ovos-messagebus/tree/0.2.1a2) (2026-07-31)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-messagebus/compare/0.2.1a1...0.2.1a2)

**Merged pull requests:**

- docs: rewrite README in Simplified Technical English [\#71](https://github.com/OpenVoiceOS/ovos-messagebus/pull/71) ([JarbasAl](https://github.com/JarbasAl))

## [0.2.1a1](https://github.com/OpenVoiceOS/ovos-messagebus/tree/0.2.1a1) (2026-07-24)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-messagebus/compare/0.2.0a1...0.2.1a1)

**Merged pull requests:**

- fix: refuse to start the webrockets backend when SSL is configured [\#69](https://github.com/OpenVoiceOS/ovos-messagebus/pull/69) ([JarbasAl](https://github.com/JarbasAl))

## [0.2.0a1](https://github.com/OpenVoiceOS/ovos-messagebus/tree/0.2.0a1) (2026-07-24)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-messagebus/compare/0.1.0a1...0.2.0a1)

**Merged pull requests:**

- feat: webrockets backend + benchmarks [\#51](https://github.com/OpenVoiceOS/ovos-messagebus/pull/51) ([JarbasAl](https://github.com/JarbasAl))

## [0.1.0a1](https://github.com/OpenVoiceOS/ovos-messagebus/tree/0.1.0a1) (2026-07-24)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-messagebus/compare/0.0.15a1...0.1.0a1)

**Merged pull requests:**

- feat: serve wss:// when websocket.ssl is set [\#66](https://github.com/OpenVoiceOS/ovos-messagebus/pull/66) ([JarbasAl](https://github.com/JarbasAl))

## [0.0.15a1](https://github.com/OpenVoiceOS/ovos-messagebus/tree/0.0.15a1) (2026-07-24)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-messagebus/compare/0.0.14a1...0.0.15a1)

**Merged pull requests:**

- fix: read ssl from the websocket config section [\#64](https://github.com/OpenVoiceOS/ovos-messagebus/pull/64) ([JarbasAl](https://github.com/JarbasAl))

## [0.0.14a1](https://github.com/OpenVoiceOS/ovos-messagebus/tree/0.0.14a1) (2026-07-23)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-messagebus/compare/0.0.13a2...0.0.14a1)

**Merged pull requests:**

- fix: create asyncio event loop explicitly instead of deprecated implicit get\_event\_loop [\#62](https://github.com/OpenVoiceOS/ovos-messagebus/pull/62) ([JarbasAl](https://github.com/JarbasAl))

## [0.0.13a2](https://github.com/OpenVoiceOS/ovos-messagebus/tree/0.0.13a2) (2026-06-20)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-messagebus/compare/0.0.13a1...0.0.13a2)

**Merged pull requests:**

- refactor: migrate packaging to pyproject.toml [\#59](https://github.com/OpenVoiceOS/ovos-messagebus/pull/59) ([JarbasAl](https://github.com/JarbasAl))

## [0.0.13a1](https://github.com/OpenVoiceOS/ovos-messagebus/tree/0.0.13a1) (2026-06-20)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-messagebus/compare/0.0.12a1...0.0.13a1)

**Merged pull requests:**

- refactor: migrate packaging to pyproject.toml [\#57](https://github.com/OpenVoiceOS/ovos-messagebus/pull/57) ([JarbasAl](https://github.com/JarbasAl))

## [0.0.12a1](https://github.com/OpenVoiceOS/ovos-messagebus/tree/0.0.12a1) (2026-06-06)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-messagebus/compare/0.0.11a4...0.0.12a1)

**Merged pull requests:**

- fix\(deps\): allow ovos-bus-client 2.x \(widen cap to \<3.0.0\) [\#55](https://github.com/OpenVoiceOS/ovos-messagebus/pull/55) ([JarbasAl](https://github.com/JarbasAl))

## [0.0.11a4](https://github.com/OpenVoiceOS/ovos-messagebus/tree/0.0.11a4) (2025-12-19)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-messagebus/compare/0.0.11a3...0.0.11a4)

**Merged pull requests:**

- chore\(deps\): update dependency python to 3.14 [\#45](https://github.com/OpenVoiceOS/ovos-messagebus/pull/45) ([renovate[bot]](https://github.com/apps/renovate))

## [0.0.11a3](https://github.com/OpenVoiceOS/ovos-messagebus/tree/0.0.11a3) (2025-12-19)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-messagebus/compare/0.0.11a2...0.0.11a3)

**Merged pull requests:**

- chore\(deps\): update actions/setup-python action to v6 [\#49](https://github.com/OpenVoiceOS/ovos-messagebus/pull/49) ([renovate[bot]](https://github.com/apps/renovate))

## [0.0.11a2](https://github.com/OpenVoiceOS/ovos-messagebus/tree/0.0.11a2) (2025-12-18)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-messagebus/compare/0.0.11a1...0.0.11a2)

**Merged pull requests:**

- chore: Configure Renovate [\#44](https://github.com/OpenVoiceOS/ovos-messagebus/pull/44) ([renovate[bot]](https://github.com/apps/renovate))

## [0.0.11a1](https://github.com/OpenVoiceOS/ovos-messagebus/tree/0.0.11a1) (2025-06-18)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-messagebus/compare/0.0.10...0.0.11a1)



\* *This Changelog was automatically generated by [github_changelog_generator](https://github.com/github-changelog-generator/github-changelog-generator)*
