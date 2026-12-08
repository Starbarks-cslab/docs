"""Capsule-dispenser structure and static checks."""
from __future__ import annotations

from textx import get_location
from textx.exceptions import TextXSemanticError

from ..dsl.spec import DSLSpec
from ..plantuml.output import PlantUMLDiagramRenderer
from .presentation.capsuledispensers import CapsuleDispensersPumlRenderer


def _error(obj, message):
    raise TextXSemanticError(message, **get_location(obj))


def _unique(objects, kind):
    names = set()
    for obj in objects:
        if obj.name in names:
            _error(obj, f'Duplicate {kind} name "{obj.name}".')
        names.add(obj.name)


def check_model(model, metamodel):
    _unique(model.moduleControllers, "module controller")


def configure(metamodel):
    metamodel.register_model_processor(check_model)


SPEC = DSLSpec(
    name="cddsl",
    pattern="*.domain",
    grammar="domain.tx",
    root_type="CapsuleDispenserModel",
    description="Capsule-dispenser domain DSL (main controller, module controllers, servos, and IR sensors).",
    configure=configure,
    renderer=CapsuleDispensersPumlRenderer(),
    output_renderers={"diagram": PlantUMLDiagramRenderer()},
    ocl="domain.ocl",
)
