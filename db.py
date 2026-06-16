"""Conexión a SQLite y creación de tablas.

La base de datos es un único archivo `pedidos.db` en la raíz del proyecto.
Se crea sola la primera vez que se llama a `init_db()`.
"""

import os
import sqlite3

# Ruta absoluta a pedidos.db (siempre junto a este archivo)
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pedidos.db")


def get_conn():
    """Devuelve una conexión a la base de datos.

    Las filas se devuelven como `sqlite3.Row` para poder accederlas por nombre
    de columna (fila["nombre"]) además de por índice.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    # Activar las llaves foráneas (vienen apagadas por defecto en SQLite)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Crea las tablas si no existen. Es seguro llamarla varias veces."""
    conn = get_conn()
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS clientes (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre    TEXT NOT NULL,
            apellido  TEXT,
            telefono  TEXT,
            email     TEXT,
            notas     TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS pedidos (
            id                      INTEGER PRIMARY KEY AUTOINCREMENT,
            cliente_id              INTEGER REFERENCES clientes(id),
            descripcion             TEXT NOT NULL,
            cantidad                INTEGER,
            monto                   REAL,
            fecha_evento            TEXT,             -- ISO: YYYY-MM-DD
            fecha_objetivo_entrega  TEXT,             -- fecha_evento - DIAS_MARGEN_ENTREGA
            fecha_muestra_enviada   TEXT,
            fecha_muestra_aprobada  TEXT,
            fecha_orden_proveedor   TEXT,
            fecha_shipping          TEXT,
            fecha_entrega           TEXT,
            fecha_recordatorio_pago TEXT,             -- fecha_evento + DIAS_RECORDATORIO_PAGO
            estatus                 TEXT DEFAULT 'ingresado',
            pagado                  INTEGER DEFAULT 0, -- 0 = no, 1 = sí
            notas                   TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS recordatorios (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            pedido_id INTEGER REFERENCES pedidos(id),
            tipo      TEXT,    -- muestra | aprobacion | orden_proveedor | shipping | entrega | pago
            fecha     TEXT,    -- ISO: YYYY-MM-DD
            cumplido  INTEGER DEFAULT 0  -- 0 = pendiente, 1 = cumplido
        )
        """
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print(f"Base de datos lista en: {DB_PATH}")
