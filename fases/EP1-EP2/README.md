# CorePulse-IA · ISY0101 · Evaluaciones Parciales 1 y 2

**Integrantes:** Tomás Hoyt y Maximiliano Carrasco · Ingeniería en Informática · Duoc UC, sede Valparaíso.

Este repositorio conserva la solución de la **EP1 (LLM + RAG)** y añade para la **EP2 un agente funcional** capaz de usar herramientas, recuperar memoria, planificar pasos, adaptar decisiones y registrar resultados dentro de un flujo organizacional simulado de mesa de ayuda TI.

La guía rápida está en [LEEME_PRIMERO_EP2.md](LEEME_PRIMERO_EP2.md) y la verificación paso a paso en [COMO_CORROBORAR_EP2.md](COMO_CORROBORAR_EP2.md). Entregables: [informe PDF de cinco páginas](documentos/Informe_EP2_CorePulse_IA.pdf) y [presentación PowerPoint](documentos/Presentacion_EP2_CorePulse_IA.pptx).

## Alcance de esta entrega

Los requisitos se contrastaron con la pauta oficial completa, disponible en `docs/prueba2/pauta_fuente/EP2_ISY0101_estudiante.pdf`. El trabajo de este ramo es el agente académico independiente: herramientas, memoria, planificación, documentación y demo. El PowerPoint es el apoyo visual de la exposición. La ejecución del agente se realiza por consola. No se incorporan requisitos de observabilidad de EP3 ni se integra el agente en la aplicación gráfica del otro ramo.

## Qué hace la EP2

El agente recibe una solicitud y telemetría verificable de CorePulse. Luego:

`memoria → planificación → consulta de telemetría → consulta RAG → razonamiento → LLM → validator → escritura opcional → memoria`

Principios heredados de EP1:

- la telemetría verificada sigue siendo la fuente de verdad;
- un dato ausente permanece `N/A` (`REAL_OR_NA`);
- el LLM interpreta, pero no controla sensores;
- RAG conserva fuentes y trazabilidad;
- Python mantiene las reglas duras y la validación.

## Framework de agentes

La orquestación formal de EP2 usa **LangGraph `StateGraph`** (`core/corepulse_ai/agent/langgraph_runtime.py`). El núcleo funcional del agente permanece desacoplado en `CorePulseAgent` para que sus decisiones puedan probarse de forma determinista.

## Herramientas

| Tool | Tipo | Uso |
|---|---|---|
| `consult_telemetry` | consulta | normaliza métricas y aplica REAL_OR_NA |
| `consult_knowledge` | consulta | recupera RAG interno/externo |
| `reason_conditions` | razonamiento | evalúa prioridad y decisión |
| `request_verification` | razonamiento/control | se activa cuando falta una métrica crítica |
| `escalate_case` | razonamiento/control | se activa ante condición alta |
| `write_case_report` | escritura | genera un registro Markdown |
| `memory_recall` | memoria | recupera contexto corto/largo |
| `memory_persist` | memoria/escritura | guarda resumen en SQLite |

## Memoria

- **Corto plazo:** últimos eventos por `session_id`, acotados para no crecer indefinidamente.
- **Largo plazo:** SQLite con solicitud, resúmenes sanitizados, prioridad y decisión; antecedentes acotados incorporados al contexto LLM incluso tras reiniciar el proceso.
- **Recuperación semántica:** MiniLM multilingüe, vectores de 384 dimensiones y similitud coseno, con filtro previo por sesión.
- No se guardan API keys en la memoria del agente.

## Planificación adaptativa

El planner cambia el flujo ante condiciones distintas:

- temperatura CPU/GPU ≥ 90 °C → `high` + `escalate_case`;
- CPU ≥ 85 % con temperatura `N/A` → `verification_required` + `request_verification`;
- uso elevado sin criterio crítico → `medium`;
- resto → `normal`.

## Dónde está cada cosa

