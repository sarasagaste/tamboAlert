"""Excepciones propias de TamboAlert.

Cada regla de negocio que se incumple lanza una excepción con un mensaje
claro; el menú las captura y se las muestra al usuario sin cerrar el programa.
"""


class TamboAlertError(Exception):
    """Clase base de todas las excepciones del sistema."""


class DatoInvalidoError(TamboAlertError):
    """Un dato ingresado no cumple el formato o el rango permitido."""


class CodigoDuplicadoError(TamboAlertError):
    """Se intenta registrar un lote con un código que ya existe (HU01)."""


class LoteNoEncontradoError(TamboAlertError):
    """No existe un lote con el código indicado."""


class LoteVencidoError(TamboAlertError):
    """Se intenta vender un lote vencido: la venta queda bloqueada (HU09)."""


class LoteCerradoError(TamboAlertError):
    """Se intenta operar con un lote cuyo stock ya llegó a 0 (HU09)."""


class StockInsuficienteError(TamboAlertError):
    """La cantidad pedida supera el stock disponible (HU06, HU09)."""


class DescuentoNoAplicableError(TamboAlertError):
    """El lote no admite descuento o el descuento ya fue aplicado (HU05)."""


class MotivoMermaInvalidoError(TamboAlertError):
    """El motivo de la merma no corresponde al estado del lote (HU06)."""
