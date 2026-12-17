"""Physical dispenser system referenced by the server."""
from textx import get_children_of_type, get_location
from textx.exceptions import TextXSemanticError

from ..dsl.spec import DSLSpec
from ..plantuml.output import PlantUMLDiagramRenderer
from .presentation.capsuledispensers import SystemPumlRenderer


def unique(objects, kind, attribute="name"):
    names = set()
    for obj in objects:
        value = getattr(obj, attribute)
        if value in names:
            raise TextXSemanticError(f'Duplicate {kind} {attribute} "{value}".', **get_location(obj))
        names.add(value)


def check_system(model):
    unique(model.building.floors, "floor")
    unique([location for floor in model.building.floors for location in floor.locations], "location")
    unique(model.users, "user")
    unique(model.users, "user", "cardIdentifier")
    unique(model.flavors, "flavor")
    unique(model.mainControllers, "main controller")
    unique(model.moduleControllers, "module controller")
    unique(get_children_of_type("Weight", model), "weight")
    unique([module for main in model.mainControllers for module in main.moduleControllers], "installed module")


def configure(metamodel):
    metamodel.register_obj_processors({"SystemDocument": check_system})


SPEC = DSLSpec(
    name="systemdsl",
    pattern="*.system",
    grammar="domain/system.tx",
    root_type="SystemDocument",
    description="Starbarks users, flavors, physical controllers and installed hardware.",
    configure=configure,
    renderer=SystemPumlRenderer(),
    output_renderers={"diagram": PlantUMLDiagramRenderer()},
    ocl="domain/system.ocl",
)
