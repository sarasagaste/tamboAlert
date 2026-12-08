"""Crea lotes_tamboalert.json con 5 lotes de ejemplo (fechas relativas a hoy).

Útil para grabar el video: ejecutar  python datos_ejemplo.py  y luego  python main.py
"""
from datetime import date, timedelta

from tamboalert.fabrica import LoteFactory
from tamboalert.inventario import Inventario
from tamboalert.menu import ARCHIVO_DATOS

hoy = date.today()
inv = Inventario()
for tipo, cod, prod, cant, precio, dias in (
        ("1", "L001", "Sándwich de pollo", 12, 6.50, 1),
        ("1", "L002", "Yogurt natural", 20, 4.20, 3),
        ("1", "L003", "Empanada de carne", 8, 4.50, -1),
        ("2", "L004", "Galletas de avena", 40, 2.80, 22),
        ("2", "L005", "Pan de molde", 15, 7.90, 42)):
    inv.registrar_lote(LoteFactory.crear_lote(tipo, cod, prod, cant, precio,
                                              hoy + timedelta(days=dias)))
inv.guardar(ARCHIVO_DATOS)
print(f"Se creó {ARCHIVO_DATOS} con {len(inv.lotes)} lotes de ejemplo.")
