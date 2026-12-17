# DOCS

## Install dependencies

```sh
sudo apt-get install python3-venv openjdk-17-jdk maven make curl graphviz
```

On Windows, install Python 3, a JDK (17+), [Maven](https://maven.apache.org/download.cgi) and [Graphviz](https://graphviz.org/download/), and put `mvn` and `dot` on your `PATH`. Run `make` from a shell that has GNU make and a POSIX shell (e.g. MSYS2 or Git Bash). The Makefile then uses `py -3` and `.venv/Scripts/` (override with `make PYTHON=python`).

## Run

The build tool writes site files, report inputs, diagrams and simulators to
`tools/xtext-build-tool/generated/`. Git ignores this directory. Use `--out`
to override the destination for an individual `ramde` command. Grammar diagrams
go in `metamodels/`, domain instances in `models/`, protocol and REST outputs
in `protocols/`, specifications in `requirements/`, use cases in `use-cases/`
and state diagrams and simulators in `state-machines/`.

```sh
# Validate OCL
make validate

# Generate documents
make build

# Generate report artifacts (requirements tables, use-case PNGs, protocol and REST LaTeX)
make report-artifacts

# compile 04_report/CSLAB_G2_report.tex
make report
```

## Exported docs

Browse the generated model artifacts and compiled report at [starbucks-vcomics.github.io/docs/](https://starbucks-vcomics.github.io/docs/).

## Dispenser domain

[Starbarks.system](02_model/Starbarks.system) defines users, flavors, physical
controllers and the modules installed on each main controller. System is a
document scope, not an owning object. Each module controller references exactly
one flavor, which other modules can share. Users and flavors are standalone
declarations. The building contains floors, each with one or more rooms or
points. Each main controller references one location
by its building-wide unique name. The Porto floor layout is illustrative.
Each main controller owns one or more `IoComponent` instances. The NFC reader,
rotary encoder and buttons are inputs; the LCD is an output. User interactions
are behavior, not permanent links between users and hardware.
Each servo declares its load and release angles. The verification timeout is
firmware behavior, not a configurable attribute of the physical module.

[StarbarksSystem.domain](02_model/StarbarksSystem.domain) imports the system
using a relative path and defines the server, database, REST API and MQTT
broker. [Server.rest](02_model/Server.rest) defines the endpoints; the domain
model names the API and broker without repeating routes or deployment choices.
Accounts reference users and store their budgets, roles and activation status.

The database contains accounts, devices, registered flavors, modules, events
and warnings. A device references its modules directly. A module can be
unassigned or attached to one device. Each module references its physical
controller, which determines its current flavor.
Each timestamped module observation references the weight measured by its
attached controller's sensor. The gram reading is defined only in the system
model. Thresholds and reported state belong to the module record; capacity
belongs to the physical module. Each module contains one
or more components. A sensor reports its health and produces one `Measurement`:
`Weight` in nonnegative grams or `IrPresence` indicating whether the beam is
interrupted. An actuator performs one `Actuation`: `ServoAngles` specifies
the load and release positions in degrees.
The dispenser configuration requires
`weightGrams`, `angleDegrees` and `infraredPresence` on every module.
Budget checks and one pending dispense at a time are main-controller behavior,
not configuration switches. A successful dispense requires both a single IR
interruption followed by a clear beam and a matching one-capsule weight drop.
Events record the device, module and flavor at the time of the event. Dispense
events reference a registered account by its user ID. Events require an
attached device/module pair. Warnings can also refer
to a device alone. The example includes a successful dispense and a low-stock
warning, not a live database export.

The [server grammar](01_metamodels/domain/server.tx) imports the
[system grammar](01_metamodels/domain/system.tx). Each grammar has a matching
OCL file. The [server rules](01_metamodels/domain/server.ocl)
derive eligibility from active users' remaining balances and estimate stock from
timestamped weights. A missing observation is not an empty module.

Run `make validate` after upgrading to refresh the editable DSL registration and
OCL bridge. With the virtual environment activated, inspect the derived values:

```sh
ramde --metamodel-dir 01_metamodels check --derived 02_model
ramde --metamodel-dir 01_metamodels build 02_model/Starbarks.system 02_model/StarbarksSystem.domain --png
```

Each domain model produces a pair of diagrams, for example
`models/system_starbarks.png` and `metamodels/system_grammar.png`.
The same convention applies to `server`. Only
directly referenced types appear in the external package, without their fields.
The same views are available as PlantUML and SVG.