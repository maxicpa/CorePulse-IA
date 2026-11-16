# Cómo corroborar y entregar CorePulse-IA (EP2)

La carpeta del proyecto ahora es `C:\Users\maxim\Documents\Proyectos\CorePulse-IA`. Los comandos se ejecutan desde esa raíz. Corresponde a ISY0101 y a la pauta oficial completa de EP2: agente por consola y presentación PowerPoint como apoyo visual.

## 1 Ubicarse en el proyecto

```powershell
Set-Location -LiteralPath 'C:\Users\maxim\Documents\Proyectos\CorePulse-IA'
python --version
```

Se espera Python 3.12.x. Si faltan las dependencias:

```powershell
python -m pip install -r requirements.txt
python tools\preparar_memoria_semantica.py
```

En otro equipo, extraer primero el ZIP o RAR completo y abrir PowerShell en la carpeta extraída `CorePulse-IA`. Los scripts resuelven sus rutas a partir de esa carpeta; no requieren el nombre largo anterior.

## 2 Corroborar lo que ya está guardado

```powershell
python tools\corroborar_entrega_ep2.py
```

Debe terminar con `RESULTADO: PASS (8 escenarios, 12 turnos)` cuando la evidencia vigente incluye mock y Groq. Comprueba los resultados guardados de 58 pruebas, ambos self-checks, la prueba semántica IE4, decisiones, memoria, herramientas, archivos Markdown, SQLite y hashes. También comprueba PDF de cinco páginas y PPTX de doce diapositivas con notas.

Esta revisión no llama a la API ni vuelve a ejecutar los tests. Guarda su resultado en `evidence/ep2/corroboracion_entrega.json`. Abrir los documentos y ensayar la presentación son comprobaciones adicionales.

## 3 Volver a ejecutar las pruebas y los escenarios

Con la configuración de Groq existente:

```powershell
python tools\validar_entrega_ep2.py --real
python tools\corroborar_entrega_ep2.py
```

El primer comando ejecuta pytest, self-check EP1, self-check EP2 y cuatro escenarios con mock y con Groq: ocho recorridos, doce turnos. Debe terminar con `Resultado: PASS`. La consola indica la nueva carpeta `evidence/ep2/entrega_.../` y se actualiza `ultima_validacion.json`.

Para ejecutar sólo mock, sin red ni llamadas al proveedor:

```powershell
python tools\validar_entrega_ep2.py
python tools\corroborar_entrega_ep2.py
```

En ese caso se esperan cuatro escenarios y seis turnos. Esa ejecución pasa a ser la evidencia vigente y debe describirse como mock. Para volver a incluir Groq, repetir la validación con `--real`.

La clave de este equipo se carga desde la configuración persistente de CorePulse. El comprimido no contiene la clave: en otro equipo se debe configurar Groq si se desea usar `--real`. Mock funciona sin ella.

## 4 Probar cada comportamiento de la demo

Ejecutar uno por uno. Cada script espera una tecla al terminar.

```powershell
.\scripts\08_demo_langgraph_ep2.bat
.\scripts\10_demo_na_adaptativa_ep2.bat
.\scripts\11_demo_memoria_ep2.bat
```

| Demo | Qué debe verse | Qué demuestra |
|---|---|---|
| Multietapa | Prioridad normal → alta → media; informe Markdown en el tercer turno; validación PASS | Framework, consulta, razonamiento, adaptación y escritura |
| Sensor ausente | Temperatura CPU N/A y solicitud de verificación | Conservación de incertidumbre y cambio del plan |
| Memoria entre procesos | Segundo proceso con cero eventos cortos y al menos un antecedente persistente; LAB-VALPO-17 en el contexto | Continuidad después de reiniciar |

Los scripts usan mock. Para observar generación real:

```powershell
python tools\corepulse_agent_cli.py --provider groq
```

La consola muestra un resumen por turno y la ubicación del JSON completo. El tamaño del JSON no tiene un máximo indicado en las capturas. Las cinco páginas corresponden al informe.

## 5 Localizar y abrir el informe y el PPT

