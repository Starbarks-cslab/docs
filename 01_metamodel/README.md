# Smart Coffee Capsules Dispenser Requirements

The requirements model in `coffee_dispenser.model` is parsed with the textX
metamodel in `coffee_dispenser.tx`. Requirement statements use EARS patterns:

- Unconditional: `THE SYSTEM SHALL ...`
- Event-driven: `WHEN <trigger>, THE SYSTEM SHALL ...`
- State-driven: `WHILE <state>, THE SYSTEM SHALL ...`
- Unwanted behavior: `IF <condition>, THEN THE SYSTEM SHALL ...`
- Optional feature: `WHERE <feature>, THE SYSTEM SHALL ...`

`MUST`, `SHOULD`, and `COULD` indicate requirement priority. Hazard records
include a mitigation and links to the requirements that specify that
mitigation. Hazard status describes the specification's coverage, not verified
implementation status.

## Validation

Install textX with its CLI support, then run the check from this directory:

```sh
python3 -m pip install 'textX[cli]'
textx check coffee_dispenser.model --grammar coffee_dispenser.tx
```

## Scope and assumptions

The model covers NFC-based user login, flavor selection and web registration,
inventory sensing and counting, low-stock and refill notifications, MQTT
reporting, servo dispensing, embedded assembly code, wireless sensor networking,
and the initial no-dispense hazard. Network-unavailable behavior and the other
hazards are included as safety requirements and mitigations to validate during
design and implementation. Sensor thresholds, retry limits, and timing bounds
remain deployment parameters to be agreed and assigned before verification.