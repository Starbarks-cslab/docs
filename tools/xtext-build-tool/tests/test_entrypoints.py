"""languages.py / generators.py — entry points manufactured from the registry."""
from __future__ import annotations

import pytest


def test_language_entrypoints_exist_for_each_spec():
    from core import languages
    from core.dsl import DSL_REGISTRY

    for name in DSL_REGISTRY:
        entry = getattr(languages, name)
        assert callable(entry.metamodel)
        assert entry.description == DSL_REGISTRY[name].description


def test_generator_entrypoints_exist_for_each_spec_and_target():
    from core import generators
    from core.dsl import DSL_REGISTRY

    for name in DSL_REGISTRY:
        if DSL_REGISTRY[name].renderer is None:
            continue
        for target in ("plantuml", "svg"):
            entry = getattr(generators, f"{name}_{target}")
            assert callable(entry.generator)
            assert (entry.language, entry.target) == (name, target)


def test_generator_refuses_to_overwrite(tmp_path, monkeypatch, capsys):
    from core import generators

    target = tmp_path / "m.usecase.svg"
    target.write_text("old")
    fake_model = type("M", (), {"_tx_filename": str(tmp_path / "m.usecase")})()
    monkeypatch.setattr(generators, "diagram_views", lambda *args: {
        tmp_path / "m.usecase": "existing",
        tmp_path / "m.usecase.other": "new",
    })

    monkeypatch.setattr("core.plantuml.output.render_svg", lambda source: source)
    generators._run(fake_model, tmp_path, overwrite=False, links="none", layout="dot", svg=True)
    out = capsys.readouterr().out
    assert "Not overwriting" in out
    assert target.read_text() == "old"  # untouched
    assert (tmp_path / "m.usecase.other.svg").read_text() == "new"  # untouched
