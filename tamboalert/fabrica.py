"""Patrón Factory Method: crea el lote correcto según su tipo (HU01).

El menú no necesita saber qué subclase instanciar: le pide el lote a la
fábrica. Para agregar un tipo nuevo (por ejemplo, congelados) basta con
registrarlo en el diccionario _TIPOS.
"""
from .excepciones import DatoInvalidoError
from .modelo import LoteRefrigerado, LoteSeco


class LoteFactory:
    _TIPOS = {
        "1": LoteRefrigerado, "refrigerado": LoteRefrigerado,
        "2": LoteSeco, "seco": LoteSeco,
    }

    @classmethod
    def crear_lote(cls, tipo, codigo, producto, cantidad, precio, fecha_vencimiento):
        clase = cls._TIPOS.get(str(tipo).strip().lower())
        if clase is None:
            raise DatoInvalidoError("Tipo de lote no válido. Use 1 (Refrigerado) o 2 (Seco).")
        return clase(codigo, producto, cantidad, precio, fecha_vencimiento)
