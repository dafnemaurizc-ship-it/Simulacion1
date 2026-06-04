import salabim as sim
import random

sim.yieldless(False)


class Paciente(sim.Component):
    def process(self):
        self.tipo = random.choices(
            ["leve", "moderado", "critico"], weights=[55, 35, 10]
        )[0]

        # Registro
        yield self.hold(random.uniform(2, 4))

        # Triaje
        self.enter(cola_triaje)
        yield self.request(enfermero_triaje)
        self.leave(cola_triaje)
        yield self.hold(random.uniform(3, 6))
        self.release(enfermero_triaje)

        # Ruta según gravedad
        if self.tipo == "leve":
            self.enter(cola_general)
            yield self.request(medico_general)
            self.leave(cola_general)
            yield self.hold(random.uniform(10, 15))
            self.release(medico_general)

            # Algunos leves pueden requerir observación
            if random.random() < 0.10:
                yield from self.observacion()

        elif self.tipo == "moderado":
            self.enter(cola_prioritaria)
            yield self.request(medico_emergencia)
            self.leave(cola_prioritaria)
            yield self.hold(random.uniform(20, 35))
            self.release(medico_emergencia)

            if random.random() < 0.45:
                yield from self.observacion()

        else:
            # Críticos: atención prioritaria
            self.enter(cola_criticos)
            yield self.request(medico_emergencia)
            self.leave(cola_criticos)
            yield self.hold(random.uniform(40, 60))
            self.release(medico_emergencia)

            yield from self.observacion()

    def observacion(self):
        self.enter(cola_observacion)
        yield self.request(camas_observacion)
        self.leave(cola_observacion)
        yield self.hold(random.uniform(60, 180))
        self.release(camas_observacion)


class GeneradorPacientes(sim.Component):
    def __init__(self, intervalo_llegada, **kwargs):
        super().__init__(**kwargs)
        self.intervalo_llegada = intervalo_llegada

    def process(self):
        while True:
            Paciente()
            yield self.hold(random.expovariate(1 / self.intervalo_llegada))


def ejecutar_escenario(
    nombre, intervalo_llegada, n_triaje, n_general, n_emergencia, n_camas
):
    global env
    global cola_triaje, cola_general, cola_prioritaria, cola_criticos, cola_observacion
    global enfermero_triaje, medico_general, medico_emergencia, camas_observacion

    print(f"\n--- {nombre} ---")

    env = sim.Environment(trace=False)

    cola_triaje = sim.Queue("Cola triaje")
    cola_general = sim.Queue("Cola consulta general")
    cola_prioritaria = sim.Queue("Cola consulta prioritaria")
    cola_criticos = sim.Queue("Cola críticos")
    cola_observacion = sim.Queue("Cola observación")

    enfermero_triaje = sim.Resource("Enfermero triaje", capacity=n_triaje)
    medico_general = sim.Resource("Médico general", capacity=n_general)
    medico_emergencia = sim.Resource("Médico emergencia", capacity=n_emergencia)
    camas_observacion = sim.Resource("Camas observación", capacity=n_camas)

    GeneradorPacientes(intervalo_llegada)

    env.run(till=1440)  # 24 horas en minutos

    cola_triaje.print_statistics()
    cola_general.print_statistics()
    cola_prioritaria.print_statistics()
    cola_criticos.print_statistics()
    cola_observacion.print_statistics()

    enfermero_triaje.print_statistics()
    medico_general.print_statistics()
    medico_emergencia.print_statistics()
    camas_observacion.print_statistics()


def main():
    # Escenario 1: base
    ejecutar_escenario(
        nombre="Escenario 1: Situación base",
        intervalo_llegada=8,
        n_triaje=1,
        n_general=1,
        n_emergencia=1,
        n_camas=4,
    )

    # Escenario 2: hora punta
    ejecutar_escenario(
        nombre="Escenario 2: Aumento de demanda",
        intervalo_llegada=5,
        n_triaje=1,
        n_general=1,
        n_emergencia=1,
        n_camas=4,
    )

    # Escenario 3: mejora operativa
    ejecutar_escenario(
        nombre="Escenario 3: Mejora de recursos",
        intervalo_llegada=5,
        n_triaje=2,
        n_general=1,
        n_emergencia=2,
        n_camas=6,
    )


if __name__ == "__main__":
    main()
