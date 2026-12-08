"""Patrón Observer: avisos de vencimiento.

El Inventario (sujeto) avisa a sus observadores cada vez que un lote está en
Alerta, Urgente o Vencido. Hoy el observador escribe en consola; mañana se
podría agregar otro que envíe un correo al administrador sin cambiar Inventario.
"""
from abc import ABC, abstractmethod

from .estrategias import VENCIDO


class ObservadorAlerta(ABC):
    @abstractmethod
    def actualizar(self, lote, estado, dias):
        """Recibe el aviso de un lote en riesgo."""


class AlertaConsola(ObservadorAlerta):
    """Guarda los mensajes de alerta para mostrarlos en el menú."""

    def __init__(self):
        self.mensajes = []

    def actualizar(self, lote, estado, dias):
        if estado == VENCIDO:
            texto = f"[!] {lote.codigo} {lote.producto}: VENCIDO. Retirar y registrar merma."
        else:
            texto = f"[!] {lote.codigo} {lote.producto}: {estado} ({dias} día(s))."
        self.mensajes.append(texto)

    def limpiar(self):
        self.mensajes.clear()
