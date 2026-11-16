# Memoria y recuperación semántica de contexto

## Corto y largo plazo (IE3)

`ShortTermMemory` conserva hasta 12 eventos por sesión dentro del proceso. `LongTermMemory` guarda en SQLite solicitud, resumen sanitizado, prioridad, decisión y fecha. También guarda un embedding normalizado y el identificador del modelo. Cada operación confirma o revierte la transacción y cierra la conexión.

## Recuperación por significado (IE4)

FastEmbed 0.9.1 ejecuta en CPU `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, con vectores de 384 dimensiones. Se prepara una vez con `python tools/preparar_memoria_semantica.py`; los pesos se guardan fuera del proyecto en la caché de usuario de CorePulse. Después, la ejecución habitual carga sólo archivos locales.

La búsqueda filtra primero por `session_id`, compara el vector de la consulta con todos los antecedentes de esa sesión y ordena por similitud coseno. Admite resultados desde 0,25, un umbral del prototipo verificado con los escenarios controlados. Recupera hasta cuatro registros y usa recencia sólo como desempate. No sustituye una consulta ajena por recuerdos recientes de forma silenciosa. Las memorias antiguas se migran y reciben sus vectores sin perder los registros.

En un diálogo activo, la consulta anterior del usuario aporta contexto a seguimientos breves como «la temperatura subió». La traza registra `expanded_with_short_term`. Tras reiniciar no hay ese apoyo: la demo semántica prueba la recuperación sólo desde SQLite.

La traza incluye método, modelo, dimensión, candidatos, umbral y puntuaciones. El modelo trunca a 128 tokens de entrada; los resúmenes y consultas se mantienen acotados. La búsqueda es lineal sobre la sesión y resulta adecuada para el laboratorio. Un volumen de producción requeriría evaluar un índice vectorial y concurrencia.

## Contexto enviado al LLM

Se reservan hasta tres antecedentes, de 350 caracteres cada uno, dentro de un mensaje de máximo 1.200 caracteres. Se agregan hasta cinco mensajes recientes: seis en total. El historial queda identificado como antecedente y no sustituye la telemetría actual. Un N/A del turno actual se conserva aunque antes hubiera una temperatura.

## Evidencias

- Scripts 11: dos procesos recuperan LAB-VALPO-17 con cero eventos cortos.
- Script 12: «La portátil se apaga por sobrecalentamiento…» se recupera con «El ordenador se calienta demasiado y termina apagándose». No comparten tokens relevantes. El antecedente TALLER-SEM-01 entra en el contexto del agente nuevo y se conserva la temperatura N/A.
- Tests: paráfrasis real, aislamiento de sesiones, migración SQLite, rechazo de contexto ajeno y recuperación más allá de los últimos 40 registros.
- Evidencia oficial: `semantic_retrieval.json` en el directorio señalado por `evidence/ep2/ultima_validacion.json`.

Referencia: Qdrant. (s. f.). *FastEmbed*. https://qdrant.tech/documentation/embeddings/fastembed/
