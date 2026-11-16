# Evidencias EP2

## Evidencia vigente

`ultima_validacion.json` identifica la última validación completa. El directorio indicado conserva pytest, ambos self-checks y los comandos y salidas de cuatro escenarios ejecutados con mock y Groq real. Las bases SQLite y los informes generados están dentro de ese directorio.

La validación final aprobó 58 pruebas y 13 comprobaciones del self-check EP2. Los ocho escenarios completaron doce turnos válidos. El seguimiento de memoria se ejecutó en un proceso nuevo: cero eventos cortos, recuperación del antecedente LAB-VALPO-17 y temperatura actual N/A.

Los resultados se revisan en la salida de consola y los registros JSON. La presentación PowerPoint incluye un extracto textual de la evidencia del turno crítico.

## Reproducir

```powershell
python tools\validar_entrega_ep2.py
python tools\validar_entrega_ep2.py --real
```

El segundo comando incluye llamadas Groq con la configuración existente. No incorpora la clave a la evidencia. Las carpetas anteriores conservan ejecuciones históricas; el archivo ultima_validacion identifica el resultado vigente.

## Carpeta renombrada y copia de entrega

El proyecto actual se llama `CorePulse-IA`. Los registros históricos conservan las rutas originales de su ejecución; el comprobador resuelve las rutas de evidencias respecto de la copia actual sin alterar los hashes. ZIP y RAR incluyen la evidencia vigente, el PDF y el PPTX. Las instrucciones actuales están en `COMO_CORROBORAR_EP2.md`.

## Organización de la entrega

El informe y el PPT están en `documentos/` dentro del proyecto. Los comprimidos se generan fuera, en la carpeta hermana `CorePulse-IA_Paquetes`, e incluyen código, documentación y evidencia vigente. El empaquetador no incluye otros comprimidos.

## Preparación de la memoria semántica

La primera vez, con internet: `python tools/preparar_memoria_semantica.py`. Descarga MiniLM multilingüe (unos 220 MB) a la caché de usuario, fuera del proyecto y de los comprimidos. Después la búsqueda funciona localmente. Para comprobar la caché sin red: `python tools/preparar_memoria_semantica.py --offline`. La demo de IE4 es `.\scripts\12_demo_memoria_semantica_ep2.bat`: reinicia el proceso, recupera una paráfrasis sin palabras comunes y conserva N/A. La interpretación de esa prueba usa mock y los embeddings son reales. La demo principal de generación real sigue siendo `.\scripts\09_demo_groq_agente_ep2.bat`.

La evidencia vigente también incluye `semantic_retrieval.json`, comprobando una paráfrasis sin tokens comunes en otro proceso. El archivo identifica modelo, dimensión, puntuación y contexto LLM. Los pesos del modelo se preparan por separado y no se empaquetan.
