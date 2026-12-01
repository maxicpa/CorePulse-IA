# Cumplimiento de la pauta oficial EP2 (ISY0101)

Fuente: `pauta_fuente/EP2_ISY0101_estudiante.pdf`, ocho páginas. La pauta asigna 60 % al encargo (IE1–IE6) y 40 % a la presentación (IE7–IE10). Cada indicador pesa 10 %. Esta matriz relaciona requisitos y evidencia; la calificación la determina el docente.

| Indicador | Qué se entrega para evaluarlo | Evidencia concreta |
|---|---|---|
| IE1 · Herramientas autónomas (10 %) | Consulta de métricas y RAG, reglas de decisión, verificación/escalamiento e informe Markdown | `tool_trace`, pasos del plan en estado done y pruebas de escritura válida/rechazo |
| IE2 · Framework, escalabilidad y compatibilidad (10 %) | LangGraph StateGraph sobre etapas desacopladas, contratos compartidos con el modo nativo y Python 3.12 | `langgraph_runtime.py`, tests de ambos ejecutores, CI y justificación de componentes |
| IE3 · Memoria y continuidad (10 %) | 12 eventos cortos por sesión, resúmenes y vectores SQLite persistentes | Reinicio real de procesos, recuperación de LAB-VALPO-17 y prueba de 46 antecedentes |
| IE4 · Recuperación semántica (10 %) | FastEmbed local, MiniLM multilingüe de 384 dimensiones, similitud coseno y filtro previo por sesión | `semantic_retrieval.json`: cero palabras compartidas, nuevo proceso y caso TALLER-SEM-01 dentro del contexto LLM |
| IE5 · Planificación priorizada (10 %) | Reglas ordenadas para N/A, temperatura alta, uso alto y monitoreo; escritura opcional | Escenario multietapa, orden de nodos y herramientas de las ramas |
| IE6 · Informe, diagramas y respaldo (10 %) | PDF de cinco páginas, arquitectura, flujos y decisiones justificadas con fuentes | `documentos/Informe_EP2_CorePulse_IA.pdf`, README, diagramas Mermaid y referencias APA |
| IE7 · Decisiones ante condiciones del entorno (10 %) | Demo multietapa, sensor ausente y memoria semántica entre procesos | Scripts 09, 10 y 12; mediciones simuladas identificadas y generación real con Groq en el caso principal |
| IE8 · Arquitectura en GitHub y README (10 %) | README con instalación, preparación del modelo, ejecución, pruebas y diagrama de orquestación | Repositorio existente `https://github.com/maxicpa/CorePulse-IA`; la versión publicada debe corresponder a esta entrega |
| IE9 · Elección de componentes alineada al flujo (10 %) | Relación requisito–componente–alternativa–límite | `justificacion_componentes.md`, informe y diapositiva 11 |
| IE10 · Defensa técnica con evidencia (10 %) | PPT de 12 diapositivas, notas y reparto de diez minutos para ambos, respuestas de defensa | `guion_presentacion_10_min.md`, `preguntas_defensa_ep2.md` y archivos de evidencia |

## Condiciones formales

- Pareja: Tomás Hoyt y Maximiliano Carrasco. Ponderación de EP2 en la asignatura: 35 %.
- Presentación: 10 minutos de exposición y 10 de preguntas, con participación equitativa y demo en vivo.
- Informe: máximo cinco páginas. Incluye conclusiones, reflexiones individuales y declaración del apoyo de IA.
- Repositorio con código, README, diagramas, boceto, escenarios y evidencias de pruebas.
- Entrega del informe y enlace por AVA y correo, en el plazo que fije el docente. La pauta ubica presentación en semana 12 y entrega en semana 13; no permite deducir una fecha de calendario.
- El anuncio del docente remitido por el estudiante deja sin efecto el límite de uso de IA. Se conservan los demás elementos exigidos: validación, declaración de apoyo y reflexiones individuales.

El resultado local se comprueba con `python tools/corroborar_entrega_ep2.py`. La exposición, las respuestas del equipo y el envío por los canales del curso requieren participación de los estudiantes.
