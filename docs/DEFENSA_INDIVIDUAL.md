# Defensa individual · Evaluación Parcial 3

Apoyo visual: abre `dashboard/index.html`. El panel carga la campaña final desde el disco.

| Minuto | Demostración | Qué explicar |
| --- | --- | --- |
| 0–2 | Panel completo | CorePulse diagnostica incidentes de mesa de ayuda. Se agregó una traza por turno a la CLI existente y se instrumentaron nodos de LangGraph y del ejecutor nativo. |
| 2–4 | Perfil **Base** | Precisión compara cada turno con respuestas esperadas. Consistencia compara pares válidos para el mismo caso y número de turno. En primera campaña la ruta de red se equivocaba de forma consistente. |
| 4–6 | Filtrar **Conexión intermitente**. Cargar el `metrics.json` de `antes` y volver a cargar el de `despues`. | Explicar el falso positivo de «ram» dentro de «programa». Mostrar el control fallido de ruta en una traza anterior y el control correcto posterior. |
| 6–8 | Filtrar **Demora inyectada**, luego **Fallo de proveedor** | Seguir `agent.run → llm_interpretation → llm.generate`. Explicar los 120 ms de espera añadida y por qué el aumento de latencia no exige un aumento equivalente de CPU. |
| 8–10 | Filtrar **Salida inválida** | Mostrar `llm.validate` rechazado y `write_case_report` bloqueado. Explicar la preservación de N/A, citas inválidas, minimización y revisión humana. |
| 10–20 | Preguntas | Apoyar cada respuesta con los datos del panel y las propuestas del informe. |

Si ya tienes el entorno preparado, inicia el [monitor en vivo](../README.md#monitor-en-vivo) antes de exponer. Ejecuta el caso de sensor ausente en otra terminal y sigue la traza nueva. En un ensayo con proveedor de prueba, muestra la etiqueta **Inyección de prueba** y comprueba que el estado de la ejecución se interpreta por separado.

## Preguntas para ensayar

**¿Cómo puede haber 100 % de consistencia y precisión incompleta?** La primera compara ejecuciones entre sí. Si todas toman la misma ruta incorrecta, los pares coinciden y la referencia funcional falla. Las ejecuciones rechazadas o interrumpidas no generan una firma válida para ese cálculo. La tasa de errores usa el total de intentos.

**¿Qué significa el p95?** Es el menor valor que deja al menos el 95 % de la muestra por debajo o igual, usando rango más próximo. Con ocho observaciones de un escenario coincide con el máximo. Presenta siempre el tamaño muestral. La CPU acumula el tiempo en todos los hilos del proceso y puede exceder la latencia de pared.

**¿Qué separa un rechazo del validador de una excepción?** Un rechazo tiene una salida interpretable que rompe el contrato y activa el bloqueo del informe. Una excepción puede cortar el flujo antes de validar. El span raíz registra el resultado final y las etapas hijas permiten localizarlo.

**¿Qué mide la precisión de 48/48?** Ruta, prioridad, decisión, sensores seleccionados, continuidad de corto plazo, ejecución de herramientas, validación y presencia del artefacto esperado. Es precisión funcional sobre el conjunto rotulado, con generación mock. La utilidad diagnóstica del texto, la calidad de un LLM remoto y el rendimiento de producción quedan fuera del experimento.

**¿Qué cambio sería prioritario para escalar?** Medir con un proveedor real y concurrencia antes de fijar objetivos. En la prueba controlada la espera se atribuye al proveedor. Para producción se propone un presupuesto por turno y por intento, con reintentos acotados, revisión manual y alerta sobre error y latencia por proveedor. En paralelo, comparar un RAG compartido con dos consultas actuales, preservando el manifiesto de fuentes y los resultados de las pruebas.

**¿Qué datos contiene la evidencia?** El JSONL registra IDs opacos, etapas, tiempos de pared y CPU, resultados y contadores. El exportador de la campaña incorpora etiquetas y comprobaciones de escenarios sintéticos. SQLite y el registro histórico de la CLI son superficies diferentes que requieren controles de acceso, retención y minimización antes de un despliegue real.

**¿Dónde está el control humano?** El asistente diagnostica, sugiere y prioriza. Una temperatura no verificable deriva a comprobación y una salida rechazada no se usa para escribir el caso. El personal de soporte confirma acciones de impacto. En producción se propone revisión humana del incidente y de cualquier ampliación de datos enviados al modelo.

