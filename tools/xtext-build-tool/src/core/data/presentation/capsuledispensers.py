"""PlantUML composition diagram for capsule-dispenser models."""
from __future__ import annotations

from textx.export import PlantUmlRenderer, get_unified_classes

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


def _grammar_view(classes, namespace: str, layout: str) -> str:
    renderer = PlantUmlRenderer()
    out = [renderer.get_header(), "skinparam packageStyle folder\nhide empty members\n"]
    if layout == "smetana":
        out.append("!pragma layout smetana\n")
    local = [
        cls for cls in classes
        if cls.fqn.startswith(f"{namespace}.") and cls.fqn != "system.SystemDocument"
    ]
    for cls in local:
        out.append(renderer.render_class(cls))
    # PlantUML creates name-only classes for external targets of local links.
    for cls in local:
        for subtype in cls.inh_by:
            out.append(renderer.render_inherited_by(cls, subtype))
        for attr in cls.attrs:
            # textX reports single assignments inside optional groups as mandatory.
            if (cls.fqn, attr.name) in {
                ("server.DeviceEvent", "account"),
                ("server.Warning", "module"),
                ("server.Module", "observation"),
            }:
                arrow = "*-->" if attr.cont else "-->"
                out.append(f'{cls.fqn} {arrow} "0..1" {attr.cls.fqn}: {attr.name}\n')
            elif attr.ref and not attr.cont and attr.mult == "1":
                out.append(f'{cls.fqn} --> "1" {attr.cls.fqn}: {attr.name}\n')
            elif attr.ref:
                out.append(renderer.render_attr_link(cls, attr))
    out.append(renderer.get_trailer())
    return "".join(out)


class DomainView(PumlRenderer):
    namespace: str

    def render_views(self, model, links: Links, layout: str, omit_refines: bool) -> dict[str, str]:
        classes = get_unified_classes(model._tx_metamodel)
        return {
            "": self.render(model, links, layout),
            f".{self.namespace}_grammar": _grammar_view(classes, self.namespace, layout),
        }


class _Diagram:
    def __init__(self, namespace, layout, links, direction="left to right"):
        self.links = links or Links()
        self.lines = header(layout, direction) + ["skinparam packageStyle folder", f'package "{namespace}" {{']

    def declare(self, obj, alias, color, name=None):
        label = self.links.label(obj, escape(quote_text(name or obj.name)))
        self.lines.append(f'object "{label}" as {alias} <<{type(obj).__name__}>> {color}')

    def fields(self, alias, obj, *names):
        for name in names:
            self.lines.append(f"{alias} : {name} = {_value(getattr(obj, name))}")


class CapsuleDispensersPumlRenderer(DomainView):
    namespace = "server"

    def render(self, model, links=None, layout="dot", omit_refines=False) -> str:
        diagram = _Diagram(self.namespace, layout, links, "top to bottom")
        out, declare, fields = diagram.lines, diagram.declare, diagram.fields

        server = f"server_{sanitize(model.name)}"
        declare(model, server, _SERVER)
        database = model.database
        declare(database, "db", _DATA)
        out.append(f'{server} *-- "1" db')
        declare(model.mqttBroker, "mqtt", _SERVER)
        out.append(f'{server} *-- "1" mqtt')
        declare(model.restApi, "api", _SERVER)
        out.append(f'{server} *-- "1" api')

        for index, account in enumerate(database.users):
            alias = f"account_{index}"
            declare(account, alias, _DATA, name=account.user.name)
            fields(alias, account, "capsuleBudget", "isAdmin", "isActive")
            out.append(f'db *-- "0..*" {alias}')

        module_aliases = {m.moduleId: f"module_{i}" for i, m in enumerate(database.modules)}
        for index, device in enumerate(database.devices):
            alias = f"device_{index}"
            declare(device, alias, _DATA)
            fields(alias, device, "deviceId", "connection", "serviceState", "fault", "lastStatus")
            out.append(f'db *-- "0..*" {alias}')

        flavor_aliases = {flavor.name: f"flavor_{i}" for i, flavor in enumerate(database.flavors)}
        for module in database.modules:
            alias = module_aliases[module.moduleId]
            declare(module, alias, _DATA, name=module.moduleId)
            fields(alias, module, "lowStockThreshold", "unitWeight", "sensorTolerance",
                   "verificationIntervalSeconds", "retryLimit", "state", "stockState", "fault", "lastStatus")
            if module.observation is not None:
                fields(alias, module.observation, "weightObservedAt")
            out.append(f'db *-- "0..*" {alias}')

        # Show foreign keys on the rows rather than drawing every history edge.
        def row(record, alias, name, table):
            declare(record, alias, _DATA, name=name)
            out.append(f'db *-- "0..*" {alias} : {table}')
            out.append(f"{alias} : deviceId = {_value(record.device.deviceId)}")
            if record.module is not None:
                out.append(f"{alias} : moduleId = {_value(record.module.moduleId)}")

        for index, event in enumerate(database.events):
            alias = f"event_{index}"
            row(event, alias, event.eventId, "events")
            fields(alias, event, "eventType", "timestamp", "quantity", "fault")
            out.append(f"{alias} : flavorId = {_value(event.flavor.name)}")
            if event.account is not None:
                out.append(f"{alias} : account = {_value(event.account.user.name)}")
        for index, warning in enumerate(database.warnings):
            alias = f"warning_{index}"
            row(warning, alias, warning.warningId, "warnings")
            fields(alias, warning, "type", "status", "message", "createdAt", "updatedAt")

        out.extend(["}", 'package "system" {'])
        for index, account in enumerate(database.users):
            declare(account.user, f"user_{index}", _DATA)
        for flavor in database.flavors:
            declare(flavor, flavor_aliases[flavor.name], _DATA)
        for index, module in enumerate(database.modules):
            declare(module.controller, f"hardware_{index}", _CONTROLLER)
            if module.observation is not None:
                declare(module.observation.weight, f"weight_{index}", _DATA)
        for index, device in enumerate(database.devices):
            declare(device.controller, f"main_{index}", _CONTROLLER)
        out.append("}")
        for index in range(len(database.users)):
            out.append(f'account_{index} --> "1" user_{index} : user')
        for alias in flavor_aliases.values():
            out.append(f'db --> "0..*" {alias} : flavors')
        for index, module in enumerate(database.modules):
            out.append(f'module_{index} --> "1" hardware_{index} : controller')
            if module.observation is not None:
                out.append(f'module_{index} --> weight_{index} : weight')
        for index, device in enumerate(database.devices):
            out.append(f'device_{index} --> "1" main_{index} : controller')
            for module in device.modules:
                out.append(f'device_{index} --> {module_aliases[module.moduleId]} : modules')
        out.append("@enduml")
        return "\n".join(out)


