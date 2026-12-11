"""Capsule-dispenser domain concepts and operating constraints."""
from __future__ import annotations

from ..dsl.spec import DSLSpec
from ..plantuml.output import PlantUMLDiagramRenderer
from .presentation.capsules import CapsuleDomainPumlRenderer


def configure(metamodel):
    return None


SPEC = DSLSpec(
    name="capsuledsl",
    pattern="*.capsuledomain",
    grammar="domain/capsule_domain.tx",
    root_type="CapsuleSystemModel",
    description="Capsule-dispenser domain model and operating constraints.",
    configure=configure,
    renderer=CapsuleDomainPumlRenderer(),
    output_renderers={"diagram": PlantUMLDiagramRenderer()},
    default_outputs=("diagram",),
    ocl="domain/capsule_domain.ocl",
)