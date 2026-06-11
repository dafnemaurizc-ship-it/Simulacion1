from __future__ import annotations

from dataclasses import dataclass, field
import random
from typing import Dict, Iterable

import salabim as sim

sim.yieldless(False)

SIM_DURATION_MINUTES = 1440
DEFAULT_SPEED = 30
INITIAL_SCENARIO_KEY = "mejora"

PATIENT_COLORS = {
    "leve": "#4caf50",
    "moderado": "#f59e0b",
    "critico": "#ef4444",
}

ZONE_LAYOUT = {
    "entrada": (80, 715),
    "registro": (180, 715),
    "cola_triaje": (330, 715),
    "servicio_triaje": (505, 715),
    "cola_general": (330, 560),
    "servicio_general": (505, 560),
    "cola_prioritaria": (330, 405),
    "servicio_prioritaria": (505, 405),
    "cola_criticos": (850, 405),
    "servicio_criticos": (1030, 405),
    "cola_observacion": (850, 230),
    "servicio_observacion": (1040, 230),
    "salida": (1270, 715),
}

QUEUE_STEP = {
    "cola_triaje": (-24, 0),
    "cola_general": (-24, 0),
    "cola_prioritaria": (-24, 0),
    "cola_criticos": (-24, 0),
    "cola_observacion": (-24, 0),
}

RESOURCE_SLOTS = {
    "servicio_triaje": (0, -34),
    "servicio_general": (0, -34),
    "servicio_prioritaria": (0, -34),
    "servicio_criticos": (0, -34),
    "servicio_observacion": (30, -34),
}


@dataclass(frozen=True)
class ScenarioConfig:
    key: str
    nombre: str
    intervalo_llegada: float
    n_triaje: int
    n_general: int
    n_emergencia: int
    n_camas: int
    till: int = SIM_DURATION_MINUTES


SCENARIOS = {
    "base": ScenarioConfig(
        key="base",
        nombre="Escenario 1: Situación base",
        intervalo_llegada=8,
        n_triaje=1,
        n_general=1,
        n_emergencia=1,
        n_camas=4,
    ),
    "demanda": ScenarioConfig(
        key="demanda",
        nombre="Escenario 2: Aumento de demanda",
        intervalo_llegada=5,
        n_triaje=1,
        n_general=1,
        n_emergencia=1,
        n_camas=4,
    ),
    "mejora": ScenarioConfig(
        key="mejora",
        nombre="Escenario 3: Mejora de recursos",
        intervalo_llegada=5,
        n_triaje=2,
        n_general=1,
        n_emergencia=2,
        n_camas=6,
    ),
}


def get_initial_scenario(key: str = INITIAL_SCENARIO_KEY) -> ScenarioConfig:
    return SCENARIOS[key]


class AnimationController:
    def __init__(self, env: sim.Environment):
        self.env = env
        self.reset_requested = False

    def toggle_pause(self):
        self.env.paused(not self.env.paused())

    def pause_label(self):
        return "Reanudar" if self.env.paused() else "Pausar"

    def request_reset(self):
        self.reset_requested = True
        self.env.an_quit()

    def set_speed(self, value):
        self.env.speed(float(value))


