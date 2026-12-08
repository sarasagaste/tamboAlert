"""Clases del modelo: Lote (abstracta), LoteRefrigerado, LoteSeco, Venta y Merma.

- Encapsulamiento: los atributos son privados (__) y se leen con propiedades
  (getters). El stock y los precios solo cambian con métodos que validan las
  reglas de negocio (vender, dar_de_baja, aplicar_liquidacion).
- Herencia: LoteRefrigerado y LoteSeco heredan de Lote.
- Polimorfismo: cada subclase implementa a su manera calcular_estado() y tipo.
"""
import math
from abc import ABC, abstractmethod
from datetime import date

from .estrategias import (ALERTA, OPTIMO, URGENTE, VENCIDO,
                          DescuentoRefrigerado, DescuentoSeco)
from .excepciones import (DatoInvalidoError, DescuentoNoAplicableError,
                          LoteCerradoError, LoteVencidoError,
                          MotivoMermaInvalidoError, StockInsuficienteError)

MOTIVO_VENCIDO = "Vencido"
MOTIVO_DANADO = "Dañado"
MOTIVO_FRIO = "Mala cadena de frío"
MOTIVOS_MERMA = (MOTIVO_VENCIDO, MOTIVO_DANADO, MOTIVO_FRIO)


def _validar_entero_positivo(valor, nombre):
    if isinstance(valor, bool) or not isinstance(valor, int) or valor <= 0:
        raise DatoInvalidoError(f"{nombre} debe ser un número entero mayor a 0.")
    return valor


class Lote(ABC):
    """Lote de un producto perecible que ingresa a la tienda."""

    def __init__(self, codigo, producto, cantidad, precio, fecha_vencimiento,
                 estrategia):
        codigo = str(codigo).strip().upper()
        if not codigo:
            raise DatoInvalidoError("El código del lote no puede estar vacío.")
        self.__codigo = codigo
        self.__producto = None
        self.producto = producto            # usa el setter (valida)
        self.__stock = _validar_entero_positivo(cantidad, "La cantidad")
        precio = float(precio)
        if not math.isfinite(precio) or precio <= 0:
            raise DatoInvalidoError("El precio debe ser un número finito mayor a 0.")
        if not isinstance(fecha_vencimiento, date):
            raise DatoInvalidoError("La fecha de vencimiento no es válida.")
        self.__precio_original = round(precio, 2)
        self.__precio_actual = round(precio, 2)
        self.__descuento_aplicado = 0
        self.__fecha_vencimiento = fecha_vencimiento
        self._estrategia = estrategia

    # ---------- getters y setters ----------
    @property
    def codigo(self):
        return self.__codigo

    @property
    def producto(self):
        return self.__producto

    @producto.setter
    def producto(self, valor):
        valor = str(valor).strip()
        if not valor:
            raise DatoInvalidoError("El nombre del producto no puede estar vacío.")
        self.__producto = valor

    @property
    def stock(self):
        return self.__stock

    @property
    def precio_original(self):
        return self.__precio_original

    @property
    def precio_actual(self):
        return self.__precio_actual

    @property
    def descuento_aplicado(self):
        return self.__descuento_aplicado

    @property
    def fecha_vencimiento(self):
        return self.__fecha_vencimiento

    # ---------- métodos polimórficos ----------
    @property
    @abstractmethod
    def tipo(self):
        """Nombre del tipo de lote."""

    @abstractmethod
    def calcular_estado(self, hoy=None):
        """Clasifica el lote según sus días restantes (HU03)."""

    # ---------- cálculos (HU02, HU05) ----------
    def dias_restantes(self, hoy=None):
        hoy = hoy or date.today()
        return (self.__fecha_vencimiento - hoy).days

    def esta_vencido(self, hoy=None):
        return self.dias_restantes(hoy) <= 0

    def esta_cerrado(self):
        return self.__stock == 0

    def porcentaje_descuento(self, hoy=None):
        return self._estrategia.porcentaje(self.calcular_estado(hoy))

    def precio_liquidacion(self, hoy=None):
        """El descuento siempre se calcula sobre el precio original."""
        pct = self.porcentaje_descuento(hoy)
        return round(self.__precio_original * (100 - pct) / 100, 2)

    def aplicar_liquidacion(self, hoy=None):
        """Aplica el descuento del estado actual y devuelve el nuevo precio.

        Reglas (HU05): no aplica a lotes Óptimos, Vencidos ni cerrados; no se
        aplica dos veces el mismo descuento; al pasar de Alerta a Urgente el
        descuento se reemplaza (no se acumula).
        """
        if self.esta_cerrado():
            raise LoteCerradoError(f"El lote {self.codigo} está cerrado (stock 0).")
        estado = self.calcular_estado(hoy)
        pct = self.porcentaje_descuento(hoy)
        if pct == 0:
            raise DescuentoNoAplicableError(
                f"No se aplica descuento a un lote en estado {estado}.")
        if pct <= self.__descuento_aplicado:
            raise DescuentoNoAplicableError(
                f"El lote ya tiene aplicado un descuento de {self.__descuento_aplicado} %.")
        self.__descuento_aplicado = pct
        self.__precio_actual = self.precio_liquidacion(hoy)
        return self.__precio_actual

    # ---------- operaciones de control (HU06, HU09) ----------
    def puede_venderse(self, hoy=None):
        return not self.esta_vencido(hoy) and not self.esta_cerrado()

    def vender(self, cantidad, hoy=None):
        """Registra una venta. Bloquea la venta de lotes vencidos (HU09)."""
        hoy = hoy or date.today()
        _validar_entero_positivo(cantidad, "La cantidad vendida")
        if self.esta_vencido(hoy):
            raise LoteVencidoError(
                f"VENTA BLOQUEADA: el lote {self.codigo} está vencido. "
                "Registre la merma con el motivo 'Vencido'.")
        if self.esta_cerrado():
            raise LoteCerradoError(f"El lote {self.codigo} está cerrado (stock 0).")
        if cantidad > self.__stock:
            raise StockInsuficienteError(
                f"La cantidad no puede superar el stock ({self.__stock}).")
        self.__stock -= cantidad
        return Venta(self.codigo, cantidad, self.__precio_actual, hoy,
                     self.__descuento_aplicado > 0)

    def dar_de_baja(self, cantidad, motivo, hoy=None):
        """Registra una merma valorizada al precio original (HU06)."""
        hoy = hoy or date.today()
        _validar_entero_positivo(cantidad, "La cantidad a dar de baja")
        if motivo not in MOTIVOS_MERMA:
            raise DatoInvalidoError("Motivo de merma no válido.")
        if motivo == MOTIVO_VENCIDO and not self.esta_vencido(hoy):
            raise MotivoMermaInvalidoError(
                "El motivo 'Vencido' solo se acepta si el lote ya venció.")
        if cantidad > self.__stock:
            raise StockInsuficienteError(
                f"La cantidad no puede superar el stock ({self.__stock}).")
        self.__stock -= cantidad
        return Merma(self.codigo, cantidad, motivo, self.__precio_original, hoy)

    # ---------- persistencia (HU11) ----------
    def a_diccionario(self):
        return {
            "tipo": self.tipo,
            "codigo": self.codigo,
            "producto": self.producto,
            "stock": self.__stock,
            "precio_original": self.__precio_original,
            "precio_actual": self.__precio_actual,
            "descuento_aplicado": self.__descuento_aplicado,
            "fecha_vencimiento": self.__fecha_vencimiento.isoformat(),
        }

    def _restaurar(self, stock, precio_actual, descuento):
        """Solo lo usa Inventario al cargar el archivo guardado."""
        self.__stock = int(stock)
        self.__precio_actual = float(precio_actual)
        self.__descuento_aplicado = int(descuento)

    def __str__(self):
        return f"{self.codigo} - {self.producto} ({self.tipo})"


