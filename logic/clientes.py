"""Lógica de clientes: CRUD + historial de pedidos.

SQL directo con sqlite3, sin ORM (regla del proyecto).
"""

from db import get_conn


def crear_cliente(nombre, apellido=None, telefono=None, email=None, notas=None):
    """Crea un cliente y devuelve su id."""
    conn = get_conn()
    cur = conn.execute(
        """
        INSERT INTO clientes (nombre, apellido, telefono, email, notas)
        VALUES (?, ?, ?, ?, ?)
        """,
        (nombre, apellido, telefono, email, notas),
    )
    conn.commit()
    nuevo_id = cur.lastrowid
    conn.close()
    return nuevo_id


def obtener_cliente(cliente_id):
    """Devuelve un cliente como dict, o None si no existe."""
    conn = get_conn()
    fila = conn.execute(
        "SELECT * FROM clientes WHERE id = ?", (cliente_id,)
    ).fetchone()
    conn.close()
    return dict(fila) if fila else None


def listar_clientes():
    """Devuelve todos los clientes ordenados por nombre."""
    conn = get_conn()
    filas = conn.execute(
        "SELECT * FROM clientes ORDER BY nombre, apellido"
    ).fetchall()
    conn.close()
    return [dict(f) for f in filas]


def actualizar_cliente(cliente_id, nombre, apellido=None, telefono=None,
                       email=None, notas=None):
    """Actualiza todos los campos de un cliente."""
    conn = get_conn()
    conn.execute(
        """
        UPDATE clientes
           SET nombre = ?, apellido = ?, telefono = ?, email = ?, notas = ?
         WHERE id = ?
        """,
        (nombre, apellido, telefono, email, notas, cliente_id),
    )
    conn.commit()
    conn.close()


def eliminar_cliente(cliente_id):
    """Elimina un cliente. No toca sus pedidos (quedan con cliente_id apuntando
    a un cliente inexistente); en este proyecto chico se asume que solo se borran
    clientes sin pedidos."""
    conn = get_conn()
    conn.execute("DELETE FROM clientes WHERE id = ?", (cliente_id,))
    conn.commit()
    conn.close()


def historial_cliente(cliente_id):
    """Devuelve todos los pedidos de un cliente, del más reciente al más viejo."""
    conn = get_conn()
    filas = conn.execute(
        """
        SELECT * FROM pedidos
         WHERE cliente_id = ?
         ORDER BY COALESCE(fecha_evento, '') DESC, id DESC
        """,
        (cliente_id,),
    ).fetchall()
    conn.close()
    return [dict(f) for f in filas]
