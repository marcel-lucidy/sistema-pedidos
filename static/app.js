/* Sistema de Gestión de Pedidos — lógica del dashboard (vanilla JS) */

// Estado global mínimo
let CONFIG = { estatus: [], estatus_label: {} };
let CLIENTES = [];

// ---------------------------------------------------------------------------
// Utilidades
// ---------------------------------------------------------------------------

async function api(metodo, url, body) {
  const opciones = { method: metodo, headers: {} };
  if (body !== undefined) {
    opciones.headers["Content-Type"] = "application/json";
    opciones.body = JSON.stringify(body);
  }
  const resp = await fetch(url, opciones);
  const data = resp.status === 204 ? null : await resp.json().catch(() => null);
  if (!resp.ok) {
    const msg = (data && data.error) || `Error ${resp.status}`;
    throw new Error(msg);
  }
  return data;
}

function esc(texto) {
  if (texto === null || texto === undefined) return "";
  return String(texto)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function fmtFecha(iso) {
  if (!iso) return "—";
  // Mostrar dd/mm/aaaa sin sufrir corrimientos de zona horaria
  const [a, m, d] = iso.split("-");
  return `${d}/${m}/${a}`;
}

function fmtMonto(valor) {
  if (valor === null || valor === undefined || valor === "") return "—";
  return "$" + Number(valor).toLocaleString("es-MX", { minimumFractionDigits: 2 });
}

function nombreCliente(p) {
  const n = [p.cliente_nombre, p.cliente_apellido].filter(Boolean).join(" ");
  return n || "—";
}

let toastTimer = null;
function toast(msg, esError = false) {
  let el = document.getElementById("toast");
  if (!el) {
    el = document.createElement("div");
    el.id = "toast";
    document.body.appendChild(el);
  }
  el.textContent = msg;
  el.className = "visible" + (esError ? " error" : "");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.className = ""; }, 2800);
}

// ---------------------------------------------------------------------------
// Modales
// ---------------------------------------------------------------------------

function abrirModal(id) { document.getElementById(id).classList.remove("oculto"); }
function cerrarModal(id) { document.getElementById(id).classList.add("oculto"); }

// ---------------------------------------------------------------------------
// Recordatorios
// ---------------------------------------------------------------------------

async function renderRecordatorios() {
  const cont = document.getElementById("lista-recordatorios");
  const items = await api("GET", "/api/recordatorios");
  if (!items.length) {
    cont.innerHTML = '<p class="sin-datos">No hay recordatorios pendientes. 🎉</p>';
    return;
  }
  cont.innerHTML = items.map((r) => {
    const cliente = [r.cliente_nombre, r.cliente_apellido].filter(Boolean).join(" ") || "—";
    return `
      <div class="recordatorio ${r.vencido ? "vencido" : ""}">
        <div class="info">
          <span><strong>${esc(r.tipo_label)}</strong> — ${esc(r.pedido_descripcion)} (${esc(cliente)})</span>
          <span class="fecha">${r.vencido ? "Venció el" : "Para el"} ${fmtFecha(r.fecha)}</span>
        </div>
        <button class="btn btn-mini" data-cumplir="${r.id}">Marcar hecho</button>
      </div>`;
  }).join("");
}

// ---------------------------------------------------------------------------
// Pedidos
// ---------------------------------------------------------------------------

function badgeEstatus(estatus) {
  const label = CONFIG.estatus_label[estatus] || estatus;
  return `<span class="badge badge-${esc(estatus)}">${esc(label)}</span>`;
}

async function renderPedidos() {
  const filtro = document.getElementById("filtro-estatus").value;
  const url = filtro ? `/api/pedidos?estatus=${encodeURIComponent(filtro)}` : "/api/pedidos";
  const pedidos = await api("GET", url);
  const tbody = document.querySelector("#tabla-pedidos tbody");

  if (!pedidos.length) {
    tbody.innerHTML = '<tr><td colspan="9" class="sin-datos">No hay pedidos.</td></tr>';
    return;
  }

  const esUltimo = (estatus) => CONFIG.estatus.indexOf(estatus) === CONFIG.estatus.length - 1;

  tbody.innerHTML = pedidos.map((p) => `
    <tr>
      <td>${esc(nombreCliente(p))}</td>
      <td>${esc(p.descripcion)}</td>
      <td>${p.cantidad ?? "—"}</td>
      <td>${fmtMonto(p.monto)}</td>
      <td>${fmtFecha(p.fecha_evento)}</td>
      <td>${fmtFecha(p.fecha_objetivo_entrega)}</td>
      <td>${badgeEstatus(p.estatus)}</td>
      <td class="${p.pagado ? "pago-si" : "pago-no"}">${p.pagado ? "Sí" : "No"}</td>
      <td>
        <div class="acciones-celda">
          ${esUltimo(p.estatus) ? "" : `<button class="btn btn-mini btn-primario" data-avanzar="${p.id}">Avanzar ▸</button>`}
          <button class="btn btn-mini" data-estatus="${p.id}" data-estatus-actual="${esc(p.estatus)}">Estatus</button>
          <button class="btn btn-mini" data-pagado="${p.id}" data-pagado-valor="${p.pagado}">${p.pagado ? "Marcar impago" : "Marcar pagado"}</button>
          <button class="btn btn-mini" data-editar-pedido="${p.id}">Editar</button>
          <button class="btn btn-mini btn-peligro" data-eliminar-pedido="${p.id}">Eliminar</button>
        </div>
      </td>
    </tr>`).join("");
}

