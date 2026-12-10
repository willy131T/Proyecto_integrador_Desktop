const API = "";
let currentUser = null;
let currentView = "resumen";

const $ = (id) => document.getElementById(id);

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

async function checkHealth() {
  try {
    const h = await apiFetch("/health");
    const pill = $("api-status-pill");
    pill.textContent = `● En línea (${h.engine.toUpperCase()})`;
    pill.className = "pill pill-ok";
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
          ["resumen", "📊 Resumen"],
          ["citas", "📅 Agenda"],
          ["pacientes", "👥 Expedientes"],
          ["inventario", "📦 Inventario"],
          ["pagos", "💳 Pagos"],
          ["precios", "💲 Precios Estimados"],
          ["equipo", "👨‍⚕️ Equipo Médico"],
        ]
      : [
          ["mi_portal", "🏠 Mi Portal"],
          ["precios", "💲 Precios Estimados"],
          ["agendar_paciente", "➕ Agendar Cita"],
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

async function renderView(view) {
  currentView = view;
  document.querySelectorAll(".nav-item").forEach((b) => {
    b.classList.toggle("active", b.dataset.view === view);
  });
  const container = $("view-content");
  container.innerHTML = `<div class="card">⏳ Cargando datos desde el servidor...</div>`;

  try {
    if (view === "resumen") await viewResumen(container);
    else if (view === "citas") await viewCitas(container);
    else if (view === "pacientes") await viewPacientes(container);
    else if (view === "inventario") await viewInventario(container);
    else if (view === "pagos") await viewPagos(container);
    else if (view === "precios") await viewPrecios(container);
    else if (view === "equipo") await viewEquipo(container);
    else if (view === "mi_portal") await viewMiPortal(container);
    else if (view === "agendar_paciente") await viewAgendarPaciente(container);
  } catch (err) {
    container.innerHTML = `<div class="card">⚠️ Error: ${err.message}</div>`;
  }
}

async function viewResumen(el) {
  $("page-title").textContent = "Resumen Ejecutivo";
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
      <div class="card kpi-card"><small>Total Pacientes</small><div class="kpi-value" style="color:var(--primary)">${pacs.pacientes.length}</div></div>
      <div class="card kpi-card"><small>Citas Pendientes</small><div class="kpi-value" style="color:var(--secondary)">${pendientes}</div></div>
      <div class="card kpi-card"><small>Stock Crítico (<=15)</small><div class="kpi-value" style="color:${totalAlertas ? "var(--danger)" : "var(--success)"}">${totalAlertas}</div></div>
      <div class="card kpi-card"><small>Total Recaudado</small><div class="kpi-value" style="color:var(--success)">$${Number(fin.total_recaudado).toFixed(2)}</div></div>
      <div class="card kpi-card"><small>Saldo Pendiente</small><div class="kpi-value" style="color:var(--warning)">$${Number(fin.total_pendiente).toFixed(2)}</div></div>
    </div>
    <div class="card">
      <h3 style="margin-bottom:12px">Próximas Citas Registradas</h3>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Fecha</th><th>Hora</th><th>Paciente</th><th>Doctor</th><th>Motivo</th><th>Estado</th></tr></thead>
          <tbody>
            ${citas.citas.slice(0, 8).map((c) => `
              <tr>
                <td>${c.fecha}</td><td>${c.hora}</td><td><strong>${c.paciente}</strong></td>
                <td>${c.doctor}</td><td>${c.motivo}</td>
                <td><span class="pill ${c.estado === "Completada" ? "pill-ok" : "pill-warn"}">${c.estado}</span></td>
              </tr>`).join("")}
          </tbody>
        </table>
      </div>
    </div>`;
}

async function viewCitas(el) {
  $("page-title").textContent = "Agenda de Citas";
  const [citasRes, docsRes, pacsRes] = await Promise.all([
    apiFetch("/api/citas"),
    apiFetch("/api/auth/doctores"),
    apiFetch("/api/pacientes"),
  ]);
  el.innerHTML = `
    <div class="card">
      <h3 style="margin-bottom:12px">➕ Agendar Nueva Cita</h3>
      <form id="form-cita" class="inline-form">
        <label>Paciente<select id="c-pac">${pacsRes.pacientes.map((p) => `<option>${p.nombre}</option>`).join("")}</select></label>
        <label>Doctor<select id="c-doc">${docsRes.doctores.map((d) => `<option>${d}</option>`).join("")}</select></label>
        <label>Fecha (DD/MM/YYYY)<input id="c-fec" value="20/12/2026" required /></label>
        <label>Hora (HH:MM)<input id="c-hor" value="11:00" required /></label>
        <label>Motivo<input id="c-mot" value="Revisión general" required /></label>
        <button class="btn btn-primary" type="submit">Guardar</button>
      </form>
    </div>
    <div class="card table-wrap">
      <table>
        <thead><tr><th>Fecha</th><th>Hora</th><th>Paciente</th><th>Doctor</th><th>Motivo</th><th>Estado</th><th>Acciones</th></tr></thead>
        <tbody>
          ${citasRes.citas.map((c) => `
            <tr>
              <td>${c.fecha}</td><td>${c.hora}</td><td><strong>${c.paciente}</strong></td>
              <td>${c.doctor}</td><td>${c.motivo}</td>
              <td><span class="pill ${c.estado === "Completada" ? "pill-ok" : "pill-warn"}">${c.estado}</span></td>
              <td>
                ${c.estado === "Pendiente" ? `<button class="btn btn-success btn-sm" onclick="completarCita(${c.id})">✓</button>` : ""}
                <button class="btn btn-danger btn-sm" onclick="eliminarCita(${c.id})">✕</button>
              </td>
            </tr>`).join("")}
        </tbody>
      </table>
    </div>`;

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
  showToast("Cita completada.");
  renderView("citas");
};
window.eliminarCita = async (id) => {
  await apiFetch(`/api/citas/${id}`, { method: "DELETE" });
  showToast("Cita cancelada.");
  renderView("citas");
};

async function viewPacientes(el) {
  $("page-title").textContent = "Expedientes Clínicos";
  const res = await apiFetch("/api/pacientes");
  el.innerHTML = `
    <div class="card table-wrap">
      <table>
        <thead><tr><th>Nombre</th><th>Edad</th><th>Teléfono</th><th>Alergias</th><th>Tratamiento</th></tr></thead>
        <tbody>
          ${res.pacientes.map((p) => `
            <tr>
              <td><strong>${p.nombre}</strong></td><td>${p.edad ?? "-"}</td><td>${p.telefono ?? "-"}</td>
              <td><span class="pill ${p.alergias !== "Ninguna" ? "pill-danger" : "pill-ok"}">${p.alergias}</span></td>
              <td>${p.tratamiento}</td>
            </tr>`).join("")}
        </tbody>
      </table>
    </div>`;
}

async function viewInventario(el) {
  $("page-title").textContent = "Inventario Odontológico";
  const res = await apiFetch("/api/inventario");
  el.innerHTML = `
    <div class="card">
      <h3 style="margin-bottom:12px">➕ Registrar Insumo</h3>
      <form id="form-inv" class="inline-form">
        <label>Nombre<input id="inv-nom" required /></label>
        <label>Cantidad<input id="inv-cant" type="number" min="0" value="20" required /></label>
        <label>Categoría
          <select id="inv-cat"><option>Materiales</option><option>Medicamentos</option><option>Desechables</option><option>Instrumental</option></select>
        </label>
        <button class="btn btn-primary" type="submit">Agregar</button>
      </form>
    </div>
    <div class="card table-wrap">
      <table>
        <thead><tr><th>Insumo</th><th>Categoría</th><th>Cantidad</th><th>Estado</th><th>Acciones</th></tr></thead>
        <tbody>
          ${res.inventario.map((m) => `
            <tr>
              <td><strong>${m.nombre}</strong></td><td>${m.categoria}</td><td><strong>${m.cantidad}</strong></td>
              <td><span class="pill ${m.cantidad <= 15 ? "pill-danger" : "pill-ok"}">${m.cantidad <= 15 ? "STOCK BAJO" : "NORMAL"}</span></td>
              <td style="display:flex;gap:6px;flex-wrap:wrap">
                <button class="btn btn-ghost btn-sm" onclick="ajustarInsumo(${m.id}, ${JSON.stringify(m.nombre).replace(/"/g, '&quot;')}, ${Math.max(0, m.cantidad - 1)}, ${JSON.stringify(m.categoria).replace(/"/g, '&quot;')})">-1</button>
                <button class="btn btn-ghost btn-sm" onclick="ajustarInsumo(${m.id}, ${JSON.stringify(m.nombre).replace(/"/g, '&quot;')}, ${m.cantidad + 1}, ${JSON.stringify(m.categoria).replace(/"/g, '&quot;')})">+1</button>
                <button class="btn btn-primary btn-sm" onclick="editarInsumo(${m.id}, ${JSON.stringify(m.nombre).replace(/"/g, '&quot;')}, ${m.cantidad}, ${JSON.stringify(m.categoria).replace(/"/g, '&quot;')})">✏️</button>
                <button class="btn btn-danger btn-sm" onclick="eliminarInsumo(${m.id})">🗑️</button>
              </td>
            </tr>`).join("")}
        </tbody>
      </table>
    </div>`;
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

async function viewPagos(el) {
  $("page-title").textContent = "Pagos y Finanzas";
  const [pagosRes, resFin, pacsRes] = await Promise.all([
    apiFetch("/api/pagos"),
    apiFetch("/api/pagos/resumen"),
    apiFetch("/api/pacientes"),
  ]);
  el.innerHTML = `
    <div class="kpi-grid">
      <div class="card kpi-card"><small>Total Recaudado</small><div class="kpi-value" style="color:var(--success)">$${Number(resFin.total_recaudado).toFixed(2)}</div></div>
      <div class="card kpi-card"><small>Saldo Pendiente</small><div class="kpi-value" style="color:var(--warning)">$${Number(resFin.total_pendiente).toFixed(2)}</div></div>
      <div class="card kpi-card"><small>Movimientos</small><div class="kpi-value" style="color:var(--primary)">${resFin.cantidad_pagos}</div></div>
    </div>
    <div class="card">
      <h3 style="margin-bottom:12px">➕ Registrar Cobro</h3>
      <form id="form-pago" class="inline-form">
        <label>Paciente<select id="p-pac">${pacsRes.pacientes.map((p) => `<option>${p.nombre}</option>`).join("")}</select></label>
        <label>Concepto<input id="p-conc" placeholder="Ej. Limpieza dental" required /></label>
        <label>Monto MXN<input id="p-mon" type="number" step="0.01" min="1" value="500" required /></label>
        <label>Método<select id="p-met"><option>Efectivo</option><option>Tarjeta</option><option>Transferencia</option></select></label>
        <label>Estado<select id="p-est"><option>Pagado</option><option>Pendiente</option></select></label>
        <button class="btn btn-primary" type="submit">Registrar</button>
      </form>
    </div>
    <div class="card table-wrap">
      <table>
        <thead><tr><th>Fecha</th><th>Paciente</th><th>Concepto</th><th>Método</th><th>Monto</th><th>Estado</th><th>Acción</th></tr></thead>
        <tbody>
          ${pagosRes.pagos.map((p) => `
            <tr>
              <td>${p.fecha}</td><td><strong>${p.nombre_paciente}</strong></td><td>${p.concepto}</td><td>${p.metodo_pago}</td>
              <td><strong>$${Number(p.monto).toFixed(2)}</strong></td>
              <td><span class="pill ${p.estado === "Pagado" ? "pill-ok" : "pill-warn"}">${p.estado}</span></td>
              <td>${p.estado === "Pendiente" ? `<button class="btn btn-success btn-sm" onclick="liquidarPago(${p.id})">✓ Liquidar</button>` : "—"}</td>
            </tr>`).join("")}
        </tbody>
      </table>
    </div>`;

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
              <td><strong>${d.nombre}</strong></td><td>@${d.usuario}</td>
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

async function viewMiPortal(el) {
  $("page-title").textContent = `Hola, ${currentUser.nombre}`;
  const [prox, diags, pagos] = await Promise.all([
    apiFetch(`/api/citas/proxima/${encodeURIComponent(currentUser.nombre)}`),
    apiFetch(`/api/pacientes/${encodeURIComponent(currentUser.nombre)}/diagnosticos`),
    apiFetch(`/api/pagos/paciente/${encodeURIComponent(currentUser.nombre)}`),
  ]);
  const c = prox.proxima_cita;
  const waMsg = encodeURIComponent(`Hola, soy ${currentUser.nombre}. Me comunico desde OdontoCloud Web.`);
  const listaPagos = pagos.pagos || [];
  el.innerHTML = `
    <div class="kpi-grid">
      <div class="card kpi-card"><small>Total Pagado</small><div class="kpi-value" style="color:var(--success)">$${Number(pagos.total_pagado).toFixed(2)}</div></div>
      <div class="card kpi-card"><small>Saldo Pendiente</small><div class="kpi-value" style="color:var(--warning)">$${Number(pagos.saldo_pendiente).toFixed(2)}</div></div>
      <div class="card kpi-card"><small>Alergias</small><div class="kpi-value" style="font-size:1.1rem">${currentUser.alergias || "Ninguna"}</div></div>
    </div>
    <div class="card">
      <div class="toolbar">
        <h3>📅 Próxima Cita</h3>
        <a class="btn btn-whatsapp btn-sm" target="_blank" rel="noopener" href="https://wa.me/525551234567?text=${waMsg}">💬 Contactar por WhatsApp</a>
      </div>
      <p style="margin-top:10px;color:var(--muted)">${c ? `${c.fecha} a las ${c.hora} con <strong>${c.doctor}</strong> — ${c.motivo}` : "No tienes citas pendientes."}</p>
    </div>
    <div class="card table-wrap">
      <div class="toolbar" style="margin-bottom:10px">
        <h3>💳 Estado de Cuenta y Pagos</h3>
        <span class="pill pill-muted">Simulación disponible en adeudos pendientes</span>
      </div>
      ${listaPagos.length ? `
        <table>
          <thead><tr><th>Fecha</th><th>Concepto</th><th>Método</th><th>Monto</th><th>Estado</th><th>Acción</th></tr></thead>
          <tbody>
            ${listaPagos.map((p) => `
              <tr>
                <td>${p.fecha}</td>
                <td><strong>${p.concepto}</strong></td>
                <td>${p.metodo_pago}</td>
                <td><strong>$${Number(p.monto).toFixed(2)}</strong></td>
                <td><span class="pill ${p.estado === "Pagado" ? "pill-ok" : "pill-warn"}">${p.estado}</span></td>
                <td>${p.estado === "Pendiente"
                  ? `<button class="btn btn-success btn-sm" onclick="abrirCheckoutSimulado(${p.id}, ${JSON.stringify(p.concepto).replace(/"/g, '&quot;')}, ${Number(p.monto)})">💳 Pagar (Simulado)</button>`
                  : "✓ Liquidado"}</td>
              </tr>`).join("")}
          </tbody>
        </table>` : "<p style='color:var(--muted)'>No tienes movimientos registrados.</p>"}
    </div>
    <div class="card">
      <h3 style="margin-bottom:10px">🦷 Historial Clínico</h3>
      ${diags.diagnosticos.length ? diags.diagnosticos.map((d) => `<p style="margin-bottom:8px"><strong>${d.fecha}</strong>: ${d.procedimiento} <small style="color:var(--muted)">(${d.medicamentos || "Sin receta"})</small></p>`).join("") : "<p style='color:var(--muted)'>Sin diagnósticos registrados.</p>"}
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
        <div style="font-size:.9rem;font-weight:600">${concepto}</div>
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
      renderView("mi_portal");
    } catch (err) {
      btn.disabled = false;
      btn.textContent = "✓ Pagar Ahora";
      showToast(err.message, true);
    }
  };
};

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
          <select id="pr-cat" style="max-width:170px">${cats.map((c) => `<option>${c}</option>`).join("")}</select>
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
        <td><strong>${i.procedimiento}</strong></td>
        <td><span class="pill pill-muted">${i.categoria}</span></td>
        <td>${i.duracion}</td>
        <td><strong style="color:var(--success)">${i.precio_estimado}</strong></td>
        <td style="color:var(--muted)">${i.detalle}</td>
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
        <label>Odontólogo<select id="pc-doc">${docs.doctores.map((d) => `<option>${d}</option>`).join("")}</select></label>
        <div class="grid-2">
          <label>Fecha (DD/MM/YYYY)<input id="pc-fec" value="22/12/2026" required /></label>
          <label>Hora (HH:MM)<input id="pc-hor" value="10:30" required /></label>
        </div>
        <label>Procedimiento / Motivo
          <select id="pc-mot-sel">
            ${tarifario.map((t) => `<option value="${t.procedimiento}" data-precio="${t.precio_estimado}" ${t.procedimiento === pre ? "selected" : ""}>${t.procedimiento} (${t.precio_estimado})</option>`).join("")}
            <option value="Otro">Otro procedimiento...</option>
          </select>
        </label>
        <div id="pc-precio-badge" class="pill pill-ok" style="align-self:flex-start">💲 Costo estimado: ${tarifario[0].precio_estimado}</div>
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
