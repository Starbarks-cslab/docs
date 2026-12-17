"""Capsule-dispenser structure and static checks."""
from __future__ import annotations

from textx import get_location
from textx.exceptions import TextXSemanticError
from textx.scoping import Postponed
from textx.scoping.providers import PlainNameImportURI

from ..dsl.spec import DSLSpec
from ..plantuml.output import PlantUMLDiagramRenderer
from .presentation.capsuledispensers import CapsuleDispensersPumlRenderer
from .systemdsl import unique as _unique


def _error(obj, message):
    raise TextXSemanticError(message, **get_location(obj))


def _by_id(table, key):
    def resolve(row, attr, ref):
        return next((item for item in getattr(row.parent, table) if getattr(item, key) == ref.obj_name), None)

    return resolve


def _account_by_user(event, attr, ref):
    for account in event.parent.users:
        if account.user is None:
            return Postponed()
        if account.user.name == ref.obj_name:
            return account
    return None


def check_model(model):
    database = model.database
    controllers = [device.controller for device in database.devices]
    _unique(controllers, "registered controller")
    _unique(database.flavors, "flavor")
    users = [account.user for account in database.users]
    _unique(users, "registered user")
    for event in database.events:
        if event.flavor not in database.flavors:
            _error(event, "The flavor is not registered in the database.")
    _unique(database.devices, "device", "deviceId")
    _unique(database.modules, "module", "moduleId")
    _unique(database.events, "event", "eventId")
    _unique(database.warnings, "warning", "warningId")
    _unique([m for d in database.devices for m in d.modules], "attached module", "moduleId")
    _unique([m.controller for m in database.modules], "module controller")
    for device in database.devices:
        for module in device.modules:
            if module.controller not in device.controller.moduleControllers:
                _error(device, "The module controller does not belong to the registered device.")
    for module in database.modules:
        if module.controller.flavor not in database.flavors:
            _error(module, "The flavor is not registered in the database.")
        observation = module.observation
        if observation is not None and not any(
            getattr(part, "measures", None) is observation.weight for part in module.controller.components
        ):
            _error(observation, "The weight must be measured by the attached module controller.")
    for row in database.events + database.warnings:
        if row.module is not None and row.module not in row.device.modules:
            _error(row, "The module is not attached to this device.")


def configure(metamodel):
    metamodel.register_scope_providers({
        "*.*": PlainNameImportURI(search_path=[]),
        "*.device": _by_id("devices", "deviceId"),
        "*.module": _by_id("modules", "moduleId"),
        "Device.modules": _by_id("modules", "moduleId"),
        "DeviceEvent.account": _account_by_user,
    })
    metamodel.register_obj_processors({"Server": check_model})


SPEC = DSLSpec(
    name="cddsl",
    pattern="*.domain",
    grammar="domain/server.tx",
    root_type="Server",
    description="Starbarks server, database, REST API and MQTT broker.",
    configure=configure,
    renderer=CapsuleDispensersPumlRenderer(),
    output_renderers={"diagram": PlantUMLDiagramRenderer()},
    ocl="domain/server.ocl",
)
