"""Parámetros configurables del sistema de pedidos.

Centralizados acá para no repetir números mágicos por el código.
"""

# fecha_objetivo_entrega = fecha_evento - DIAS_MARGEN_ENTREGA
DIAS_MARGEN_ENTREGA = 10

# fecha_recordatorio_pago = fecha_evento + DIAS_RECORDATORIO_PAGO
DIAS_RECORDATORIO_PAGO = 7

# Estatus válidos del pedido, EN ORDEN.
# El orden importa: se usa para avanzar de un estatus al siguiente.
ESTATUS = [
    "ingresado",
    "muestra_enviada",
    "muestra_aprobada",
    "orden_enviada",
    "esperando_shipping",
    "entregado",
    "cobrado",
]

# Etiquetas legibles para mostrar en el dashboard.
ESTATUS_LABEL = {
    "ingresado": "Ingresado",
    "muestra_enviada": "Muestra enviada",
    "muestra_aprobada": "Muestra aprobada",
    "orden_enviada": "Orden enviada al proveedor",
    "esperando_shipping": "Esperando shipping",
    "entregado": "Entregado",
    "cobrado": "Cobrado",
}

# Modelo de Claude para el resumen de correo del proveedor.
MODELO_CLAUDE = "claude-sonnet-4-6"
