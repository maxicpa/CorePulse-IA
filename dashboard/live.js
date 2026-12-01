"use strict";

const byId = id => document.getElementById(id);
const providerLabels = { mock: "Mock", groq: "Groq", ollama: "Ollama", fault_injected: "Inyección de prueba", custom: "Otro" };
const statusLabels = {
  open: "Sin cierre", ok: "Correcto", exception: "Excepción", tool_error: "Fallo de herramienta",
  validation_rejected: "Rechazo de validación", policy_blocked: "Bloqueo por validación"
};
const numbers = new Intl.NumberFormat("es-CL", { maximumFractionDigits: 1 });
const time = new Intl.DateTimeFormat("es-CL", { hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23" });
let traces = [];
let selected;
let lastPayload = "";
let source = "";
let discarded = 0;

function el(tag, text, css) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (css) node.className = css;
  return node;
}

function indicator(title, value, note) {
  const card = el("article", undefined, "kpi");
  card.append(el("span", title), el("strong", value), el("span", note));
  return card;
}

function traceStatus(trace) {
  return trace.root?.status || "open";
}

function render() {
  const provider = byId("provider").value;
  const outcome = byId("outcome").value;
  const rows = traces.filter(trace => (!provider || trace.root?.provider === provider) &&
    (!outcome || traceStatus(trace) === outcome));
  const closed = rows.filter(trace => trace.root);
  const errors = closed.filter(trace => trace.root.status !== "ok").length;
  const latencies = closed.map(trace => trace.root.duration_ms).sort((a, b) => a - b);
  const p95 = latencies[Math.ceil(latencies.length * .95) - 1];
  byId("live-kpis").replaceChildren(
    indicator("Turnos cerrados", closed.length, "en el filtro"),
    indicator("Turnos sin cierre", rows.length - closed.length, "recibieron etapas"),
    indicator("Frecuencia de errores", closed.length ? numbers.format(100 * errors / closed.length) + " %" : "—",
      errors + "/" + closed.length + " turnos cerrados"),
    indicator("Latencia p95", p95 === undefined ? "—" : numbers.format(p95) + " ms", "duración total del turno")
  );

  if (!rows.some(trace => trace.trace_id === selected)) selected = rows[0]?.trace_id;
  byId("live-note").textContent = (rows.length ? rows.length + " turnos. Selecciona uno para ver sus etapas." :
    "Todavía no hay turnos con estos filtros.") + (discarded ? " Líneas omitidas: " + discarded + "." : "");
  byId("live-rows").replaceChildren(...rows.map(trace => {
    const tr = el("tr");
    const start = trace.root?.started_at_utc || trace.spans[0]?.started_at_utc;
    const button = el("button", time.format(new Date(start)) + " · " + trace.trace_id.slice(0, 8), "turn-button mono");
    const current = trace.trace_id === selected;
    tr.setAttribute("aria-selected", String(current));
    button.setAttribute("aria-pressed", String(current));
    button.addEventListener("click", () => {
      selected = trace.trace_id;
      for (const item of byId("live-rows").querySelectorAll("tr")) {
        item.setAttribute("aria-selected", String(item === tr));
        item.querySelector("button").setAttribute("aria-pressed", String(item === tr));
      }
      showTrace(trace);
    });
    const idCell = el("td");
    idCell.append(button);
    const providerCell = el("td", providerLabels[trace.root?.provider] || "—");
    const statusCell = el("td");
    const status = traceStatus(trace);
    statusCell.append(el("span", statusLabels[status],
      "badge" + (status === "open" ? " pending" : status === "ok" ? "" : " problem")));
    tr.append(idCell, providerCell, statusCell, el("td", trace.root ? numbers.format(trace.root.duration_ms) : "—"));
    return tr;
  }));
  showTrace(rows.find(trace => trace.trace_id === selected));
}

function showTrace(trace) {
  byId("trace-id").textContent = trace?.trace_id || "";
  const root = trace?.root;
  byId("trace-summary").textContent = root
    ? [statusLabels[root.status], root.route, root.priority, numbers.format(root.duration_ms) + " ms",
      numbers.format(root.process_cpu_ms) + " ms CPU"].filter(Boolean).join(" · ")
    : trace ? "Etapas recibidas. El turno aún carece de un registro de cierre." : "Selecciona un turno.";
  const container = byId("spans");
  container.replaceChildren();
  if (!trace) return;
  const start = Date.parse(root?.started_at_utc || trace.spans[0]?.started_at_utc);
  const offset = span => Math.max(0, span.offset_ms ?? Date.parse(span.started_at_utc) - start);
  const extent = Math.max(1, root?.duration_ms || 0, ...trace.spans.map(span => offset(span) + span.duration_ms));
  for (const span of trace.spans) {
    const nested = trace.spans.some(parent => parent.span_id === span.parent_span_id);
    const failed = span.status !== "ok";
    const row = el("div", undefined, "span-row");
    const label = el("span", span.stage + (span.attempt ? " · " + span.attempt : ""),
      "mono" + (nested ? " nested" : "") + (failed ? " span-error" : ""));
    const band = el("span");
    const fill = el("span", undefined, "bar live-bar " + (failed ? "p95" : "p50"));
    fill.style.marginLeft = offset(span) / extent * 100 + "%";
    fill.style.width = span.duration_ms / extent * 100 + "%";
    band.append(fill);
    row.title = [statusLabels[span.status], span.error_count && span.error_count + " errores de validación"].filter(Boolean).join(" · ");
    row.append(label, band, el("span", numbers.format(span.duration_ms) + " ms", "bar-label"));
    container.append(row);
  }
}

function connection(text, css = "") {
  const notice = byId("connection");
  if (notice.textContent !== text) notice.textContent = text;
  notice.className = "badge live-connection " + css;
}

async function poll() {
  try {
    const response = await fetch("/api/live", { cache: "no-store", signal: AbortSignal.timeout(3000) });
    if (!response.ok) throw Error("Monitor desconectado");
    const payload = await response.text();
    if (payload !== lastPayload) {
      const snapshot = JSON.parse(payload);
      traces = snapshot.traces;
      discarded = snapshot.discarded_lines;
      source = snapshot.source;
      render();
      lastPayload = payload;
    }
    connection(source === "ready" ? "En vivo · cada 1 s" : "Esperando archivo de trazas",
      source === "ready" ? "" : "pending");
  } catch {
    connection("Sin conexión · datos anteriores", "problem");
  } finally {
    setTimeout(poll, 1000);
  }
}
const filters = document.querySelector(".filters");
filters.addEventListener("change", render);
filters.addEventListener("reset", () => setTimeout(render, 0));
render();
poll();
