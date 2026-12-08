# Code Generation: Capsule-Dispenser Simulators

## Approach

```mermaid
flowchart LR
    SM[CapsuleDispenser.state] --> TX[textX model loading]
    CM[CapsuleDispenser.domain] --> TX
    TX --> V[Python validation and optional OCL]
    V --> DATA[Serializable model projection]
    DATA --> J[Jinja simulator.py.j2]
    J --> PY[generated/capsule_dispenser.py]
    PY --> CLI[Standalone CLI]
    DATA --> H[Jinja visualizer.html.j2]
    H --> HTML[generated/capsule_dispenser.html]
    HTML --> WEB[Interactive browser visualization]
```

## Source Models

The state model defines the states, transitions, and behaviours that the
simulators step through.

![Capsule-dispenser state model](../generated/codegen/CapsuleDispenser.state.svg)

The domain model supplies the dispenser name, its main controller, and each
module controller with its servo and optional IR sensor.

![Capsule-dispenser domain model](../generated/codegen/CapsuleDispenser.domain.svg)

## Metamodel

The following diagram is a focused projection of the state and domain grammars,
with representative invariants from the domain OCL file in the docs repository.

![Generation metamodel and constraint examples](../generated/codegen/metamodel.svg)

Before generating with a domain model, `ramde generate` invokes the existing OCL

## Run and Regenerate

```sh
ramde generate /path/to/dispenser.state --domain /path/to/dispenser.domain
python3 generated/capsule_dispenser.py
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