```text
Proyectos/
  CorePulse-IA/                       proyecto para trabajar y publicar en GitHub
    documentos/                      informe PDF y presentación PPTX
    docs/prueba2/                    documentación técnica, guion y pauta
    core/, tools/, scripts/          programa y comandos de ejecución
    tests/, examples/, knowledge/    pruebas, escenarios y fuentes
    evidence/                        resultados de las ejecuciones
  CorePulse-IA_Paquetes/              comprimidos listos para enviar
    CorePulse_IA_EP2_entrega.rar
    CorePulse_IA_EP2_entrega.zip
    MANIFEST_SHA256_EP2.txt
```

En este equipo el proyecto está en `C:\Users\maxim\Documents\Proyectos\CorePulse-IA`.

```powershell
Set-Location -LiteralPath 'C:\Users\maxim\Documents\Proyectos\CorePulse-IA'
python tools\corroborar_entrega_ep2.py
```

El PDF y el PPT se mantienen en `documentos/`. El ZIP y el RAR se generan **fuera del proyecto**, en la carpeta hermana `CorePulse-IA_Paquetes`. Cada comprimido contiene una sola carpeta `CorePulse-IA`, con código, guías, evidencias y los documentos. No contiene otro ZIP ni otro RAR.

```powershell
python tools\empaquetar_ep2.py --rar
```

Con WinRAR instalado se generan ambos formatos; omitir `--rar` genera sólo ZIP. La carpeta privada `.corepulse_agent/` conserva memoria local y material de trabajo y no se empaqueta. La pauta completa y las capturas están en `docs/prueba2/pauta_fuente/`.

## Instalación

Requiere Python 3.12:

```powershell
python -m pip install -r requirements.txt
python tools\preparar_memoria_semantica.py
```

## Validación completa

```powershell
python -m pytest -q
python tools\isy0101_self_check.py
python tools\isy0101_ep2_self_check.py
```

También:

```powershell
.\scripts\06_pruebas_ep2.bat
```

## Demo principal EP2 con LangGraph

No requiere API key:

```powershell
python tools\corepulse_agent_cli.py --framework langgraph --provider mock --reset-memory --scenario examples\agent\scenario_incidente_multietapa.json
```

El escenario contiene tres etapas:

1. diagnóstico inicial;
2. la CPU cambia a 97 % / 96 °C y el agente eleva la prioridad;
3. se solicita un informe y el agente recupera contexto previo, decide y escribe el registro.

La consola muestra un resumen por turno: datos medidos, prioridad, decisión, memoria recuperada, herramientas, interpretación y validación. En el segundo turno debe observarse prioridad **alta** y la decisión **Escalar el caso y diagnosticar**.

El JSON completo se guarda automáticamente en `evidence/ep2/ejecuciones/`, con un nombre distinto por ejecución. `--evidence RUTA` permite elegir el archivo. Para mostrar todos los detalles en consola, añade `--json`; este modo emite JSON válido por la salida estándar y la ubicación de la evidencia por la salida de errores.

El resumen acorta los textos extensos y muestra hasta tres recomendaciones. El archivo JSON conserva la interpretación, las recomendaciones y las trazas completas.

## Demo de condición N/A

```powershell
python tools\corepulse_agent_cli.py --framework langgraph --provider mock --reset-memory --scenario examples\agent\scenario_sensor_na.json
```

La consola debe indicar **requiere verificación**, **Verificar el sensor antes de concluir** y **Temperatura CPU: N/A**. El JSON conserva:

```text
cpu_temperature = N/A
priority = verification_required
decision = verificar_sensor_antes_de_concluir
```

## Demo con Groq real

La CLI carga automáticamente la configuración persistente existente de CorePulse. Con Groq configurado:

```powershell
python tools\corepulse_agent_cli.py --framework langgraph --provider groq --reset-memory --scenario examples\agent\scenario_incidente_multietapa.json
```

