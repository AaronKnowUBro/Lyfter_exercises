"""Pruebas unitarias de la lógica y la persistencia (no usan la interfaz gráfica).

Ejecutar con:  python -m unittest test_logica.py -v
"""

import csv
import os
import tempfile
import unittest
from datetime import date

from logica import (
    ErrorValidacion, GestorFinanzas, validar_monto, validar_fecha_movimiento,
    validar_color, calcular_total_ingresos, calcular_total_gastos, calcular_balance,
)
from persistencia import guardar_datos, cargar_datos, exportar_a_csv

HOY_FIJO = date(2025, 7, 31)  # fecha "actual" fija para que las pruebas no cambien con el tiempo


def crear_gestor_de_ejemplo():
    gestor = GestorFinanzas()
    gestor.agregar_categoria("Trabajo", "#00FF00")
    gestor.agregar_categoria("Comida", "#FFA500")
    gestor.agregar_ingreso("Salario", 1000, "Trabajo", "02/07/2025", hoy=HOY_FIJO)
    gestor.agregar_gasto("Comida", 20, "Comida", "03/07/2025", hoy=HOY_FIJO)
    gestor.agregar_gasto("Ropa", 50, "Comida", "12/07/2025", hoy=HOY_FIJO)
    return gestor


class PruebasValidaciones(unittest.TestCase):

    def test_monto_valido_se_convierte_a_numero(self):
        self.assertEqual(validar_monto("25,50"), 25.5)

    def test_monto_no_numerico_lanza_error(self):
        with self.assertRaises(ErrorValidacion):
            validar_monto("abc")

    def test_monto_cero_o_negativo_lanza_error(self):
        with self.assertRaises(ErrorValidacion):
            validar_monto("0")
        with self.assertRaises(ErrorValidacion):
            validar_monto("-5")

    def test_fecha_con_formato_invalido_lanza_error(self):
        with self.assertRaises(ErrorValidacion) as contexto:
            validar_fecha_movimiento("2025-07-20", hoy=HOY_FIJO)
        self.assertIn("Formato de fecha inválido", str(contexto.exception))

    def test_fecha_futura_lanza_error(self):
        with self.assertRaises(ErrorValidacion) as contexto:
            validar_fecha_movimiento("01/08/2025", hoy=HOY_FIJO)
        self.assertIn("no puede ser en el futuro", str(contexto.exception))

    def test_color_se_normaliza_y_valida(self):
        self.assertEqual(validar_color("#ffa500"), "#FFA500")
        with self.assertRaises(ErrorValidacion):
            validar_color("naranja")


class PruebasGestorFinanzas(unittest.TestCase):

    def test_agregar_categoria_guarda_su_color(self):
        gestor = GestorFinanzas()
        gestor.agregar_categoria("Comida", "#FFA500")
        self.assertEqual(gestor.obtener_color_categoria("Comida"), "#FFA500")

    def test_categoria_vacia_lanza_error(self):
        with self.assertRaises(ErrorValidacion):
            GestorFinanzas().agregar_categoria("   ")

    def test_categoria_repetida_lanza_error_sin_importar_mayusculas(self):
        gestor = GestorFinanzas()
        gestor.agregar_categoria("Comida")
        with self.assertRaises(ErrorValidacion):
            gestor.agregar_categoria("comida")

    def test_no_se_puede_agregar_movimiento_sin_categorias(self):
        with self.assertRaises(ErrorValidacion):
            GestorFinanzas().agregar_gasto("Pizza", 40, "Comida", hoy=HOY_FIJO)

    def test_movimiento_sin_fecha_usa_la_fecha_de_hoy(self):
        gestor = GestorFinanzas()
        gestor.agregar_categoria("Trabajo")
        movimiento = gestor.agregar_ingreso("Venta libro", 50, "Trabajo", hoy=HOY_FIJO)
        self.assertEqual(movimiento.fecha, HOY_FIJO)

    def test_gasto_tiene_monto_negativo_para_mostrar(self):
        gestor = crear_gestor_de_ejemplo()
        gasto = gestor.movimientos[1]
        self.assertEqual(gasto.monto, 20)
        self.assertEqual(gasto.monto_con_signo, -20)

    def test_totales_y_balance(self):
        movimientos = crear_gestor_de_ejemplo().movimientos
        self.assertEqual(calcular_total_ingresos(movimientos), 1000)
        self.assertEqual(calcular_total_gastos(movimientos), 70)
        self.assertEqual(calcular_balance(movimientos), 930)

    def test_filtrar_por_rango_de_fechas(self):
        gestor = crear_gestor_de_ejemplo()
        filtrados = gestor.filtrar_por_fechas("01/07/2025", "10/07/2025")
        self.assertEqual([movimiento.titulo for movimiento in filtrados], ["Salario", "Comida"])

    def test_filtrar_con_rango_invertido_lanza_error(self):
        with self.assertRaises(ErrorValidacion):
            crear_gestor_de_ejemplo().filtrar_por_fechas("10/07/2025", "01/07/2025")


class PruebasPersistencia(unittest.TestCase):

    def setUp(self):
        self.carpeta_temporal = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.carpeta_temporal.cleanup()

    def ruta_temporal(self, nombre_archivo):
        return os.path.join(self.carpeta_temporal.name, nombre_archivo)

    def test_guardar_y_cargar_conserva_los_datos(self):
        ruta = self.ruta_temporal("datos.json")
        guardar_datos(crear_gestor_de_ejemplo(), ruta)
        gestor_cargado = cargar_datos(ruta)
        self.assertEqual(len(gestor_cargado.movimientos), 3)
        self.assertEqual(gestor_cargado.obtener_color_categoria("Comida"), "#FFA500")
        self.assertEqual(gestor_cargado.movimientos[0].fecha, date(2025, 7, 2))

    def test_cargar_archivo_inexistente_devuelve_gestor_vacio(self):
        gestor = cargar_datos(self.ruta_temporal("no_existe.json"))
        self.assertFalse(gestor.hay_categorias())
        self.assertEqual(gestor.movimientos, [])

    def test_exportar_csv_incluye_encabezados_y_totales(self):
        ruta = self.ruta_temporal("movimientos.csv")
        exportar_a_csv(crear_gestor_de_ejemplo().movimientos, ruta)
        with open(ruta, encoding="utf-8-sig", newline="") as archivo:
            filas = list(csv.reader(archivo))
        self.assertEqual(filas[0], ["Fecha", "Título", "Monto", "Categoría", "Tipo"])
        self.assertEqual(filas[2], ["03/07/2025", "Comida", "-20", "Comida", "Gasto"])
        self.assertEqual(filas[-1], ["Balance Neto: ₡930"])


if __name__ == "__main__":
    unittest.main()
