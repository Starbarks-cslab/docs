"""OCL constraint selection for the CLI."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from click.testing import CliRunner

from core import paths
from core.ocl import bridge


@pytest.mark.skipif(
    bridge.find_bridge_jar() is None or bridge.render.find_java() is None,
    reason="OCL bridge jar or Java not available",
)
def test_cli_checks_constraints_from_selected_directory(tmp_path):
    from core.cli import main
    from core.languages import configure_metamodels

    original = paths.metamodels_dir()
    alternate = tmp_path / "metamodels"
    shutil.copytree(original, alternate)
    constraints = alternate / "sysml" / "requirements.ocl"
    constraints.write_text(constraints.read_text().replace(
        "self.status = 'APPROVED' implies self.author <> ''",
        "false",
    ))
    source = paths.models_dir() / "Example.requirements"
    runner = CliRunner()
    try:
        result = runner.invoke(main, ["--metamodel-dir", str(original), "check", str(source)])
        assert result.exit_code == 0, result.output
        result = runner.invoke(main, ["--metamodel-dir", str(alternate), "check", str(source)])
        assert result.exit_code != 0
        assert "Requirement violates OCL invariant ApprovedRequiresAuthor" in result.output
        constraints.unlink()
        result = runner.invoke(main, ["--metamodel-dir", str(alternate), "check", str(source)])
        assert result.exit_code != 0
        assert "OCL file not found:" in result.output
    finally:
        configure_metamodels(None)


@pytest.mark.skipif(
    bridge.find_bridge_jar() is None or bridge.render.find_java() is None,
    reason="OCL bridge jar or Java not available",
)
def test_capsule_domain_rejects_invalid_ids_and_timeout():
    from core import ocl
    from core.build import load_model
    from core.dsl import dsl_for_model
    from core.languages import configure_metamodels

    repository = Path(__file__).resolve().parents[3]
    configure_metamodels(repository / "01_metamodels")
    source = repository / "02_model" / "CapsuleDispenser.capsuledomain"
    try:
        model = load_model(source)
        dispenser = model.dispensers[0]
        dispenser.name = ""
        dispenser.modules[0].name = ""
        dispenser.modules[0].flavorId = ""
        dispenser.policy.requestTimeoutSeconds = 3.0
        model.budgets[0].name = ""
        model.budgets[1].name = model.budgets[0].name

        violations = ocl.validate(model, model._tx_metamodel, dsl_for_model(model))
        messages = "\n".join(violation.format(str(source)) for violation in violations)
        assert "NonEmptyName" in messages
        assert "NonEmptyFlavorId" in messages
        assert "NonEmptyUserIds" in messages
        assert "UniqueUserBudgets" in messages
        assert "RequestTimeoutCoversModules" in messages
    finally:
        configure_metamodels(None)
