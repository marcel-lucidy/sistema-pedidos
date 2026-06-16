#!/usr/bin/env bash
# Instala dependencias y levanta el Sistema de Gestión de Pedidos.
# Uso:  ./run.sh
set -e

cd "$(dirname "$0")"

# 1. Verificar que haya Python 3
if command -v python3 >/dev/null 2>&1; then
  PY=python3
elif command -v python >/dev/null 2>&1; then
  PY=python
else
  echo "❌ No se encontró Python. Instalá Python 3.8+ desde"
  echo "   https://www.python.org/downloads/  y volvé a correr ./run.sh"
  exit 1
fi

# 2. Crear el entorno virtual si no existe
if [ ! -d ".venv" ]; then
  echo "📦 Creando entorno virtual (.venv)…"
  "$PY" -m venv .venv
fi

# 3. Instalar dependencias
echo "⬇️  Instalando dependencias…"
.venv/bin/python -m pip install --quiet --upgrade pip
.venv/bin/python -m pip install --quiet -r requirements.txt

# 4. Elegir un puerto libre (en macOS el 5000 suele estar ocupado por AirPlay)
PORT=$(.venv/bin/python - <<'PY'
import socket
elegido = 5000
for p in range(5000, 5051):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.3)
        try:
            s.connect(("127.0.0.1", p))   # conectó => puerto ocupado
        except OSError:
            elegido = p                   # nadie escucha => libre
            break
print(elegido)
PY
)
export PORT
URL="http://127.0.0.1:$PORT"

# 5. Abrir el navegador (cuando el server ya arrancó)
if command -v open >/dev/null 2>&1; then ABRIR="open";          # macOS
elif command -v xdg-open >/dev/null 2>&1; then ABRIR="xdg-open"; # Linux
else ABRIR=""; fi
if [ -n "$ABRIR" ]; then ( sleep 2; "$ABRIR" "$URL" >/dev/null 2>&1 ) & fi

echo ""
echo "✅ Listo. Abriendo $URL"
echo "   (si no abre solo, copiá esa URL en tu navegador)"
echo "   Para detener el servidor: Ctrl+C"
echo ""

# 6. Levantar el servidor en primer plano (Ctrl+C lo detiene)
exec .venv/bin/python app.py
