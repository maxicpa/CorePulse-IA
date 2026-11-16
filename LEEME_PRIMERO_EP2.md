# Empezar con CorePulse-IA (EP2)

La carpeta actual es `C:\Users\maxim\Documents\Proyectos\CorePulse-IA`.

```powershell
Set-Location -LiteralPath 'C:\Users\maxim\Documents\Proyectos\CorePulse-IA'
python tools\corroborar_entrega_ep2.py
```

Debe terminar en PASS. Revisa las evidencias ya guardadas y los entregables, sin llamar a la API.

## Volver a ejecutar todo

```powershell
python tools\validar_entrega_ep2.py --real
python tools\corroborar_entrega_ep2.py
```

Ejecuta las 58 pruebas, ambos self-checks y los escenarios mock/Groq. Para comprobar sólo mock sin llamadas externas, omitir `--real`. La guía completa explica los resultados esperados de cada modo: [COMO_CORROBORAR_EP2.md](COMO_CORROBORAR_EP2.md).

## Demo rápida

```powershell
.\scripts\08_demo_langgraph_ep2.bat
```

Debe mostrar tres turnos con prioridades normal, alta y media. La consola resume cada turno y guarda el JSON completo. Para una llamada real, con Groq configurado:

```powershell
python tools\corepulse_agent_cli.py --provider groq
```

## Informe, PPT y comprimidos

El informe PDF y el PowerPoint están en `documentos/` del proyecto:

- `documentos/Informe_EP2_CorePulse_IA.pdf`: cinco páginas.
- `documentos/Presentacion_EP2_CorePulse_IA.pptx`: doce diapositivas con notas para ambos integrantes.

Los comprimidos están en **`C:\Users\maxim\Documents\Proyectos\CorePulse-IA_Paquetes`**, fuera del proyecto:

- `CorePulse_IA_EP2_entrega.zip`: paquete completo.
- `CorePulse_IA_EP2_entrega.rar`: el mismo material en formato RAR.

Dentro de cada uno hay una sola carpeta `CorePulse-IA`, con los documentos en `documentos/` y sin otros comprimidos dentro.

Para regenerar ambos comprimidos con WinRAR instalado:

```powershell
python tools\empaquetar_ep2.py --rar
```

Para generar sólo ZIP, omitir `--rar`. El empaquetador evita los temporales de pytest que pueden mostrar «Acceso denegado» si se comprime toda la carpeta a mano.

## Abrir y ensayar

```powershell
Start-Process .\documentos\Informe_EP2_CorePulse_IA.pdf
Start-Process .\documentos\Presentacion_EP2_CorePulse_IA.pptx
```

Ensayar diez minutos de exposición y diez de preguntas. El JSON no tiene un máximo de tamaño indicado en las capturas; el límite de cinco páginas se aplica al informe.

## Preparación de la memoria semántica

La primera vez, con internet: `python tools/preparar_memoria_semantica.py`. Descarga MiniLM multilingüe (unos 220 MB) a la caché de usuario, fuera del proyecto y de los comprimidos. Después la búsqueda funciona localmente. Para comprobar la caché sin red: `python tools/preparar_memoria_semantica.py --offline`. La demo de IE4 es `.\scripts\12_demo_memoria_semantica_ep2.bat`: reinicia el proceso, recupera una paráfrasis sin palabras comunes y conserva N/A. La interpretación de esa prueba usa mock y los embeddings son reales. La demo principal de generación real sigue siendo `.\scripts\09_demo_groq_agente_ep2.bat`.
