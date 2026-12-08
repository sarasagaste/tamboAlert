"""Clase Inventario: agrupa los lotes, ventas y mermas de la tienda.

Es el sujeto del patrón Observer y ofrece las funcionalidades de control
(registrar, buscar, listar) y de cálculo (reporte, pérdidas, ingresos).
"""
import csv
import json
import os
from datetime import date

from .estrategias import ESTADOS, OPTIMO
from .excepciones import CodigoDuplicadoError, LoteNoEncontradoError
from .fabrica import LoteFactory
from .modelo import MOTIVOS_MERMA, Merma, Venta


class Inventario:
    def __init__(self, fecha_hoy=None):
        self.__lotes = {}
        self.__ventas = []
        self.__mermas = []
        self.__observadores = []
        self.__fecha_hoy = fecha_hoy          # fija la fecha en las pruebas

    # ---------- fecha del sistema ----------
    def hoy(self):
        return self.__fecha_hoy or date.today()

    # ---------- Observer ----------
    def agregar_observador(self, observador):
        self.__observadores.append(observador)

    def revisar_alertas(self):
        """Notifica a los observadores cada lote con stock que está en riesgo."""
        for lote in self.listar_ordenado():
            if lote.esta_cerrado():
                continue
            estado = lote.calcular_estado(self.hoy())
            if estado != OPTIMO:
                for obs in self.__observadores:
                    obs.actualizar(lote, estado, lote.dias_restantes(self.hoy()))

    # ---------- control ----------
    def registrar_lote(self, lote):
        if lote.codigo in self.__lotes:
            raise CodigoDuplicadoError(f"Ya existe un lote con el código {lote.codigo}.")
        self.__lotes[lote.codigo] = lote
        return lote

    def existe(self, codigo):
        return str(codigo).strip().upper() in self.__lotes

    def buscar_por_codigo(self, codigo):
        lote = self.__lotes.get(str(codigo).strip().upper())
        if lote is None:
            raise LoteNoEncontradoError(f"No existe un lote con el código {codigo}.")
        return lote

    def buscar_por_nombre(self, texto):
        texto = str(texto).strip().lower()
        return [l for l in self.__lotes.values() if texto in l.producto.lower()]

    def listar_ordenado(self):
        return sorted(self.__lotes.values(), key=lambda l: l.dias_restantes(self.hoy()))

    def conteo_por_estado(self):
        conteo = {estado: 0 for estado in ESTADOS}
        for lote in self.__lotes.values():
            if not lote.esta_cerrado():
                conteo[lote.calcular_estado(self.hoy())] += 1
        return conteo

    def aplicar_liquidacion(self, codigo):
        return self.buscar_por_codigo(codigo).aplicar_liquidacion(self.hoy())

    def registrar_venta(self, codigo, cantidad):
        venta = self.buscar_por_codigo(codigo).vender(cantidad, self.hoy())
        self.__ventas.append(venta)
        return venta

    def registrar_merma(self, codigo, cantidad, motivo):
        merma = self.buscar_por_codigo(codigo).dar_de_baja(cantidad, motivo, self.hoy())
        self.__mermas.append(merma)
        return merma

    # ---------- cálculos (HU06, HU10) ----------
    @property
    def lotes(self):
        return list(self.__lotes.values())

    @property
    def ventas(self):
        return list(self.__ventas)

    @property
    def mermas(self):
        return list(self.__mermas)

    def perdida_del_mes(self, anio=None, mes=None):
        anio = anio or self.hoy().year
        mes = mes or self.hoy().month
        return round(sum(m.perdida for m in self.__mermas
                         if m.fecha.year == anio and m.fecha.month == mes), 2)

    def perdida_por_motivo(self):
        resultado = {motivo: 0.0 for motivo in MOTIVOS_MERMA}
        for m in self.__mermas:
            resultado[m.motivo] = round(resultado[m.motivo] + m.perdida, 2)
        return resultado

    def perdida_total(self):
        return round(sum(m.perdida for m in self.__mermas), 2)

    def ingreso_por_liquidaciones(self):
        return round(sum(v.total for v in self.__ventas if v.con_descuento), 2)

    def ingreso_total_ventas(self):
        return round(sum(v.total for v in self.__ventas), 2)

    def valor_inventario(self):
        """Valor de lo que aún se puede vender (no incluye lotes vencidos)."""
        return round(sum(l.stock * l.precio_actual for l in self.__lotes.values()
                         if not l.esta_vencido(self.hoy())), 2)

    def valor_en_riesgo(self):
        """Valor (a precio original) de los lotes vencidos que siguen en tienda."""
        return round(sum(l.stock * l.precio_original for l in self.__lotes.values()
                         if l.esta_vencido(self.hoy())), 2)

    def generar_reporte(self):
        return {
            "fecha": self.hoy(),
            "total_lotes": len(self.__lotes),
            "total_unidades": sum(l.stock for l in self.__lotes.values()),
            "valor_inventario": self.valor_inventario(),
            "valor_en_riesgo": self.valor_en_riesgo(),
            "por_estado": self.conteo_por_estado(),
            "ingreso_ventas": self.ingreso_total_ventas(),
            "ingreso_liquidaciones": self.ingreso_por_liquidaciones(),
            "perdida_mes": self.perdida_del_mes(),
            "perdida_por_motivo": self.perdida_por_motivo(),
            "perdida_total": self.perdida_total(),
        }

    def exportar_reporte_csv(self, carpeta="."):
        """HU12: guarda el reporte con la fecha en el nombre y devuelve la ruta."""
        r = self.generar_reporte()
        ruta = os.path.join(carpeta, f"reporte_tamboalert_{r['fecha']:%Y%m%d}.csv")
        with open(ruta, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["Indicador", "Valor"])
            w.writerow(["Fecha", r["fecha"].strftime("%d/%m/%Y")])
            w.writerow(["Total de lotes", r["total_lotes"]])
            w.writerow(["Total de unidades", r["total_unidades"]])
            w.writerow(["Valor del inventario (S/)", f"{r['valor_inventario']:.2f}"])
            w.writerow(["Valor vencido en tienda (S/)", f"{r['valor_en_riesgo']:.2f}"])
            for estado, n in r["por_estado"].items():
                w.writerow([f"Lotes {estado}", n])
            w.writerow(["Ingreso total por ventas (S/)", f"{r['ingreso_ventas']:.2f}"])
            w.writerow(["Ingreso por liquidaciones (S/)", f"{r['ingreso_liquidaciones']:.2f}"])
            for motivo, p in r["perdida_por_motivo"].items():
                w.writerow([f"Pérdida por {motivo} (S/)", f"{p:.2f}"])
            w.writerow(["Pérdida del mes (S/)", f"{r['perdida_mes']:.2f}"])
            w.writerow(["Pérdida total por mermas (S/)", f"{r['perdida_total']:.2f}"])
        return os.path.abspath(ruta)

    # ---------- persistencia (HU11) ----------
    def guardar(self, ruta):
        datos = {
            "lotes": [l.a_diccionario() for l in self.__lotes.values()],
            "ventas": [v.a_diccionario() for v in self.__ventas],
            "mermas": [m.a_diccionario() for m in self.__mermas],
        }
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=2)

    def cargar(self, ruta):
        """Carga los datos; si el archivo no existe, lo crea vacío."""
        if not os.path.exists(ruta):
            self.guardar(ruta)
            return
        with open(ruta, encoding="utf-8") as f:
            datos = json.load(f)
        for d in datos.get("lotes", []):
            lote = LoteFactory.crear_lote(
                d["tipo"], d["codigo"], d["producto"], max(int(d["stock"]), 1),
                d["precio_original"], date.fromisoformat(d["fecha_vencimiento"]))
            lote._restaurar(d["stock"], d["precio_actual"], d["descuento_aplicado"])
            self.__lotes[lote.codigo] = lote
        for d in datos.get("ventas", []):
            self.__ventas.append(Venta(d["codigo_lote"], d["cantidad"], d["precio_unitario"],
                                       date.fromisoformat(d["fecha"]), d["con_descuento"]))
        for d in datos.get("mermas", []):
            self.__mermas.append(Merma(d["codigo_lote"], d["cantidad"], d["motivo"],
                                       d["precio_unitario"], date.fromisoformat(d["fecha"])))
