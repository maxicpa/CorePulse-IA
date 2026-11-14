"""Genera el informe PDF de cinco páginas a partir de la validación guardada.

Requiere reportlab (herramienta de documentación, no dependencia del agente).
"""
from pathlib import Path
import json
import re
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Preformatted
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon

ROOT = Path(__file__).resolve().parents[1]
status = json.loads((ROOT / "evidence/ep2/ultima_validacion.json").read_text(encoding="utf-8"))
assert status["all_passed"]
evidence = ROOT / status["evidence_directory"]
test_text = (evidence / "pytest.txt").read_text(encoding="utf-8")
test_count = re.search(r"(\d+) passed", test_text).group(1)
checks = json.loads((evidence / "self_check_ep2.json").read_text(encoding="utf-8"))
for name, file in [("Arial", "arial.ttf"), ("ArialBold", "arialbd.ttf"), ("ArialItalic", "ariali.ttf"), ("ArialBoldItalic", "arialbi.ttf")]:
    pdfmetrics.registerFont(TTFont(name, str(Path("C:/Windows/Fonts") / file)))
pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="ArialBold", italic="ArialItalic", boldItalic="ArialBoldItalic")
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="Body", fontName="Arial", fontSize=10.3, leading=14.7,
                         spaceAfter=9, textColor=colors.black))
styles.add(ParagraphStyle(name="Section", fontName="ArialBold", fontSize=15, leading=19,
                         spaceBefore=11, spaceAfter=11, textColor=colors.black))
styles.add(ParagraphStyle(name="Sub", fontName="ArialBold", fontSize=11.5, leading=15,
                         spaceBefore=9, spaceAfter=8, textColor=colors.black))
styles.add(ParagraphStyle(name="Main", fontName="ArialBold", fontSize=24, leading=29,
                         spaceAfter=15, textColor=colors.black))
styles.add(ParagraphStyle(name="SmallText", fontName="Arial", fontSize=8.7, leading=12,
                         spaceAfter=7, textColor=colors.black))
story = []


def p(text, style="Body"):
    story.append(Paragraph(text, styles[style]))


