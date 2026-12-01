# Guion de la defensa: diez minutos

Abrir `documentos/Presentacion_EP2_CorePulse_IA.pptx`. Las notas incluyen explicación y fuentes. La pauta completa exige diez minutos de exposición y diez de preguntas, con participación equitativa. El reparto es continuo: **Tomás 1–6 (cinco minutos); Maximiliano 7–12 (cinco minutos), incluida toda la demo**.

| Diapositiva | Tiempo | Integrante | Explicación |
|---|---|---|---|
| 1 CorePulse IA | 0:00–0:20 | Tomás | Equipo, caso y continuidad de EP1 |
| 2 Caso y alcance | 0:20–1:05 | Tomás | Qué problema recibe soporte y qué agrega EP2 |
| 3 Flujo LangGraph | 1:05–2:15 | Tomás | Recorrer nodos y explicar las ramas |
| 4 Herramientas | 2:15–3:05 | Tomás | Consulta, razonamiento y escritura comprobable |
| 5 Memoria y semántica | 3:05–4:15 | Tomás | Diferenciar persistencia de recuperación por significado |
| 6 Prioridad | 4:15–5:00 | Tomás | Orden de reglas; ceder la palabra a Maximiliano al terminar |
| 7 Multietapa | 5:00–5:25 | Maximiliano | Relacionar los gráficos con la decisión |
| 8 Salida real | 5:25–5:45 | Maximiliano | Resumen de consola, fuentes y archivo generado |
| 9 Demo en vivo | 5:45–8:30 | Maximiliano | Maximiliano ejecuta Groq, N/A y paráfrasis entre procesos, y muestra el Markdown |
| 10 Pruebas y límites | 8:30–9:00 | Maximiliano | 58 pruebas, ocho recorridos y evidencia semántica adicional |
| 11 Componentes | 9:00–9:40 | Maximiliano | Justificar los cuatro componentes y su límite de escala |
| 12 Conclusiones | 9:40–10:00 | Maximiliano | Continuidad, adaptación y registro; preguntas para ambos |

## Preparación antes de entrar a la sala

Desde la raíz del proyecto: `python tools/preparar_memoria_semantica.py --offline` y `python tools/corroborar_entrega_ep2.py`. Probar la conexión Groq con anticipación. Dejar PowerShell listo en la carpeta del proyecto y el PPT abierto. Los 58 tests completos se ejecutan antes de exponer.

## Demostración — a cargo de Maximiliano

1. `.\scripts\09_demo_groq_agente_ep2.bat`: tres turnos con Groq real. Mostrar la prioridad alta del segundo, la memoria recuperada y el informe Markdown del tercero. Las métricas son simuladas.
2. `.\scripts\10_demo_na_adaptativa_ep2.bat`: confirmar temperatura N/A y herramienta request_verification.
3. `.\scripts\12_demo_memoria_semantica_ep2.bat`: mostrar dos procesos, cero palabras comunes y TALLER-SEM-01 recuperado con embeddings reales. La interpretación usa mock; decirlo expresamente.

Cada script espera una tecla al finalizar. Si no hay red, el caso multietapa puede ejecutarse con el script 08, identificado como mock; mostrar por separado la evidencia Groq guardada y aclarar que corresponde a una ejecución anterior.

## Respuestas que ambos deben poder defender

Por qué el modelo recuerda un caso con otras palabras; cómo se filtra la sesión; qué significa similitud coseno; qué decisiones controla Python; por qué N/A permanece ausente; dónde se guarda el informe; qué se comprobó y qué no se midió en producción.

El reparto organiza la exposición. Ambos deben conocer el flujo completo y revisar que las reflexiones del informe representen su comprensión y participación.
