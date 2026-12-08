# TamboAlert

Control de lotes perecibles y mermas para Tiendas Tambo+.
Trabajo Final de Fundamentos de Programación 2 (IS275), UPC.

## Requisitos
Python 3.10 o superior. No necesita librerías externas.

## Cómo ejecutar
```
python datos_ejemplo.py      # opcional: crea 5 lotes de ejemplo
python main.py               # abre el menú
python -m unittest -v        # corre las 33 pruebas unitarias
```

## Estructura
```
main.py                      punto de entrada
datos_ejemplo.py             datos de prueba para el video
tamboalert/
  modelo.py                  Lote (abstracta), LoteRefrigerado, LoteSeco, Venta, Merma
  estrategias.py             patrón Strategy: descuentos por tipo y estado
  fabrica.py                 patrón Factory Method: creación de lotes
  observador.py              patrón Observer: alertas de vencimiento
  inventario.py              Inventario: control, cálculos, reporte, archivo JSON/CSV
  excepciones.py             excepciones de las reglas de negocio
  menu.py                    menú de consola y lectura validada de datos
tests/
  test_tamboalert.py         pruebas unitarias (unittest)
```

## Reglas de negocio principales
- **RN01 Bloqueo de venta (HU09):** un lote con 0 días o menos no se puede vender.
- **RN02 Liquidación (HU05):** el descuento se calcula sobre el precio original, no se acumula y no se aplica dos veces.
- **RN03 Merma (HU06):** pérdida = cantidad × precio original; el motivo "Vencido" solo se acepta si el lote ya venció.
