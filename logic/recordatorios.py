"""Cálculo y gestión de recordatorios.

Un recordatorio es una fecha en la que conviene revisar/avanzar un pedido.
El sistema genera automáticamente los recordatorios para los que conoce fecha:

  - 'entrega' → fecha_objetivo_entrega (fecha_evento - DIAS_MARGEN_ENTREGA)
  - 'pago'    → fecha_recordatorio_pago (fecha_evento + DIAS_RECORDATORIO_PAGO)

Los demás tipos del workflow ('muestra', 'aprobacion', 'orden_proveedor',
'shipping') se marcan como cumplidos a medida que el pedido avanza de estatus;
no se generan con fecha automática porque el sistema no la calcula.

SQL directo con sqlite3, sin ORM (regla del proyecto).
"""

from datetime import date

from db import get_conn

# Etiquetas legibles de cada tipo de recordatorio.
TIPO_LABEL = {
    "muestra": "Enviar muestra",
    "aprobacion": "Aprobación de muestra",
    "orden_proveedor": "Orden al proveedor",
    "shipping": "Seguimiento de shipping",
    "entrega": "Entrega",
    "pago": "Cobro / pago",
}


def _upsert(conn, pedido_id, tipo, fecha):
    """Crea o actualiza el recordatorio (pedido_id, tipo) con la fecha dada,
    preservando el flag `cumplido` si el recordatorio ya existía."""
    fila = conn.execute(
        "SELECT id FROM recordatorios WHERE pedido_id = ? AND tipo = ?",
        (pedido_id, tipo),
    ).fetchone()
    if fila:
        conn.execute(
            "UPDATE recordatorios SET fecha = ? WHERE id = ?",
            (fecha, fila["id"]),
        )
    else:
        conn.execute(
            """
            INSERT INTO recordatorios (pedido_id, tipo, fecha, cumplido)
            VALUES (?, ?, ?, 0)
            """,
            (pedido_id, tipo, fecha),
        )


def generar_para_pedido(pedido_id):
    """(Re)genera los recordatorios automáticos de un pedido a partir de sus
    fechas. Preserva el estado `cumplido` de los recordatorios existentes.

    Si una fecha no está disponible, elimina ese recordatorio (si existía).
    """
    conn = get_conn()
    pedido = conn.execute(
        """
        SELECT fecha_objetivo_entrega, fecha_recordatorio_pago
          FROM pedidos WHERE id = ?
        """,
        (pedido_id,),
    ).fetchone()
    if not pedido:
        conn.close()
        return

    fechas = {
        "entrega": pedido["fecha_objetivo_entrega"],
        "pago": pedido["fecha_recordatorio_pago"],
    }
    for tipo, fecha in fechas.items():
        if fecha:
            _upsert(conn, pedido_id, tipo, fecha)
        else:
            conn.execute(
                "DELETE FROM recordatorios WHERE pedido_id = ? AND tipo = ?",
                (pedido_id, tipo),
            )

    conn.commit()
    conn.close()


def recordatorios_de_pedido(pedido_id):
    """Devuelve los recordatorios de un pedido, ordenados por fecha."""
    conn = get_conn()
    filas = conn.execute(
        """
        SELECT * FROM recordatorios
         WHERE pedido_id = ?
         ORDER BY COALESCE(fecha, '') ASC
        """,
        (pedido_id,),
    ).fetchall()
    conn.close()
    return [dict(f) for f in filas]


def listar_pendientes():
    """Devuelve todos los recordatorios pendientes (cumplido = 0) con datos del
    pedido y del cliente, ordenados por fecha (los más próximos/vencidos primero).

    Cada fila incluye un campo extra `vencido` (True si la fecha ya pasó).
    """
    hoy = date.today().isoformat()
    conn = get_conn()
    filas = conn.execute(
        """
        SELECT r.*,
               p.descripcion AS pedido_descripcion,
               p.estatus     AS pedido_estatus,
               c.nombre      AS cliente_nombre,
               c.apellido    AS cliente_apellido
          FROM recordatorios r
          JOIN pedidos  p ON p.id = r.pedido_id
          LEFT JOIN clientes c ON c.id = p.cliente_id
         WHERE r.cumplido = 0
           AND r.fecha IS NOT NULL AND r.fecha <> ''
         ORDER BY r.fecha ASC
        """
    ).fetchall()
    conn.close()

    resultado = []
    for f in filas:
        d = dict(f)
        d["vencido"] = d["fecha"] <= hoy
        d["tipo_label"] = TIPO_LABEL.get(d["tipo"], d["tipo"])
        resultado.append(d)
    return resultado


def marcar_cumplido(recordatorio_id):
    """Marca un recordatorio como cumplido por su id."""
    conn = get_conn()
    conn.execute(
        "UPDATE recordatorios SET cumplido = 1 WHERE id = ?", (recordatorio_id,)
    )
    conn.commit()
    conn.close()


def marcar_cumplido_por_tipo(pedido_id, tipo):
    """Marca como cumplido el recordatorio de un tipo dado para un pedido.
    Si no existe, no hace nada (se invoca al avanzar de estatus)."""
    conn = get_conn()
    conn.execute(
        "UPDATE recordatorios SET cumplido = 1 WHERE pedido_id = ? AND tipo = ?",
        (pedido_id, tipo),
    )
    conn.commit()
    conn.close()