Ambos están en la subcarpeta `documentos` del proyecto y se incluyen en el ZIP y el RAR.

```powershell
Start-Process .\documentos\Informe_EP2_CorePulse_IA.pdf
Start-Process .\documentos\Presentacion_EP2_CorePulse_IA.pptx
```

El PDF tiene cinco páginas: caso, arquitectura, herramientas, memoria, decisiones, resultados, conclusiones y referencias. El PPTX tiene doce diapositivas con gráficos y diagramas editables, un extracto real de consola y notas para ambos integrantes. Ensayar diez minutos de exposición y diez de preguntas.

## 6 Crear el comprimido de entrega

Para regenerar el ZIP y también un RAR con WinRAR instalado:

```powershell
python tools\corroborar_entrega_ep2.py
python tools\empaquetar_ep2.py --rar
```

Sin WinRAR, generar sólo ZIP:

```powershell
python tools\empaquetar_ep2.py
```

Los archivos se guardan fuera del proyecto, en la carpeta hermana:

```text
C:\Users\maxim\Documents\Proyectos\CorePulse-IA_Paquetes\
  CorePulse_IA_EP2_entrega.zip
  CorePulse_IA_EP2_entrega.rar
  MANIFEST_SHA256_EP2.txt
```

Cada comprimido contiene una sola carpeta `CorePulse-IA`, con código, guías, escenarios, pruebas, evidencias, el informe en `documentos/Informe_EP2_CorePulse_IA.pdf` y el PPT en `documentos/Presentacion_EP2_CorePulse_IA.pptx`. El manifiesto registra los hashes del contenido y también está dentro del comprimido.

El RAR se construye desde una copia limpia del ZIP y se comprueba con WinRAR antes de guardarlo. Los comprimidos no se incluyen dentro de otros comprimidos ni dentro de la carpeta del programa. Todo se genera desde archivos en segundo plano.

### El aviso «Acceso denegado» de WinRAR

Se detectó ese error al leer una carpeta temporal `.corepulse_agent/pytest_...` de la carpeta de trabajo. Esa carpeta no es parte de la entrega. El empaquetador selecciona el material necesario y omite `.corepulse_agent`, cachés, `.git`, configuraciones privadas y temporales de construcción.

Usar el comprimido preparado en `CorePulse-IA_Paquetes` evita tener que comprimir toda la carpeta de trabajo con sus temporales. WinRAR también abre el ZIP.

## 7 Entrega al profesor

La matriz `docs/prueba2/matriz_pauta_codigo_ep2.md` relaciona IE1 a IE10 y las condiciones formales con su evidencia. Quedan a cargo del equipo: publicar la versión final en GitHub/GitLab, enviar el PDF y el enlace por AVA/correo dentro del plazo y realizar la exposición con participación de ambos.

Las rutas absolutas de ejecuciones anteriores se conservan como historial. El comprobador las resuelve respecto de la carpeta actual de evidencias para poder revisar una copia extraída en otra ubicación.

## Ubicación de la pauta y temporales

La pauta completa y las capturas anteriores se conservan en `docs/prueba2/pauta_fuente/`. Las copias duplicadas y los temporales de construcción se guardaron en el respaldo privado `.corepulse_agent/respaldos/organizacion_20261103/`. Esa carpeta no forma parte del material para el profesor. La carpeta antigua `entrega` fue reemplazada por las ubicaciones indicadas arriba.

## Preparación de la memoria semántica

La primera vez, con internet: `python tools/preparar_memoria_semantica.py`. Descarga MiniLM multilingüe (unos 220 MB) a la caché de usuario, fuera del proyecto y de los comprimidos. Después la búsqueda funciona localmente. Para comprobar la caché sin red: `python tools/preparar_memoria_semantica.py --offline`. La demo de IE4 es `.\scripts\12_demo_memoria_semantica_ep2.bat`: reinicia el proceso, recupera una paráfrasis sin palabras comunes y conserva N/A. La interpretación de esa prueba usa mock y los embeddings son reales. La demo principal de generación real sigue siendo `.\scripts\09_demo_groq_agente_ep2.bat`.
