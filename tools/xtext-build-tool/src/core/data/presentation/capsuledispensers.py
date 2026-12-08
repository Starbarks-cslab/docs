"""PlantUML composition diagram for capsule-dispenser models."""
from __future__ import annotations

from ...plantuml.common import Links, escape, header, quote_text, sanitize
from ...plantuml.presentation import PumlRenderer


class CapsuleDispensersPumlRenderer(PumlRenderer):
    def render(self, model, links: Links | None = None, layout: str = "dot", omit_refines: bool = False) -> str:
        links = links or Links()
        out = header(layout)

        def declare(obj, alias, color):
            label = links.label(obj, escape(quote_text(obj.name)))
            out.append(f'object "{label}" as {alias} <<{type(obj).__name__}>> {color}')

        dispenser = f"dispenser_{sanitize(model.name)}"
        declare(model, dispenser, "#FCF3CF")

        main = f"main_{sanitize(model.mainController.name)}"
        declare(model.mainController, main, "#F4F6F7")
        out.append(f"{dispenser} *-- {main}")

        for index, module in enumerate(model.moduleControllers):
            module_id = f"module_{index}_{sanitize(module.name)}"
            declare(module, module_id, "#F4F6F7")
            out.append(f"{dispenser} *-- {module_id}")

            servo = f"{module_id}_servo_{sanitize(module.servo.name)}"
            declare(module.servo, servo, "#D6EAF8")
            out.append(f"{module_id} *-- {servo}")

            if module.irSensor is not None:
                sensor = f"{module_id}_ir_{sanitize(module.irSensor.name)}"
                declare(module.irSensor, sensor, "#D5F5E3")
                out.append(f"{module_id} *-- {sensor}")
        out.append("@enduml")
        return "\n".join(out)
