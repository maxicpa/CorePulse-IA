# Evidencia de EP3

Las campañas usan LangGraph, generación mock, MiniLM local y SQLite. Cada directorio contiene archivos metrics.json y traces.jsonl.

| Campaña | Turnos | Spans | Precisión base |
| --- | ---: | ---: | ---: |
| [antes](antes/20261130T015013-348a6ad8/) | 72 | 1000 | 40/48 |
| [despues](despues/20261130T015631-94d3fc1b/) | 72 | 1128 | 48/48 |

La campaña posterior agrega el desglose de persistencia y registra el bloqueo de escritura como etapa. Los archivos JSONL agrupan los spans por trace_id. El dashboard carga la campaña posterior al abrirlo.

## Pruebas verificadas

- Pytest en Python 3.12 · 70 aprobadas. El resultado JUnit incluye las pruebas heredadas y las de privacidad, enlace entre spans, errores, enrutamiento y lectura acotada del monitor.
- CLI con ejecutor nativo · El caso de sensor ausente completa el flujo con prioridad de verificación y conserva N/A.
- Edge de escritorio y viewport de 390 px · Carga local, importación de las dos campañas, filtros combinados, selección de trazas, estado vacío y restablecimiento correctos.
- Monitor en Edge · Se observó un turno sin cierre mientras el proveedor de prueba esperaba, y su actualización automática a cerrado. Se verificaron los filtros de proveedor y resultado, el rechazo de validación y el bloqueo de escritura.
- Integridad de evidencia · Los spans de ambas campañas conservan sus relaciones padre-hijo y cada turno coincide con su traza JSONL.

La carpeta [monitor](monitor/) contiene las trazas de cuatro turnos de la verificación en navegador. Incluye una demora de unos tres segundos para observar la transición en vivo. Esta demostración corresponde a una sesión separada de las dos campañas de medición.