class SystemPumlRenderer(DomainView):
    namespace = "system"

    def render(self, model, links=None, layout="dot", omit_refines=False) -> str:
        diagram = _Diagram(self.namespace, layout, links)
        out, declare, fields = diagram.lines, diagram.declare, diagram.fields
        out.insert(-1, f"title {escape(model.name)}")
        declare(model.building, "building", _ROOT)
        fields("building", model.building, "address")
        locations = {}
        for index, floor in enumerate(model.building.floors):
            floor_alias = f"floor_{index}"
            declare(floor, floor_alias, _DATA)
            out.append(f"building *-- {floor_alias}")
            for position, location in enumerate(floor.locations):
                alias = locations[location.name] = f"location_{index}_{position}"
                declare(location, alias, _DATA)
                out.append(f"{floor_alias} *-- {alias}")
        for index, user in enumerate(model.users):
            alias = f"user_{index}"
            declare(user, alias, _DATA)
            fields(alias, user, "displayName", "cardIdentifier")
        flavors = {}
        for index, flavor in enumerate(model.flavors):
            alias = flavors[flavor.name] = f"flavor_{index}"
            declare(flavor, alias, _DATA)
            fields(alias, flavor, "displayName", "isActive")
        modules = {}
        for index, module in enumerate(model.moduleControllers):
            alias = modules[module.name] = f"module_{index}"
            declare(module, alias, _CONTROLLER)
            fields(alias, module, "capacity")
            out.append(f'{alias} --> "1" {flavors[module.flavor.name]} : flavor')
            for position, part in enumerate(module.components):
                component = f"{alias}_component_{position}"
                sensor = hasattr(part, "measures")
                role = "measures" if sensor else "actuates"
                declare(part, component, _SENSOR if sensor else _HARDWARE)
                if sensor:
                    fields(component, part, "healthy")
                value = getattr(part, role)
                declare(value, f"{component}_value", _DATA)
                if hasattr(value, "loadDegrees"):
                    fields(f"{component}_value", value, "loadDegrees", "releaseDegrees")
                elif hasattr(value, "grams"):
                    fields(f"{component}_value", value, "grams")
                elif hasattr(value, "present"):
                    fields(f"{component}_value", value, "present")
                out.append(f"{alias} *-- {component}")
                out.append(f'{component} *-- "1" {component}_value : {role}')
        for index, main in enumerate(model.mainControllers):
            alias = f"main_{index}"
            declare(main, alias, _CONTROLLER)
            out.append(f'{alias} --> "1" {locations[main.location.name]} : location')
            for position, part in enumerate(main.ioComponents):
                peripheral = f"{alias}_peripheral_{position}"
                declare(part, peripheral, _HARDWARE)
                if hasattr(part, "role"):
                    fields(peripheral, part, "role")
                out.append(f"{alias} *-- {peripheral}")
            for module in main.moduleControllers:
                out.append(f"{alias} --> {modules[module.name]} : modules")
        out.extend(["}", "@enduml"])
        return "\n".join(out)
