"""Lógica de pedidos: CRUD + cambio de estatus + cálculo de fechas derivadas.

SQL directo con sqlite3, sin ORM (regla del proyecto).
"""

from datetime import date, timedelta

from db import get_conn
from config import (
    DIAS_MARGEN_ENTREGA,
    DIAS_RECORDATORIO_PAGO,
    ESTATUS,
)

# Al alcanzar un estatus, se estampa la fecha correspondiente con el día de hoy.
ESTATUS_A_FECHA = {
    "muestra_enviada": "fecha_muestra_enviada",
    "muestra_aprobada": "fecha_muestra_aprobada",
    "orden_enviada": "fecha_orden_proveedor",
    "esperando_shipping": "fecha_shipping",
    "entregado": "fecha_entrega",
}

# Al alcanzar un estatus, se marca cumplido el recordatorio de ese tipo.
ESTATUS_A_RECORDATORIO = {
    "muestra_enviada": "muestra",
    "muestra_aprobada": "aprobacion",
    "orden_enviada": "orden_proveedor",
    "esperando_shipping": "shipping",
    "entregado": "entrega",
    "cobrado": "pago",
}


def _calcular_fechas_derivadas(fecha_evento):
    """A partir de la fecha del evento, calcula la fecha objetivo de entrega y
    la fecha de recordatorio de pago. Devuelve (objetivo, recordatorio_pago).

    Si no hay fecha de evento, devuelve (None, None).
    """
    if not fecha_evento:
        return None, None
    ev = date.fromisoformat(fecha_evento)
    objetivo = (ev - timedelta(days=DIAS_MARGEN_ENTREGA)).isoformat()
    rec_pago = (ev + timedelta(days=DIAS_RECORDATORIO_PAGO)).isoformat()
    return objetivo, rec_pago


def crear_pedido(cliente_id, descripcion, cantidad=None, monto=None,
                 fecha_evento=None, notas=None):
    """Crea un pedido (estatus inicial 'ingresado'), calcula sus fechas
    derivadas y genera sus recordatorios. Devuelve el id del pedido nuevo.
    """
    objetivo, rec_pago = _calcular_fechas_derivadas(fecha_evento)

    conn = get_conn()
    cur = conn.execute(
        """
        INSERT INTO pedidos (
            cliente_id, descripcion, cantidad, monto,
            fecha_evento, fecha_objetivo_entrega, fecha_recordatorio_pago,
            estatus, pagado, notas
        ) VALUES (?, ?, ?, ?, ?, ?, ?, 'ingresado', 0, ?)
        """,
        (cliente_id, descripcion, cantidad, monto,
         fecha_evento, objetivo, rec_pago, notas),
    )
    conn.commit()
    pedido_id = cur.lastrowid
    conn.close()

    # Generar recordatorios para el pedido recién creado (import diferido para
    # no acoplar este módulo con recordatorios al importar).
    from logic import recordatorios
    recordatorios.generar_para_pedido(pedido_id)

    return pedido_id


def obtener_pedido(pedido_id):
    """Devuelve un pedido como dict, o None si no existe."""
    conn = get_conn()
    fila = conn.execute(
        "SELECT * FROM pedidos WHERE id = ?", (pedido_id,)
    ).fetchone()
    conn.close()
    return dict(fila) if fila else None


def listar_pedidos(estatus=None):
    """Devuelve los pedidos con el nombre del cliente incluido.

    Si se pasa `estatus`, filtra por ese estatus. Ordena por fecha objetivo de
    entrega (los más urgentes primero), dejando al final los que no tienen fecha.
    """
    conn = get_conn()
    sql = """
        SELECT p.*,
               c.nombre   AS cliente_nombre,
               c.apellido AS cliente_apellido
          FROM pedidos p
          LEFT JOIN clientes c ON c.id = p.cliente_id
    """
    params = ()
    if estatus:
        sql += " WHERE p.estatus = ?"
        params = (estatus,)
    # Las fechas vacías ('' o NULL) van al final.
    sql += """
        ORDER BY CASE WHEN p.fecha_objetivo_entrega IS NULL
                        OR p.fecha_objetivo_entrega = '' THEN 1 ELSE 0 END,
                 p.fecha_objetivo_entrega ASC,
                 p.id DESC
    """
    filas = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(f) for f in filas]


