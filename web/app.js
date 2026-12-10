const API = "";
let currentUser = null;
let currentView = "resumen";

const $ = (id) => document.getElementById(id);

function esc(val) {
  return String(val ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function showToast(msg, isError = false) {
  const el = document.createElement("div");
  el.className = "toast";
  el.style.borderLeft = `4px solid ${isError ? "var(--danger)" : "var(--success)"}`;
  el.textContent = msg;
  $("toast-container").appendChild(el);
  setTimeout(() => el.remove(), 3600);
}

async function apiFetch(path, options = {}) {
  const res = await fetch(`${API}${path}`, {
    cache: "no-store",
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `Error HTTP ${res.status}`);
  return data;
}

function downloadCsv(filename, headers, rows) {
  const escapeCell = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
  const csv = [headers.map(escapeCell).join(","), ...rows.map((r) => r.map(escapeCell).join(","))].join("\r\n");
  const blob = new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
  showToast(`📥 Exportado: ${filename}`);
}

function openPrintableDoc(title, bodyHtml) {
  const w = window.open("", "_blank", "width=760,height=640");
  if (!w) { showToast("Permite ventanas emergentes para imprimir el PDF.", true); return; }
  w.document.write(`<!DOCTYPE html><html lang="es"><head><meta charset="UTF-8"><title>${esc(title)}</title>
  <style>body{font-family:Arial,sans-serif;padding:32px;color:#0f172a}
  .hdr{border-bottom:3px solid #0284c7;padding-bottom:12px;margin-bottom:20px;display:flex;justify-content:space-between}
  .box{background:#f8fafc;border:1px solid #cbd5e1;border-radius:10px;padding:16px;margin-bottom:16px}
  h1{margin:0;color:#0284c7;font-size:22px} small{color:#475569}
  @media print{.no-print{display:none}}</style></head><body>
  <div class="hdr"><div><h1>🦷 OdontoCloud</h1><small>Clínica Dental • Comprobante Digital</small></div>
  <div style="text-align:right"><strong>${esc(title)}</strong><br/><small>${new Date().toLocaleDateString("es-MX")}</small></div></div>
  ${bodyHtml}
  <button class="no-print" onclick="window.print()" style="padding:10px 18px;background:#0284c7;color:#fff;border:none;border-radius:8px;cursor:pointer">🖨️ Imprimir / Guardar PDF</button>
  </body></html>`);
  w.document.close();
}

async function checkHealth() {
  try {
    const h = await apiFetch("/health");
    const pill = $("api-status-pill");
    const label = h.engine === "postgresql" ? "Neon PostgreSQL en línea" : `En línea (${h.engine.toUpperCase()})`;
    pill.textContent = `● ${label}`;
    pill.className = "pill pill-ok";
    $("page-subtitle").textContent = `Panel de Control Odontológico • ${label}`;
  } catch {
    const pill = $("api-status-pill");
    pill.textContent = "● Servidor despertando / sin conexión";
    pill.className = "pill pill-warn";
  }
}

// Auth UI
$("tab-login").onclick = () => {
  $("tab-login").classList.add("active");
  $("tab-register").classList.remove("active");
  $("login-form").classList.remove("hidden");
  $("register-form").classList.add("hidden");
};
$("tab-register").onclick = () => {
  $("tab-register").classList.add("active");
  $("tab-login").classList.remove("active");
  $("register-form").classList.remove("hidden");
  $("login-form").classList.add("hidden");
};

document.querySelectorAll("[data-demo-user]").forEach((btn) => {
  btn.onclick = () => {
    $("login-user").value = btn.dataset.demoUser;
    $("login-pass").value = btn.dataset.demoPass;
  };
});

$("login-form").onsubmit = async (e) => {
  e.preventDefault();
  try {
    const res = await apiFetch("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({
        usuario: $("login-user").value.trim(),
        password: $("login-pass").value.trim(),
      }),
    });
    currentUser = res.usuario;
    enterApp();
  } catch (err) {
    showToast(err.message, true);
  }
};

$("register-form").onsubmit = async (e) => {
  e.preventDefault();
  try {
    await apiFetch("/api/auth/registro-paciente", {
      method: "POST",
      body: JSON.stringify({
        nombre: $("reg-nombre").value.trim(),
        edad: Number($("reg-edad").value),
        alergias: $("reg-alergias").value.trim() || "Ninguna",
        usuario: $("reg-user").value.trim(),
        password: $("reg-pass").value.trim(),
      }),
    });
    showToast("Cuenta creada. Ahora puedes iniciar sesión.");
    $("tab-login").click();
  } catch (err) {
    showToast(err.message, true);
  }
};

$("btn-theme").onclick = () => {
  const html = document.documentElement;
  html.dataset.theme = html.dataset.theme === "dark" ? "light" : "dark";
};

$("btn-logout").onclick = () => {
  currentUser = null;
  $("app-shell").classList.add("hidden");
  $("auth-view").classList.remove("hidden");
};

$("btn-refresh").onclick = () => renderView(currentView);

function enterApp() {
  $("auth-view").classList.add("hidden");
  $("app-shell").classList.remove("hidden");
  $("user-name").textContent = currentUser.nombre;
  $("user-role").textContent = currentUser.rol === "dentista" ? "Odontólogo / Admin" : "Paciente";

  const items =
    currentUser.rol === "dentista"
      ? [
          ["resumen", "▪  Resumen"],
          ["citas", "▸  Agenda de Citas"],
          ["pacientes", "▸  Expedientes"],
          ["inventario", "▸  Inventario"],
          ["pagos", "▸  Pagos y Finanzas"],
          ["precios", "▸  Precios Estimados"],
          ["bi_reportes", "▸  BI y Reportes"],
          ["equipo", "▸  Equipo Médico"],
        ]
      : [
          ["mi_portal", "▪  Mi Portal"],
          ["mis_pagos", "▸  Mis Pagos"],
          ["precios", "▸  Precios Estimados"],
          ["agendar_paciente", "+  Agendar Cita"],
        ];

  const menu = $("nav-menu");
  menu.innerHTML = "";
  items.forEach(([id, label]) => {
    const b = document.createElement("button");
    b.className = "nav-item";
    b.dataset.view = id;
    b.textContent = label;
    b.onclick = () => renderView(id);
    menu.appendChild(b);
  });

  renderView(items[0][0]);
}

window.navegarA = (view) => renderView(view);

async function renderView(view) {
  currentView = view;
  document.querySelectorAll(".nav-item").forEach((b) => {
    b.classList.toggle("active", b.dataset.view === view);
  });
  const container = $("view-content");
  container.innerHTML = `<div class="card">⏳ Sincronizando datos desde la nube...</div>`;

  try {
    if (view === "resumen") await viewResumen(container);
    else if (view === "citas") await viewCitas(container);
    else if (view === "pacientes") await viewPacientes(container);
    else if (view === "inventario") await viewInventario(container);
    else if (view === "pagos") await viewPagos(container);
    else if (view === "precios") await viewPrecios(container);
    else if (view === "bi_reportes") await viewBI(container);
    else if (view === "equipo") await viewEquipo(container);
    else if (view === "mi_portal") await viewMiPortal(container);
    else if (view === "mis_pagos") await viewMisPagos(container);
    else if (view === "agendar_paciente") await viewAgendarPaciente(container);
  } catch (err) {
    container.innerHTML = `<div class="card">⚠️ Error: ${esc(err.message)}</div>`;
  }
}

function kpiCardHtml(label, value, sub, color, targetView) {
  return `
    <div class="card kpi-card" onclick="${targetView ? `navegarA('${targetView}')` : ""}">
      <div class="kpi-strip" style="background:${color}"></div>
      <small>${esc(label)}</small>
      <div class="kpi-value" style="color:${color}">${esc(value)}</div>
      <div class="kpi-sub">${esc(sub)}</div>
    </div>`;
}