function opcionesClientesSelect(seleccionado) {
  const opts = ['<option value="">— Sin cliente —</option>'];
  for (const c of CLIENTES) {
    const nombre = [c.nombre, c.apellido].filter(Boolean).join(" ");
    const sel = String(c.id) === String(seleccionado) ? " selected" : "";
    opts.push(`<option value="${c.id}"${sel}>${esc(nombre)}</option>`);
  }
  return opts.join("");
}

function abrirModalPedido(pedido) {
  document.getElementById("titulo-modal-pedido").textContent = pedido ? "Editar pedido" : "Nuevo pedido";
  document.getElementById("pedido-id").value = pedido ? pedido.id : "";
  document.getElementById("pedido-cliente").innerHTML = opcionesClientesSelect(pedido ? pedido.cliente_id : "");
  document.getElementById("pedido-descripcion").value = pedido ? (pedido.descripcion || "") : "";
  document.getElementById("pedido-cantidad").value = pedido && pedido.cantidad != null ? pedido.cantidad : "";
  document.getElementById("pedido-monto").value = pedido && pedido.monto != null ? pedido.monto : "";
  document.getElementById("pedido-fecha-evento").value = pedido ? (pedido.fecha_evento || "") : "";
  document.getElementById("pedido-notas").value = pedido ? (pedido.notas || "") : "";
  abrirModal("modal-pedido");
}

async function guardarPedido(evento) {
  evento.preventDefault();
  const id = document.getElementById("pedido-id").value;
  const body = {
    cliente_id: document.getElementById("pedido-cliente").value || null,
    descripcion: document.getElementById("pedido-descripcion").value,
    cantidad: document.getElementById("pedido-cantidad").value,
    monto: document.getElementById("pedido-monto").value,
    fecha_evento: document.getElementById("pedido-fecha-evento").value,
    notas: document.getElementById("pedido-notas").value,
  };
  try {
    if (id) await api("PUT", `/api/pedidos/${id}`, body);
    else await api("POST", "/api/pedidos", body);
    cerrarModal("modal-pedido");
    toast("Pedido guardado");
    await Promise.all([renderPedidos(), renderRecordatorios()]);
  } catch (e) { toast(e.message, true); }
}

// ---------------------------------------------------------------------------
// Clientes
// ---------------------------------------------------------------------------

async function cargarClientes() {
  CLIENTES = await api("GET", "/api/clientes");
}

async function renderClientes() {
  await cargarClientes();
  const tbody = document.querySelector("#tabla-clientes tbody");
  if (!CLIENTES.length) {
    tbody.innerHTML = '<tr><td colspan="5" class="sin-datos">No hay clientes.</td></tr>';
    return;
  }
  tbody.innerHTML = CLIENTES.map((c) => {
    const nombre = [c.nombre, c.apellido].filter(Boolean).join(" ");
    return `
      <tr>
        <td>${esc(nombre)}</td>
        <td>${esc(c.telefono) || "—"}</td>
        <td>${esc(c.email) || "—"}</td>
        <td>${esc(c.notas) || "—"}</td>
        <td>
          <div class="acciones-celda">
            <button class="btn btn-mini" data-historial="${c.id}" data-nombre="${esc(nombre)}">Historial</button>
            <button class="btn btn-mini" data-editar-cliente="${c.id}">Editar</button>
            <button class="btn btn-mini btn-peligro" data-eliminar-cliente="${c.id}">Eliminar</button>
          </div>
        </td>
      </tr>`;
  }).join("");
}

