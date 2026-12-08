"""PlantUML object diagram for capsule-dispenser domain models."""
from __future__ import annotations

from ...plantuml.common import Links, escape, header, quote_text, sanitize
from ...plantuml.presentation import PumlRenderer


class CapsuleDomainPumlRenderer(PumlRenderer):
    def render(self, model, links: Links | None = None, layout: str = "dot", omit_refines: bool = False) -> str:
        links = links or Links()
        out = header(layout)

        def label(obj, text):
            return links.label(obj, escape(quote_text(text)))

        out.append(f'title {label(model, model.name)}')
        system_id = f"system_{sanitize(model.name)}"
        out.append(
            f'  object "{label(model, model.name)}" as {system_id} '
            '<<CapsuleSystemModel>> #F4F6F7 {'
        )
        out.append("  }")

        for dispenser_index, dispenser in enumerate(model.dispensers):
            dispenser_id = f"dispenser_{dispenser_index}_{sanitize(dispenser.name)}"
            module_aliases = {
                id(module): f"{dispenser_id}_module_{index}_{sanitize(module.name)}"
                for index, module in enumerate(dispenser.modules)
            }
            out.append(
                f'  object "{label(dispenser, dispenser.name)}" as {dispenser_id} '
                '<<Dispenser>> #F4F6F7 {'
            )
            out.append("  }")
            out.append(f"  {system_id} *--> {dispenser_id} : dispensers")

            for module in dispenser.modules:
                alias = module_aliases[id(module)]
                out.append(
                    f'  object "{label(module, module.name)}" as {alias} '
                    '<<CapsuleModule>> #DDEBF7 {'
                )
                for field in (
                    "flavorId", "stock", "capacity", "lowStockThreshold",
                    "capsuleWeightGrams", "weightToleranceGrams",
                    "servoClosedAngleDegrees", "servoOpenAngleDegrees",
                    "dispenseTimeoutSeconds", "weightSensorHealthy",
                    "irSensorHealthy", "state",
                ):
                    out.append(f"    {field} = {getattr(module, field)}")
                out.append("  }")
                out.append(f"  {dispenser_id} *--> {alias} : modules")

            policy = dispenser.policy
            policy_alias = f"{dispenser_id}_policy"
            out.append(
                f'  object "{label(policy, "Dispense Policy")}" as {policy_alias} '
                '<<DispensePolicy>> #E8DAEF {'
            )
            for field in (
                "maxConcurrentDispenses", "requestTimeoutSeconds",
                "requireServerAuthorization", "requireWeightVerification",
                "requireIrConfirmation",
            ):
                out.append(f"    {field} = {getattr(policy, field)}")
            out.append("  }")
            out.append(f"  {dispenser_id} *--> {policy_alias} : policy")

        for budget_index, budget in enumerate(model.budgets):
            alias = f"{system_id}_budget_{budget_index}_{sanitize(budget.name)}"
            out.append(
                f'  object "{label(budget, budget.name)}" as {alias} '
                '<<UserBudget>> #FCF3CF {'
            )
            out.append(f"    limit = {budget.limit}")
            out.append(f"    remaining = {budget.remaining}")
            out.append("  }")
            out.append(f"  {system_id} *--> {alias} : user budgets")

        out.append("@enduml")
        return "\n".join(out)