// ==============================================================================
// DOCTOR: RESUMEN (Igual a Desktop ResumenView)
// ==============================================================================
async function viewResumen(el) {
  $("page-title").textContent = `¡Bienvenido, ${currentUser.nombre}!`;
  const [pacs, citas, alertas, fin] = await Promise.all([
    apiFetch("/api/pacientes"),
    apiFetch("/api/citas"),
    apiFetch("/api/inventario/alertas"),
    apiFetch("/api/pagos/resumen"),
  ]);
  const pendientes = citas.citas.filter((c) => c.estado === "Pendiente").length;
  const totalAlertas = (alertas.alertas || []).length;

  el.innerHTML = `
    <div class="kpi-grid">
      ${kpiCardHtml("PACIENTES", pacs.pacientes.length, "Expedientes activos", "#0284c7", "pacientes")}
      ${kpiCardHtml("CITAS PENDIENTES", pendientes, `${citas.citas.length} registradas en total`, "#0d9488", "citas")}
      ${kpiCardHtml("RECAUDADO", `$${Number(fin.total_recaudado).toLocaleString("en-US", { maximumFractionDigits: 0 })}`, `Pendiente: $${Number(fin.total_pendiente).toLocaleString("en-US", { maximumFractionDigits: 0 })}`, "#10b981", "pagos")}
      ${kpiCardHtml("STOCK CRÍTICO (<=15)", totalAlertas, "Clic para revisar insumos", totalAlertas ? "#ef4444" : "#10b981", "inventario")}
    </div>

    <div class="quick-grid">
      <button class="quick-btn" style="background:#00A878" onclick="navegarA('pacientes')">
        <strong>Expedientes de Pacientes</strong>
        <span>Consultar diagnósticos y recetas</span>
      </button>
      <button class="quick-btn" style="background:#F59E0B" onclick="navegarA('inventario')">
        <strong>Control de Inventario</strong>
        <span>Altas, ajustes y stock bajo</span>
      </button>
      <button class="quick-btn" style="background:#475569" onclick="navegarA('equipo')">
        <strong>Equipo Médico</strong>
        <span>Gestionar odontólogos activos</span>
      </button>
    </div>

    <div class="card">
      <div class="toolbar" style="margin-bottom:12px">
        <h3>Últimas Citas en Agenda</h3>
        <button class="btn btn-ghost btn-sm" style="color:#38bdf8;border-color:transparent" onclick="navegarA('citas')">Ver Agenda Completa →</button>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Fecha</th><th>Hora</th><th>Paciente</th><th>Odontólogo</th><th>Motivo / Procedimiento</th><th>Estado</th></tr></thead>
          <tbody>
            ${citas.citas.slice(0, 12).map((c) => `
              <tr>
                <td>${esc(c.fecha)}</td><td>${esc(c.hora)}</td><td><strong>${esc(c.paciente)}</strong></td>
                <td>${esc(c.doctor)}</td><td>${esc(c.motivo)}</td>
                <td><span class="pill ${c.estado === "Completada" ? "pill-ok" : "pill-warn"}">${esc(c.estado)}</span></td>
              </tr>`).join("")}
          </tbody>
        </table>
      </div>
    </div>`;
}

// ==============================================================================
// DOCTOR: AGENDA DE CITAS (Con filtros y CSV como Desktop)
// ==============================================================================
async function viewCitas(el) {
  $("page-title").textContent = "Agenda de Citas";
  const [citasRes, docsRes, pacsRes] = await Promise.all([
    apiFetch("/api/citas"),
    apiFetch("/api/auth/doctores"),
    apiFetch("/api/pacientes"),
  ]);
  const citas = citasRes.citas || [];
  el.innerHTML = `
    <div class="card">
      <div class="toolbar" style="margin-bottom:12px">
        <h3>➕ Agendar Nueva Cita</h3>
        <button id="btn-export-citas" class="btn btn-secondary btn-sm" type="button">↓ Exportar CSV</button>
      </div>
      <form id="form-cita" class="inline-form">
        <label>Paciente<select id="c-pac">${pacsRes.pacientes.map((p) => `<option>${esc(p.nombre)}</option>`).join("")}</select></label>
        <label>Doctor<select id="c-doc">${docsRes.doctores.map((d) => `<option>${esc(d)}</option>`).join("")}</select></label>
        <label>Fecha (DD/MM/YYYY)<input id="c-fec" value="20/12/2026" required /></label>
        <label>Hora (HH:MM)<input id="c-hor" value="11:00" required /></label>
        <label>Motivo<input id="c-mot" value="Limpieza dental (Profilaxis)" required /></label>
        <button class="btn btn-primary" type="submit">Guardar</button>
      </form>
    </div>
    <div class="card">
      <div class="toolbar" style="margin-bottom:12px">
        <div style="display:flex;gap:8px;flex-wrap:wrap;flex:1">
          <input id="cit-search" placeholder="🔍 Buscar paciente o motivo..." style="max-width:240px" />
          <select id="cit-doc-fil" style="max-width:180px">
            <option value="Todos">Todos los doctores</option>
            ${docsRes.doctores.map((d) => `<option>${esc(d)}</option>`).join("")}
          </select>
          <select id="cit-est-fil" style="max-width:160px">
            <option value="Todos">Todos los estados</option>
            <option value="Pendiente">Pendiente</option>
            <option value="Completada">Completada</option>
          </select>
        </div>
        <span id="cit-count" class="pill pill-muted">${citas.length} citas</span>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Fecha</th><th>Hora</th><th>Paciente</th><th>Doctor</th><th>Motivo</th><th>Estado</th><th>Acciones</th></tr></thead>
          <tbody id="cit-tbody"></tbody>
        </table>
      </div>
    </div>`;

  const pintar = () => {
    const q = $("cit-search").value.trim().toLowerCase();
    const doc = $("cit-doc-fil").value;
    const est = $("cit-est-fil").value;
    const fil = citas.filter((c) =>
      (doc === "Todos" || c.doctor === doc) &&
      (est === "Todos" || c.estado === est) &&
      (!q || c.paciente.toLowerCase().includes(q) || c.motivo.toLowerCase().includes(q))
    );
    $("cit-count").textContent = `${fil.length} citas`;
    $("cit-tbody").innerHTML = fil.map((c) => `
      <tr>
        <td>${esc(c.fecha)}</td><td>${esc(c.hora)}</td><td><strong>${esc(c.paciente)}</strong></td>
        <td>${esc(c.doctor)}</td><td>${esc(c.motivo)}</td>
        <td><span class="pill ${c.estado === "Completada" ? "pill-ok" : "pill-warn"}">${esc(c.estado)}</span></td>
        <td>
          ${c.estado === "Pendiente" ? `<button class="btn btn-success btn-sm" onclick="completarCita(${c.id})">✓</button>` : ""}
          <button class="btn btn-danger btn-sm" onclick="eliminarCita(${c.id})">✕</button>
        </td>
      </tr>`).join("");
  };
  $("cit-search").oninput = pintar;
  $("cit-doc-fil").onchange = pintar;
  $("cit-est-fil").onchange = pintar;
  pintar();

  $("btn-export-citas").onclick = () => downloadCsv(
    "agenda_citas.csv",
    ["ID", "Fecha", "Hora", "Paciente", "Odontólogo", "Motivo", "Estado"],
    citas.map((c) => [c.id, c.fecha, c.hora, c.paciente, c.doctor, c.motivo, c.estado])
  );

  $("form-cita").onsubmit = async (e) => {
    e.preventDefault();
    try {
      await apiFetch("/api/citas", {
        method: "POST",
        body: JSON.stringify({
          nombre_paciente: $("c-pac").value,
          doctor: $("c-doc").value,
          fecha: $("c-fec").value.trim(),
          hora: $("c-hor").value.trim(),
          motivo: $("c-mot").value.trim(),
        }),
      });
      showToast("Cita agendada correctamente.");
      renderView("citas");
    } catch (err) {
      showToast(err.message, true);
    }
  };
}

