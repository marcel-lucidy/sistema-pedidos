# Sistema de Gestión de Pedidos — CLAUDE.md

## Descripción del proyecto
App local para gestionar el ciclo completo de pedidos de productos personalizados.
Sin servidores en la nube. Sin suscripciones. Todo corre en la máquina del usuario.
Volumen: ~10 pedidos al mes.

## Stack

- **Backend:** Python 3 + Flask
- **Base de datos:** SQLite (archivo `pedidos.db`, en la raíz del proyecto)
- **Frontend:** HTML + CSS + JavaScript vanilla (sin frameworks)
- **Correo:** Python `imaplib` (IMAP directo, sin OAuth)
- **IA:** Anthropic Python SDK (solo para el botón de revisión de correo del proveedor)

## Estructura de carpetas

```
pedidos-app/
├── pedidos.db           # base de datos SQLite (se crea sola)
├── db.py                # conexión y creación de tablas
├── app.py               # servidor Flask (rutas del backend)
├── logic/
│   ├── pedidos.py       # lógica de pedidos (CRUD + cambio de estatus)
│   ├── clientes.py      # lógica de clientes (CRUD + historial)
│   ├── recordatorios.py # cálculo y gestión de recordatorios
│   └── correo.py        # lectura de correo IMAP + resumen con Claude
├── static/
│   ├── style.css
│   └── app.js
└── templates/
    └── index.html       # dashboard principal
```

## Reglas de desarrollo

1. **Código simple y legible.** Este es un proyecto personal pequeño, no una startup. Sin abstracciones innecesarias.
2. **Todo en español.** Labels, mensajes, nombres de columnas, comentarios en el código: español.
3. **No usar ORMs.** Usar SQL directo con `sqlite3` de Python. Más claro y sin dependencias.
4. **No instalar librerías innecesarias.** Solo Flask, anthropic, y la stdlib de Python.
5. **El dashboard corre en `http://localhost:5000`.** El usuario lo abre en su browser.
6. **`pedidos.db` nunca se sube a ningún lado.** Está en `.gitignore`.

## Base de datos — tablas

### clientes
```sql
id INTEGER PRIMARY KEY AUTOINCREMENT,
nombre TEXT NOT NULL,
apellido TEXT,
telefono TEXT,
email TEXT,
notas TEXT
```

### pedidos
```sql
id INTEGER PRIMARY KEY AUTOINCREMENT,
cliente_id INTEGER REFERENCES clientes(id),
descripcion TEXT NOT NULL,
cantidad INTEGER,
monto REAL,
fecha_evento TEXT,               -- ISO: YYYY-MM-DD
fecha_objetivo_entrega TEXT,     -- fecha_evento - 10 días (parametrizable)
fecha_muestra_enviada TEXT,
fecha_muestra_aprobada TEXT,
fecha_orden_proveedor TEXT,
fecha_shipping TEXT,
fecha_entrega TEXT,
fecha_recordatorio_pago TEXT,    -- fecha_evento + 7 días
estatus TEXT DEFAULT 'ingresado', -- ver lista de estatus
pagado INTEGER DEFAULT 0,        -- 0 = no, 1 = sí
notas TEXT
```

### recordatorios
```sql
id INTEGER PRIMARY KEY AUTOINCREMENT,
pedido_id INTEGER REFERENCES pedidos(id),
tipo TEXT,      -- 'muestra' | 'aprobacion' | 'orden_proveedor' | 'shipping' | 'entrega' | 'pago'
fecha TEXT,     -- ISO: YYYY-MM-DD
cumplido INTEGER DEFAULT 0   -- 0 = pendiente, 1 = cumplido
```

## Estatus válidos del pedido (en orden)
```
ingresado → muestra_enviada → muestra_aprobada → orden_enviada → esperando_shipping → entregado → cobrado
```

## Parámetros configurables
- `DIAS_MARGEN_ENTREGA = 10`  → fecha_objetivo_entrega = fecha_evento - 10 días
- `DIAS_RECORDATORIO_PAGO = 7` → fecha_recordatorio_pago = fecha_evento + 7 días

## Correo del proveedor (IMAP)
- La lectura de correo es **100% manual**: solo se dispara cuando el usuario presiona el botón.
- Usar `imaplib` + `email` de la stdlib. Sin OAuth. Credenciales en variables de entorno (`.env`).
- Los mails se pasan a Claude (claude-sonnet-4-6) para que devuelva un resumen por pedido abierto.
- El resumen se muestra en el dashboard, no se guarda en la base de datos.

## Variables de entorno (.env)
```
ANTHROPIC_API_KEY=sk-...
MAIL_HOST=imap.gmail.com
MAIL_USER=tucorreo@gmail.com
MAIL_PASS=tu_app_password
MAIL_PROVEEDOR=correo@proveedor.com
```

## Cómo correr la app
```bash
pip install flask anthropic python-dotenv
python app.py
# Abrir http://localhost:5000
```
