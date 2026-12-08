"""Pruebas unitarias de los métodos de negocio de TamboAlert.

Ejecutar desde la carpeta del proyecto:  python -m unittest -v
"""
import os
import tempfile
import unittest
from datetime import date, timedelta

from tamboalert.estrategias import ALERTA, OPTIMO, URGENTE, VENCIDO
from tamboalert.excepciones import (CodigoDuplicadoError, DatoInvalidoError,
                                    DescuentoNoAplicableError, LoteCerradoError,
                                    LoteNoEncontradoError, LoteVencidoError,
                                    MotivoMermaInvalidoError, StockInsuficienteError)
from tamboalert.fabrica import LoteFactory
from tamboalert.inventario import Inventario
from tamboalert.modelo import (MOTIVO_DANADO, MOTIVO_FRIO, MOTIVO_VENCIDO,
                               LoteRefrigerado, LoteSeco)
from tamboalert.observador import AlertaConsola

HOY = date(2026, 11, 18)


def en(dias):
    return HOY + timedelta(days=dias)


class TestRegistroYValidaciones(unittest.TestCase):          # HU01
    def test_fabrica_crea_el_tipo_correcto(self):
        self.assertIsInstance(LoteFactory.crear_lote("1", "L1", "Yogurt", 5, 3, en(5)), LoteRefrigerado)
        self.assertIsInstance(LoteFactory.crear_lote("seco", "L2", "Pan", 5, 3, en(5)), LoteSeco)

    def test_fabrica_rechaza_tipo_invalido(self):
        with self.assertRaises(DatoInvalidoError):
            LoteFactory.crear_lote("9", "L1", "Yogurt", 5, 3, en(5))

    def test_cantidad_y_precio_invalidos(self):
        with self.assertRaises(DatoInvalidoError):
            LoteRefrigerado("L1", "Yogurt", 0, 3, en(5))
        with self.assertRaises(DatoInvalidoError):
            LoteRefrigerado("L1", "Yogurt", 5, -1, en(5))

    def test_codigo_duplicado(self):
        inv = Inventario(HOY)
        inv.registrar_lote(LoteSeco("L1", "Pan", 5, 3, en(40)))
        with self.assertRaises(CodigoDuplicadoError):
            inv.registrar_lote(LoteSeco("l1", "Galletas", 5, 3, en(40)))

    def test_encapsulamiento_stock_no_se_puede_asignar(self):
        lote = LoteSeco("L1", "Pan", 5, 3, en(40))
        with self.assertRaises(AttributeError):
            lote.stock = 100


class TestDiasYEstados(unittest.TestCase):                    # HU02, HU03
    def test_dias_restantes(self):
        self.assertEqual(LoteSeco("L1", "Pan", 5, 3, en(10)).dias_restantes(HOY), 10)

    def test_estados_refrigerado(self):
        casos = {5: OPTIMO, 3: ALERTA, 2: ALERTA, 1: URGENTE, 0: VENCIDO, -2: VENCIDO}
        for dias, esperado in casos.items():
            lote = LoteRefrigerado("L1", "Yogurt", 5, 3, en(dias))
            self.assertEqual(lote.calcular_estado(HOY), esperado, f"{dias} días")

    def test_estados_seco(self):
        casos = {31: OPTIMO, 30: ALERTA, 8: ALERTA, 7: URGENTE, 1: URGENTE, 0: VENCIDO}
        for dias, esperado in casos.items():
            lote = LoteSeco("L1", "Pan", 5, 3, en(dias))
            self.assertEqual(lote.calcular_estado(HOY), esperado, f"{dias} días")

    def test_polimorfismo_mismos_dias_distinto_estado(self):
        refrigerado = LoteRefrigerado("L1", "Yogurt", 5, 3, en(5))
        seco = LoteSeco("L2", "Pan", 5, 3, en(5))
        self.assertEqual(refrigerado.calcular_estado(HOY), OPTIMO)
        self.assertEqual(seco.calcular_estado(HOY), URGENTE)