window.completarCita = async (id) => {
  await apiFetch(`/api/citas/${id}/completar`, { method: "PUT" });
  showToast("Cita marcada como completada.");
  renderView("citas");
};
window.eliminarCita = async (id) => {
  await apiFetch(`/api/citas/${id}`, { method: "DELETE" });
  showToast("Cita cancelada.");
  renderView("citas");
};

// ==============================================================================
// DOCTOR: EXPEDIENTES MAESTRO-DETALLE + DIAGNÓSTICOS + RECETA PDF
// ==============================================================================
async function viewPacientes(el) {
  $("page-title").textContent = "Expedientes Clínicos";
  const res = await apiFetch("/api/pacientes");
  const pacientes = res.pacientes || [];
  let chip = "todos";
  let selPaciente = pacientes[0] || null;

  el.innerHTML = `
    <div class="card">
      <div class="toolbar">
        <div class="chip-bar" style="flex:1">
          <input id="pac-search" placeholder="🔍 Buscar nombre, alergia o tratamiento..." style="max-width:290px;min-width:220px" />
          <button class="chip-btn active" data-chip="todos">Todos</button>
          <button class="chip-btn" data-chip="alergias">Con Alergias</button>
          <button class="chip-btn" data-chip="tratamiento">Con Tratamiento</button>
        </div>
        <span id="pac-count" class="pill pill-muted">${pacientes.length} pacientes</span>
      </div>
    </div>
    <div class="split-grid">
      <div class="card" id="pac-list-pane" style="max-height:600px;overflow-y:auto"></div>
      <div class="card" id="pac-detail-pane"></div>
    </div>`;

  const loadDetail = async (pac) => {
    selPaciente = pac;
    if (!pac) {
      $("pac-detail-pane").innerHTML = `<p style="color:var(--muted)">Selecciona un paciente para ver su expediente.</p>`;
      return;
    }
    $("pac-detail-pane").innerHTML = `<p style="color:var(--muted)">Cargando diagnósticos de ${esc(pac.nombre)}...</p>`;
    const dxRes = await apiFetch(`/api/pacientes/${encodeURIComponent(pac.nombre)}/diagnosticos`);
    const diags = dxRes.diagnosticos || [];
    const tieneAlergia = pac.alergias && pac.alergias.toLowerCase() !== "ninguna";
    $("pac-detail-pane").innerHTML = `
      <div class="toolbar" style="margin-bottom:12px">
        <div>
          <h3>${esc(pac.nombre)}</h3>
          <small style="color:var(--muted)">${pac.edad || 0} años · Tel: ${esc(pac.telefono || "N/D")}</small>
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <button class="btn btn-primary btn-sm" id="btn-add-dx">+ Diagnóstico / Receta</button>
          ${diags.length ? `<button class="btn btn-secondary btn-sm" id="btn-print-receta">📄 Receta PDF</button>` : ""}
        </div>
      </div>
      <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px">
        <span class="pill ${tieneAlergia ? "pill-danger" : "pill-ok"}">${tieneAlergia ? "⚠️" : "✓"} Alergias: ${esc(pac.alergias || "Ninguna")}</span>
        <span class="pill pill-muted">🦷 ${esc(pac.tratamiento || "Sin tratamiento")}</span>
      </div>
      <h4 style="margin-bottom:10px">Historial de Diagnósticos (${diags.length})</h4>
      <div style="max-height:380px;overflow-y:auto">
        ${diags.length ? diags.map((d) => `
          <div class="card" style="padding:12px;margin-bottom:8px;background:var(--card-alt)">
            <div style="display:flex;justify-content:space-between;margin-bottom:4px">
              <strong>🗓️ ${esc(d.fecha)}</strong>
              <small style="color:var(--muted)">${esc(d.cita_info)}</small>
            </div>
            <p style="font-size:.88rem;margin-bottom:4px">🦷 <strong>Procedimiento:</strong> ${esc(d.procedimiento)}</p>
            <p style="font-size:.84rem;color:var(--muted)">💊 <strong>Receta:</strong> ${esc(d.medicamentos || "Ninguno")}</p>
          </div>`).join("") : `<p style="color:var(--muted)">No hay diagnósticos registrados.</p>`}
      </div>`;

    $("btn-add-dx").onclick = () => abrirModalDiagnostico(pac.nombre, () => loadDetail(pac));
    if ($("btn-print-receta")) {
      const ult = diags[0];
      $("btn-print-receta").onclick = () => openPrintableDoc(
        `Receta Médica — ${pac.nombre}`,
        `<div class="box"><strong>Paciente:</strong> ${esc(pac.nombre)} (${pac.edad || 0} años)<br/>
         <strong>Alergias:</strong> ${esc(pac.alergias || "Ninguna")}<br/>
         <strong>Odontólogo:</strong> ${esc(currentUser.nombre)}</div>
         <div class="box"><strong>Fecha:</strong> ${esc(ult.fecha)}<br/>
         <strong>Procedimiento:</strong> ${esc(ult.procedimiento)}<br/>
         <strong>Prescripción / Receta:</strong><br/>${esc(ult.medicamentos || "Indicaciones generales")}</div>`
      );
    }
  };

  const renderList = () => {
    const q = $("pac-search").value.trim().toLowerCase();
    const fil = pacientes.filter((p) => {
      const al = (p.alergias || "Ninguna").toLowerCase();
      const tr = (p.tratamiento || "").toLowerCase();
      if (chip === "alergias" && (al === "ninguna" || !al)) return false;
      if (chip === "tratamiento" && (tr.includes("sin tratamiento") || !tr)) return false;
      if (q && !p.nombre.toLowerCase().includes(q) && !al.includes(q) && !tr.includes(q)) return false;
      return true;
    });
    $("pac-count").textContent = `${fil.length} pacientes`;
    const pane = $("pac-list-pane");
    pane.innerHTML = fil.length ? "" : `<p style="color:var(--muted)">Sin resultados.</p>`;
    fil.forEach((p) => {
      const btn = document.createElement("button");
      btn.className = `patient-item ${selPaciente && selPaciente.nombre === p.nombre ? "active" : ""}`;
      btn.innerHTML = `<strong>${esc(p.nombre)}</strong><br/><small style="color:var(--muted)">${p.edad || 0} años · Alergias: ${esc(p.alergias || "Ninguna")}</small>`;
      btn.onclick = () => {
        selPaciente = p;
        renderList();
        loadDetail(p);
      };
      pane.appendChild(btn);
    });
  };

  document.querySelectorAll("[data-chip]").forEach((b) => {
    b.onclick = () => {
      chip = b.dataset.chip;
      document.querySelectorAll("[data-chip]").forEach((x) => x.classList.toggle("active", x === b));
      renderList();
    };
  });
  $("pac-search").oninput = renderList;
  renderList();
  loadDetail(selPaciente);
}

