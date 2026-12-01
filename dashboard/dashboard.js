"use strict";
const byId = id => document.getElementById(id);
const fmt = value => value === null || value === undefined ? "—" :
  new Intl.NumberFormat("es-CL", { maximumFractionDigits: 1 }).format(value);
const rates = (num, denom) => denom ? fmt(100 * num / denom) + " %" : "—";
const profiles = { baseline: "Base", slow: "Demora inyectada", provider_error: "Fallo de proveedor", invalid_output: "Salida inválida" };
const statuses = { ok: "Completado", validation_rejected: "Rechazo de validación", exception: "Excepción", tool_error: "Fallo de herramienta" };
const missesReference = row => Object.values(row.checks).some(ok => !ok);
const outcome = row => row.root.status === "ok" && missesReference(row) ? "quality_failure" : row.root.status;
let data;
let selected;
let filtered;
function element(name, text, className) {
  const node = document.createElement(name);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}
function options(id, values, first) {
  const select = byId(id);
  select.replaceChildren(new Option(first, ""));
  for (const [value, label] of values) select.append(new Option(label, value));
}
function percentile(values, probability) {
  if (!values.length) return null;
  const order = [...values].sort((a, b) => a - b);
  const mid = Math.floor(order.length / 2);
  if (probability === .5)
    return order.length % 2 ? order[mid] : (order[mid - 1] + order[mid]) / 2;
  return order[Math.ceil(order.length * probability) - 1];
}
function group(rows, key) {
  const groups = new Map();
  for (const row of rows) {
    const label = key(row);
    if (!groups.has(label)) groups.set(label, []);
    groups.get(label).push(row);
  }
  return groups;
}
function summary(rows) {
  const quality = rows.filter(row => Object.keys(row.checks).length);
  const correct = quality.filter(row => Object.values(row.checks).every(Boolean)).length;
  const errors = rows.filter(row => row.root.status !== "ok").length;
  const valid = quality.filter(row => row.signature !== null);
  let matching = 0;
  let pairs = 0;
  for (const comparable of group(valid, r => JSON.stringify([r.case, r.turn])).values()) {
    const counts = group(comparable, r => JSON.stringify(r.signature));
    const comb = n => n * (n - 1) / 2;
    pairs += comb(comparable.length);
    for (const equal of counts.values()) matching += comb(equal.length);
  }
  return { quality, correct, errors, valid, matching, pairs };
}
function setData(value) {
  if (!value || !Array.isArray(value.rows) || !value.rows.length ||
      !value.rows.every(row => row.root && Array.isArray(row.spans) && row.checks))
    throw Error("Formato de métricas inválido.");
  data = value;
  selected = null;
  options("case", [...group(data.rows, r => r.case)].map(([key, items]) => [key, items[0].label]), "Todos los escenarios");
  options("profile", Object.entries(profiles), "Todos los perfiles");
  options("outcome", [...Object.entries(statuses), ["quality_failure", "Desvío funcional"]], "Todos los resultados");
  byId("campaign").textContent = data.campaign;
  byId("context").textContent = data.framework + " · " + data.provider + " · " + data.repeats +
    " repeticiones por escenario · telemetría sintética";
  render();
}
function indicator(title, value, note, css) {
  const card = element("article", undefined, "kpi");
  card.append(element("span", title), element("strong", value, css), element("span", note));
  return card;
}
function bar(value, maximum, css, details) {
  const line = element("div", undefined, "bar-line");
  const fill = element("div", undefined, "bar " + css);
  fill.style.width = Math.min(100, Math.max(0, maximum ? value / maximum * 100 : 0)) + "%";
  line.append(fill, element("span", fmt(value), "bar-label"));
  line.title = details + " " + fmt(value) + " ms";
  return line;
}
function charts(id, fields) {
  const container = byId(id);
  container.replaceChildren();
  const groups = [...group(filtered, r => r.case).values()];
  const points = groups.map(rows => fields.map(([key, quantile]) =>
    percentile(rows.map(r => r.root[key]), quantile)));
  const max = Math.max(0, ...points.flat());
  groups.forEach((rows, i) => {
    const chartRow = element("div", undefined, "chart-row");
    const series = element("div", undefined, "series");
    fields.forEach(([, quantile, css], j) => series.append(bar(points[i][j], max, css, "p" + quantile * 100)));
    chartRow.append(element("div", rows[0].label, "chart-name"), series);
    container.append(chartRow);
  });
  if (!groups.length) container.append(element("p", "No hay turnos con estos filtros."));
}
function render() {
  filtered = data.rows.filter(r => (!byId("case").value || r.case === byId("case").value) &&
    (!byId("profile").value || r.profile === byId("profile").value) &&
    (!byId("outcome").value || outcome(r) === byId("outcome").value));
  const s = summary(filtered);
  const injected = filtered.filter(r => r.fault_detected === true).length;
  const latencies = filtered.map(r => r.root.duration_ms);
  const cpuTimes = filtered.map(r => r.root.process_cpu_ms);
  byId("kpis").replaceChildren(
    indicator("Turnos", fmt(filtered.length), "en el filtro"),
    indicator("Precisión", rates(s.correct, s.quality.length), s.correct + "/" + s.quality.length + " con referencia", "quality"),
    indicator("Consistencia", rates(s.matching, s.pairs), fmt(s.matching) + "/" + fmt(s.pairs) + " pares válidos", "quality"),
    indicator("Errores de ejecución", rates(s.errors, filtered.length),
      s.errors + "/" + filtered.length + " turnos" + (injected ? " · " + injected + " inyectados" : ""), "failure"),
    indicator("Latencia p95", fmt(percentile(latencies, .95)) + (latencies.length ? " ms" : ""), "p50 " + fmt(percentile(latencies, .5)) + " ms"),
    indicator("CPU p50", fmt(percentile(cpuTimes, .5)) + (cpuTimes.length ? " ms" : ""), fmt(cpuTimes.reduce((a, b) => a + b, 0)) + " ms CPU acumulados")
  );
  charts("latency", [["duration_ms", .5, "p50"], ["duration_ms", .95, "p95"]]);
  charts("cpu", [["process_cpu_ms", .5, "cpu"]]);
  if (!filtered.some(r => r.root.trace_id === selected)) selected = filtered[0]?.root.trace_id;
  renderRows();
  renderTrace();
}
function renderRows() {
  byId("run-count").textContent = filtered.length + " turnos. Selecciona un escenario de la tabla.";
  byId("rows").replaceChildren(...filtered.map(row => {
    const tr = element("tr");
    tr.setAttribute("aria-selected", String(row.root.trace_id === selected));
    const name = element("button", row.label, "turn-button");
    name.type = "button";
    name.setAttribute("aria-pressed", String(row.root.trace_id === selected));
    name.addEventListener("click", () => {
      selected = row.root.trace_id;
      for (const item of byId("rows").querySelectorAll("tr")) {
        const isCurrent = item === tr;
        item.setAttribute("aria-selected", String(isCurrent));
        item.querySelector("button").setAttribute("aria-pressed", String(isCurrent));
      }
      renderTrace();
    });
    const nameCell = element("td");
    nameCell.append(name);
    const statusCell = element("td");
    const state = outcome(row);
    statusCell.append(element("span", state === "quality_failure" ? "Desvío funcional" : statuses[state] || state,
      state === "ok" ? "badge" : state === "quality_failure" ? "badge pending" : "badge problem"));
    tr.append(nameCell, element("td", row.repeat + "/" + row.turn), statusCell,
      element("td", fmt(row.root.duration_ms)));
    return tr;
  }));
}
function renderTrace() {
  const run = filtered.find(r => r.root.trace_id === selected);
  byId("trace-id").textContent = run?.root.trace_id || "";
  byId("trace-summary").textContent = run
    ? [statuses[run.root.status], run.root.route, run.root.priority, fmt(run.root.duration_ms) + " ms",
       fmt(run.root.process_cpu_ms) + " ms CPU"].filter(Boolean).join(" · ")
    : "No hay una traza seleccionada.";
  byId("checks").replaceChildren();
  byId("spans").replaceChildren();
  if (!run) return;
  for (const [name, ok] of Object.entries(run.checks)) {
    byId("checks").append(element("span", name + (ok ? " ✓" : " ✕"), ok ? "badge" : "badge problem"));
  }
  if (run.expected_stage)
    byId("checks").append(element("span", run.fault_detected ? "Fallo esperado detectado" : "Fallo esperado sin comprobar",
      run.fault_detected ? "badge" : "badge problem"));
  const steps = run.spans;
  const start = Date.parse(run.root.started_at_utc);
  for (const step of steps) {
    const nested = step.parent_span_id !== run.root.span_id;
    const failed = step.status !== "ok";
    const row = element("div", undefined, "span-row");
    const label = element("span", step.stage + (step.attempt ? " · " + step.attempt : ""),
      ["mono", nested ? "nested" : "", failed ? "span-error" : ""].join(" "));
    const band = element("div");
    const fill = element("div", undefined, "bar " + (failed ? "p95" : "p50"));
    const total = run.root.duration_ms || 1;
    const elapsed = step.offset_ms === undefined ? Date.parse(step.started_at_utc) - start :
      step.offset_ms - run.root.offset_ms;
    const offset = Math.min(100, Math.max(0, elapsed / total * 100));
    fill.style.marginLeft = offset + "%";
    fill.style.width = Math.min(100 - offset, Math.max(0, step.duration_ms / total * 100)) + "%";
    band.append(fill);
    row.title = [step.status, fmt(step.duration_ms) + " ms", fmt(step.process_cpu_ms) + " ms CPU",
      step.error_count ? step.error_count + " errores del validador" : ""].filter(Boolean).join(" · ");
    row.append(label, band, element("span", fmt(step.duration_ms) + " ms", "bar-label"));
    byId("spans").append(row);
  }
}
let importedCampaign;
function loadCampaign() {
  const campaigns = { before: window.COREPULSE_BEFORE, after: window.COREPULSE_DATA, imported: importedCampaign };
  const filters = ["case", "profile", "outcome"].map(id => [id, byId(id).value]);
  setData(campaigns[byId("dataset").value]);
  for (const [id, value] of filters) {
    if ([...byId(id).options].some(option => option.value === value)) byId(id).value = value;
  }
  byId("file-status").textContent = "";
  render();
}
byId("dataset").addEventListener("change", loadCampaign);
byId("file").addEventListener("change", async event => {
  const file = event.target.files[0];
  if (!file) return;
  try {
    if (file.size > 30_000_000) throw Error("El archivo excede 30 MB.");
    const imported = JSON.parse(await file.text());
    setData(imported);
    const selector = byId("dataset");
    selector.querySelector('option[value="imported"]')?.remove();
    selector.add(new Option(file.name, "imported"));
    selector.value = "imported";
    importedCampaign = imported;
    byId("file-status").textContent = "Métricas cargadas.";
  } catch (error) {
    byId("file-status").textContent = "El archivo no contiene una campaña válida.";
  }
  event.target.value = "";
});
document.querySelector(".filters").addEventListener("change", () => data && render());
document.querySelector(".filters").addEventListener("reset", event => {
  event.preventDefault();
  for (const id of ["case", "profile", "outcome"]) byId(id).value = "";
  if (data) render();
});
if (window.COREPULSE_DATA) setData(window.COREPULSE_DATA);
else byId("file-status").textContent = "Carga un archivo metrics.json.";
if (location.protocol === "http:") {
  byId("live-link").href = "/";
  byId("live-link").hidden = false;
}
