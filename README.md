# Simulación de Atención de Emergencia

Una simulación discreta de un servicio de atención de emergencia médica que modela el flujo de pacientes a través de diferentes etapas de triaje y atención.

## 📋 Descripción

Este proyecto simula el funcionamiento de un servicio de emergencia (departamento de urgencias) con múltiples escenarios para analizar cómo diferentes configuraciones de recursos afectan los tiempos de espera y la capacidad de atención.

### Características principales

- **Simulación discreta** usando la biblioteca [Salabim](https://www.salabim.org/)
- **Tres escenarios configurables** para comparar el impacto de recursos:
  - **Escenario 1 (Base)**: Situación base con recursos limitados
  - **Escenario 2 (Demanda)**: Mayor demanda de pacientes
  - **Escenario 3 (Mejora)**: Aumento de personal y camas
- **Clasificación de pacientes** por nivel de urgencia:
  - Leve (verde)
  - Moderado (naranja)
  - Crítico (rojo)
- **Visualización en tiempo real** del flujo de pacientes

### Flujo de atención

```
Entrada → Registro → Triaje → [Servicios según prioridad] → Observación → Salida
```

Los pacientes son atendidos según su nivel de urgencia en diferentes colas y servicios.

## 🚀 Instalación

### Requisitos previos

- Python 3.12+
- pip o uv (gestor de paquetes)

### Pasos de instalación

1. Clona el repositorio:
```bash
git clone https://github.com/dafnemaurizc-ship-it/Simulacion1.git
cd Simulacion1
```

2. Instala las dependencias:

**Con pip:**
```bash
pip install -r requirements.txt
```

**Con uv:**
```bash
uv sync
```

## 📦 Dependencias

- **salabim** (>=25.0.15): Framework de simulación discreta
- **pillow** (>=12.0.0): Procesamiento de imágenes
- **greenlet** (>=3.2.4): Soporte para corutinas

## 🧪 Pruebas

Ejecuta los tests con:

```bash
pytest tests/
```

Los tests incluyen:
- `test_emergencia_import.py`: Verifica que el módulo se importe correctamente
- `test_emergencia_model.py`: Pruebas del modelo de simulación

## 📊 Escenarios

El proyecto incluye tres escenarios predefinidos:

| Escenario | Intervalo llegadas | Triaje | General | Emergencia | Camas |
|-----------|------------------|--------|---------|-----------|-------|
| Base      | 8 min            | 1      | 1       | 1         | 4     |
| Demanda   | 5 min            | 1      | 1       | 1         | 4     |
| Mejora    | 5 min            | 2      | 1       | 2         | 6     |

## 🛠 Desarrollo

### Estructura del proyecto

```
simulacion-prueba/
├── emergencia.py           # Código principal de la simulación
├── pyproject.toml          # Configuración del proyecto
├── tests/                  # Tests unitarios
│   ├── test_emergencia_import.py
│   └── test_emergencia_model.py
├── uv.lock                 # Lockfile de dependencias
└── README.md              # Este archivo
```

### Variables de configuración

En `emergencia.py` puedes ajustar:

- `SIM_DURATION_MINUTES`: Duración de la simulación (default: 1440 minutos = 24 horas)
- `DEFAULT_SPEED`: Velocidad de la visualización
- `INITIAL_SCENARIO_KEY`: Escenario inicial a ejecutar

## 📈 Métricas de salida

La simulación recopila y analiza:

- Tiempos de espera promedio por tipo de paciente
- Tiempo total en el sistema
- Utilización de recursos
- Longitud máxima de colas
- Tasa de atención

## 📝 Configuración de escenarios personalizados

Para agregar un nuevo escenario, modifica el diccionario `SCENARIOS` en `emergencia.py`:

```python
"nuevo_escenario": ScenarioConfig(
    key="nuevo_escenario",
    nombre="Mi escenario personalizado",
    intervalo_llegada=6,      # Minutos
    n_triaje=2,               # Número de recursos
    n_general=2,
    n_emergencia=2,
    n_camas=8,
),
```

## 🤝 Contribuciones

Las contribuciones son bienvenidas. Por favor:

1. Haz un fork del repositorio
2. Crea una rama para tu feature (`git checkout -b feature/AmazingFeature`)
3. Commit tus cambios (`git commit -m 'Add some AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abre un Pull Request

## 📄 Licencia

Este proyecto está bajo licencia MIT. Ver `LICENSE` para más detalles.

## 👤 Autor

**Dafne Mauriz**

- GitHub: [@dafnemaurizc-ship-it](https://github.com/dafnemaurizc-ship-it)

## 📧 Contacto

Para preguntas o sugerencias sobre el proyecto, puedes crear un issue en el repositorio.

---

**Última actualización**: Junio 2026