function abrirModalCliente(cliente) {
  document.getElementById("titulo-modal-cliente").textContent = cliente ? "Editar cliente" : "Nuevo cliente";
  document.getElementById("cliente-id").value = cliente ? cliente.id : "";
  document.getElementById("cliente-nombre").value = cliente ? (cliente.nombre || "") : "";
  document.getElementById("cliente-apellido").value = cliente ? (cliente.apellido || "") : "";
  document.getElementById("cliente-telefono").value = cliente ? (cliente.telefono || "") : "";
  document.getElementById("cliente-email").value = cliente ? (cliente.email || "") : "";
  document.getElementById("cliente-notas").value = cliente ? (cliente.notas || "") : "";
  abrirModal("modal-cliente");
}

async function guardarCliente(evento) {
  evento.preventDefault();
  const id = document.getElementById("cliente-id").value;
  const body = {
    nombre: document.getElementById("cliente-nombre").value,
    apellido: document.getElementById("cliente-apellido").value,
    telefono: document.getElementById("cliente-telefono").value,
    email: document.getElementById("cliente-email").value,
    notas: document.getElementById("cliente-notas").value,
  };
  try {
    if (id) await api("PUT", `/api/clientes/${id}`, body);
    else await api("POST", "/api/clientes", body);
    cerrarModal("modal-cliente");
    toast("Cliente guardado");
    await renderClientes();
  } catch (e) { toast(e.message, true); }
}

async function mostrarHistorial(clienteId, nombre) {
  const cliente = await api("GET", `/api/clientes/${clienteId}`);
  document.getElementById("titulo-historial").textContent = `Historial de ${nombre}`;
  const cont = document.getElementById("contenido-historial");
  const pedidos = cliente.historial || [];
  if (!pedidos.length) {
    cont.innerHTML = '<p class="sin-datos">Este cliente no tiene pedidos.</p>';
  } else {
    cont.innerHTML = pedidos.map((p) => `
      <div class="historial-item">
        <div class="desc">${esc(p.descripcion)}</div>
        <div class="meta">
          ${badgeEstatus(p.estatus)} ·
          Evento: ${fmtFecha(p.fecha_evento)} ·
          Monto: ${fmtMonto(p.monto)} ·
          ${p.pagado ? "Pagado" : "Pendiente de pago"}
        </div>
      </div>`).join("");
  }
  abrirModal("modal-historial");
}

// ---------------------------------------------------------------------------
// Correo del proveedor
// ---------------------------------------------------------------------------

