"""Servidor Flask del sistema de gestión de pedidos.

Expone el dashboard en http://localhost:5000 y una API JSON sencilla para
clientes, pedidos y recordatorios. La lógica vive en el paquete `logic/`.
"""

import os

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

from db import init_db
from config import ESTATUS, ESTATUS_LABEL
from logic import clientes, pedidos, recordatorios, correo

load_dotenv()  # carga el .env si existe

app = Flask(__name__)
init_db()  # crea las tablas si no existen


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _a_int(valor):
    """Convierte a int, o None si está vacío/ausente."""
    if valor is None or valor == "":
        return None
    return int(valor)


def _a_float(valor):
    """Convierte a float, o None si está vacío/ausente."""
    if valor is None or valor == "":
        return None
    return float(valor)


def _texto(valor):
    """Devuelve el texto sin espacios, o None si queda vacío."""
    if valor is None:
        return None
    valor = str(valor).strip()
    return valor or None


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/config")
def api_config():
    """Estatus válidos y sus etiquetas, para que el frontend arme los menús."""
    return jsonify({
        "estatus": ESTATUS,
        "estatus_label": ESTATUS_LABEL,
    })


# ---------------------------------------------------------------------------
# Clientes
# ---------------------------------------------------------------------------

@app.route("/api/clientes", methods=["GET"])
def api_listar_clientes():
    return jsonify(clientes.listar_clientes())


@app.route("/api/clientes", methods=["POST"])
def api_crear_cliente():
    d = request.get_json(force=True)
    nombre = _texto(d.get("nombre"))
    if not nombre:
        return jsonify({"error": "El nombre es obligatorio"}), 400
    cid = clientes.crear_cliente(
        nombre,
        _texto(d.get("apellido")),
        _texto(d.get("telefono")),
        _texto(d.get("email")),
        _texto(d.get("notas")),
    )
    return jsonify(clientes.obtener_cliente(cid)), 201


@app.route("/api/clientes/<int:cliente_id>", methods=["GET"])
def api_obtener_cliente(cliente_id):
    cliente = clientes.obtener_cliente(cliente_id)
    if not cliente:
        return jsonify({"error": "Cliente no encontrado"}), 404
    cliente["historial"] = clientes.historial_cliente(cliente_id)
    return jsonify(cliente)


@app.route("/api/clientes/<int:cliente_id>", methods=["PUT"])
def api_actualizar_cliente(cliente_id):
    if not clientes.obtener_cliente(cliente_id):
        return jsonify({"error": "Cliente no encontrado"}), 404
    d = request.get_json(force=True)
    nombre = _texto(d.get("nombre"))
    if not nombre:
        return jsonify({"error": "El nombre es obligatorio"}), 400
    clientes.actualizar_cliente(
        cliente_id,
        nombre,
        _texto(d.get("apellido")),
        _texto(d.get("telefono")),
        _texto(d.get("email")),
        _texto(d.get("notas")),
    )
    return jsonify(clientes.obtener_cliente(cliente_id))


@app.route("/api/clientes/<int:cliente_id>", methods=["DELETE"])
def api_eliminar_cliente(cliente_id):
    clientes.eliminar_cliente(cliente_id)
    return jsonify({"ok": True})


# ---------------------------------------------------------------------------
# Pedidos
# ---------------------------------------------------------------------------

@app.route("/api/pedidos", methods=["GET"])
def api_listar_pedidos():
    estatus = request.args.get("estatus") or None
    return jsonify(pedidos.listar_pedidos(estatus))


@app.route("/api/pedidos", methods=["POST"])
def api_crear_pedido():
    d = request.get_json(force=True)
    descripcion = _texto(d.get("descripcion"))
    if not descripcion:
        return jsonify({"error": "La descripción es obligatoria"}), 400
    pid = pedidos.crear_pedido(
        _a_int(d.get("cliente_id")),
        descripcion,
        _a_int(d.get("cantidad")),
        _a_float(d.get("monto")),
        _texto(d.get("fecha_evento")),
        _texto(d.get("notas")),
    )
    return jsonify(pedidos.obtener_pedido(pid)), 201


