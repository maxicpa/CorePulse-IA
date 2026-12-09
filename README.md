# CorePulse IA · Proyecto de la asignatura

**Tomás Hoyt y Maximiliano Carrasco** · Ingeniería en Informática · Duoc UC, sede Valparaíso.

CorePulse diagnostica incidentes de mesa de ayuda a partir de telemetría, fuentes RAG y memoria de sesión. La EP3 agrega observabilidad a los ejecutores LangGraph y nativo, una campaña funcional reproducible y un dashboard de latencia, CPU, calidad y errores con exploración de trazas.

## Evaluaciones

| Fase | Material |
| --- | --- |
| EP1 · Pipeline LLM y RAG | [Entrega EP1](fases/EP1/README.md), [documentación](fases/EP1/docs/corepulse_ai/) y [pruebas originales](fases/EP1/tests/corepulse_ai/). |
| EP2 · Agente y memoria | [Entrega EP2](fases/EP2/README.md), [informe](fases/EP2/documentos/Informe_EP2_CorePulse_IA.pdf) y [presentación](fases/EP2/documentos/Presentacion_EP2_CorePulse_IA.pptx). |
| EP3 · Observabilidad | [Presentación para la defensa](docs/Presentacion_EP3_CorePulse_IA.pptx), [informe](docs/Informe_EP3_CorePulse_IA.pdf) y [dashboard](dashboard/index.html). |
| EFT · Evaluación Final Transversal | [Guía de entrega y defensa](docs/EFT/LEEME_EFT.md), [notebook](docs/EFT/CorePulse_IA_EFT.ipynb), [informe editable](docs/EFT/Informe_EFT_CorePulse_IA.pdf) y [presentación](docs/EFT/Presentacion_EFT_CorePulse_IA.pptx). |

La raíz contiene el programa acumulado. Para reproducir la EP1 o la EP2, abre una terminal en la carpeta de esa evaluación y sigue su README.

## Evaluación Final Transversal

El material está en [docs/EFT](docs/EFT/). El notebook extrae una copia del código y permite repetir la demo, las pruebas y la campaña sin clonar el repositorio. En Windows, [DEMO_EFT.cmd](docs/EFT/DEMO_EFT.cmd) usa el entorno local para demostrar los tres turnos del agente. El dashboard de la raíz puede importar [las métricas del EFT](docs/EFT/evidencia/metrics.json).

La versión técnica verificada incluye un informe PDF con campos editables. La entrega académica requiere confirmar el caso con el docente y completar los campos de fundamentación, conclusiones y reflexiones del equipo.

## Entrega

- [Informe técnico](docs/Informe_EP3_CorePulse_IA.pdf)
- [Dashboard interactivo](dashboard/index.html)
- [Diseño y definición de métricas](docs/DISEÑO.md)
- [Guía de defensa individual](docs/DEFENSA_INDIVIDUAL.md)
- [Evidencia registrada y pruebas](evidence/ep3/)
- [Escenarios y resultados esperados](examples/agent/evaluacion_ep3.json)

Abre **dashboard/index.html** en Edge, Chrome o Firefox. La campaña final está incluida y se carga sin servidor ni conexión. Los filtros afectan los indicadores, gráficos y turnos. Pulsa un turno para seguir sus etapas. Selecciona **Perfil → Base** y cambia **Campaña** entre **Antes de la corrección** y **Después de la corrección** para comparar los mismos escenarios. Usa **Cargar métricas JSON** para abrir ejecuciones nuevas.

## Monitor en vivo

Una vez instalado Python, ejecuta esto desde la raíz del proyecto y abre [el monitor local](http://127.0.0.1:8765/).

```powershell
python tools/monitorear_ep3.py
```

En otra terminal, ejecuta la CLI con trazabilidad como se indica abajo. Ambos comandos usan `.corepulse_agent/ep3-trace.jsonl`. El monitor lee los eventos cada segundo y muestra las etapas ya escritas, incluso antes del cierre del turno. Muestra hasta 50 turnos recientes y calcula errores y latencia sobre los turnos cerrados. Los filtros permiten distinguir el proveedor y el resultado. Para monitorear otro JSONL de trazas, indica su ruta con `--trace-log`. El servidor escucha exclusivamente en `127.0.0.1`.

Para abrir el ejemplo de cuatro turnos que aparece en el informe, ejecuta `python tools/monitorear_ep3.py --trace-log evidence/ep3/monitor/traces.jsonl`.

## Reproducir en Windows

Ejecuta los comandos desde la raíz del proyecto con Python 3.12. La primera preparación descarga las dependencias y el modelo público de embeddings MiniLM.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe tools/preparar_memoria_semantica.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe tools/evaluar_ep3.py --repeats 8 --output .corepulse_agent/ep3
```

En macOS o Linux, crea el entorno con **python3.12 -m venv .venv** y usa **.venv/bin/python** en los siguientes comandos.

El evaluador guarda **metrics.json** y **traces.jsonl** en un subdirectorio por campaña. Importa el JSON nuevo en el dashboard. El argumento **--framework native** cambia el ejecutor. Sin argumentos, el proveedor de generación es mock, la memoria semántica funciona con MiniLM local y los fallos se inyectan con un proveedor de prueba. La latencia y CPU dependen del equipo. Para verificar la caché de MiniLM sin red, ejecuta **tools/preparar_memoria_semantica.py --offline**.

### Ejecutar la CLI del agente con trazabilidad

```powershell
.\.venv\Scripts\python.exe tools/corepulse_agent_cli.py --framework langgraph --provider mock --scenario examples/agent/scenario_sensor_na.json --trace-log .corepulse_agent/ep3-trace.jsonl --evidence .corepulse_agent/demo_sensor_na.json
```

Usa un archivo de traza distinto para cada proceso escritor. **--trace-log** registra solo datos técnicos. **--evidence** guarda el resultado detallado de la CLI, que puede contener texto de un caso. Mantén esos archivos de uso operativo en una ubicación privada. Para pruebas sintéticas con un proveedor remoto, configura la credencial localmente como variable de entorno y usa **--provider groq**. Ese perfil requiere red y puede consumir cuota. La campaña presentada usa mock.

## Resultado de referencia

Dos campañas ejecutaron los mismos siete escenarios ocho veces. En el perfil base, el acierto funcional cambió de **40/48** a **48/48** al corregir el enrutamiento. La consistencia base fue **168/168** pares en ambas campañas. Los ensayos de error verificaron ocho excepciones de proveedor y ocho rechazos de validación. La demora inyectada se verifica en el span **llm.generate**. Consulta los denominadores y las limitaciones en el informe.

## Estructura del repositorio

| Carpeta | Contenido |
| --- | --- |
| `core/` | Agente, RAG, memoria e instrumentación. |
| `dashboard/` | Panel de campañas y monitor en vivo. |
| `docs/` | Informe, presentación, diseño y guía de defensa de la EP3. |
| `fases/EP1/`, `fases/EP2/` | Entregas de las primeras dos evaluaciones. |
| `evidence/ep3/` | Campañas de referencia, demostración del monitor y resultado JUnit. |
| `examples/`, `knowledge/` | Escenarios de prueba y base de conocimiento. |
| `tests/`, `tools/` | Pruebas y comandos de ejecución. |
| `.github/workflows/` | Verificación automática en GitHub Actions. |

Para publicar en GitHub, usa esta carpeta como raíz del repositorio, con README.md en el primer nivel. Conserva el archivo oculto .gitignore. El ZIP de entrega y los archivos locales de configuración se mantienen fuera del repositorio.
