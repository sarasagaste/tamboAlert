"""Menú de consola de TamboAlert (HU07) y lectura validada de datos."""
from datetime import datetime
import math 
from .estrategias import ALERTA, OPTIMO, URGENTE, VENCIDO
from .excepciones import DatoInvalidoError, TamboAlertError
from .fabrica import LoteFactory
from .inventario import Inventario
from .modelo import MOTIVOS_MERMA
from .observador import AlertaConsola

LINEA = "=" * 60
GUION = "-" * 60
ARCHIVO_DATOS = "lotes_tamboalert.json"


# ---------- lectura de datos con control de excepciones ----------
def leer_texto(mensaje):
    while True:
        valor = input(mensaje).strip()
        if valor:
            return valor
        print(" [!] El dato no puede estar vacío.")


def leer_entero(mensaje, minimo=1):
    while True:
        try:
            valor = int(input(mensaje))
            if valor < minimo:
                raise ValueError
            return valor
        except ValueError:
            print(f" [!] Ingrese un número entero mayor o igual a {minimo}.")


def leer_decimal(mensaje):
    while True:
        try:
            valor = float(input(mensaje).replace(",", "."))
            if not math.isfinite(valor) or valor <= 0:
                raise ValueError
            return valor
        except ValueError:
            print(" [!] Ingrese un número mayor a 0.")


def leer_fecha(mensaje):
    while True:
        try:
            return datetime.strptime(input(mensaje).strip(), "%d/%m/%Y").date()
        except ValueError:
            print(" [!] Fecha no válida. Use el formato dd/mm/aaaa.")


def leer_opcion(mensaje, opciones):
    while True:
        valor = input(mensaje).strip()
        if valor in opciones:
            return valor
        print(f" [!] Opción no válida. Elija entre: {', '.join(opciones)}.")


def titulo(texto):
    print("\n" + LINEA)
    print(f" {texto}")
    print(LINEA)


def pausa():
    print(GUION)
    input(" [Enter] Volver al menú principal")


def fecha(f):
    return f.strftime("%d/%m/%Y")