class LoteRefrigerado(Lote):
    """Sándwiches, empanadas, postres, lácteos: vida útil de pocos días."""

    def __init__(self, codigo, producto, cantidad, precio, fecha_vencimiento):
        super().__init__(codigo, producto, cantidad, precio, fecha_vencimiento,
                         DescuentoRefrigerado())

    @property
    def tipo(self):
        return "Refrigerado"

    def calcular_estado(self, hoy=None):
        dias = self.dias_restantes(hoy)
        if dias <= 0:
            return VENCIDO
        if dias == 1:
            return URGENTE
        if dias <= 3:
            return ALERTA
        return OPTIMO


class LoteSeco(Lote):
    """Galletas, pan de molde, snacks: vida útil de semanas."""

    def __init__(self, codigo, producto, cantidad, precio, fecha_vencimiento):
        super().__init__(codigo, producto, cantidad, precio, fecha_vencimiento,
                         DescuentoSeco())

    @property
    def tipo(self):
        return "Seco"

    def calcular_estado(self, hoy=None):
        dias = self.dias_restantes(hoy)
        if dias <= 0:
            return VENCIDO
        if dias <= 7:
            return URGENTE
        if dias <= 30:
            return ALERTA
        return OPTIMO


class Venta:
    """Venta de unidades de un lote (HU09)."""

    def __init__(self, codigo_lote, cantidad, precio_unitario, fecha, con_descuento):
        self.__codigo_lote = codigo_lote
        self.__cantidad = cantidad
        self.__precio_unitario = precio_unitario
        self.__fecha = fecha
        self.__con_descuento = con_descuento

    @property
    def codigo_lote(self):
        return self.__codigo_lote

    @property
    def cantidad(self):
        return self.__cantidad

    @property
    def precio_unitario(self):
        return self.__precio_unitario

    @property
    def fecha(self):
        return self.__fecha

    @property
    def con_descuento(self):
        return self.__con_descuento

    @property
    def total(self):
        return round(self.__cantidad * self.__precio_unitario, 2)

    def a_diccionario(self):
        return {"codigo_lote": self.__codigo_lote, "cantidad": self.__cantidad,
                "precio_unitario": self.__precio_unitario,
                "fecha": self.__fecha.isoformat(),
                "con_descuento": self.__con_descuento}


class Merma:
    """Baja de unidades de un lote, con su pérdida económica (HU06)."""

    def __init__(self, codigo_lote, cantidad, motivo, precio_unitario, fecha):
        self.__codigo_lote = codigo_lote
        self.__cantidad = cantidad
        self.__motivo = motivo
        self.__precio_unitario = precio_unitario
        self.__fecha = fecha

    @property
    def codigo_lote(self):
        return self.__codigo_lote

    @property
    def cantidad(self):
        return self.__cantidad

    @property
    def motivo(self):
        return self.__motivo

    @property
    def precio_unitario(self):
        return self.__precio_unitario

    @property
    def fecha(self):
        return self.__fecha

    @property
    def perdida(self):
        """Pérdida = cantidad × precio original del lote."""
        return round(self.__cantidad * self.__precio_unitario, 2)

    def a_diccionario(self):
        return {"codigo_lote": self.__codigo_lote, "cantidad": self.__cantidad,
                "motivo": self.__motivo,
                "precio_unitario": self.__precio_unitario,
                "fecha": self.__fecha.isoformat()}
