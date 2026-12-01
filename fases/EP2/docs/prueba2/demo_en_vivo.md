# Demo en vivo EP2

La pauta pide una ejecución del agente ante un caso organizacional simulado. Los comandos siguientes se ejecutan desde la raíz de `CorePulse-IA`.

## Preparación

Python 3.12. La primera vez, con internet:

```powershell
python -m pip install -r requirements.txt
python tools\preparar_memoria_semantica.py
```

El modelo se guarda en la caché de usuario, fuera del proyecto. El día de la demo:

```powershell
python tools\preparar_memoria_semantica.py --offline
python tools\corroborar_entrega_ep2.py
```

## 1 Caso multietapa con Groq

```powershell
.\scripts\09_demo_groq_agente_ep2.bat
```

Mostrar tres turnos con prioridad normal, alta (96 °C) y media. En el último, mostrar la ruta del informe Markdown y abrirlo. Esto demuestra generación real, consulta, planificación adaptativa y escritura. Las métricas provienen del escenario JSON.

## 2 Temperatura ausente

```powershell
.\scripts\10_demo_na_adaptativa_ep2.bat
```

Mostrar N/A, prioridad de verificación y request_verification. Este script usa mock para la interpretación y conserva la ejecución del grafo, las herramientas y la recuperación semántica local.

## 3 Paráfrasis y reinicio (IE3 e IE4)

```powershell
.\scripts\12_demo_memoria_semantica_ep2.bat
```

El primer proceso guarda el caso térmico y un distractor. Otro proceso recibe una paráfrasis sin palabras comunes. Debe recuperar TALLER-SEM-01, mostrar cero eventos cortos, una puntuación coseno y el resultado PASS. El agente incorpora el antecedente a su contexto y mantiene N/A actual. Los embeddings son reales; la interpretación de esta prueba usa mock.

## Otra comprobación de memoria

El script 11 conserva la demo anterior de LAB-VALPO-17 entre procesos. Sirve como ejemplo adicional si el docente lo solicita. La suite también recupera un antecedente anterior entre 46 registros y comprueba aislamiento de sesiones.

## Respaldo de la demo

Si falla la conexión a Groq, usar `.\scripts\08_demo_langgraph_ep2.bat` e identificarlo como mock. Los JSON y logs de la última validación conservan las llamadas Groq reales y deben presentarse como evidencia guardada. El apoyo visual está en `documentos/Presentacion_EP2_CorePulse_IA.pptx`.

La consola muestra un resumen. El JSON completo conserva turnos, plan, memoria, fuentes y trazas. La pauta no fija un máximo para ese JSON; las cinco páginas corresponden al informe.