class TestLiquidacion(unittest.TestCase):                      # HU05
    def test_porcentajes_por_tipo_y_estado(self):
        self.assertEqual(LoteRefrigerado("A", "x", 1, 10, en(2)).porcentaje_descuento(HOY), 15)
        self.assertEqual(LoteRefrigerado("A", "x", 1, 10, en(1)).porcentaje_descuento(HOY), 40)
        self.assertEqual(LoteSeco("A", "x", 1, 10, en(20)).porcentaje_descuento(HOY), 10)
        self.assertEqual(LoteSeco("A", "x", 1, 10, en(5)).porcentaje_descuento(HOY), 30)

    def test_aplicar_liquidacion_redondea(self):
        lote = LoteRefrigerado("L1", "Sándwich", 10, 6.50, en(1))
        self.assertEqual(lote.aplicar_liquidacion(HOY), 3.90)
        self.assertEqual(lote.precio_original, 6.50)

    def test_no_aplica_a_optimo_ni_vencido(self):
        with self.assertRaises(DescuentoNoAplicableError):
            LoteRefrigerado("L1", "x", 1, 10, en(10)).aplicar_liquidacion(HOY)
        with self.assertRaises(DescuentoNoAplicableError):
            LoteRefrigerado("L1", "x", 1, 10, en(0)).aplicar_liquidacion(HOY)

    def test_no_se_aplica_dos_veces(self):
        lote = LoteRefrigerado("L1", "x", 1, 10, en(2))
        lote.aplicar_liquidacion(HOY)
        with self.assertRaises(DescuentoNoAplicableError):
            lote.aplicar_liquidacion(HOY)

    def test_descuento_se_reemplaza_y_no_se_acumula(self):
        lote = LoteRefrigerado("L1", "x", 1, 10, en(2))
        self.assertEqual(lote.aplicar_liquidacion(HOY), 8.50)          # Alerta 15 %
        self.assertEqual(lote.aplicar_liquidacion(en(1)), 6.00)        # Urgente 40 % sobre S/10


class TestVentas(unittest.TestCase):                           # HU09
    def setUp(self):
        self.inv = Inventario(HOY)
        self.inv.registrar_lote(LoteRefrigerado("L1", "Sándwich", 12, 6.50, en(1)))
        self.inv.registrar_lote(LoteRefrigerado("L3", "Empanada", 8, 4.50, en(-1)))

    def test_venta_descuenta_stock(self):
        venta = self.inv.registrar_venta("L1", 5)
        self.assertEqual(venta.total, 32.50)
        self.assertEqual(self.inv.buscar_por_codigo("L1").stock, 7)

    def test_bloqueo_venta_lote_vencido(self):
        with self.assertRaises(LoteVencidoError):
            self.inv.registrar_venta("L3", 1)
        self.assertEqual(self.inv.buscar_por_codigo("L3").stock, 8)   # stock intacto
        self.assertEqual(self.inv.ventas, [])

    def test_bloqueo_el_mismo_dia_del_vencimiento(self):
        lote = LoteRefrigerado("L9", "Postre", 3, 5, HOY)
        self.assertFalse(lote.puede_venderse(HOY))
        with self.assertRaises(LoteVencidoError):
            lote.vender(1, HOY)

    def test_no_vender_mas_que_el_stock(self):
        with self.assertRaises(StockInsuficienteError):
            self.inv.registrar_venta("L1", 13)

    def test_lote_queda_cerrado(self):
        self.inv.registrar_venta("L1", 12)
        with self.assertRaises(LoteCerradoError):
            self.inv.registrar_venta("L1", 1)

    def test_venta_con_descuento_suma_a_liquidaciones(self):
        self.inv.aplicar_liquidacion("L1")
        self.inv.registrar_venta("L1", 5)
        self.assertEqual(self.inv.ingreso_por_liquidaciones(), 19.50)

    def test_lote_inexistente(self):
        with self.assertRaises(LoteNoEncontradoError):
            self.inv.registrar_venta("X99", 1)