@dataclass
class SimulationState:
    scenario: ScenarioConfig
    animate: bool
    blind_animation: bool
    env: sim.Environment
    cola_triaje: sim.Queue
    cola_general: sim.Queue
    cola_prioritaria: sim.Queue
    cola_criticos: sim.Queue
    cola_observacion: sim.Queue
    enfermero_triaje: sim.Resource
    medico_general: sim.Resource
    medico_emergencia: sim.Resource
    camas_observacion: sim.Resource
    controller: AnimationController | None = None
    slot_assignments: Dict[str, Dict[object, int]] = field(default_factory=dict)
    completed_patients: int = 0

    def queue_for_zone(self, zone: str):
        return {
            "cola_triaje": self.cola_triaje,
            "cola_general": self.cola_general,
            "cola_prioritaria": self.cola_prioritaria,
            "cola_criticos": self.cola_criticos,
            "cola_observacion": self.cola_observacion,
        }[zone]

    def resource_for_zone(self, zone: str):
        return {
            "servicio_triaje": self.enfermero_triaje,
            "servicio_general": self.medico_general,
            "servicio_prioritaria": self.medico_emergencia,
            "servicio_criticos": self.medico_emergencia,
            "servicio_observacion": self.camas_observacion,
        }[zone]

    def allocate_slot(self, zone: str, patient) -> int:
        slots = self.slot_assignments.setdefault(zone, {})
        capacity = int(self.resource_for_zone(zone).capacity())
        used = set(slots.values())
        for index in range(capacity):
            if index not in used:
                slots[patient] = index
                return index
        fallback = len(slots)
        slots[patient] = fallback
        return fallback

    def release_slot(self, zone: str, patient):
        self.slot_assignments.setdefault(zone, {}).pop(patient, None)

    def position_for_queue(self, zone: str, patient) -> tuple[float, float]:
        members = list(self.queue_for_zone(zone))
        try:
            index = members.index(patient)
        except ValueError:
            index = 0
        base_x, base_y = ZONE_LAYOUT[zone]
        dx, dy = QUEUE_STEP[zone]
        return base_x + dx * index, base_y + dy * index

    def position_for_service(self, zone: str, patient) -> tuple[float, float]:
        base_x, base_y = ZONE_LAYOUT[zone]
        slot_index = self.slot_assignments.get(zone, {}).get(patient, 0)
        dx, dy = RESOURCE_SLOTS[zone]
        return base_x + dx * slot_index, base_y + dy * slot_index

    def resolve_position(self, zone: str, patient) -> tuple[float, float]:
        if zone in QUEUE_STEP:
            return self.position_for_queue(zone, patient)
        if zone in RESOURCE_SLOTS:
            return self.position_for_service(zone, patient)
        return ZONE_LAYOUT[zone]

    def queue_summary_lines(self) -> Iterable[str]:
        return (
            f"Triaje: {len(self.cola_triaje)}",
            f"General: {len(self.cola_general)}",
            f"Prioritaria: {len(self.cola_prioritaria)}",
            f"Criticos: {len(self.cola_criticos)}",
            f"Observacion: {len(self.cola_observacion)}",
        )

    def resource_summary_lines(self) -> Iterable[str]:
        return (
            f"Triaje: {self.enfermero_triaje.claimed_quantity():.0f}/{self.enfermero_triaje.capacity():.0f}",
            f"General: {self.medico_general.claimed_quantity():.0f}/{self.medico_general.capacity():.0f}",
            f"Emergencia: {self.medico_emergencia.claimed_quantity():.0f}/{self.medico_emergencia.capacity():.0f}",
            f"Camas: {self.camas_observacion.claimed_quantity():.0f}/{self.camas_observacion.capacity():.0f}",
        )


class Paciente(sim.Component):
    def setup(self, state: SimulationState):
        self.state = state
        self.tipo = random.choices(["leve", "moderado", "critico"], weights=[55, 35, 10])[0]
        self.zone = "entrada"
        self.visible = True
        self._transition_start = self.state.resolve_position("entrada", self)
        self._transition_end = self._transition_start
        self._transition_t0 = 0.0
        self._transition_t1 = 0.0
        if self.state.animate:
            self._build_animation()

    def _build_animation(self):
        self.state.env.AnimateCircle(
            radius=12,
            x=lambda t, self=self: self.display_x(t),
            y=lambda t, self=self: self.display_y(t),
            fillcolor=lambda self=self: PATIENT_COLORS[self.tipo],
            linecolor="#0f172a",
            linewidth=2,
            visible=lambda self=self: self.visible,
            parent=self,
            layer=-10,
            screen_coordinates=True,
        )
        self.state.env.AnimateText(
            text=lambda self=self: str(self.sequence_number()),
            x=lambda t, self=self: self.display_x(t),
            y=lambda t, self=self: self.display_y(t),
            textcolor="white",
            fontsize=9,
            visible=lambda self=self: self.visible,
            parent=self,
            layer=-11,
            screen_coordinates=True,
        )

    def display_x(self, t):
        return self._display_position(t)[0]

    def display_y(self, t):
        return self._display_position(t)[1]

    def _display_position(self, t):
        if t >= self._transition_t1:
            return self.state.resolve_position(self.zone, self)
        span = max(self._transition_t1 - self._transition_t0, 1e-9)
        factor = max(0.0, min(1.0, (t - self._transition_t0) / span))
        x0, y0 = self._transition_start
        x1, y1 = self._transition_end
        return x0 + (x1 - x0) * factor, y0 + (y1 - y0) * factor

    def transition_to(self, zone: str, duration: float = 0.75):
        now = self.env.now()
        self._transition_start = self._display_position(now)
        self.zone = zone
        self._transition_end = self.state.resolve_position(zone, self)
        self._transition_t0 = now
        self._transition_t1 = now + duration

    def process(self):
        self.transition_to("registro", duration=0.8)
        yield self.hold(random.uniform(2, 4))

        self.enter(self.state.cola_triaje)
        self.transition_to("cola_triaje", duration=0.5)
        yield self.request(self.state.enfermero_triaje)
        self.leave(self.state.cola_triaje)
        self.state.allocate_slot("servicio_triaje", self)
        self.transition_to("servicio_triaje", duration=0.5)
        yield self.hold(random.uniform(3, 6))
        self.release(self.state.enfermero_triaje)
        self.state.release_slot("servicio_triaje", self)

        if self.tipo == "leve":
            yield from self._consulta_general()
        elif self.tipo == "moderado":
            yield from self._consulta_prioritaria()
        else:
            yield from self._consulta_criticos()

        self.transition_to("salida", duration=1.2)
        self.state.completed_patients += 1
        self.visible = False
        self.remove_animation_children()

    def _consulta_general(self):
        self.enter(self.state.cola_general)
        self.transition_to("cola_general", duration=0.6)
        yield self.request(self.state.medico_general)
        self.leave(self.state.cola_general)
        self.state.allocate_slot("servicio_general", self)
        self.transition_to("servicio_general", duration=0.5)
        yield self.hold(random.uniform(10, 15))
        self.release(self.state.medico_general)
        self.state.release_slot("servicio_general", self)
        if random.random() < 0.10:
            yield from self.observacion()

    def _consulta_prioritaria(self):
        self.enter(self.state.cola_prioritaria)
        self.transition_to("cola_prioritaria", duration=0.6)
        yield self.request(self.state.medico_emergencia)
        self.leave(self.state.cola_prioritaria)
        self.state.allocate_slot("servicio_prioritaria", self)
        self.transition_to("servicio_prioritaria", duration=0.5)
        yield self.hold(random.uniform(20, 35))
        self.release(self.state.medico_emergencia)
        self.state.release_slot("servicio_prioritaria", self)
        if random.random() < 0.45:
            yield from self.observacion()

    def _consulta_criticos(self):
        self.enter(self.state.cola_criticos)
        self.transition_to("cola_criticos", duration=0.6)
        yield self.request(self.state.medico_emergencia)
        self.leave(self.state.cola_criticos)
        self.state.allocate_slot("servicio_criticos", self)
        self.transition_to("servicio_criticos", duration=0.5)
        yield self.hold(random.uniform(40, 60))
        self.release(self.state.medico_emergencia)
        self.state.release_slot("servicio_criticos", self)
        yield from self.observacion()

    def observacion(self):
        self.enter(self.state.cola_observacion)
        self.transition_to("cola_observacion", duration=0.6)
        yield self.request(self.state.camas_observacion)
        self.leave(self.state.cola_observacion)
        self.state.allocate_slot("servicio_observacion", self)
        self.transition_to("servicio_observacion", duration=0.5)
        yield self.hold(random.uniform(60, 180))
        self.release(self.state.camas_observacion)
        self.state.release_slot("servicio_observacion", self)


