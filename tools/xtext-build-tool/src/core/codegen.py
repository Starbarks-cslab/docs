from __future__ import annotations

import json
from pathlib import Path

from jinja2 import Environment, PackageLoader, StrictUndefined
from textx import get_model

from .dsl.rendering import RenderRequest


def _qualified_requirement_name(requirement) -> str:
    owner = get_model(requirement)
    return f"{owner.name}.{requirement.name}" if owner else requirement.name


def generate_source(state_model, domain_model=None, *, target="cli") -> str:
    templates = {"cli": "simulator.py.j2", "web": "visualizer.html.j2"}
    if target not in templates:
        raise ValueError(f"Unknown generation target: {target}")
    if type(state_model).__name__ != "StateMachineModel":
        raise ValueError("Expected a StateMachineModel")
    states = [state.name for state in state_model.states]
    if len(states) != len(set(states)):
        raise ValueError("State names must be unique")
    transitions = [{
        "source": item.source.name,
        "target": item.target.name,
        "event": item.trigger or item.label or "",
        "trigger": item.trigger or "",
        "guard": item.guard or "",
        "effect": item.effect or "",
        "satisfies": [_qualified_requirement_name(requirement) for requirement in item.satisfies],
    } for item in state_model.transitions]
    state_details = {
        state.name: {
            "submachine": state.submachine.name if state.submachine else "",
            "entry": state.entry or "",
            "do": state.doActivity or "",
            "exit": state.exit or "",
            "satisfies": [_qualified_requirement_name(requirement) for requirement in state.satisfies],
            "final": state in state_model.finals,
        }
        for state in state_model.states
    }
    dispenser = None
    if domain_model is not None:
        if type(domain_model).__name__ != "Server":
            raise ValueError("Expected a server domain model")
        system, = domain_model._tx_loaded_models
        dispenser = {
            "name": system.name,
            "buildingAddress": system.building.address,
            "server": domain_model.name,
            "mainControllers": [
                {
                    "name": device.controller.name,
                    "deviceId": device.deviceId,
                    "moduleControllers": [
                        {
                            "name": module.name,
                            "flavor": module.flavor.name,
                            "components": [
                                {"name": part.name,
                                 "measures": "weightGrams" if hasattr(part.measures, "grams") else part.measures.name,
                                 "healthy": part.healthy}
                                if hasattr(part, "measures")
                                else {"name": part.name, "actuates": part.actuates.name}
                                for part in module.components
                            ],
                        }
                        for module in device.controller.moduleControllers
                    ],
                }
                for device in domain_model.database.devices
            ],
        }
    data = {
        "name": state_model.name,
        "initial": state_model.initial.name,
        "states": states,
        "finals": [state.name for state in state_model.finals],
        "state_details": state_details,
        "transitions": transitions,
        "dispenser": dispenser,
    }
    environment = Environment(
        loader=PackageLoader("core", "templates"), undefined=StrictUndefined,
        autoescape=False, keep_trailing_newline=True,
    )
    return environment.get_template(templates[target]).render(
        model_literal=repr(json.dumps(data, ensure_ascii=True, sort_keys=True)),
        model_json=json.dumps(data, ensure_ascii=True, sort_keys=True).replace("<", "\\u003c"),
    )


def generate_python(state_model, domain_model=None) -> str:
    return generate_source(state_model, domain_model)


class StateMachineWebRenderer:
    def render(self, model: object, request: RenderRequest) -> tuple[Path, ...]:
        destination = request.target_base.with_suffix(".html")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(generate_source(model, target="web"), encoding="utf-8")
        return (destination,)