@app.route("/api/pedidos/<int:pedido_id>", methods=["GET"])
def api_obtener_pedido(pedido_id):
    pedido = pedidos.obtener_pedido(pedido_id)
    if not pedido:
        return jsonify({"error": "Pedido no encontrado"}), 404
    pedido["recordatorios"] = recordatorios.recordatorios_de_pedido(pedido_id)
    return jsonify(pedido)


@app.route("/api/pedidos/<int:pedido_id>", methods=["PUT"])
def api_actualizar_pedido(pedido_id):
    if not pedidos.obtener_pedido(pedido_id):
        return jsonify({"error": "Pedido no encontrado"}), 404
    d = request.get_json(force=True)
    descripcion = _texto(d.get("descripcion"))
    if not descripcion:
        return jsonify({"error": "La descripción es obligatoria"}), 400
    pedidos.actualizar_pedido(
        pedido_id,
        descripcion,
        _a_int(d.get("cantidad")),
        _a_float(d.get("monto")),
        _texto(d.get("fecha_evento")),
        _texto(d.get("notas")),
    )
    return jsonify(pedidos.obtener_pedido(pedido_id))


@app.route("/api/pedidos/<int:pedido_id>", methods=["DELETE"])
def api_eliminar_pedido(pedido_id):
    pedidos.eliminar_pedido(pedido_id)
    return jsonify({"ok": True})


@app.route("/api/pedidos/<int:pedido_id>/avanzar", methods=["POST"])
def api_avanzar_pedido(pedido_id):
    if not pedidos.obtener_pedido(pedido_id):
        return jsonify({"error": "Pedido no encontrado"}), 404
    nuevo = pedidos.avanzar_estatus(pedido_id)
    return jsonify({"estatus": nuevo})


@app.route("/api/pedidos/<int:pedido_id>/estatus", methods=["POST"])
def api_cambiar_estatus(pedido_id):
    if not pedidos.obtener_pedido(pedido_id):
        return jsonify({"error": "Pedido no encontrado"}), 404
    d = request.get_json(force=True)
    try:
        pedidos.cambiar_estatus(pedido_id, d.get("estatus"))
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    return jsonify(pedidos.obtener_pedido(pedido_id))


@app.route("/api/pedidos/<int:pedido_id>/pagado", methods=["POST"])
def api_marcar_pagado(pedido_id):
    if not pedidos.obtener_pedido(pedido_id):
        return jsonify({"error": "Pedido no encontrado"}), 404
    d = request.get_json(force=True)
    pedidos.marcar_pagado(pedido_id, bool(d.get("pagado")))
    return jsonify(pedidos.obtener_pedido(pedido_id))


# ---------------------------------------------------------------------------
# Recordatorios
# ---------------------------------------------------------------------------

@app.route("/api/recordatorios", methods=["GET"])
def api_listar_recordatorios():
    return jsonify(recordatorios.listar_pendientes())


@app.route("/api/recordatorios/<int:recordatorio_id>/cumplir", methods=["POST"])
def api_cumplir_recordatorio(recordatorio_id):
    recordatorios.marcar_cumplido(recordatorio_id)
    return jsonify({"ok": True})


# ---------------------------------------------------------------------------
# Correo del proveedor
# ---------------------------------------------------------------------------

@app.route("/api/correo/revisar", methods=["POST"])
def api_revisar_correo():
    """Lee el correo del proveedor y devuelve un resumen por pedido abierto."""
    try:
        return jsonify(correo.revisar_correo())
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 400


if __name__ == "__main__":
    # Puerto por defecto 5000 (según el spec). En macOS el AirPlay Receiver
    # suele ocupar el 5000, así que se puede cambiar con la variable PORT,
    # por ejemplo:  PORT=5001 python app.py
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="127.0.0.1", port=port, debug=True)
