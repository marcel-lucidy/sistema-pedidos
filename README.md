# 📦 Sistema de Gestión de Pedidos

App local para gestionar el ciclo completo de pedidos de productos personalizados:
desde que entra el pedido hasta que se cobra. **Todo corre en tu máquina** — sin
servidores en la nube, sin suscripciones, sin cuentas.

Pensada para volúmenes chicos (~10 pedidos al mes), código simple y legible.

## ✨ Características

- **Clientes**: alta/baja/edición + historial de pedidos por cliente.
- **Pedidos**: CRUD completo, con cálculo automático de fechas:
  - fecha objetivo de entrega = fecha del evento − 10 días
  - recordatorio de pago = fecha del evento + 7 días
- **Estatus del pedido** en orden, con botón para avanzar paso a paso:
  `ingresado → muestra_enviada → muestra_aprobada → orden_enviada → esperando_shipping → entregado → cobrado`
- **Recordatorios** automáticos (entrega y cobro), con resaltado de vencidos.
- **Revisión de correo del proveedor** (opcional): lee tu casilla por IMAP y usa
  Claude para resumir el estado de cada pedido abierto.
- **Dashboard web** en HTML/CSS/JS vanilla, sin frameworks.

## 🧱 Stack

Python 3 + Flask · SQLite (sin ORM) · HTML/CSS/JS vanilla · IMAP (`imaplib`) · Anthropic SDK.

## 🚀 Instalación

Necesitás **Python 3.8+**.

```bash
# 1. Cloná el repo
git clone https://github.com/marcel-lucidy/sistema-pedidos.git
cd sistema-pedidos

# 2. Creá un entorno virtual e instalá las dependencias
python3 -m venv .venv
source .venv/bin/activate        # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## ▶️ Cómo correr

```bash
python app.py
# Abrí http://127.0.0.1:5000 en tu navegador
```

La base de datos `pedidos.db` se crea sola la primera vez.

> **⚠️ macOS y el puerto 5000:** en Mac el *AirPlay Receiver* suele ocupar el
> puerto 5000 y tu navegador llega a AirPlay en vez de a la app. Si no abre nada,
> corré la app en otro puerto:
> ```bash
> PORT=5001 python app.py        # luego abrí http://127.0.0.1:5001
> ```
> O desactivá *AirPlay Receiver* en Ajustes del Sistema → General → AirDrop y Handoff.

## ✉️ Correo del proveedor (opcional)

El botón "Revisar correo del proveedor" es **100% manual** y solo funciona si
configurás tus credenciales. Copiá el archivo de ejemplo y completalo:

```bash
cp .env.example .env
```

```env
ANTHROPIC_API_KEY=sk-...
MAIL_HOST=imap.gmail.com
MAIL_USER=tucorreo@gmail.com
MAIL_PASS=tu_app_password        # en Gmail: una "app password", no tu clave normal
MAIL_PROVEEDOR=correo@proveedor.com
```

El `.env` **no se sube** (está en `.gitignore`). Si no lo configurás, la app
funciona igual — solo ese botón te avisará que faltan credenciales.

## 📁 Estructura

```
sistema-pedidos/
├── app.py               # servidor Flask (rutas + API JSON)
├── db.py                # conexión y creación de tablas SQLite
├── config.py            # parámetros (días de margen, estatus, modelo de IA)
├── logic/
│   ├── pedidos.py       # CRUD de pedidos + cambio de estatus + fechas
│   ├── clientes.py      # CRUD de clientes + historial
│   ├── recordatorios.py # generación y gestión de recordatorios
│   └── correo.py        # lectura IMAP + resumen con Claude
├── templates/
│   └── index.html       # dashboard
├── static/
│   ├── style.css
│   └── app.js
├── requirements.txt
└── .env.example
```

## 🔒 Datos

Todo es local. `pedidos.db` y `.env` están en `.gitignore` y **nunca** se suben.
Para empezar de cero, borrá `pedidos.db` y volvé a correr la app.

## 📄 Licencia

[MIT](LICENSE) — usá, copiá y modificá libremente.