function abrirModalDiagnostico(nombrePaciente, onSaved) {
  const modal = document.createElement("div");
  modal.className = "modal-backdrop";
  modal.innerHTML = `
    <div class="modal-card">
      <h3 style="margin-bottom:6px">🦷 Nuevo Diagnóstico y Receta</h3>
      <p style="font-size:.85rem;color:var(--muted);margin-bottom:14px">Paciente: <strong>${esc(nombrePaciente)}</strong></p>
      <form id="form-dx" class="form-stack">
        <label>Cita / Consulta<input id="dx-cita" value="Consulta General (${new Date().toLocaleDateString("es-MX")})" required /></label>
        <label>Procedimiento Realizado<textarea id="dx-proc" rows="2" placeholder="Ej. Resina en molar 36..." required></textarea></label>
        <label>Receta / Medicamentos<textarea id="dx-med" rows="2" placeholder="Ej. Ibuprofeno 400mg cada 8 hrs por 3 días">Ninguno</textarea></label>
        <div class="grid-2" style="margin-top:6px">
          <button type="button" class="btn btn-ghost" id="btn-dx-cancel">Cancelar</button>
          <button type="submit" class="btn btn-primary">Guardar en Nube</button>
        </div>
      </form>
    </div>`;
  document.body.appendChild(modal);
  $("btn-dx-cancel").onclick = () => modal.remove();
  $("form-dx").onsubmit = async (e) => {
    e.preventDefault();
    try {
      await apiFetch(`/api/pacientes/${encodeURIComponent(nombrePaciente)}/diagnosticos`, {
        method: "POST",
        body: JSON.stringify({
          cita_info: $("dx-cita").value.trim(),
          procedimiento: $("dx-proc").value.trim(),
          medicamentos: $("dx-med").value.trim() || "Ninguno",
        }),
      });
      modal.remove();
      showToast("✅ Diagnóstico guardado en la nube.");
      if (onSaved) onSaved();
    } catch (err) {
      showToast(err.message, true);
    }
  };
}

// ==============================================================================
// DOCTOR: INVENTARIO (Con búsqueda, filtro y CSV)
// ==============================================================================
async function viewInventario(el) {
  $("page-title").textContent = "Inventario Odontológico";
  const res = await apiFetch("/api/inventario");
  const inv = res.inventario || [];
  el.innerHTML = `
    <div class="card">
      <div class="toolbar" style="margin-bottom:12px">
        <h3>➕ Registrar Insumo</h3>
        <button id="btn-export-inv" class="btn btn-secondary btn-sm" type="button">↓ Exportar CSV</button>
      </div>
      <form id="form-inv" class="inline-form">
        <label>Nombre<input id="inv-nom" required /></label>
        <label>Cantidad<input id="inv-cant" type="number" min="0" value="20" required /></label>
        <label>Categoría
          <select id="inv-cat"><option>Materiales</option><option>Medicamentos</option><option>Desechables</option><option>Instrumental</option></select>
        </label>
        <button class="btn btn-primary" type="submit">Agregar</button>
      </form>
    </div>
    <div class="card">
      <div class="toolbar" style="margin-bottom:12px">
        <input id="inv-search" placeholder="🔍 Buscar insumo o categoría..." style="max-width:260px" />
        <span id="inv-count" class="pill pill-muted">${inv.length} insumos</span>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Insumo</th><th>Categoría</th><th>Cantidad</th><th>Estado</th><th>Acciones</th></tr></thead>
          <tbody id="inv-tbody"></tbody>
        </table>
      </div>
    </div>`;

  const pintar = () => {
    const q = $("inv-search").value.trim().toLowerCase();
    const fil = inv.filter((m) => !q || m.nombre.toLowerCase().includes(q) || m.categoria.toLowerCase().includes(q));
    $("inv-count").textContent = `${fil.length} insumos`;
    $("inv-tbody").innerHTML = fil.map((m) => `
      <tr>
        <td><strong>${esc(m.nombre)}</strong></td><td>${esc(m.categoria)}</td><td><strong>${m.cantidad}</strong></td>
        <td><span class="pill ${m.cantidad <= 15 ? "pill-danger" : "pill-ok"}">${m.cantidad <= 15 ? "STOCK BAJO" : "NORMAL"}</span></td>
        <td style="display:flex;gap:6px;flex-wrap:wrap">
          <button class="btn btn-ghost btn-sm" onclick="ajustarInsumo(${m.id}, ${JSON.stringify(m.nombre).replace(/"/g, '&quot;')}, ${Math.max(0, m.cantidad - 1)}, ${JSON.stringify(m.categoria).replace(/"/g, '&quot;')})">-1</button>
          <button class="btn btn-ghost btn-sm" onclick="ajustarInsumo(${m.id}, ${JSON.stringify(m.nombre).replace(/"/g, '&quot;')}, ${m.cantidad + 1}, ${JSON.stringify(m.categoria).replace(/"/g, '&quot;')})">+1</button>
          <button class="btn btn-primary btn-sm" onclick="editarInsumo(${m.id}, ${JSON.stringify(m.nombre).replace(/"/g, '&quot;')}, ${m.cantidad}, ${JSON.stringify(m.categoria).replace(/"/g, '&quot;')})">✏️</button>
          <button class="btn btn-danger btn-sm" onclick="eliminarInsumo(${m.id})">🗑️</button>
        </td>
      </tr>`).join("");
  };
  $("inv-search").oninput = pintar;
  pintar();

  $("btn-export-inv").onclick = () => downloadCsv(
    "inventario_dental.csv",
    ["ID", "Insumo", "Categoría", "Cantidad", "Estado"],
    inv.map((m) => [m.id, m.nombre, m.categoria, m.cantidad, m.cantidad <= 15 ? "Stock Bajo" : "Normal"])
  );

  $("form-inv").onsubmit = async (e) => {
    e.preventDefault();
    try {
      await apiFetch("/api/inventario", {
        method: "POST",
        body: JSON.stringify({ nombre: $("inv-nom").value.trim(), cantidad: Number($("inv-cant").value), categoria: $("inv-cat").value }),
      });
      showToast("Insumo agregado y sincronizado.");
      renderView("inventario");
    } catch (err) {
      showToast(err.message, true);
    }
  };
}

window.ajustarInsumo = async (id, nombre, cantidad, categoria) => {
  try {
    await apiFetch(`/api/inventario/${id}`, {
      method: "PUT",
      body: JSON.stringify({ nombre, cantidad, categoria }),
    });
    showToast(`Stock de "${nombre}" actualizado a ${cantidad}.`);
    renderView("inventario");
  } catch (err) {
    showToast(err.message, true);
  }
};

window.editarInsumo = async (id, nombre, cantidad, categoria) => {
  const nueva = prompt(`Nueva cantidad para "${nombre}":`, String(cantidad));
  if (nueva === null) return;
  const num = Number(nueva);
  if (Number.isNaN(num) || num < 0) return showToast("Cantidad inválida.", true);
  await window.ajustarInsumo(id, nombre, num, categoria);
};

window.eliminarInsumo = async (id) => {
  if (!confirm("¿Eliminar este insumo del inventario?")) return;
  try {
    await apiFetch(`/api/inventario/${id}`, { method: "DELETE" });
    showToast("Insumo eliminado.");
    renderView("inventario");
  } catch (err) {
    showToast(err.message, true);
  }
};

