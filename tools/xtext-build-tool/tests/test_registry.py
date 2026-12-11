"""core/dsl/registry.py — spec discovery and renderer dispatch.

Dispatch is by *model root type name*, so plain Python stand-ins with the
same class names exercise the registry without parsing any model.
"""
from __future__ import annotations

import pytest

from core.data import capsuledsl, cddsl, projdsl, smdsl, ucdsl
from core.data.presentation.capsuledispensers import CapsuleDispensersPumlRenderer
from core.data.presentation.capsules import CapsuleDomainPumlRenderer
from core.data.presentation.statemachines import StateMachinesPumlRenderer
from core.data.presentation.usecases import UseCasesPumlRenderer
from core.dsl import registry
from core.dsl.spec import DSLSpec


class ReqModel:  # stand-in, only the class name matters for dispatch
    pass


class UCModel:
    pass


class StateMachineModel:
    pass


class CapsuleDispenserModel:
    pass


class CapsuleSystemModel:
    pass


class SomethingElse:
    pass


def test_builtin_specs_are_registered():
    assert set(registry.DSL_REGISTRY) == {"capsuledsl", "cddsl", "projdsl", "smdsl", "ucdsl", "rest", "protocol"}
    assert registry.DSL_REGISTRY["cddsl"] is cddsl.SPEC
    assert registry.DSL_REGISTRY["capsuledsl"] is capsuledsl.SPEC


@pytest.mark.parametrize(
    "name, pattern, grammar, root_type, renderer, outputs, defaults",
    [
        ("capsuledsl", "*.capsuledomain", "domain/capsule_domain.tx", "CapsuleSystemModel", CapsuleDomainPumlRenderer,
         {"diagram"}, ("diagram",)),
        ("cddsl", "*.domain", "domain/domain.tx", "CapsuleDispenserModel", CapsuleDispensersPumlRenderer,
         {"diagram"}, ("diagram",)),
        ("projdsl", "*.requirements", "sysml/requirements.tx", "ReqModel", None,
         {"pdf", "srs", "latex"}, ("pdf", "srs")),
        ("ucdsl", "*.usecase", "sysml/usecase.tx", "UCModel", UseCasesPumlRenderer,
         {"diagram"}, ("diagram",)),
        ("smdsl", "*.state", "sysml/state.tx", "StateMachineModel", StateMachinesPumlRenderer,
         {"diagram", "web"}, ("diagram",)),
    ],
)
def test_spec_fields(name, pattern, grammar, root_type, renderer, outputs, defaults):
    spec = registry.DSL_REGISTRY[name]
    assert isinstance(spec, DSLSpec)
    assert spec.name == name
    assert spec.pattern == pattern
    assert spec.grammar == grammar
    assert spec.root_type == root_type
    if renderer is None:
        assert spec.renderer is None
    else:
        assert isinstance(spec.renderer, renderer)
    assert set(spec.output_renderers) == outputs
    assert spec.default_outputs == defaults
    assert callable(spec.configure)


def test_dsl_for_model_dispatches_by_root_type():
    assert registry.dsl_for_model(CapsuleSystemModel()).name == "capsuledsl"
    assert registry.dsl_for_model(CapsuleDispenserModel()).name == "cddsl"
    assert registry.dsl_for_model(ReqModel()).name == "projdsl"
    assert registry.dsl_for_model(UCModel()).name == "ucdsl"
    assert registry.dsl_for_model(StateMachineModel()).name == "smdsl"


def test_dsl_for_model_unknown_type_raises():
    with pytest.raises(ValueError):
        registry.dsl_for_model(SomethingElse())


def test_duplicate_dsl_names_are_rejected():
    # _discover_dsls raises when two modules export the same spec name;
    # simulate by feeding it a fake package.
    import types
    from core.dsl import registry as reg

    mod = types.ModuleType("fake_data_mod")
    mod.SPEC = registry.DSL_REGISTRY["projdsl"]  # same name as a builtin
    pkg = types.ModuleType("fake_data_pkg")
    pkg.__path__ = []

    import importlib
    import pkgutil

    real_iter = reg.iter_modules
    real_import = importlib.import_module

    def fake_iter(path, prefix):
        yield from real_iter(path, prefix)
        yield pkgutil.ModuleInfo(None, "core.data.fake_data_mod", ispkg=False)

    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr(reg, "iter_modules", fake_iter)
    monkeypatch.setattr(
        reg,
        "import_module",
        lambda name: mod if "fake_data_mod" in name else real_import(name),
    )
    with pytest.raises(ValueError, match="Duplicate DSL name"):
        reg._discover_dsls()
    monkeypatch.undo()


def test_projdsl_defaults_applied_to_empty_attributes():
    from types import SimpleNamespace

    req = SimpleNamespace(status="", priority="", verificationMethod="", type="")
    projdsl.apply_requirement_defaults(req)
    assert req.status == "DRAFT"
    assert req.priority == "LOW"
    assert req.verificationMethod == "ANALYSIS"
    assert req.type == "FUNCTIONALITY"


def test_projdsl_defaults_keep_set_values():
    from types import SimpleNamespace

    req = SimpleNamespace(status="APPROVED", priority="", verificationMethod="", type="", risk="")
    projdsl.apply_requirement_defaults(req)
    assert req.status == "APPROVED"  # untouched


def test_unique_name_check_rejects_duplicates(monkeypatch):
    from types import SimpleNamespace

    from textx.exceptions import TextXSemanticError

    monkeypatch.setattr(projdsl, "get_location", lambda child: {"line": 1, "col": 1})
    container = SimpleNamespace(name="C")
    first = SimpleNamespace(name="A")
    dupe = SimpleNamespace(name="A")
    with pytest.raises(TextXSemanticError, match="Duplicate Requirement name"):
        projdsl._check_unique_names(container, [first, dupe], "Requirement")


def test_ucdsl_scope_uses_projdsl_pattern():
    scope = ucdsl.QualifiedRequirementScope()
    assert scope.pattern == "*.requirements"