def actualizar_pedido(pedido_id, descripcion, cantidad=None, monto=None,
                      fecha_evento=None, notas=None):
    """Actualiza los campos editables de un pedido y recalcula las fechas
    derivadas a partir de la fecha de evento. Regenera los recordatorios.
    """
    objetivo, rec_pago = _calcular_fechas_derivadas(fecha_evento)

    conn = get_conn()
    conn.execute(
        """
        UPDATE pedidos
           SET descripcion = ?, cantidad = ?, monto = ?,
               fecha_evento = ?, fecha_objetivo_entrega = ?,
               fecha_recordatorio_pago = ?, notas = ?
         WHERE id = ?
        """,
        (descripcion, cantidad, monto, fecha_evento, objetivo,
         rec_pago, notas, pedido_id),
    )
    conn.commit()
    conn.close()

    # Recalcular fechas implica regenerar recordatorios.
    from logic import recordatorios
    recordatorios.generar_para_pedido(pedido_id)


def eliminar_pedido(pedido_id):
    """Elimina un pedido y sus recordatorios."""
    conn = get_conn()
    conn.execute("DELETE FROM recordatorios WHERE pedido_id = ?", (pedido_id,))
    conn.execute("DELETE FROM pedidos WHERE id = ?", (pedido_id,))
    conn.commit()
    conn.close()


def cambiar_estatus(pedido_id, nuevo_estatus):
    """Cambia el estatus de un pedido. Estampa la fecha correspondiente (hoy),
    marca cumplido el recordatorio de ese tipo y, si llega a 'cobrado', marca
    el pedido como pagado.

    Lanza ValueError si el estatus no es válido.
    """
    if nuevo_estatus not in ESTATUS:
        raise ValueError(f"Estatus inválido: {nuevo_estatus}")

    hoy = date.today().isoformat()
    conn = get_conn()

    # Estampar la fecha del hito, si corresponde.
    campo_fecha = ESTATUS_A_FECHA.get(nuevo_estatus)
    if campo_fecha:
        conn.execute(
            f"UPDATE pedidos SET {campo_fecha} = ? WHERE id = ?",
            (hoy, pedido_id),
        )

    # Actualizar el estatus (y marcar pagado si llega a 'cobrado').
    if nuevo_estatus == "cobrado":
        conn.execute(
            "UPDATE pedidos SET estatus = ?, pagado = 1 WHERE id = ?",
            (nuevo_estatus, pedido_id),
        )
    else:
        conn.execute(
            "UPDATE pedidos SET estatus = ? WHERE id = ?",
            (nuevo_estatus, pedido_id),
        )

    conn.commit()
    conn.close()

    # Marcar cumplido el recordatorio asociado a este hito.
    tipo = ESTATUS_A_RECORDATORIO.get(nuevo_estatus)
    if tipo:
        from logic import recordatorios
        recordatorios.marcar_cumplido_por_tipo(pedido_id, tipo)


def avanzar_estatus(pedido_id):
    """Mueve el pedido al siguiente estatus en orden. Si ya está en el último
    ('cobrado'), no hace nada. Devuelve el nuevo estatus (o el actual si no
    avanzó).
    """
    pedido = obtener_pedido(pedido_id)
    if not pedido:
        raise ValueError(f"No existe el pedido {pedido_id}")

    actual = pedido["estatus"]
    idx = ESTATUS.index(actual) if actual in ESTATUS else -1
    if idx < 0 or idx >= len(ESTATUS) - 1:
        return actual  # estatus desconocido o ya en el último

    siguiente = ESTATUS[idx + 1]
    cambiar_estatus(pedido_id, siguiente)
    return siguiente


def marcar_pagado(pedido_id, pagado=True):
    """Marca un pedido como pagado o no pagado."""
    conn = get_conn()
    conn.execute(
        "UPDATE pedidos SET pagado = ? WHERE id = ?",
        (1 if pagado else 0, pedido_id),
    )
    conn.commit()
    conn.close()