class GeneradorPacientes(sim.Component):
    def setup(self, state: SimulationState, intervalo_llegada: float):
        self.state = state
        self.intervalo_llegada = intervalo_llegada

    def process(self):
        while True:
            Paciente(state=self.state)
            yield self.hold(random.expovariate(1 / self.intervalo_llegada))


def build_simulation_state(
    scenario: ScenarioConfig,
    animate: bool = True,
    blind_animation: bool = False,
    speed: float = DEFAULT_SPEED,
) -> SimulationState:
    env = sim.Environment(trace=False, blind_animation=blind_animation)
    if animate:
        env.animation_parameters(
            animate=True,
            synced=True,
            speed=speed,
            width=1400,
            height=860,
            title=scenario.nombre,
            show_menu_buttons=False,
            background_color="#f8fafc",
            show_fps=False,
            show_time=True,
        )

    state = SimulationState(
        scenario=scenario,
        animate=animate,
        blind_animation=blind_animation,
        env=env,
        cola_triaje=sim.Queue("Cola triaje"),
        cola_general=sim.Queue("Cola consulta general"),
        cola_prioritaria=sim.Queue("Cola consulta prioritaria"),
        cola_criticos=sim.Queue("Cola criticos"),
        cola_observacion=sim.Queue("Cola observacion"),
        enfermero_triaje=sim.Resource("Enfermero triaje", capacity=scenario.n_triaje),
        medico_general=sim.Resource("Medico general", capacity=scenario.n_general),
        medico_emergencia=sim.Resource("Medico emergencia", capacity=scenario.n_emergencia),
        camas_observacion=sim.Resource("Camas observacion", capacity=scenario.n_camas),
    )

    if animate:
        state.controller = AnimationController(env)
        configure_animation(state)

    GeneradorPacientes(state=state, intervalo_llegada=scenario.intervalo_llegada)
    return state


