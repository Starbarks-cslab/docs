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
def test_domain_rejects_invalid_ids_stock_and_timeout():
    from core import ocl
    from core.build import load_model
    from core.dsl import dsl_for_model
    from core.languages import configure_metamodels

    repository = Path(__file__).resolve().parents[3]
    configure_metamodels(repository / "01_metamodels")
    source = repository / "02_model" / "StarbarksSystem.domain"
    try:
        model = load_model(source)
        assert not ocl.validate(model, model._tx_metamodel, dsl_for_model(model))
        database = model.database
        first, second = database.modules
        device = database.devices[0]
        assert device.modules[0] is first
        assert first.controller is device.controller.moduleControllers[0]
        assert first.controller.flavor is database.flavors[0]
        assert database.events[0].account is database.users[1]
        assert database.warnings[0].module is second
        weight_sensor = next(c for c in first.controller.components if c.name == "LoadCellA")
        assert first.observation.weight is weight_sensor.measures
        weight_sensor.measures.grams = 0.0
        second.observation = None
        second.stockState = "UNKNOWN"
        report = bridge.analyze(model, model._tx_metamodel, dsl_for_model(model))
        assert not report.violations
        assert [d.value for d in report.derived if d.name == "estimatedStock"] == [0, None]
        weight_sensor.healthy = False
        other = second.controller
        other.components.remove(next(c for c in other.components if c.name == "IRSensorB"))
        database.events[0].quantity = 0
        weight_sensor.measures.grams = 200.0
        second.stockState = "CONFIRMED"
        users = database.users
        users[1].user = users[0].user
        users[1].capsuleBudget = -1

        violations = ocl.validate(model, model._tx_metamodel, dsl_for_model(model))
        messages = "\n".join(violation.format(str(source)) for violation in violations)
        assert "ValidEventPayload" in messages
        assert messages.count("IdleModuleSensorsAvailable") == 2
        assert "UniqueUserIds" in messages
        assert "NonNegativeBudget" in messages
        assert "StockWithinCapacity" in messages
        assert "ConfirmedStockNeedsWeight" in messages
        system = load_model(source.with_name("Starbarks.system"))
        system.moduleControllers[0].name = ""
        system.flavors[0].isActive = False
        parts = system.mainControllers[0].ioComponents
        next(part for part in parts if part.name == "CancelButton").role = "OK"
        components = system.moduleControllers[1].components
        next(c for c in components if c.name == "LoadCellB").measures.grams = -1.0
        components.remove(next(c for c in components if c.name == "IRSensorB"))
        next(c for c in components if c.name == "ServoB").actuates.releaseDegrees = 181
        violations = ocl.validate(system, system._tx_metamodel, dsl_for_model(system))
        assert {"NonEmptyName", "ActiveFlavor", "ExactlyOneCancelButton",
                "IrSensorRequired", "NonNegativeWeight", "ServoAnglesWithinRange"} <= {v.constraint for v in violations}
        assert all("Starbarks.system:" in v.format(str(source)) for v in violations)
    finally:
        configure_metamodels(None)