// ==============================================================================
// DOCTOR: PAGOS, COBRO, LIQUIDACIÓN, CSV Y RECIBO PDF
// ==============================================================================
async function viewPagos(el) {
  $("page-title").textContent = "Pagos, Cobros y Facturación";
  const [pagosRes, resFin, pacsRes] = await Promise.all([
    apiFetch("/api/pagos"),
    apiFetch("/api/pagos/resumen"),
    apiFetch("/api/pacientes"),
  ]);
  const pagos = pagosRes.pagos || [];
  el.innerHTML = `
    <div class="kpi-grid">
      ${kpiCardHtml("TOTAL RECAUDADO", `$${Number(resFin.total_recaudado).toFixed(2)}`, "Cobros liquidados", "#10b981", "")}
      ${kpiCardHtml("SALDO PENDIENTE", `$${Number(resFin.total_pendiente).toFixed(2)}`, "Por cobrar", "#f59e0b", "")}
      ${kpiCardHtml("MOVIMIENTOS", resFin.cantidad_pagos, "Registros totales", "#0284c7", "")}
    </div>
    <div class="card">
      <div class="toolbar" style="margin-bottom:12px">
        <h3>➕ Registrar Cobro</h3>
        <button id="btn-export-pagos" class="btn btn-secondary btn-sm" type="button">↓ Exportar CSV</button>
      </div>
      <form id="form-pago" class="inline-form">
        <label>Paciente<select id="p-pac">${pacsRes.pacientes.map((p) => `<option>${esc(p.nombre)}</option>`).join("")}</select></label>
        <label>Concepto<input id="p-conc" placeholder="Ej. Limpieza dental" required /></label>
        <label>Monto MXN<input id="p-mon" type="number" step="0.01" min="1" value="500" required /></label>
        <label>Método<select id="p-met"><option>Efectivo</option><option>Tarjeta</option><option>Transferencia</option></select></label>
        <label>Estado<select id="p-est"><option>Pagado</option><option>Pendiente</option></select></label>
        <button class="btn btn-primary" type="submit">Registrar</button>
      </form>
    </div>
    <div class="card">
      <div class="toolbar" style="margin-bottom:12px">
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <input id="pag-search" placeholder="🔍 Buscar paciente o concepto..." style="max-width:250px" />
          <select id="pag-est-fil" style="max-width:150px"><option value="Todos">Todos</option><option>Pagado</option><option>Pendiente</option></select>
        </div>
        <span id="pag-count" class="pill pill-muted">${pagos.length} movimientos</span>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Folio</th><th>Fecha</th><th>Paciente</th><th>Concepto</th><th>Método</th><th>Monto</th><th>Estado</th><th>Acciones</th></tr></thead>
          <tbody id="pag-tbody"></tbody>
        </table>
      </div>
    </div>`;

  const pintar = () => {
    const q = $("pag-search").value.trim().toLowerCase();
    const est = $("pag-est-fil").value;
    const fil = pagos.filter((p) => (est === "Todos" || p.estado === est) && (!q || p.nombre_paciente.toLowerCase().includes(q) || p.concepto.toLowerCase().includes(q)));
    $("pag-count").textContent = `${fil.length} movimientos`;
    $("pag-tbody").innerHTML = fil.map((p) => `
      <tr>
        <td>P-${p.id}</td><td>${esc(p.fecha)}</td><td><strong>${esc(p.nombre_paciente)}</strong></td><td>${esc(p.concepto)}</td><td>${esc(p.metodo_pago)}</td>
        <td><strong>$${Number(p.monto).toFixed(2)}</strong></td>
        <td><span class="pill ${p.estado === "Pagado" ? "pill-ok" : "pill-warn"}">${esc(p.estado)}</span></td>
        <td style="display:flex;gap:6px;flex-wrap:wrap">
          ${p.estado === "Pendiente" ? `<button class="btn btn-success btn-sm" onclick="liquidarPago(${p.id})">✓ Liquidar</button>` : ""}
          <button class="btn btn-ghost btn-sm" onclick="imprimirReciboPago(${p.id}, ${JSON.stringify(p.nombre_paciente).replace(/"/g, '&quot;')}, ${JSON.stringify(p.concepto).replace(/"/g, '&quot;')}, ${Number(p.monto)}, ${JSON.stringify(p.metodo_pago).replace(/"/g, '&quot;')}, ${JSON.stringify(p.estado).replace(/"/g, '&quot;')}, ${JSON.stringify(p.fecha).replace(/"/g, '&quot;')})">🧾 PDF</button>
        </td>
      </tr>`).join("");
  };
  $("pag-search").oninput = pintar;
  $("pag-est-fil").onchange = pintar;
  pintar();

  $("btn-export-pagos").onclick = () => downloadCsv(
    "pagos_odontocloud.csv",
    ["Folio", "Fecha", "Paciente", "Concepto", "Método", "Monto", "Estado"],
    pagos.map((p) => [`P-${p.id}`, p.fecha, p.nombre_paciente, p.concepto, p.metodo_pago, p.monto, p.estado])
  );

  $("form-pago").onsubmit = async (e) => {
    e.preventDefault();
    try {
      await apiFetch("/api/pagos", {
        method: "POST",
        body: JSON.stringify({
          nombre_paciente: $("p-pac").value,
          concepto: $("p-conc").value.trim(),
          monto: Number($("p-mon").value),
          metodo_pago: $("p-met").value,
          estado: $("p-est").value,
        }),
      });
      showToast("Pago registrado.");
      renderView("pagos");
    } catch (err) {
      showToast(err.message, true);
    }
  };
}

window.liquidarPago = async (id) => {
  await apiFetch(`/api/pagos/${id}/pagar`, { method: "PUT" });
  showToast("Pago liquidado.");
  renderView("pagos");
};

window.imprimirReciboPago = (id, pac, conc, monto, met, est, fecha) => {
  openPrintableDoc(
    `Recibo Folio P-${id}`,
    `<div class="box"><strong>Folio:</strong> P-${id}<br/><strong>Fecha:</strong> ${esc(fecha)}<br/>
     <strong>Paciente:</strong> ${esc(pac)}<br/><strong>Estado:</strong> ${esc(est)}</div>
     <div class="box"><strong>Concepto:</strong> ${esc(conc)}<br/>
     <strong>Método de pago:</strong> ${esc(met)}<br/>
     <h2 style="margin-top:12px;color:#10b981">Total: $${Number(monto).toFixed(2)} MXN</h2></div>`
  );
};

// ==============================================================================
// DOCTOR: BUSINESS INTELLIGENCE Y REPORTES (Paridad total con BIView Desktop)
// ==============================================================================
async function viewBI(el) {
  $("page-title").textContent = "Business Intelligence y Reportes";
  const [citasRes, pagosRes, resFin, invAlertas, invRes] = await Promise.all([
    apiFetch("/api/citas"),
    apiFetch("/api/pagos"),
    apiFetch("/api/pagos/resumen"),
    apiFetch("/api/inventario/alertas"),
    apiFetch("/api/inventario"),
  ]);
  const citas = citasRes.citas || [];
  const pagos = pagosRes.pagos || [];
  const alertas = invAlertas.alertas || [];
  const inv = invRes.inventario || [];

  const porDoctor = {};
  citas.forEach((c) => { porDoctor[c.doctor] = (porDoctor[c.doctor] || 0) + 1; });
  const totalCitas = Math.max(citas.length, 1);

  const porMetodo = {};
  pagos.filter((p) => p.estado === "Pagado").forEach((p) => {
    porMetodo[p.metodo_pago] = (porMetodo[p.metodo_pago] || 0) + Number(p.monto || 0);
  });
  const totalRec = Math.max(Number(resFin.total_recaudado || 0), 1);

  el.innerHTML = `
    <div class="card">
      <h3 style="margin-bottom:12px">Distribución de Citas por Odontólogo</h3>
      ${Object.entries(porDoctor).map(([doc, cant]) => `
        <div class="bi-row">
          <span class="bi-label">${esc(doc)}: ${cant} citas</span>
          <div class="bi-track"><div class="bi-fill" style="width:${Math.min(100, (cant / totalCitas) * 100)}%;background:var(--primary)"></div></div>
        </div>`).join("") || `<p style="color:var(--muted)">Sin citas registradas.</p>`}

      <h3 style="margin:20px 0 12px">Ingresos Recaudados por Método de Pago</h3>
      ${Object.entries(porMetodo).map(([met, monto]) => `
        <div class="bi-row">
          <span class="bi-label">${esc(met)}: $${monto.toFixed(2)}</span>
          <div class="bi-track"><div class="bi-fill" style="width:${Math.min(100, (monto / totalRec) * 100)}%;background:var(--success)"></div></div>
        </div>`).join("") || `<p style="color:var(--muted)">Sin ingresos cobrados aún.</p>`}

      <h3 style="margin:20px 0 10px;color:${alertas.length ? "var(--danger)" : "var(--success)"}">
        Alertas de Stock Crítico (<= 15 unidades): ${alertas.length}
      </h3>
      ${alertas.map((a) => `<p style="margin:0 0 6px 8px;font-size:.9rem">• ${esc(a.nombre)} (${esc(a.categoria)}): <strong>${a.cantidad} unidades</strong></p>`).join("") || "<p style='color:var(--muted)'>Todos los insumos están en nivel óptimo.</p>"}

      <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:20px">
        <button id="bi-exp-citas" class="btn btn-primary" type="button">↓ Exportar Citas CSV</button>
        <button id="bi-exp-inv" class="btn btn-secondary" type="button">↓ Exportar Inventario CSV</button>
        <button id="bi-exp-pagos" class="btn btn-success" type="button">↓ Exportar Pagos CSV</button>
      </div>
    </div>`;

  $("bi-exp-citas").onclick = () => downloadCsv("citas_bi.csv", ["ID", "Fecha", "Hora", "Paciente", "Doctor", "Motivo", "Estado"], citas.map((c) => [c.id, c.fecha, c.hora, c.paciente, c.doctor, c.motivo, c.estado]));
  $("bi-exp-inv").onclick = () => downloadCsv("inventario_bi.csv", ["ID", "Nombre", "Categoría", "Cantidad"], inv.map((m) => [m.id, m.nombre, m.categoria, m.cantidad]));
  $("bi-exp-pagos").onclick = () => downloadCsv("pagos_bi.csv", ["ID", "Fecha", "Paciente", "Concepto", "Método", "Monto", "Estado"], pagos.map((p) => [p.id, p.fecha, p.nombre_paciente, p.concepto, p.metodo_pago, p.monto, p.estado]));
}

