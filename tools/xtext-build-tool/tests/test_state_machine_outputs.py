from __future__ import annotations

import pytest
from textx.exceptions import TextXSemanticError

from core import build
from core.data.presentation.statemachines import StateMachinesPumlRenderer


def test_legacy_state_machine_syntax_remains_valid(tmp_path):
    source = tmp_path / "Legacy.state"
    source.write_text(
        'StateMachineModel Legacy { initial Idle states { State Idle, State Brewing } '
        'transitions { Idle -> Brewing label "start" } }',
        encoding="utf-8",
    )

    model = build.load_model(source)

    assert model.initial.name == "Idle"
    assert model.transitions[0].label == "start"
    assert model.finals == []


def test_imported_submachine_has_its_own_state_scope(tmp_path):
    (tmp_path / "child.state").write_text(
        'StateMachineModel Session { initial Ready states { State Ready } }'
    )
    source = tmp_path / "parent.state"
    source.write_text(
        'StateMachineModel Main { import "child.state" initial Ready '
        'states { State Ready { submachine Session } } }'
    )
    model = build.load_model(source)
    assert model.initial.submachine.initial is not model.initial
    assert "Ready : Session" in StateMachinesPumlRenderer().render(model)


def test_recursive_submachine_is_rejected(tmp_path):
    source = tmp_path / "recursive.state"
    source.write_text(
        'StateMachineModel Main { initial Ready states { State Ready { submachine Main } } }'
    )
    with pytest.raises(TextXSemanticError, match="Recursive submachine"):
        build.load_model(source)
