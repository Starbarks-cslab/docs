# Code Generation: Capsule-Dispenser Simulators

## Approach

```mermaid
flowchart LR
    SM[CapsuleDispenser.state] --> TX[textX model loading]
    CM[StarbarksSystem.domain] --> TX
    CM -->|imports| MC[Starbarks.system]
    MC --> TX
    TX --> V[Python validation and optional OCL]
    V --> DATA[Serializable model projection]
    DATA --> J[Jinja simulator.py.j2]
    J --> PY[generated/state-machines/capsule_dispenser.py]
    PY --> CLI[Standalone CLI]
    DATA --> H[Jinja visualizer.html.j2]
    H --> HTML[generated/state-machines/capsule_dispenser.html]
    HTML --> WEB[Interactive browser visualization]
```

## Source Models

The state model defines the states, transitions, and behaviours that the
simulators step through.

![Capsule-dispenser state model](../generated/codegen/CapsuleDispenser.state.svg)

The [server model](../../../../02_model/StarbarksSystem.domain) supplies device
IDs and references to physical controllers. The imported [system model](../../../../02_model/Starbarks.system)
supplies the dispenser name, installed modules, flavors and components.
Each sensor exposes `measures` and `healthy`; each actuator exposes `actuates`.

## Metamodel

The following diagram is a focused projection of the state and domain grammars,
with representative invariants from the domain OCL files in the docs repository.

![Generation metamodel and constraint examples](../generated/codegen/metamodel.svg)

Before generating with a domain model, `ramde generate` checks its OCL
constraints when the bridge is available.

## Run and Regenerate

```sh
ramde generate /path/to/dispenser.state --domain /path/to/dispenser.domain
python3 generated/state-machines/capsule_dispenser.py
```

Example commands inside the simulator:

```text
1
1
domain
reset
quit
```

```sh
ramde generate /path/to/machine.state --out generated/state_only.py
```