def table(headers, rows, widths):
    data = [[Paragraph(escape(str(x)), styles["SmallText"]) for x in row] for row in [headers, *rows]]
    t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E7EBEF")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F6F7F8")]),
        ("GRID", (0, 0), (-1, -1), .5, colors.HexColor("#D9D9D9")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    story.append(t)
    story.append(Spacer(1, 10))


def newpage(title):
    story.append(PageBreak())
    p(title, "Section")


def diagram():
    d = Drawing(480, 210)
    boxes = {
        "Entrada": (0, 174), "Memoria": (167, 174), "Plan": (334, 174),
        "Telemetría": (334, 126), "RAG": (167, 126), "Razonamiento": (0, 126),
        "Normal": (0, 77), "Alta": (167, 77), "Verificación": (334, 77),
        "LLM y validación": (167, 30),
    }
    for text, (x, y) in boxes.items():
        d.add(Rect(x, y, 146, 29, fillColor=colors.HexColor("#F2F4F6"), strokeColor=colors.HexColor("#9AA7B3"), strokeWidth=.6))
        d.add(String(x + 73, y + 10, text, fontName="Arial", fontSize=10, textAnchor="middle"))

    def arrow(x1, y1, x2, y2):
        d.add(Line(x1, y1, x2, y2, strokeColor=colors.HexColor("#536273"), strokeWidth=.8))
        if x1 == x2:
            d.add(Polygon([x2, y2, x2 - 3, y2 + 5, x2 + 3, y2 + 5], fillColor=colors.HexColor("#536273")))
        else:
            direction = 1 if x2 > x1 else -1
            d.add(Polygon([x2, y2, x2 - 5 * direction, y2 - 3, x2 - 5 * direction, y2 + 3], fillColor=colors.HexColor("#536273")))
    arrow(146, 188, 167, 188); arrow(313, 188, 334, 188); arrow(407, 174, 407, 155)
    arrow(334, 140, 313, 140); arrow(167, 140, 146, 140)
    for x in (73, 240, 407):
        d.add(Line(73, 126, x, 116, strokeColor=colors.HexColor("#536273")))
        arrow(x, 116, x, 106)
        d.add(Line(x, 77, 240, 65, strokeColor=colors.HexColor("#536273")))
    arrow(240, 65, 240, 59)
    d.add(String(240, 6, "Escritura opcional  >  Memoria persistente  >  Salida con traza", fontName="Arial", fontSize=9, textAnchor="middle"))
    story.append(d)
    story.append(Spacer(1, 8))


semantic = json.loads((evidence / "semantic_retrieval.json").read_text(encoding="utf-8"))
sem_run = semantic["run"]
sem_score = sem_run["memory_context"]["long_term"][0]["similarity_score"]

p("Agente CorePulse para mesa de ayuda TI", "Main")
p("Evaluación Parcial 2", "Section")
p("Ingeniería de Soluciones con Inteligencia Artificial - ISY0101", "Sub")
p("Tomás Hoyt y Maximiliano Carrasco<br/>Ingeniería en Informática - Duoc UC, Valparaíso<br/>14 de noviembre de 2026")
p("Caso organizacional y objetivo", "Section")
p("En esta entrega ampliamos el pipeline LLM y RAG de EP1 con un agente para seguir un incidente de mesa de ayuda. Usamos un caso simulado: un usuario de un laboratorio informático reporta lentitud. El equipo de soporte necesita relacionar lo que mide ahora con los antecedentes y decidir qué revisar antes de recomendar cambios.")
p("Organizamos la solución para consultar herramientas, mantener contexto y registrar cada decisión. La pauta oficial evalúa herramientas autónomas, framework, memoria, recuperación semántica, planificación y documentación. La defensa muestra esos comportamientos con ejemplos y evidencia, además de explicar la elección de componentes.")
table(["Objetivo", "Comprobación"], [
    ["Seguir el mismo incidente", "Recuperar antecedentes de la sesión después de reiniciar el programa."],
    ["Recuperar por significado", "Encontrar una paráfrasis sin coincidencia de palabras y aportarla al contexto del agente."],
    ["Adaptar y registrar la atención", "Cambiar el plan ante temperatura alta o N/A y escribir un informe Markdown validado."],
], [186, 294])
p("Alcance", "Sub")
p("La demo se ejecuta por consola con telemetría de escenarios JSON. Groq genera la interpretación real; mock permite repetir el flujo sin esa llamada. Escalar significa registrar la decisión para la mesa de ayuda. Las acciones sobre el equipo quedan a cargo de una persona. Los resultados completos se conservan como evidencia.")

newpage("Arquitectura, herramientas y componentes")
p("Elegimos LangGraph porque el caso necesita etapas y ramas revisables. StateGraph combina nodos controlados en Python con interpretación LLM (LangChain, s. f.). Primero recuperamos contexto y preparamos el plan. Luego consultamos métricas y fuentes, evaluamos la condición y elegimos la revisión correspondiente. La escritura se activa cuando se solicita un informe.")
diagram()
p("Figura 1. Orquestación del turno. Al finalizar se persiste un resumen del caso.", "SmallText")
table(["Tipo", "Herramientas", "Resultado"], [
    ["Consulta", "consult_telemetry y consult_knowledge", "Métricas REAL_OR_NA y fuentes RAG"],
    ["Razonamiento", "reason_conditions, request_verification y escalate_case", "Prioridad, motivo y paso adaptativo"],
    ["Escritura", "write_case_report", "Archivo Markdown tras comprobar la respuesta"],
    ["Memoria", "memory_recall y memory_persist", "Contexto recuperado y registro SQLite"],
], [85, 245, 150])
p("Conservamos el contrato de respuesta y la validación de EP1. Groq aporta generación mediante su SDK (Groq, s. f.). SQLite mantiene antecedentes sin un servidor aparte. FastEmbed ejecuta MiniLM en CPU para recuperar por significado, evitando otra credencial o llamada remota (Qdrant, s. f.). Las etapas y proveedores comparten contratos: una herramienta nueva puede añadirse sin duplicar el agente. La compatibilidad se comprueba en Python 3.12 con pruebas del ejecutor nativo y del grafo.")

newpage("Memoria semántica y planificación")
p("Continuidad y recuperación de contexto", "Sub")
p("La memoria corta conserva hasta 12 eventos por sesión. La larga guarda solicitud, resumen sanitizado, prioridad, decisión, fecha y embedding en SQLite. Cerramos cada conexión al terminar su transacción (Python Software Foundation, s. f.). Las bases anteriores se migran sin perder sus registros.")
p("MiniLM multilingüe produce vectores normalizados de 384 dimensiones. Filtramos por session_id antes de comparar similitud coseno y recuperamos hasta cuatro antecedentes desde un umbral de 0,25. Se examinan todos los registros de la sesión, no sólo los últimos 40. Una consulta breve puede apoyarse en la pregunta anterior de la memoria corta. La traza conserva modelo, candidatos y puntuaciones.")
p("El modelo se prepara una vez con internet y luego carga desde la caché local. El LLM recibe hasta seis mensajes: uno reúne hasta tres antecedentes, con un máximo conjunto de 1.200 caracteres, y los demás contienen eventos recientes. El historial se identifica como antecedente. Una temperatura anterior no completa un N/A actual.")
p("Reglas de prioridad", "Sub")
table(["Primera condición aplicable", "Prioridad", "Plan"], [
    ["CPU ≥ 85 % y temperatura N/A", "Verificación", "Pedir una medición verificable"],
    ["Temperatura CPU o GPU ≥ 90 °C", "Alta", "Escalar y diagnosticar"],
    ["CPU o disco ≥ 90 %, sin regla anterior", "Media", "Profundizar diagnóstico"],
    ["Sin condición anterior", "Normal", "Continuar monitoreo"],
], [230, 95, 155])
p("Python aplica las reglas, elige herramientas y controla la escritura. El LLM interpreta los datos y fuentes. Los umbrales son criterios del prototipo. Si la respuesta falla la validación, no se escribe como informe final ni se propaga esa interpretación como antecedente válido.")

newpage("Resultados y evidencia")
p(f"La validación completa aprobó {test_count} pruebas y los self-checks de EP1 y EP2; este último contiene {len(checks)} comprobaciones. Cuatro escenarios se ejecutaron con mock y con Groq: ocho recorridos y doce turnos válidos. Además, una prueba independiente verificó la recuperación semántica real entre procesos.")
table(["Caso", "Resultado observado"], [
    ["Incidente multietapa", "CPU 88/97/91 % y temperatura 82/96/89 °C: normal, alta y media. El tercer turno genera informe."],
    ["Sensor ausente", "CPU 96 %, temperatura N/A: solicita verificación y conserva el dato ausente."],
    ["Reinicio del caso", "Recupera LAB-VALPO-17 desde SQLite con cero eventos cortos y mantiene N/A actual."],
], [145, 335])
p("Prueba de recuperación semántica (IE4)", "Sub")
p('Guardamos: <i>La portátil se apaga por sobrecalentamiento durante cargas intensivas.</i> En otro proceso consultamos: <i>El ordenador se calienta demasiado y termina apagándose.</i> La comparación de tokens relevantes da cero coincidencias.')
p(f"El modelo recuperó el antecedente TALLER-SEM-01 con similitud coseno {sem_score:.3f}. El caso apareció en el contexto enviado al agente, que conservó la temperatura actual N/A y produjo su informe. La interpretación de esta prueba usa mock; los embeddings son reales y locales.")
p("Las pruebas también recuperan un antecedente antiguo entre 46 registros, aíslan sesiones, migran una base previa y rechazan un contexto ajeno. Eso comprueba continuidad prolongada y recuperación por significado, más allá de guardar una cadena en memoria.")
p("Cómo revisar la evidencia", "Sub")
p("evidence/ep2/ultima_validacion.json señala el directorio con logs, JSON, bases e informes. semantic_retrieval.json registra la paráfrasis, el reinicio, modelo y puntuación. Los turnos guardan plan, herramientas, fuentes y validación. Su hash SHA-256 permite comprobar integridad. Los comandos están en el README y COMO_CORROBORAR_EP2.md.")
p("Límites: escenarios simulados, RAG léxico sobre fuentes controladas y búsqueda vectorial lineal por sesión. MiniLM trunca a 128 tokens de entrada. No se midieron sensores físicos, rendimiento masivo ni reducción del tiempo de atención. PASS comprueba el contrato implementado y no confirma por sí solo una causa raíz.", "SmallText")

newpage("Conclusiones y referencias")
p("Conclusiones", "Sub")
p("El agente mantiene el caso entre turnos, lo retoma después de reiniciar y adapta el plan a los datos actuales. La prueba de paráfrasis demuestra recuperación semántica. Separar reglas, interpretación y validación permite revisar por qué se usó una herramienta y qué archivo produjo.")
p("Maximiliano Carrasco - Orquestación y herramientas", "Sub")
p("Mi área de aporte y defensa es la integración del flujo. Destaco la separación entre la interpretación del LLM y las reglas que controlan prioridad y escritura. LangGraph permite seguir el recorrido de una solicitud. Para mí, conservar ese registro es lo que permite evaluar la autonomía del prototipo con evidencia.")
p("Tomás Hoyt - Memoria y validación", "Sub")
p("Mi área de aporte y defensa es la continuidad del caso. Distingo guardar datos de recuperar un antecedente pertinente. La paráfrasis y el reinicio muestran esa diferencia. También considero necesario preservar N/A: recordar una temperatura anterior no equivale a disponer de una medición actual.")
p("Apoyo de IA", "Sub")
p("Se utilizó Codex (OpenAI, s. f.) para apoyar implementación, revisión de pruebas y redacción. El contenido técnico se contrasta con las ejecuciones conservadas. Se aplica la aclaración del docente que exceptúa el límite de uso de IA.", "SmallText")
p("Referencias", "Sub")
for ref in [
    'Groq. (s. f.). <i>Text generation</i>. GroqDocs. https://console.groq.com/docs/text-chat',
    'LangChain. (s. f.). <i>LangGraph overview</i>. Docs by LangChain. https://docs.langchain.com/oss/python/langgraph/overview',
    'OpenAI. (s. f.). <i>Codex</i>. https://openai.com/codex/',
    'Python Software Foundation. (s. f.). <i>sqlite3 - DB-API 2.0 interface for SQLite databases</i>. Python 3.12 documentation. https://docs.python.org/3.12/library/sqlite3.html',
    'Qdrant. (s. f.). <i>FastEmbed</i>. https://qdrant.tech/documentation/embeddings/fastembed/',
]:
    p(ref.replace(" https://", "<br/>https://"), "SmallText")


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Arial", 8)
    canvas.setFillColor(colors.HexColor("#555555"))
    canvas.drawString(57, 31, "CorePulse IA · ISY0101 · Evaluación Parcial 2")
    canvas.drawRightString(A4[0] - 57, 31, str(doc.page))
    canvas.restoreState()


target = ROOT / "documentos/Informe_EP2_CorePulse_IA.pdf"
document = SimpleDocTemplate(str(target), pagesize=A4, leftMargin=57, rightMargin=57,
                             topMargin=48, bottomMargin=48, title="Agente CorePulse para mesa de ayuda TI",
                             author="Tomás Hoyt y Maximiliano Carrasco")
document.build(story, onFirstPage=footer, onLaterPages=footer)
print(target)