// ==============================================================================
// DOCTOR: EQUIPO MÉDICO
// ==============================================================================
async function viewEquipo(el) {
  $("page-title").textContent = "Equipo Médico";
  const res = await apiFetch("/api/auth/doctores/detalle");
  el.innerHTML = `
    <div class="card">
      <h3 style="margin-bottom:12px">➕ Registrar Nuevo Doctor</h3>
      <form id="form-doc" class="inline-form">
        <label>Nombre completo<input id="doc-nom" placeholder="Ej. Dra. Gómez" required /></label>
        <label>Usuario único<input id="doc-usr" placeholder="dra_gomez" required /></label>
        <label>Contraseña<input id="doc-pwd" type="password" placeholder="••••••" required /></label>
        <button class="btn btn-secondary" type="submit">Crear Doctor</button>
      </form>
    </div>
    <div class="card table-wrap">
      <table>
        <thead><tr><th>Nombre</th><th>Usuario</th><th>Rol</th><th>Acciones</th></tr></thead>
        <tbody>
          ${res.doctores.map((d) => `
            <tr>
              <td><strong>${esc(d.nombre)}</strong></td><td>@${esc(d.usuario)}</td>
              <td><span class="pill ${d.es_admin_principal ? "pill-warn" : "pill-ok"}">${d.es_admin_principal ? "Dueño / Admin" : "Odontólogo"}</span></td>
              <td>
                ${d.es_admin_principal || d.usuario === currentUser.usuario
                  ? "<span style='color:var(--muted)'>Protegido</span>"
                  : `<button class="btn btn-danger btn-sm" onclick="eliminarDoctor(${d.id}, ${JSON.stringify(d.nombre).replace(/"/g, '&quot;')})">🗑️ Dar de Baja</button>`}
              </td>
            </tr>`).join("")}
        </tbody>
      </table>
    </div>`;

  $("form-doc").onsubmit = async (e) => {
    e.preventDefault();
    try {
      await apiFetch("/api/auth/registro-doctor", {
        method: "POST",
        body: JSON.stringify({
          nombre: $("doc-nom").value.trim(),
          usuario: $("doc-usr").value.trim(),
          password: $("doc-pwd").value.trim(),
        }),
      });
      showToast("Doctor registrado y sincronizado.");
      renderView("equipo");
    } catch (err) {
      showToast(err.message, true);
    }
  };
}

window.eliminarDoctor = async (id, nombre) => {
  if (!confirm(`¿Dar de baja al doctor "${nombre}"?`)) return;
  try {
    await apiFetch(`/api/auth/doctores/${id}?usuario_solicitante=${encodeURIComponent(currentUser.usuario)}`, { method: "DELETE" });
    showToast(`Doctor "${nombre}" dado de baja.`);
    renderView("equipo");
  } catch (err) {
    showToast(err.message, true);
  }
};

// ==============================================================================
// PACIENTE: MI PORTAL + MIS PAGOS (Paridad con PacienteDashboard Desktop)
// ==============================================================================
async function viewMiPortal(el) {
  $("page-title").textContent = `¡Hola, ${currentUser.nombre}!`;
  const [pacRes, prox, citasRes, diags, pagos] = await Promise.all([
    apiFetch(`/api/pacientes/${encodeURIComponent(currentUser.nombre)}`).catch(() => ({ paciente: {} })),
    apiFetch(`/api/citas/proxima/${encodeURIComponent(currentUser.nombre)}`),
    apiFetch(`/api/citas/paciente/${encodeURIComponent(currentUser.nombre)}`).catch(() => ({ citas: [] })),
    apiFetch(`/api/pacientes/${encodeURIComponent(currentUser.nombre)}/diagnosticos`),
    apiFetch(`/api/pagos/paciente/${encodeURIComponent(currentUser.nombre)}`),
  ]);
  const pac = pacRes.paciente || {};
  const edad = pac.edad || currentUser.edad || 0;
  const alergias = pac.alergias || currentUser.alergias || "Ninguna";
  const c = prox.proxima_cita;
  const citasPac = citasRes.citas || [];
  const waMsg = encodeURIComponent(`Hola, soy ${currentUser.nombre}. Me comunico desde OdontoCloud Web.`);

  el.innerHTML = `
    <div class="kpi-grid">
      ${kpiCardHtml("EDAD / ALERGIAS", `${edad} años`, `Alergias: ${alergias}`, alergias !== "Ninguna" ? "#ef4444" : "#10b981", "")}
      ${kpiCardHtml("PRÓXIMA CITA", c ? c.fecha : "Sin citas", c ? `${c.hora} • ${c.doctor}` : "Agenda cuando necesites", "#0284c7", "agendar_paciente")}
      ${kpiCardHtml("TOTAL PAGADO", `$${Number(pagos.total_pagado).toFixed(2)}`, `${(pagos.pagos || []).length} movimientos`, "#10b981", "mis_pagos")}
      ${kpiCardHtml("SALDO PENDIENTE", `$${Number(pagos.saldo_pendiente).toFixed(2)}`, Number(pagos.saldo_pendiente) > 0 ? "Disponible pago simulado" : "Al corriente", Number(pagos.saldo_pendiente) > 0 ? "#f59e0b" : "#10b981", "mis_pagos")}
    </div>

    <div class="card">
      <div class="toolbar">
        <div>
          <h3>📅 Próxima Cita</h3>
          <p style="margin-top:6px;color:var(--muted)">${c ? `${esc(c.fecha)} a las ${esc(c.hora)} con <strong>${esc(c.doctor)}</strong> — ${esc(c.motivo)}` : "No tienes citas pendientes."}</p>
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <button class="btn btn-primary btn-sm" onclick="navegarA('agendar_paciente')">+ Agendar Cita</button>
          <a class="btn btn-whatsapp btn-sm" target="_blank" rel="noopener" href="https://wa.me/525551234567?text=${waMsg}">💬 Contactar por WhatsApp</a>
        </div>
      </div>
    </div>

    <div class="grid-2">
      <div class="card table-wrap">
        <h3 style="margin-bottom:10px">🗓️ Mis Citas (${citasPac.length})</h3>
        ${citasPac.length ? `
          <table>
            <thead><tr><th>Fecha</th><th>Hora</th><th>Odontólogo</th><th>Estado</th></tr></thead>
            <tbody>
              ${citasPac.map((it) => `
                <tr><td>${esc(it.fecha)}</td><td>${esc(it.hora)}</td><td>${esc(it.doctor)}</td>
                <td><span class="pill ${it.estado === "Completada" ? "pill-ok" : "pill-warn"}">${esc(it.estado)}</span></td></tr>`).join("")}
            </tbody>
          </table>` : `<p style="color:var(--muted)">No tienes citas registradas.</p>`}
      </div>

      <div class="card">
        <h3 style="margin-bottom:10px">🦷 Historial Clínico</h3>
        ${diags.diagnosticos.length ? diags.diagnosticos.map((d) => `
          <div style="margin-bottom:10px;padding-bottom:8px;border-bottom:1px solid var(--border)">
            <strong>${esc(d.fecha)}</strong>: ${esc(d.procedimiento)}<br/>
            <small style="color:var(--muted)">💊 ${esc(d.medicamentos || "Sin receta")}</small>
          </div>`).join("") : "<p style='color:var(--muted)'>Sin diagnósticos registrados.</p>"}
      </div>
    </div>`;
}

