"use strict";
const $ = (s) => document.querySelector(s);
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids.filter((k) => k != null)); return e; };
const num = (n) => Number(n).toLocaleString("en-CA");
const LABEL = { claim: "Claim", lease: "Lease", exploration_licence: "Exploration licence", permit: "Permit", patent: "Patent (private title)", licence_of_occupation: "Licence of occupation", other: "Other",
  mineral: "Hard-rock mineral", placer: "Placer (loose gravel)", coal: "Coal", potash: "Potash", quarry: "Quarry", surface: "Surface", unknown: "Not published",
  active: "Active", pending: "Application pending", on_hold: "On hold", converted: "Converted", ended: "Ended" };
const label = (v) => LABEL[v] || v;
const iso = (d) => new Date(d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);

// Darker blue = sooner.
const DUE = [["past", "Date has passed", "#f47230"], ["d90", "Due within 90 days", "#0e3d7e"], ["y1", "91 days to 1 year", "#257de0"], ["later", "More than 1 year", "#84b9f3"], ["none", "No date published", "#8a8a8a"]];
function dueGroup(date) {
  if (!date) return "none";
  const days = (new Date(date) - new Date(iso(new Date()))) / 864e5;
  return days < 0 ? "past" : days <= 90 ? "d90" : days <= 365 ? "y1" : "later";
}

