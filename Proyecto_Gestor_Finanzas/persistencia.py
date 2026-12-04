"""Guardar y cargar los datos en archivos (JSON) y exportar a CSV."""

import csv
import json
import os

from logica import (
    GestorFinanzas, Movimiento, Categoria, convertir_texto_a_fecha, formatear_fecha,
    formatear_monto, calcular_total_ingresos, calcular_total_gastos, calcular_balance,
)

RUTA_DATOS_POR_DEFECTO = "datos_finanzas.json"
ENCABEZADOS_CSV = ["Fecha", "Título", "Monto", "Categoría", "Tipo"]


class ErrorPersistencia(Exception):
    """Error al leer el archivo de datos (por ejemplo, si está dañado)."""


# --- Conversión entre objetos y diccionarios ---

def movimiento_a_diccionario(movimiento):
    return {
        "fecha": formatear_fecha(movimiento.fecha),
        "titulo": movimiento.titulo,
        "monto": movimiento.monto,
        "categoria": movimiento.categoria,
        "tipo": movimiento.tipo,
    }


def diccionario_a_movimiento(datos):
    return Movimiento(
        titulo=datos["titulo"],
        monto=datos["monto"],
        categoria=datos["categoria"],
        tipo=datos["tipo"],
        fecha=convertir_texto_a_fecha(datos["fecha"]),
    )


def gestor_a_diccionario(gestor):
    return {
        "categorias": {nombre: categoria.color for nombre, categoria in gestor.categorias.items()},
        "movimientos": [movimiento_a_diccionario(movimiento) for movimiento in gestor.movimientos],
    }


def diccionario_a_gestor(datos):
    gestor = GestorFinanzas()
    for nombre, color in datos.get("categorias", {}).items():
        gestor.categorias[nombre] = Categoria(nombre, color)
    for datos_movimiento in datos.get("movimientos", []):
        gestor.movimientos.append(diccionario_a_movimiento(datos_movimiento))
    return gestor


# --- Archivos ---

def guardar_datos(gestor, ruta=RUTA_DATOS_POR_DEFECTO):
    """Guarda todas las categorías y movimientos en un archivo JSON."""
    with open(ruta, "w", encoding="utf-8") as archivo:
        json.dump(gestor_a_diccionario(gestor), archivo, ensure_ascii=False, indent=4)


def cargar_datos(ruta=RUTA_DATOS_POR_DEFECTO):
    """Carga los datos guardados. Si el archivo no existe, devuelve un gestor vacío."""
    if not os.path.exists(ruta):
        return GestorFinanzas()
    try:
        with open(ruta, "r", encoding="utf-8") as archivo:
            return diccionario_a_gestor(json.load(archivo))
    except (json.JSONDecodeError, KeyError, ValueError, AttributeError) as error:
        raise ErrorPersistencia(f"No se pudo leer el archivo '{ruta}': {error}")


def exportar_a_csv(movimientos, ruta):
    """Crea un CSV con los movimientos y, al final, los totales."""
    # utf-8-sig hace que Excel muestre bien las tildes y el símbolo ₡
    with open(ruta, "w", newline="", encoding="utf-8-sig") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(ENCABEZADOS_CSV)
        for movimiento in movimientos:
            escritor.writerow([
                formatear_fecha(movimiento.fecha),
                movimiento.titulo,
                formatear_monto(movimiento.monto_con_signo).replace("₡", ""),
                movimiento.categoria,
                movimiento.tipo,
            ])
        escritor.writerow([])
        escritor.writerow(["Totales:"])
        escritor.writerow([f"Ingresos: {formatear_monto(calcular_total_ingresos(movimientos))}"])
        escritor.writerow([f"Gastos: {formatear_monto(calcular_total_gastos(movimientos))}"])
        escritor.writerow([f"Balance Neto: {formatear_monto(calcular_balance(movimientos))}"])
