# DOCS

## Install dependencies

```sh
sudo apt-get install python3-venv openjdk-17-jdk maven make curl graphviz
```

```sh
git submodule update --init --recursive
```

## Run

```sh
# Validate OCL
make validate

# Generate documents
make build

# Generate report artifacts (requirements tables, use-case PNGs) into build/report-artifacts/
make report-artifacts

# compile 04_report/CSLAB_G2_report.tex
make report
```

<<<<<<< HEAD
=======
## MQTT and BLE contracts

[CapsuleDispenser.protocol](02_model/CapsuleDispenser.protocol) defines the
communication paths in [03_architecture](03_architecture): primary MQTT from
Main and modules through Tailscale Funnel to Mosquitto, Main-only EMQX fallback,
the server broker bridge, and local BLE commands/status.

The shared [protocol metamodel](01_metamodels/protocol.tx) defines participants,
brokers, routes, topic publishers/subscribers, QoS/retention, BLE service and
characteristic UUIDs, GATT operations, and typed JSON payloads with examples.
The tool validates references, uniqueness, QoS, UUID syntax, publish-topic
templates, and example payload types/required fields/enumerations.

`make build` emits a textual specification (`.protocol.pdf`),
a Markdown contract (`.protocol.md`), and a machine-readable contract
(`.protocol.json`) with JSON Schema objects for payloads. These files are
linked from the published page. Protocol models do not generate UML.

The architecture specifies flows, not wire formats. Topic names, UUIDs,
JSON encoding, QoS and retention are explicitly **draft proposals**. Conditional
requirements (such as request/user identity for dispense outcomes), nonnegative
stock, timestamp formats, bridge-loop prevention, authorization, deduplication,
offline event persistence and BLE MTU/framing are documented firmware/server
obligations, not implemented or fully enforced by this metamodel.

To render only the contracts without Java/Graphviz:

```sh
.venv/bin/ramde --metamodel-dir 01_metamodels build \
  02_model/CapsuleDispenser.protocol --out build/site \
  --output pdf
```

Renderer changes live in the `external/xtext-build-tool` submodule. Publish
that submodule revision and update its pin before deploying from a fresh clone.

>>>>>>> fb83dd9 (docs: Update requirements)
## Exported docs

Browse the generated model artifacts and compiled report at [starbucks-vcomics.github.io/docs/](https://starbucks-vcomics.github.io/docs/).