def configure_animation(state: SimulationState):
    env = state.env
    for label, zone, width, height, color in (
        ("Registro", "registro", 120, 70, "#dbeafe"),
        ("Triaje", "servicio_triaje", 120, 90, "#bfdbfe"),
        ("Consulta general", "servicio_general", 140, 90, "#dcfce7"),
        ("Prioritaria", "servicio_prioritaria", 140, 90, "#fef3c7"),
        ("Criticos", "servicio_criticos", 140, 90, "#fee2e2"),
        ("Observacion", "servicio_observacion", 170, 110, "#ede9fe"),
        ("Salida", "salida", 100, 70, "#e2e8f0"),
    ):
        x, y = ZONE_LAYOUT[zone]
        env.AnimateRectangle(
            spec=(-width / 2, -height / 2, width / 2, height / 2),
            x=x,
            y=y,
            fillcolor=color,
            linecolor="#475569",
            linewidth=2,
            screen_coordinates=True,
        )
        env.AnimateText(
            text=label,
            x=x,
            y=y + height / 2 + 18,
            fontsize=15,
            textcolor="#0f172a",
            screen_coordinates=True,
        )

    for label, zone in (
        ("Cola triaje", "cola_triaje"),
        ("Cola general", "cola_general"),
        ("Cola prioritaria", "cola_prioritaria"),
        ("Cola criticos", "cola_criticos"),
        ("Cola observacion", "cola_observacion"),
    ):
        x, y = ZONE_LAYOUT[zone]
        env.AnimateLine(
            spec=(-90, 0, 20, 0),
            x=x,
            y=y - 20,
            linecolor="#94a3b8",
            linewidth=3,
            screen_coordinates=True,
        )
        env.AnimateText(
            text=label,
            x=x - 30,
            y=y + 22,
            fontsize=13,
            textcolor="#334155",
            screen_coordinates=True,
        )

    env.AnimateRectangle(
        spec=(0, 0, 290, 220),
        x=1080,
        y=610,
        fillcolor="#ffffff",
        linecolor="#cbd5e1",
        linewidth=2,
        screen_coordinates=True,
    )
    env.AnimateText(
        text="Colas en vivo",
        x=1225,
        y=810,
        fontsize=17,
        textcolor="#0f172a",
        screen_coordinates=True,
    )
    env.AnimateText(
        text=lambda: "\n".join(state.queue_summary_lines()),
        x=1105,
        y=775,
        text_anchor="nw",
        fontsize=14,
        textcolor="#1e293b",
        screen_coordinates=True,
    )
    env.AnimateText(
        text="Ocupacion",
        x=1225,
        y=690,
        fontsize=17,
        textcolor="#0f172a",
        screen_coordinates=True,
    )
    env.AnimateText(
        text=lambda: "\n".join(state.resource_summary_lines()),
        x=1105,
        y=660,
        text_anchor="nw",
        fontsize=14,
        textcolor="#1e293b",
        screen_coordinates=True,
    )
    env.AnimateText(
        text=lambda: f"Atendidos: {state.completed_patients}",
        x=1105,
        y=605,
        text_anchor="nw",
        fontsize=14,
        textcolor="#1e293b",
        screen_coordinates=True,
    )
    env.AnimateText(
        text=f"{state.scenario.nombre} | verde=leve  ambar=moderado  rojo=critico",
        x=700,
        y=830,
        fontsize=18,
        textcolor="#0f172a",
        screen_coordinates=True,
    )

    env.AnimateButton(
        x=1060,
        y=90,
        width=120,
        text=state.controller.pause_label,
        action=state.controller.toggle_pause,
        fillcolor="#2563eb",
        color="white",
        env=env,
    )
    env.AnimateButton(
        x=1195,
        y=90,
        width=120,
        text="Reset",
        action=state.controller.request_reset,
        fillcolor="#dc2626",
        color="white",
        env=env,
    )
    env.AnimateSlider(
        x=1030,
        y=32,
        width=260,
        vmin=5,
        vmax=120,
        v=DEFAULT_SPEED,
        resolution=5,
        label="Velocidad",
        action=state.controller.set_speed,
        env=env,
    )


def print_statistics(state: SimulationState):
    state.cola_triaje.print_statistics()
    state.cola_general.print_statistics()
    state.cola_prioritaria.print_statistics()
    state.cola_criticos.print_statistics()
    state.cola_observacion.print_statistics()
    state.enfermero_triaje.print_statistics()
    state.medico_general.print_statistics()
    state.medico_emergencia.print_statistics()
    state.camas_observacion.print_statistics()


def run_scenario(
    scenario: ScenarioConfig,
    animate: bool = True,
    blind_animation: bool = False,
    till: int | None = None,
    print_stats: bool = True,
) -> tuple[SimulationState, bool]:
    state = build_simulation_state(
        scenario=scenario,
        animate=animate,
        blind_animation=blind_animation,
    )
    print(f"\n--- {scenario.nombre} ---")
    state.env.run(till=scenario.till if till is None else till)
    reset_requested = bool(state.controller and state.controller.reset_requested)
    if print_stats and not reset_requested:
        print_statistics(state)
    state.env.quit()
    return state, reset_requested


def main():
    scenario = get_initial_scenario()
    while True:
        _, reset_requested = run_scenario(scenario=scenario, animate=True, print_stats=True)
        if not reset_requested:
            break


if __name__ == "__main__":
    main()
