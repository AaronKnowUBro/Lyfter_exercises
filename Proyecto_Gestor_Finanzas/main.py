"""Punto de entrada: abre la ventana principal y atiende los eventos.

Ejecutar con:  python main.py
"""

import os

import FreeSimpleGUI as sg

from logica import ErrorValidacion, TIPO_GASTO, TIPO_INGRESO
from persistencia import ErrorPersistencia, cargar_datos, guardar_datos, exportar_a_csv
from interfaces import (
    crear_ventana_principal, actualizar_ventana_principal, abrir_ventana_agregar_categoria,
    abrir_ventana_agregar_movimiento, pedir_ruta_csv, mostrar_error, mostrar_mensaje,
)

# El archivo de datos se guarda junto a este script, sin importar desde dónde se ejecute
CARPETA_PROYECTO = os.path.dirname(os.path.abspath(__file__))
RUTA_DATOS = os.path.join(CARPETA_PROYECTO, "datos_finanzas.json")


def obtener_movimientos_a_mostrar(gestor, filtro_fechas):
    """Devuelve los movimientos y el texto de estado según el filtro activo (o None)."""
    if filtro_fechas is None:
        return gestor.obtener_movimientos_ordenados(), "Mostrando todos los movimientos"
    fecha_inicio, fecha_fin = filtro_fechas
    movimientos = gestor.filtrar_por_fechas(fecha_inicio, fecha_fin)
    return movimientos, f"Filtrando desde {fecha_inicio} hasta {fecha_fin}"


def refrescar(ventana, gestor, filtro_fechas):
    movimientos, texto_estado = obtener_movimientos_a_mostrar(gestor, filtro_fechas)
    actualizar_ventana_principal(ventana, gestor, movimientos, texto_estado)


def agregar_movimiento(gestor, tipo):
    """Abre el formulario de ingreso/gasto. Devuelve True si se agregó algo."""
    if not gestor.hay_categorias():
        mostrar_error("No hay categorías disponibles. Agregue una categoría primero.")
        return False
    movimiento = abrir_ventana_agregar_movimiento(gestor, tipo)
    if movimiento is None:
        return False
    mostrar_mensaje(f"Nuevo {tipo.lower()} agregado:\n{movimiento.describir()}")
    return True


def exportar_movimientos(gestor):
    ruta = pedir_ruta_csv()
    if not ruta:
        return
    try:
        exportar_a_csv(gestor.obtener_movimientos_ordenados(), ruta)
        mostrar_mensaje(f"Archivo exportado en:\n{ruta}")
    except OSError as error:
        mostrar_error(f"No se pudo guardar el archivo: {error}")


def main():
    try:
        gestor = cargar_datos(RUTA_DATOS)
    except ErrorPersistencia as error:
        # No seguimos: si continuáramos, el guardado automático borraría los datos dañados
        mostrar_error(f"{error}\nRevise o mueva el archivo antes de volver a abrir el programa.")
        return

    ventana = crear_ventana_principal()
    filtro_fechas = None  # None = sin filtro; si no, (fecha_inicio, fecha_fin) como texto
    refrescar(ventana, gestor, filtro_fechas)

    while True:
        evento, valores = ventana.read()
        if evento in (sg.WIN_CLOSED, "-SALIR-"):
            break

        hubo_cambios = False
        if evento == "-AGREGAR_CATEGORIA-":
            hubo_cambios = abrir_ventana_agregar_categoria(gestor) is not None
        elif evento == "-AGREGAR_GASTO-":
            hubo_cambios = agregar_movimiento(gestor, TIPO_GASTO)
        elif evento == "-AGREGAR_INGRESO-":
            hubo_cambios = agregar_movimiento(gestor, TIPO_INGRESO)
        elif evento == "-FILTRAR-":
            filtro_nuevo = (valores["-FECHA_INICIO-"].strip(), valores["-FECHA_FIN-"].strip())
            try:
                gestor.filtrar_por_fechas(*filtro_nuevo)  # solo para validar las fechas
                filtro_fechas = filtro_nuevo
            except ErrorValidacion as error:
                mostrar_error(error)
        elif evento == "-MOSTRAR_TODO-":
            filtro_fechas = None
            ventana["-FECHA_INICIO-"].update("")
            ventana["-FECHA_FIN-"].update("")
        elif evento == "-EXPORTAR_CSV-":
            exportar_movimientos(gestor)

        if hubo_cambios:
            guardar_datos(gestor, RUTA_DATOS)  # guardado automático después de cada cambio
        refrescar(ventana, gestor, filtro_fechas)

    guardar_datos(gestor, RUTA_DATOS)  # guardado al cerrar
    ventana.close()


if __name__ == "__main__":
    main()