No incorporar la clave al código ni a las evidencias.

## Apoyo visual y validación de entrega

```powershell
python tools\validar_entrega_ep2.py
```

El validador ejecuta pruebas, self-checks y cuatro escenarios; añadir `--real` incluye Groq. Las evidencias se revisan en la consola y los archivos JSON guardados. La pauta visible no fija un tamaño máximo para el JSON. El límite de cinco páginas corresponde al informe.

## Estructura EP2

```text
core/corepulse_ai/agent/
  orchestrator.py          agente funcional
  langgraph_runtime.py     StateGraph / orquestación
  memory.py                corto + largo plazo SQLite
  planner.py               planificación adaptativa
  tools.py                 consulta, razonamiento y escritura
  models.py                estructuras de plan y tools

examples/agent/             escenarios multietapa
tests/corepulse_ai/         tests EP1 + EP2
tools/corepulse_agent_cli.py
tools/isy0101_ep2_self_check.py
docs/prueba2/               documentación exigida
evidence/ep2/               pruebas y demos
documentos/                 informe PDF y presentación PPTX EP2
```

## Documentación EP2

- `docs/prueba2/requisitos_ep2.md`
- `docs/prueba2/arquitectura_orquestacion.md`
- `docs/prueba2/memoria_contexto.md`
- `docs/prueba2/planificacion_decisiones.md`
- `docs/prueba2/herramientas_agente.md`
- `docs/prueba2/demo_en_vivo.md`
- `docs/prueba2/matriz_pauta_codigo_ep2.md`
- `docs/prueba2/referencias_apa.md`
- `docs/prueba2/guion_presentacion_10_min.md`
- `docs/prueba2/preguntas_defensa_ep2.md`
- `docs/prueba2/boceto_agente.md`

## Caso organizacional

El caso simulado representa una **mesa de ayuda TI** que recibe un incidente por lentitud. El agente debe mantener continuidad entre turnos, reevaluar el caso cuando cambia la telemetría, consultar documentación, razonar sobre prioridad y registrar el resultado cuando se solicita.

## Seguridad y límites

- No ejecuta cambios sensibles del sistema.
- La escritura está restringida al directorio configurado para reportes.
- El LLM no modifica `measured_data`.
- La memoria persistente almacena resúmenes, no secretos.
- El RAG documental sigue siendo léxico/determinista. La memoria persistente usa embeddings multilingües reales.
- La autonomía demostrada es deliberadamente acotada: consultar, planificar, interpretar, registrar y escalar lógicamente.

## GitHub Actions

El workflow ejecuta en Windows/Python 3.12:

1. instalación de dependencias;
2. pytest;
3. self-check EP1;
4. self-check EP2;
5. smoke test real del grafo LangGraph con proveedor mock.

## Preparación de la memoria semántica

La primera vez, con internet: `python tools/preparar_memoria_semantica.py`. Descarga MiniLM multilingüe (unos 220 MB) a la caché de usuario, fuera del proyecto y de los comprimidos. Después la búsqueda funciona localmente. Para comprobar la caché sin red: `python tools/preparar_memoria_semantica.py --offline`. La demo de IE4 es `.\scripts\12_demo_memoria_semantica_ep2.bat`: reinicia el proceso, recupera una paráfrasis sin palabras comunes y conserva N/A. La interpretación de esa prueba usa mock y los embeddings son reales. La demo principal de generación real sigue siendo `.\scripts\09_demo_groq_agente_ep2.bat`.

La matriz oficial y los límites de cada componente están en [matriz IE1–IE10](docs/prueba2/matriz_pauta_codigo_ep2.md) y [justificación de diseño](docs/prueba2/justificacion_componentes.md).

La subida puede repartirse entre ambos integrantes con los comandos de [publicación en equipo](docs/prueba2/subir_github_en_equipo.md). La entrega final requiere completar ambas partes.