class MenuTamboAlert:
    def __init__(self, inventario=None, archivo=ARCHIVO_DATOS):
        self.inventario = inventario or Inventario()
        self.archivo = archivo
        self.alertas = AlertaConsola()
        self.inventario.agregar_observador(self.alertas)

    # ---------- pantalla 1 ----------
    def mostrar_menu(self):
        inv = self.inventario
        c = inv.conteo_por_estado()
        titulo("TAMBOALERT - TIENDAS TAMBO+\n Control de lotes perecibles y mermas")
        print(f" Fecha del sistema: {fecha(inv.hoy())}")
        print(" RESUMEN DE ALERTAS")
        print(f" Vencidos: {c[VENCIDO]}  Urgentes: {c[URGENTE]}  "
              f"Alertas: {c[ALERTA]}  Óptimos: {c[OPTIMO]}")
        self.alertas.limpiar()
        inv.revisar_alertas()
        for m in self.alertas.mensajes[:5]:
            print(" " + m)
        print(GUION)
        for n, t in (("1", "Registrar lote"), ("2", "Buscar lote"),
                     ("3", "Listar lotes y alertas"), ("4", "Aplicar liquidación"),
                     ("5", "Registrar merma"), ("6", "Registrar venta"),
                     ("7", "Reporte consolidado"), ("0", "Salir")):
            print(f" [{n}] {t}")

    def ejecutar(self):
        try:
            self.inventario.cargar(self.archivo)
        except (OSError, ValueError, KeyError, TamboAlertError) as e:
            print(f" [!] No se pudo leer el archivo de datos: {e}")
        acciones = {"1": self.registrar_lote, "2": self.buscar_lote,
                    "3": self.listar_lotes, "4": self.aplicar_liquidacion,
                    "5": self.registrar_merma, "6": self.registrar_venta,
                    "7": self.reporte}
        while True:
            self.mostrar_menu()
            opcion = leer_opcion(" Seleccione una opción: ", list("01234567"))
            if opcion == "0":
                self.inventario.guardar(self.archivo)
                print(" Datos guardados. ¡Hasta pronto!")
                break
            try:
                acciones[opcion]()
            except TamboAlertError as e:          # reglas de negocio
                print(f" [!] {e}")
                pausa()
            except (KeyboardInterrupt, EOFError):
                print("\n Operación cancelada.")

    # ---------- pantalla 2 ----------
    def registrar_lote(self):
        titulo("1. REGISTRAR LOTE")
        while True:
            codigo = leer_texto(" Código del lote ..........: ").upper()
            if not self.inventario.existe(codigo):
                break
            print(" [!] Ese código ya existe. Ingrese otro.")
        producto = leer_texto(" Producto .................: ")
        tipo = leer_opcion(" Tipo [1] Refrigerado [2] Seco : ", ["1", "2"])
        cantidad = leer_entero(" Cantidad .................: ")
        precio = leer_decimal(" Precio unitario (S/) .....: ")
        venc = leer_fecha(" Fecha de vencimiento .....: ")
        lote = LoteFactory.crear_lote(tipo, codigo, producto, cantidad, precio, venc)
        self.inventario.registrar_lote(lote)
        hoy = self.inventario.hoy()
        print(GUION)
        print(" Lote registrado correctamente.")
        print(f" Días restantes: {lote.dias_restantes(hoy)}  Estado: {lote.calcular_estado(hoy)}")
        pausa()

    # ---------- pantalla 3 ----------
    def buscar_lote(self):
        titulo("2. BUSCAR LOTE")
        modo = leer_opcion(" Buscar por [1] Código [2] Nombre : ", ["1", "2"])
        texto = leer_texto(" Texto a buscar .................: ")
        if modo == "1":
            resultados = [self.inventario.buscar_por_codigo(texto)]
        else:
            resultados = self.inventario.buscar_por_nombre(texto)
        print(GUION)
        if not resultados:
            print(" No se encontraron lotes con ese texto.")
        else:
            print(f" Resultados encontrados: {len(resultados)}")
            hoy = self.inventario.hoy()
            for l in resultados:
                print(f" Código ..: {l.codigo}\n Producto : {l.producto}\n Tipo ....: {l.tipo}")
                print(f" Stock ...: {l.stock} unidades\n Precio ..: S/ {l.precio_actual:.2f}")
                print(f" Vence ...: {fecha(l.fecha_vencimiento)} ({l.dias_restantes(hoy)} días)")
                print(f" Estado ..: {l.calcular_estado(hoy)}\n")
        pausa()

    # ---------- pantalla 4 ----------
    def listar_lotes(self):
        titulo("3. LISTAR LOTES Y ALERTAS")
        lotes = self.inventario.listar_ordenado()
        if not lotes:
            print(" No hay lotes registrados.")
            pausa()
            return
        hoy = self.inventario.hoy()
        print(f" {'COD':<5}{'PRODUCTO':<20}{'TIPO':<8}{'STOCK':>6} {'VENCE':<11}{'DÍAS':>5} ESTADO")
        print(GUION)
        for l in lotes:
            estado = "CERRADO" if l.esta_cerrado() else l.calcular_estado(hoy).split()[0]
            print(f" {l.codigo:<5}{l.producto[:19]:<20}{l.tipo[:7]:<8}{l.stock:>6} "
                  f"{fecha(l.fecha_vencimiento):<11}{l.dias_restantes(hoy):>5} {estado}")
        c = self.inventario.conteo_por_estado()
        print(GUION)
        print(" Total de lotes por estado:")
        print(f" Vencido: {c[VENCIDO]}  Urgente: {c[URGENTE]}  Alerta: {c[ALERTA]}  Óptimo: {c[OPTIMO]}")
        pausa()

    # ---------- pantalla 5 ----------
    def aplicar_liquidacion(self):
        titulo("4. APLICAR LIQUIDACIÓN")
        lote = self.inventario.buscar_por_codigo(leer_texto(" Código del lote ..........: "))
        hoy = self.inventario.hoy()
        print(GUION)
        print(f" Producto : {lote.producto}  Tipo: {lote.tipo}")
        print(f" Días restantes: {lote.dias_restantes(hoy)}  Estado: {lote.calcular_estado(hoy)}")
        print(GUION)
        print(f" Precio original ..........: S/ {lote.precio_original:.2f}")
        print(f" Precio actual ............: S/ {lote.precio_actual:.2f}")
        print(f" Descuento sugerido .......: {lote.porcentaje_descuento(hoy)} %")
        print(f" Precio de liquidación ....: S/ {lote.precio_liquidacion(hoy):.2f}")
        if leer_opcion(" ¿Aplicar el nuevo precio? (S/N): ", ["S", "N", "s", "n"]).upper() == "S":
            nuevo = self.inventario.aplicar_liquidacion(lote.codigo)
            print(GUION)
            print(f" Precio actualizado correctamente: S/ {nuevo:.2f}")
        else:
            print(" No se modificó el precio.")
        pausa()

    # ---------- pantalla 6 ----------
    def registrar_merma(self):
        titulo("5. REGISTRAR MERMA")
        lote = self.inventario.buscar_por_codigo(leer_texto(" Código del lote ..........: "))
        hoy = self.inventario.hoy()
        print(f" Producto : {lote.producto}  Stock disponible: {lote.stock}  "
              f"Estado: {lote.calcular_estado(hoy)}")
        while True:
            cantidad = leer_entero(" Cantidad a dar de baja ...: ")
            if cantidad <= lote.stock:
                break
            print(f" [!] La cantidad no puede superar el stock ({lote.stock}).")
        op = leer_opcion(" Motivo [1] Vencido [2] Dañado [3] Mala cadena de frío : ",
                         ["1", "2", "3"])
        merma = self.inventario.registrar_merma(lote.codigo, cantidad, MOTIVOS_MERMA[int(op) - 1])
        print(GUION)
        print(f" Pérdida de esta merma ....: {merma.cantidad} x S/ {merma.precio_unitario:.2f}"
              f" = S/ {merma.perdida:.2f}")
        print(f" Stock restante del lote ..: {lote.stock}")
        print(f" Pérdida acumulada del mes : S/ {self.inventario.perdida_del_mes():.2f}")
        print(GUION)
        print(" Merma registrada correctamente.")
        pausa()

    # ---------- pantalla 7 ----------
    def registrar_venta(self):
        titulo("6. REGISTRAR VENTA")
        lote = self.inventario.buscar_por_codigo(leer_texto(" Código del lote ..........: "))
        hoy = self.inventario.hoy()
        if not lote.puede_venderse(hoy):
            # El bloqueo se valida aquí y, de nuevo, dentro de Lote.vender()
            lote.vender(1, hoy)
        print(f" Producto : {lote.producto}  Stock disponible: {lote.stock}")
        cantidad = leer_entero(" Unidades vendidas ........: ")
        venta = self.inventario.registrar_venta(lote.codigo, cantidad)
        print(GUION)
        print(f" Total de la venta ........: {venta.cantidad} x S/ {venta.precio_unitario:.2f}"
              f" = S/ {venta.total:.2f}")
        print(f" Stock actualizado ........: {lote.stock}")
        if lote.esta_cerrado():
            print(" El lote quedó CERRADO (stock 0).")
        print(GUION)
        print(" Venta registrada correctamente.")
        pausa()

    # ---------- pantalla 8 ----------
    def reporte(self):
        titulo("7. REPORTE CONSOLIDADO")
        r = self.inventario.generar_reporte()
        e = r["por_estado"]
        print(f" Fecha del reporte ........: {fecha(r['fecha'])}")
        print(GUION)
        print(f" Total de lotes ...........: {r['total_lotes']}")
        print(f" Total de unidades ........: {r['total_unidades']}")
        print(f" Valor del inventario .....: S/ {r['valor_inventario']:.2f}")
        print(f" Valor vencido en tienda ..: S/ {r['valor_en_riesgo']:.2f}")
        print(f" Lotes por estado: Óptimo: {e[OPTIMO]}  Alerta: {e[ALERTA]}  "
              f"Urgente: {e[URGENTE]}  Vencido: {e[VENCIDO]}")
        print(f" Ingreso total por ventas .: S/ {r['ingreso_ventas']:.2f}")
        print(f" Ingreso por liquidaciones : S/ {r['ingreso_liquidaciones']:.2f}")
        print(" Pérdida por motivo:")
        for motivo, p in r["perdida_por_motivo"].items():
            print(f"   {motivo:<22}: S/ {p:.2f}")
        print(f" Pérdida del mes ..........: S/ {r['perdida_mes']:.2f}")
        print(f" Pérdida total por mermas .: S/ {r['perdida_total']:.2f}")
        print(GUION)
        if leer_opcion(" [1] Exportar a CSV [0] Volver al menú principal : ", ["0", "1"]) == "1":
            try:
                print(f" Reporte guardado en: {self.inventario.exportar_reporte_csv()}")
            except OSError as ex:
                raise DatoInvalidoError(f"No se pudo guardar el archivo: {ex}")
            pausa()