async function viewMisPagos(el) {
  $("page-title").textContent = "Mis Pagos y Estado de Cuenta";
  const pagos = await apiFetch(`/api/pagos/paciente/${encodeURIComponent(currentUser.nombre)}`);
  const listaPagos = pagos.pagos || [];
  el.innerHTML = `
    <div class="kpi-grid">
      ${kpiCardHtml("TOTAL PAGADO", `$${Number(pagos.total_pagado).toFixed(2)}`, "Pagos completados", "#10b981", "")}
      ${kpiCardHtml("SALDO PENDIENTE", `$${Number(pagos.saldo_pendiente).toFixed(2)}`, Number(pagos.saldo_pendiente) > 0 ? "Usa Pagar (Simulado)" : "Al corriente", Number(pagos.saldo_pendiente) > 0 ? "#f59e0b" : "#10b981", "")}
      ${kpiCardHtml("MOVIMIENTOS", listaPagos.length, "Historial de cuenta", "#0284c7", "")}
    </div>
    <div class="card table-wrap">
      <div class="toolbar" style="margin-bottom:12px">
        <h3>💳 Historial de Pagos</h3>
        <span class="pill pill-muted">Simulación escolar disponible en adeudos pendientes</span>
      </div>
      ${listaPagos.length ? `
        <table>
          <thead><tr><th>Folio</th><th>Fecha</th><th>Concepto</th><th>Método</th><th>Monto</th><th>Estado</th><th>Acción</th></tr></thead>
          <tbody>
            ${listaPagos.map((p) => `
              <tr>
                <td>P-${p.id}</td><td>${esc(p.fecha)}</td><td><strong>${esc(p.concepto)}</strong></td><td>${esc(p.metodo_pago)}</td>
                <td><strong>$${Number(p.monto).toFixed(2)}</strong></td>
                <td><span class="pill ${p.estado === "Pagado" ? "pill-ok" : "pill-warn"}">${esc(p.estado)}</span></td>
                <td style="display:flex;gap:6px;flex-wrap:wrap">
                  ${p.estado === "Pendiente"
                    ? `<button class="btn btn-success btn-sm" onclick="abrirCheckoutSimulado(${p.id}, ${JSON.stringify(p.concepto).replace(/"/g, '&quot;')}, ${Number(p.monto)})">💳 Pagar (Simulado)</button>`
                    : `<button class="btn btn-ghost btn-sm" onclick="imprimirReciboPago(${p.id}, ${JSON.stringify(currentUser.nombre).replace(/"/g, '&quot;')}, ${JSON.stringify(p.concepto).replace(/"/g, '&quot;')}, ${Number(p.monto)}, ${JSON.stringify(p.metodo_pago).replace(/"/g, '&quot;')}, ${JSON.stringify(p.estado).replace(/"/g, '&quot;')}, ${JSON.stringify(p.fecha).replace(/"/g, '&quot;')})">🧾 Recibo</button>`}
                </td>
              </tr>`).join("")}
          </tbody>
        </table>` : "<p style='color:var(--muted)'>No tienes movimientos registrados.</p>"}
    </div>`;
}

window.abrirCheckoutSimulado = (idPago, concepto, monto) => {
  const modal = document.createElement("div");
  modal.className = "modal-backdrop";
  modal.innerHTML = `
    <div class="modal-card">
      <h3 style="margin-bottom:4px">💳 Checkout Simulado OdontoCloud</h3>
      <p style="font-size:.82rem;color:var(--warning);margin-bottom:14px">Simulación escolar • No realiza cargos bancarios reales</p>
      <div class="card" style="margin-bottom:14px;padding:12px">
        <div style="font-size:.9rem;font-weight:600">${esc(concepto)}</div>
        <div style="font-size:1.35rem;font-weight:700;color:var(--success);margin-top:4px">$${Number(monto).toFixed(2)} MXN</div>
      </div>
      <form id="form-sim-pago" class="form-stack">
        <label>Método de pago simulado
          <select id="sim-met">
            <option value="Tarjeta">Tarjeta de Débito / Crédito</option>
            <option value="Transferencia">Transferencia SPEI</option>
          </select>
        </label>
        <label>Tarjeta / Referencia demo
          <input id="sim-ref" value="4532 •••• •••• 8841 (Visa Demo)" required />
        </label>
        <div class="grid-2" style="margin-top:6px">
          <button type="button" class="btn btn-ghost" id="btn-sim-cancel">Cancelar</button>
          <button type="submit" class="btn btn-success" id="btn-sim-ok">✓ Pagar Ahora</button>
        </div>
      </form>
    </div>`;
  document.body.appendChild(modal);
  $("btn-sim-cancel").onclick = () => modal.remove();
  $("form-sim-pago").onsubmit = async (e) => {
    e.preventDefault();
    const btn = $("btn-sim-ok");
    btn.disabled = true;
    btn.textContent = "Procesando...";
    try {
      const metodo = $("sim-met").value;
      await apiFetch(`/api/pagos/${idPago}/pagar?metodo_pago=${encodeURIComponent(metodo)}`, { method: "PUT" });
      modal.remove();
      showToast(`✅ Pago simulado aprobado ($${Number(monto).toFixed(2)} MXN · ${metodo}).`);
      renderView(currentView === "mis_pagos" ? "mis_pagos" : "mi_portal");
    } catch (err) {
      btn.disabled = false;
      btn.textContent = "✓ Pagar Ahora";
      showToast(err.message, true);
    }
  };
};

// ==============================================================================
// COMPARTIDO: PRECIOS ESTIMADOS Y AGENDAR CITA
// ==============================================================================
const TARIFARIO_FALLBACK = [
  { id: 1, procedimiento: "Revisión general y diagnóstico", categoria: "Preventiva", duracion: "30 min", precio_estimado: "$450.00 MXN", detalle: "Valoración bucal completa y plan de tratamiento." },
  { id: 2, procedimiento: "Limpieza dental (Profilaxis)", categoria: "Preventiva", duracion: "45 min", precio_estimado: "$650.00 MXN", detalle: "Eliminación de sarro con ultrasonido y pulido." },
  { id: 3, procedimiento: "Resina / Calce estético", categoria: "Restauración", duracion: "50 min", precio_estimado: "$750.00 - $950.00 MXN", detalle: "Obturación estética del tono natural del diente." },
  { id: 4, procedimiento: "Ortodoncia (Ajuste / Revisión)", categoria: "Ortodoncia", duracion: "40 min", precio_estimado: "$850.00 MXN", detalle: "Cambio de ligas, arcos y control mensual." },
  { id: 5, procedimiento: "Dolor agudo / Urgencia", categoria: "Urgencias", duracion: "45 min", precio_estimado: "$700.00 - $1,100.00 MXN", detalle: "Atención inmediata para alivio de dolor o infección." },
  { id: 6, procedimiento: "Extracción dental simple", categoria: "Cirugía", duracion: "45 min", precio_estimado: "$900.00 - $1,300.00 MXN", detalle: "Incluye anestesia local y sutura simple si aplica." },
  { id: 7, procedimiento: "Blanqueamiento dental LED", categoria: "Estética", duracion: "60 min", precio_estimado: "$1,800.00 - $2,400.00 MXN", detalle: "Sesión clínica de aclaramiento dental asistido." },
  { id: 8, procedimiento: "Endodoncia (Conductos)", categoria: "Especialidad", duracion: "75 min", precio_estimado: "$2,500.00 - $3,500.00 MXN", detalle: "Tratamiento de conductos radiculares por especialista." },
];

async function obtenerTarifarioWeb() {
  try {
    const res = await apiFetch("/api/pagos/precios");
    if (res && Array.isArray(res.procedimientos) && res.procedimientos.length) return res.procedimientos;
  } catch {}
  return TARIFARIO_FALLBACK;
}

async function viewPrecios(el) {
  $("page-title").textContent = "Precios Estimados por Procedimiento";
  const items = await obtenerTarifarioWeb();
  const cats = ["Todas", ...new Set(items.map((i) => i.categoria))];
  const esPaciente = currentUser && currentUser.rol !== "dentista";

  el.innerHTML = `
    <div class="card" style="border-color:rgba(245,158,11,.45);background:rgba(245,158,11,.08)">
      <strong style="color:var(--warning)">⚠️ Costos orientativos en MXN:</strong>
      <span style="color:var(--muted)"> los montos finales pueden variar según la valoración clínica del odontólogo.</span>
    </div>
    <div class="card">
      <div class="toolbar">
        <div style="display:flex;gap:8px;flex-wrap:wrap;flex:1">
          <input id="pr-search" placeholder="🔍 Buscar procedimiento..." style="max-width:260px" />
          <select id="pr-cat" style="max-width:170px">${cats.map((c) => `<option>${esc(c)}</option>`).join("")}</select>
        </div>
        <span id="pr-count" class="pill pill-muted">${items.length} servicios</span>
      </div>
    </div>
    <div class="card table-wrap">
      <table>
        <thead><tr><th>Procedimiento</th><th>Categoría</th><th>Duración</th><th>Precio Estimado</th><th>Detalle</th>${esPaciente ? "<th>Acción</th>" : ""}</tr></thead>
        <tbody id="pr-tbody"></tbody>
      </table>
    </div>`;

  const pintar = () => {
    const q = $("pr-search").value.trim().toLowerCase();
    const cat = $("pr-cat").value;
    const filtrados = items.filter((i) => (cat === "Todas" || i.categoria === cat) && (!q || i.procedimiento.toLowerCase().includes(q) || i.detalle.toLowerCase().includes(q)));
    $("pr-count").textContent = `${filtrados.length} servicios`;
    $("pr-tbody").innerHTML = filtrados.map((i) => `
      <tr>
        <td><strong>${esc(i.procedimiento)}</strong></td>
        <td><span class="pill pill-muted">${esc(i.categoria)}</span></td>
        <td>${esc(i.duracion)}</td>
        <td><strong style="color:var(--success)">${esc(i.precio_estimado)}</strong></td>
        <td style="color:var(--muted)">${esc(i.detalle)}</td>
        ${esPaciente ? `<td><button class="btn btn-primary btn-sm" onclick="agendarConProcedimiento(${JSON.stringify(i.procedimiento).replace(/"/g, '&quot;')})">➕ Agendar</button></td>` : ""}
      </tr>`).join("");
  };
  $("pr-search").oninput = pintar;
  $("pr-cat").onchange = pintar;
  pintar();
}

window.agendarConProcedimiento = async (proc) => {
  window.__motivoPreseleccionado = proc;
  await renderView("agendar_paciente");
};

async function viewAgendarPaciente(el) {
  $("page-title").textContent = "Agendar Nueva Cita";
  const [docs, tarifario] = await Promise.all([apiFetch("/api/auth/doctores"), obtenerTarifarioWeb()]);
  const pre = window.__motivoPreseleccionado || "";
  window.__motivoPreseleccionado = "";

  el.innerHTML = `
    <div class="card" style="max-width:560px">
      <form id="form-pac-cita" class="form-stack">
        <label>Odontólogo<select id="pc-doc">${docs.doctores.map((d) => `<option>${esc(d)}</option>`).join("")}</select></label>
        <div class="grid-2">
          <label>Fecha (DD/MM/YYYY)<input id="pc-fec" value="22/12/2026" required /></label>
          <label>Hora (HH:MM)<input id="pc-hor" value="10:30" required /></label>
        </div>
        <label>Procedimiento / Motivo
          <select id="pc-mot-sel">
            ${tarifario.map((t) => `<option value="${esc(t.procedimiento)}" data-precio="${esc(t.precio_estimado)}" ${t.procedimiento === pre ? "selected" : ""}>${esc(t.procedimiento)} (${esc(t.precio_estimado)})</option>`).join("")}
            <option value="Otro">Otro procedimiento...</option>
          </select>
        </label>
        <div id="pc-precio-badge" class="pill pill-ok" style="align-self:flex-start">💲 Costo estimado: ${esc(tarifario[0].precio_estimado)}</div>
        <label id="pc-otro-wrap" class="hidden">Especificar motivo<input id="pc-mot" placeholder="Describe tu consulta..." /></label>
        <button class="btn btn-primary" type="submit">Confirmar Cita</button>
      </form>
    </div>`;

  const syncMotivo = () => {
    const sel = $("pc-mot-sel");
    const opt = sel.options[sel.selectedIndex];
    if (sel.value === "Otro") {
      $("pc-otro-wrap").classList.remove("hidden");
      $("pc-precio-badge").textContent = "💲 Costo estimado: Sujeto a valoración en clínica";
    } else {
      $("pc-otro-wrap").classList.add("hidden");
      $("pc-precio-badge").textContent = `💲 Costo estimado: ${opt.dataset.precio || "$450.00 MXN"}`;
    }
  };
  $("pc-mot-sel").onchange = syncMotivo;
  syncMotivo();

  $("form-pac-cita").onsubmit = async (e) => {
    e.preventDefault();
    const selVal = $("pc-mot-sel").value;
    const motivoFinal = selVal === "Otro" ? $("pc-mot").value.trim() : selVal;
    if (!motivoFinal) { showToast("Escribe el motivo de tu cita.", true); return; }
    try {
      await apiFetch("/api/citas", {
        method: "POST",
        body: JSON.stringify({
          nombre_paciente: currentUser.nombre,
          doctor: $("pc-doc").value,
          fecha: $("pc-fec").value.trim(),
          hora: $("pc-hor").value.trim(),
          motivo: motivoFinal,
        }),
      });
      showToast("¡Cita agendada con éxito!");
      renderView("mi_portal");
    } catch (err) {
      showToast(err.message, true);
    }
  };
}

checkHealth();
