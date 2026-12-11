"""PlantUML composition diagram for capsule-dispenser models."""
from __future__ import annotations

from ...plantuml.common import Links, escape, header, quote_text, sanitize
from ...plantuml.presentation import PumlRenderer

_HARDWARE = "#D6EAF8"
_SENSOR = "#D5F5E3"
_CONTROLLER = "#F4F6F7"
_SERVER = "#FADBD8"
_DATA = "#E8DAEF"
_ROOT = "#FCF3CF"


def _value(value) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str):
        return f'"{escape(value)}"'
    return str(value)


class CapsuleDispensersPumlRenderer(PumlRenderer):
    def render(self, model, links: Links | None = None, layout: str = "dot", omit_refines: bool = False) -> str:
        links = links or Links()
        out = header(layout)

        def declare(obj, alias, color, name=None):
            label = links.label(obj, escape(quote_text(name or obj.name)))
            out.append(f'object "{label}" as {alias} <<{type(obj).__name__}>> {color}')

        def fields(alias, obj, *names):
            for name in names:
                out.append(f"{alias} : {name} = {_value(getattr(obj, name))}")

        def communication(alias, obj):
            pairs = ", ".join(f"({entry.peer}, {entry.protocol})" for entry in obj.communication)
            out.append(f"{alias} : communication = [{pairs}]")

        dispenser = f"dispenser_{sanitize(model.name)}"
        declare(model, dispenser, _ROOT)
        fields(dispenser, model, "buildingAddress")

        policy = f"{dispenser}_policy"
        declare(model.policy, policy, _DATA, name="policy")
        fields(
            policy, model.policy, "maxConcurrentDispenses", "requestTimeoutSeconds",
            "requireBudgetCheck", "requireWeightVerification", "requireIrConfirmation",
        )
        out.append(f'{dispenser} *-- "1" {policy}')

        # Aliases of elements that other elements point to by reference.
        aliases: dict[int, str] = {}

        server = f"server_{sanitize(model.server.name)}"
        declare(model.server, server, _SERVER)
        communication(server, model.server)
        out.append(f'{dispenser} *-- "1" {server}')

        broker = f"broker_{sanitize(model.broker.name)}"
        declare(model.broker, broker, _SERVER)
        communication(broker, model.broker)
        out.append(f'{dispenser} *-- "1" {broker}')

        for index, flavor in enumerate(model.server.flavors):
            alias = aliases[id(flavor)] = f"flavor_{index}_{sanitize(flavor.name)}"
            declare(flavor, alias, _DATA)
            fields(alias, flavor, "displayName", "isActive")
            out.append(f'{server} *-- "1..*" {alias}')

        for index, capsule in enumerate(model.server.capsules):
            alias = aliases[id(capsule)] = f"capsule_{index}_{sanitize(capsule.name)}"
            declare(capsule, alias, _DATA)
            fields(alias, capsule, "type")
            out.append(f'{server} *-- "0..*" {alias}')
            out.append(f'{alias} --> "1" {aliases[id(capsule.flavor)]} : flavor')

        for index, user in enumerate(model.server.users):
            alias = aliases[id(user)] = f"user_{index}_{sanitize(user.name)}"
            declare(user, alias, _DATA)
            fields(alias, user, "displayName", "cardIdentifier", "capsuleBudget", "isAdmin", "isActive")
            out.append(f'{server} *-- "0..*" {alias}')

        for main_index, main_controller in enumerate(model.mainControllers):
            main = aliases[id(main_controller)] = f"main_{main_index}_{sanitize(main_controller.name)}"
            declare(main_controller, main, _CONTROLLER)
            fields(main, main_controller, "deviceId", "connection", "serviceState", "fault")
            communication(main, main_controller)
            out.append(f'{dispenser} *-- "1..*" {main}')

            peripherals = [
                (main_controller.nfcReader, _SENSOR),
                (main_controller.rotaryEncoder, _SENSOR),
                *((button, _SENSOR) for button in main_controller.buttons),
                (main_controller.display, _HARDWARE),
            ]
            for index, (peripheral, color) in enumerate(peripherals):
                alias = f"{main}_peripheral_{index}_{sanitize(peripheral.name)}"
                declare(peripheral, alias, color)
                if hasattr(peripheral, "role"):
                    out.append(f"{alias} : role = {peripheral.role}")
                out.append(f"{main} *-- {alias}")

            for index, module in enumerate(main_controller.moduleControllers):
                module_id = aliases[id(module)] = f"module_{main_index}_{index}_{sanitize(module.name)}"
                declare(module, module_id, _CONTROLLER)
                fields(
                    module_id, module, "unitWeightGrams", "sensorToleranceGrams", "lowStockThreshold",
                    "verificationIntervalSeconds", "retryLimit", "weightGrams", "state", "stockState", "fault",
                )
                communication(module_id, module)
                out.append(f'{main} *-- "1..*" {module_id}')
                out.append(f'{module_id} --> "1" {aliases[id(module.capsule)]} : capsule')

                servo = f"{module_id}_servo_{sanitize(module.servo.name)}"
                declare(module.servo, servo, _HARDWARE)
                out.append(f"{module_id} *-- {servo}")

                load_cell = f"{module_id}_loadcell_{sanitize(module.loadCell.name)}"
                declare(module.loadCell, load_cell, _SENSOR)
                out.append(f"{module_id} *-- {load_cell}")

                if module.irSensor is not None:
                    sensor = f"{module_id}_ir_{sanitize(module.irSensor.name)}"
                    declare(module.irSensor, sensor, _SENSOR)
                    out.append(f'{module_id} *-- "0..1" {sensor}')

        out.append("@enduml")
        return "\n".join(out)
