import types

import pytest

import emergencia


def test_default_scenario_is_base():
    scenario = emergencia.get_initial_scenario()

    assert scenario.key == "base"
    assert scenario.nombre == "Escenario 1: Situación base"
    assert scenario.intervalo_llegada == 8


def test_build_simulation_state_uses_scenario_capacities():
    scenario = emergencia.SCENARIOS["mejora"]
    state = emergencia.build_simulation_state(scenario, animate=False, blind_animation=True)

    assert state.scenario is scenario
    assert state.enfermero_triaje.capacity() == 2
    assert state.medico_general.capacity() == 1
    assert state.medico_emergencia.capacity() == 2
    assert state.camas_observacion.capacity() == 6


def test_reset_controller_marks_reset_and_quits_environment():
    called = []
    fake_env = types.SimpleNamespace(an_quit=lambda: called.append("quit"))
    controller = emergencia.AnimationController(fake_env)

    controller.request_reset()

    assert controller.reset_requested is True
    assert called == ["quit"]


@pytest.mark.parametrize(
    ("tipo", "expected"),
    [
        ("leve", "#4caf50"),
        ("moderado", "#f59e0b"),
        ("critico", "#ef4444"),
    ],
)
def test_patient_color_map(tipo, expected):
    assert emergencia.PATIENT_COLORS[tipo] == expected