async function revisarCorreo() {
  const btn = document.getElementById("btn-revisar-correo");
  const seccion = document.getElementById("seccion-correo");
  const meta = document.getElementById("correo-meta");
  const resumen = document.getElementById("correo-resumen");

  btn.disabled = true;
  const textoOriginal = btn.textContent;
  btn.textContent = "Leyendo correo…";
  try {
    const data = await api("POST", "/api/correo/revisar");
    seccion.classList.remove("oculto");
    meta.textContent = `${data.correos_leidos} correo(s) leído(s) · ${data.pedidos_abiertos} pedido(s) abierto(s)`;
    resumen.textContent = data.resumen;
    seccion.scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (e) {
    toast(e.message, true);
  } finally {
    btn.disabled = false;
    btn.textContent = textoOriginal;
  }
}

// ---------------------------------------------------------------------------
// Estatus (cambio manual)
// ---------------------------------------------------------------------------

function abrirModalEstatus(pedidoId, estatusActual) {
  document.getElementById("estatus-pedido-id").value = pedidoId;
  const sel = document.getElementById("estatus-select");
  sel.innerHTML = CONFIG.estatus.map((e) =>
    `<option value="${e}"${e === estatusActual ? " selected" : ""}>${esc(CONFIG.estatus_label[e] || e)}</option>`
  ).join("");
  abrirModal("modal-estatus");
}

async function guardarEstatus() {
  const id = document.getElementById("estatus-pedido-id").value;
  const estatus = document.getElementById("estatus-select").value;
  try {
    await api("POST", `/api/pedidos/${id}/estatus`, { estatus });
    cerrarModal("modal-estatus");
    toast("Estatus actualizado");
    await Promise.all([renderPedidos(), renderRecordatorios()]);
  } catch (e) { toast(e.message, true); }
}

// ---------------------------------------------------------------------------
// Eventos
// ---------------------------------------------------------------------------

function conectarEventos() {
  // Pestañas
  document.querySelectorAll(".tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab").forEach((b) => b.classList.remove("activo"));
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("activo"));
      btn.classList.add("activo");
      document.getElementById("tab-" + btn.dataset.tab).classList.add("activo");
    });
  });

  // Filtro y botones de "nuevo"
  document.getElementById("filtro-estatus").addEventListener("change", renderPedidos);
  document.getElementById("btn-nuevo-pedido").addEventListener("click", () => abrirModalPedido(null));
  document.getElementById("btn-nuevo-cliente").addEventListener("click", () => abrirModalCliente(null));

  // Revisar correo del proveedor
  document.getElementById("btn-revisar-correo").addEventListener("click", revisarCorreo);

  // Formularios
  document.getElementById("form-pedido").addEventListener("submit", guardarPedido);
  document.getElementById("form-cliente").addEventListener("submit", guardarCliente);
  document.getElementById("btn-guardar-estatus").addEventListener("click", guardarEstatus);

  // Cerrar modales (botones [data-cerrar-modal] y clic en el fondo)
  document.querySelectorAll("[data-cerrar-modal]").forEach((btn) => {
    btn.addEventListener("click", () => btn.closest(".modal").classList.add("oculto"));
  });
  document.querySelectorAll(".modal").forEach((m) => {
    m.addEventListener("click", (e) => { if (e.target === m) m.classList.add("oculto"); });
  });

  // Delegación de clics en recordatorios
  document.getElementById("lista-recordatorios").addEventListener("click", async (e) => {
    const id = e.target.dataset.cumplir;
    if (!id) return;
    try {
      await api("POST", `/api/recordatorios/${id}/cumplir`);
      toast("Recordatorio marcado como hecho");
      await renderRecordatorios();
    } catch (err) { toast(err.message, true); }
  });

  // Delegación de clics en la tabla de pedidos
  document.querySelector("#tabla-pedidos tbody").addEventListener("click", async (e) => {
    const t = e.target;
    try {
      if (t.dataset.avanzar) {
        await api("POST", `/api/pedidos/${t.dataset.avanzar}/avanzar`);
        toast("Pedido avanzado");
        await Promise.all([renderPedidos(), renderRecordatorios()]);
      } else if (t.dataset.estatus) {
        abrirModalEstatus(t.dataset.estatus, t.dataset.estatusActual);
      } else if (t.dataset.pagado) {
        const nuevo = t.dataset.pagadoValor === "1" ? false : true;
        await api("POST", `/api/pedidos/${t.dataset.pagado}/pagado`, { pagado: nuevo });
        await renderPedidos();
      } else if (t.dataset.editarPedido) {
        const p = await api("GET", `/api/pedidos/${t.dataset.editarPedido}`);
        abrirModalPedido(p);
      } else if (t.dataset.eliminarPedido) {
        if (confirm("¿Eliminar este pedido y sus recordatorios?")) {
          await api("DELETE", `/api/pedidos/${t.dataset.eliminarPedido}`);
          toast("Pedido eliminado");
          await Promise.all([renderPedidos(), renderRecordatorios()]);
        }
      }
    } catch (err) { toast(err.message, true); }
  });

  // Delegación de clics en la tabla de clientes
  document.querySelector("#tabla-clientes tbody").addEventListener("click", async (e) => {
    const t = e.target;
    try {
      if (t.dataset.historial) {
        await mostrarHistorial(t.dataset.historial, t.dataset.nombre);
      } else if (t.dataset.editarCliente) {
        const c = CLIENTES.find((x) => String(x.id) === t.dataset.editarCliente);
        abrirModalCliente(c);
      } else if (t.dataset.eliminarCliente) {
        if (confirm("¿Eliminar este cliente?")) {
          await api("DELETE", `/api/clientes/${t.dataset.eliminarCliente}`);
          toast("Cliente eliminado");
          await renderClientes();
        }
      }
    } catch (err) { toast(err.message, true); }
  });
}

// ---------------------------------------------------------------------------
// Arranque
// ---------------------------------------------------------------------------

async function init() {
  try {
    CONFIG = await api("GET", "/api/config");
    // Llenar el filtro de estatus
    const filtro = document.getElementById("filtro-estatus");
    for (const e of CONFIG.estatus) {
      const opt = document.createElement("option");
      opt.value = e;
      opt.textContent = CONFIG.estatus_label[e] || e;
      filtro.appendChild(opt);
    }
    conectarEventos();
    await cargarClientes();
    await Promise.all([renderRecordatorios(), renderPedidos(), renderClientes()]);
  } catch (e) {
    toast("Error al cargar el dashboard: " + e.message, true);
  }
}

document.addEventListener("DOMContentLoaded", init);
