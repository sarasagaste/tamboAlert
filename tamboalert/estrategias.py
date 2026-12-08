"""Patrón Strategy: reglas de descuento por liquidación (HU05).

Cada tipo de lote usa una estrategia distinta. Para cambiar los porcentajes,
o agregar un tipo nuevo, solo se crea otra estrategia, sin tocar la clase Lote.
"""
from abc import ABC, abstractmethod

OPTIMO = "ÓPTIMO"
ALERTA = "ALERTA DE PROMOCIÓN"
URGENTE = "URGENTE LIQUIDACIÓN"
VENCIDO = "VENCIDO"

ESTADOS = (VENCIDO, URGENTE, ALERTA, OPTIMO)


class EstrategiaDescuento(ABC):
    """Interfaz común de las estrategias de descuento."""

    @abstractmethod
    def porcentaje(self, estado):
        """Devuelve el porcentaje de descuento (0-100) para un estado."""


class DescuentoRefrigerado(EstrategiaDescuento):
    """Refrigerado: 15 % en Alerta y 40 % en Urgente."""

    _TABLA = {ALERTA: 15, URGENTE: 40}

    def porcentaje(self, estado):
        return self._TABLA.get(estado, 0)


class DescuentoSeco(EstrategiaDescuento):
    """Seco: 10 % en Alerta y 30 % en Urgente."""

    _TABLA = {ALERTA: 10, URGENTE: 30}

    def porcentaje(self, estado):
        return self._TABLA.get(estado, 0)