class TestMermas(unittest.TestCase):                           # HU06, HU10
    def setUp(self):
        self.inv = Inventario(HOY)
        self.inv.registrar_lote(LoteRefrigerado("L1", "Sándwich", 12, 6.50, en(1)))
        self.inv.registrar_lote(LoteRefrigerado("L3", "Empanada", 8, 4.50, en(-1)))

    def test_perdida_cantidad_por_precio_original(self):
        merma = self.inv.registrar_merma("L3", 3, MOTIVO_VENCIDO)
        self.assertEqual(merma.perdida, 13.50)
        self.assertEqual(self.inv.buscar_por_codigo("L3").stock, 5)

    def test_merma_usa_precio_original_aunque_haya_descuento(self):
        self.inv.aplicar_liquidacion("L1")            # precio actual S/ 3.90
        merma = self.inv.registrar_merma("L1", 2, MOTIVO_DANADO)
        self.assertEqual(merma.perdida, 13.00)        # 2 x 6.50

    def test_motivo_vencido_solo_si_esta_vencido(self):
        with self.assertRaises(MotivoMermaInvalidoError):
            self.inv.registrar_merma("L1", 1, MOTIVO_VENCIDO)

    def test_merma_no_supera_stock(self):
        with self.assertRaises(StockInsuficienteError):
            self.inv.registrar_merma("L3", 10, MOTIVO_VENCIDO)

    def test_perdida_por_motivo_y_del_mes(self):
        self.inv.registrar_merma("L3", 2, MOTIVO_VENCIDO)       # 9.00
        self.inv.registrar_merma("L1", 1, MOTIVO_FRIO)          # 6.50
        por_motivo = self.inv.perdida_por_motivo()
        self.assertEqual(por_motivo[MOTIVO_VENCIDO], 9.00)
        self.assertEqual(por_motivo[MOTIVO_FRIO], 6.50)
        self.assertEqual(self.inv.perdida_del_mes(), 15.50)
        self.assertEqual(self.inv.perdida_del_mes(2026, 10), 0)


class TestInventarioYReporte(unittest.TestCase):               # HU04, HU08, HU10-12
    def setUp(self):
        self.inv = Inventario(HOY)
        for lote in (LoteRefrigerado("L001", "Sándwich de pollo", 12, 6.50, en(1)),
                     LoteRefrigerado("L002", "Yogurt natural", 20, 4.20, en(3)),
                     LoteRefrigerado("L003", "Empanada de carne", 8, 4.50, en(-1)),
                     LoteSeco("L004", "Galletas de avena", 40, 2.80, en(22)),
                     LoteSeco("L005", "Pan de molde", 15, 7.90, en(42))):
            self.inv.registrar_lote(lote)

    def test_listado_ordenado_por_dias(self):
        codigos = [l.codigo for l in self.inv.listar_ordenado()]
        self.assertEqual(codigos, ["L003", "L001", "L002", "L004", "L005"])

    def test_conteo_por_estado(self):
        self.assertEqual(self.inv.conteo_por_estado(),
                         {VENCIDO: 1, URGENTE: 1, ALERTA: 2, OPTIMO: 1})

    def test_busqueda_parcial_sin_mayusculas(self):
        self.assertEqual(len(self.inv.buscar_por_nombre("YOGU")), 1)
        self.assertEqual(self.inv.buscar_por_nombre("leche"), [])

    def test_valor_inventario_excluye_vencidos(self):
        # 12*6.5 + 20*4.2 + 40*2.8 + 15*7.9 = 78 + 84 + 112 + 118.5
        self.assertEqual(self.inv.valor_inventario(), 392.50)
        self.assertEqual(self.inv.valor_en_riesgo(), 36.00)

    def test_observer_avisa_lotes_en_riesgo(self):
        obs = AlertaConsola()
        self.inv.agregar_observador(obs)
        self.inv.revisar_alertas()
        self.assertEqual(len(obs.mensajes), 4)          # todos menos el óptimo
        self.assertIn("VENCIDO", obs.mensajes[0])

    def test_guardar_cargar_y_exportar(self):
        self.inv.aplicar_liquidacion("L001")
        self.inv.registrar_venta("L001", 2)
        self.inv.registrar_merma("L003", 8, MOTIVO_VENCIDO)
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = os.path.join(carpeta, "datos.json")
            self.inv.guardar(ruta)
            otro = Inventario(HOY)
            otro.cargar(ruta)
            self.assertEqual(otro.buscar_por_codigo("L001").precio_actual, 3.90)
            self.assertEqual(otro.buscar_por_codigo("L003").stock, 0)
            self.assertEqual(otro.perdida_total(), 36.00)
            csv_ruta = otro.exportar_reporte_csv(carpeta)
            self.assertTrue(os.path.exists(csv_ruta))
            self.assertIn("20261118", csv_ruta)

    def test_cargar_crea_archivo_si_no_existe(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = os.path.join(carpeta, "nuevo.json")
            Inventario(HOY).cargar(ruta)
            self.assertTrue(os.path.exists(ruta))


if __name__ == "__main__":
    unittest.main()