async function api(path, body) {
  let r;
  try {
    r = await fetch(path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {});
  } catch { throw new Error("Couldn't reach the server. If this page has been open a while, reload it to sign in again."); }
  if (!(r.headers.get("content-type") || "").includes("json")) throw new Error(r.ok || r.status === 401 ? "Your sign-in expired. Reload the page." : `The server returned an error (${r.status}). Try again.`);
  const data = await r.json();
  if (!r.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Check the filter values: one of them isn't valid.");
  return data;
}

function grid(columns, rows) {
  const body = rows.map((r) => el("tr", {}, ...r.map((v) => el("td", { className: v === null ? "null" : typeof v === "number" ? "num" : "", title: v === null ? "" : String(v), textContent: v === null ? "empty" : typeof v === "boolean" ? String(v) : v }))));
  return el("table", {}, el("thead", {}, el("tr", {}, ...columns.map((c) => el("th", { scope: "col" }, c.name, c.type ? el("small", { textContent: c.type }) : null)))), el("tbody", {}, ...body));
}

/* ---------- Explorer ---------- */
const form = $("#filters");
const DEFAULT_STATUS = ["active", "unknown"];
let map, mapReady = false, claims = [], places = {}, request = 0;

function checks(id, items) {
  $("#" + id).replaceChildren(...items.map((o) => el("label", { title: o.title || "" }, el("input", { type: "checkbox", name: id, value: o.value, defaultChecked: id === "status" && DEFAULT_STATUS.includes(o.value), disabled: !o.count }), o.text, el("span", { className: "n", textContent: o.count ? num(o.count) : "no data" }))));
}

function readFilters() {
  const f = {}, d = new FormData(form);
  for (const k of ["jurisdiction", "status", "type", "mineral"]) f[k] = d.getAll(k);
  for (const k of ["due_from", "due_to", "holder"]) if (d.get(k)) f[k] = d.get(k);
  for (const k of ["held_min", "held_max", "area_min", "area_max"]) if (d.get(k)) f[k] = Number(d.get(k));
  return f;
}

async function showSample() {
  const mine = ++request;
  $("#go").disabled = true; $("#summary").className = ""; $("#summary").textContent = "Picking a random sample…";
  try {
    const r = await api("api/sample", readFilters());
    if (mine !== request) return;
    claims = r.claims;
    const noShape = claims.filter((c) => c.lon === null).length;
    let text = r.total === 0 ? "No claims match. Try fewer filters." : r.total > claims.length ? `Showing ${num(claims.length)} picked at random from ${num(r.total)} matches.` : `Showing all ${num(r.total)} matches.`;
    if (r.skipped_no_date) text += ` Another ${num(r.skipped_no_date)} were left out because the registry gives no date for them.`;
    if (noShape) text += ` ${noShape} have no shape, so they appear only in the list.`;
    $("#summary").textContent = text;
    drawMap(true); drawList();
  } catch (e) {
    if (mine === request) { $("#summary").className = "error"; $("#summary").textContent = e.message; }
  } finally { if (mine === request) $("#go").disabled = false; }
}

function drawMap(fit) {
  if (!mapReady) return;
  const on = claims.map((c, i) => [c, i]).filter(([c]) => c.lon !== null);
  const feature = (geometry, c, i) => ({ type: "Feature", geometry, properties: { i, due: dueGroup(c.due_date) } });
  map.getSource("points").setData({ type: "FeatureCollection", features: on.map(([c, i]) => feature({ type: "Point", coordinates: [c.lon, c.lat] }, c, i)) });
  map.getSource("shapes").setData({ type: "FeatureCollection", features: on.filter(([c]) => c.shape).map(([c, i]) => feature(c.shape, c, i)) });
  document.querySelectorAll(".maplibregl-popup").forEach((p) => p.remove());
  if (fit && on.length) {
    const b = new maplibregl.LngLatBounds();
    on.forEach(([c]) => b.extend([c.lon, c.lat]));
    map.fitBounds(b, { padding: 50, maxZoom: 11, duration: 600 });
  }
}

const years = (d) => (d ? ((Date.now() - new Date(d)) / 31557600000).toFixed(1) : null);
function details(c) {
  const rows = [["Place", places[c.jurisdiction]], ["Type", `${label(c.type)}, ${label(c.mineral).toLowerCase()}`], ["Status", label(c.status) + (c.status_original ? ` (registry: ${c.status_original})` : "")],
    ["Owner", c.holders || "Not published"], ["Issued", c.issue_date ? `${c.issue_date} (${years(c.issue_date)} years)` : "Not published"], ["Due", c.due_date || "Not published"], ["Area", c.area_ha === null ? "Unknown" : `${num(c.area_ha)} ha`]];
  return el("div", { className: "popup" }, el("strong", { textContent: c.official_id + (c.name ? ` · ${c.name}` : "") }), el("dl", {}, ...rows.flatMap(([k, v]) => [el("dt", { textContent: k }), el("dd", { textContent: v })])));
}

function drawList() {
  const cols = ["Place", "ID", "Name", "Type", "Mineral", "Status", "Issued", "Years", "Due", "Area (ha)", "Owner"].map((name) => ({ name }));
  $("#list").replaceChildren(grid(cols, claims.map((c) => [places[c.jurisdiction], c.official_id, c.name, label(c.type), label(c.mineral), label(c.status), c.issue_date, c.issue_date ? Number(years(c.issue_date)) : null, c.due_date, c.area_ha, c.holders])));
}

function startMap() {
  if (!window.maplibregl) { $("#map").textContent = "The map library didn't load. The list still works."; return; }
  map = new maplibregl.Map({ container: "map", style: "https://tiles.openfreemap.org/styles/positron", center: [-96, 60], zoom: 2.6 });
  map.addControl(new maplibregl.NavigationControl({ showCompass: false }));
  map.addControl(new maplibregl.ScaleControl());
  map.on("load", () => {
    const empty = { type: "FeatureCollection", features: [] };
    const color = ["match", ["get", "due"], ...DUE.flatMap(([k, , c]) => [k, c]), "#8a8a8a"];
    map.addSource("shapes", { type: "geojson", data: empty });
    map.addSource("points", { type: "geojson", data: empty });
    map.addLayer({ id: "shape-fill", type: "fill", source: "shapes", paint: { "fill-color": color, "fill-opacity": 0.35 } });
    map.addLayer({ id: "shape-line", type: "line", source: "shapes", paint: { "line-color": color, "line-width": 1.5 } });
    map.addLayer({ id: "points", type: "circle", source: "points", paint: { "circle-radius": 5, "circle-color": color, "circle-stroke-color": "#fff", "circle-stroke-width": 1, "circle-opacity": ["interpolate", ["linear"], ["zoom"], 10, 1, 13, 0], "circle-stroke-opacity": ["interpolate", ["linear"], ["zoom"], 10, 1, 13, 0] } });
    const hits = (e) => map.queryRenderedFeatures([[e.point.x - 5, e.point.y - 5], [e.point.x + 5, e.point.y + 5]], { layers: ["points", "shape-fill"] });
    const tip = new maplibregl.Popup({ closeButton: false, closeOnClick: false, className: "tip", offset: 8 });
    map.on("mousemove", (e) => {
      const f = hits(e)[0], c = f && claims[f.properties.i];
      map.getCanvas().style.cursor = c ? "pointer" : "";
      if (c) tip.setLngLat(e.lngLat).setText(`${c.official_id} · ${places[c.jurisdiction]} · due ${c.due_date || "not published"}`).addTo(map); else tip.remove();
    });
    map.on("mouseout", () => tip.remove());
    map.on("click", (e) => { const f = hits(e)[0]; if (f && claims[f.properties.i]) { tip.remove(); new maplibregl.Popup({ maxWidth: "340px" }).setLngLat(e.lngLat).setDOMContent(details(claims[f.properties.i])).addTo(map); } });
    mapReady = true; drawMap(true);
  });
}

form.addEventListener("submit", (e) => { e.preventDefault(); showSample(); });
form.addEventListener("reset", () => setTimeout(showSample));
document.querySelectorAll("[data-days]").forEach((b) => b.addEventListener("click", () => {
  const days = b.dataset.days, end = new Date();
  end.setDate(end.getDate() + Number(days));
  form.due_from.value = days ? iso(new Date()) : ""; form.due_to.value = days ? iso(end) : "";
  showSample();
}));
document.querySelectorAll("[data-view]").forEach((b) => b.addEventListener("click", () => {
  const list = b.dataset.view === "list";
  $("#list").hidden = !list; $("#map").hidden = list; $("#legend").hidden = list;
  document.querySelectorAll("[data-view]").forEach((x) => { x.classList.toggle("on", x === b); x.setAttribute("aria-pressed", x === b); });
  if (!list && map) { map.resize(); }
}));
$("#legend").replaceChildren(...DUE.map(([, text, c]) => { const i = el("i"); i.style.background = c; return el("div", {}, i, text); }));

/* ---------- Database ---------- */
let allTables, current;
const size = (b) => (b >= 1e9 ? (b / 1e9).toFixed(1) + " GB" : b >= 1e6 ? Math.round(b / 1e6) + " MB" : Math.max(1, Math.round(b / 1e3)) + " kB");
const busy = (t) => { $("#dbinfo").className = ""; $("#dbinfo").textContent = t; };
const failed = (e) => { $("#dbinfo").className = "error"; $("#dbinfo").textContent = e.message; };

async function loadTables() {
  if (allTables) return;
  try { allTables = await api("api/tables"); drawTables(); } catch (e) { $("#tables").textContent = e.message; }
}
function drawTables() {
  const q = $("#find").value.toLowerCase(), found = allTables.tables.filter((t) => t.name.includes(q));
  const section = (schema, title) => {
    const rows = found.filter((t) => t.schema === schema);
    return rows.length ? [el("h3", { textContent: title }), ...rows.map((t) => {
      const b = el("button", { type: "button", title: `${t.schema}.${t.name} (${t.kind}, ${size(t.bytes)})`, className: current && current.schema === t.schema && current.name === t.name ? "on" : "" }, el("span", { textContent: t.name }), el("small", { textContent: t.rows === null ? t.kind : "~" + num(t.rows) }));
      b.addEventListener("click", () => { current = { ...t, offset: 0 }; drawTables(); showTable(); });
      return b;
    })] : [];
  };
  $("#tables").replaceChildren(el("p", { className: "hint", textContent: `Whole database: ${size(allTables.database_bytes)}. Row counts are estimates.` }), ...section("core", "core: common tables"), ...section("src", "src: as published by each registry"));
}
let dbRequest = 0;
async function showTable() {
  const mine = ++dbRequest, t = current;
  busy(`Loading ${t.schema}.${t.name}…`);
  try {
    const r = await api(`api/tables/${t.schema}/${t.name}?offset=${t.offset}`);
    if (mine !== dbRequest) return;
    busy(`${t.schema}.${t.name}: ${r.rows.length ? `rows ${num(t.offset + 1)} to ${num(t.offset + r.rows.length)}` : "no rows"}${t.rows === null ? "" : ` of about ${num(t.rows)}`}, ${r.columns.length} columns`);
    $("#dbrows").replaceChildren(grid(r.columns, r.rows)); $("#dbrows").scrollTop = 0;
    $("#dbpager").hidden = false; $("#prev").disabled = !t.offset; $("#next").disabled = r.rows.length < r.limit;
  } catch (e) { if (mine === dbRequest) failed(e); }
}
$("#prev").addEventListener("click", () => { current.offset -= 50; showTable(); });
$("#next").addEventListener("click", () => { current.offset += 50; showTable(); });
$("#find").addEventListener("input", () => allTables && drawTables());
$("#sqlform").addEventListener("submit", async (e) => {
  e.preventDefault();
  const mine = ++dbRequest, start = Date.now();
  busy("Running…"); $("#dbpager").hidden = true; current = null; if (allTables) drawTables();
  try {
    const r = await api("api/sql", { query: $("#sql").value });
    if (mine !== dbRequest) return;
    busy(`${r.more ? "First " : ""}${num(r.rows.length)} row${r.rows.length === 1 ? "" : "s"} in ${((Date.now() - start) / 1000).toFixed(1)} s`);
    $("#dbrows").replaceChildren(grid(r.columns, r.rows));
  } catch (err) { if (mine === dbRequest) { failed(err); $("#dbrows").replaceChildren(); } }
});
$("#sql").addEventListener("keydown", (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); $("#sqlform").requestSubmit(); } });

/* ---------- Tabs ---------- */
function route() {
  const tab = location.hash === "#database" ? "database" : "explorer";
  $("#explorer").hidden = tab !== "explorer"; $("#database").hidden = tab !== "database";
  document.querySelectorAll("[data-tab]").forEach((a) => { a.classList.toggle("on", a.dataset.tab === tab); a.toggleAttribute("aria-current", a.dataset.tab === tab); });
  if (tab === "database") loadTables(); else if (map) map.resize();
}
addEventListener("hashchange", route);

route(); startMap();
api("api/options").then((o) => {
  places = Object.fromEntries(o.jurisdictions.map((j) => [j.code, j.name]));
  checks("jurisdiction", o.jurisdictions.map((j) => ({ value: j.code, text: j.name, count: j.count, title: j.note || "" })));
  for (const k of ["status", "type", "mineral"]) checks(k, o[k].map((x) => ({ value: x.value, text: label(x.value), count: x.count })));
  showSample();
}).catch((e) => { $("#summary").className = "error"; $("#summary").textContent = e.message; });
