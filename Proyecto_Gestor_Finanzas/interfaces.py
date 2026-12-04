"""Ventanas de la aplicación (presentación). Aquí solo se usa FreeSimpleGUI.

Las ventanas piden datos al usuario y se los pasan al GestorFinanzas,
que es quien valida y guarda la información en memoria.
"""

from datetime import date

import FreeSimpleGUI as sg

from logica import (
    ErrorValidacion, TIPO_GASTO, COLOR_POR_DEFECTO, formatear_fecha, formatear_monto,
    calcular_total_ingresos, calcular_total_gastos, calcular_balance,
)

sg.theme("LightGrey1")

ENCABEZADOS_TABLA = ["Fecha", "Título", "Monto", "Categoría", "Tipo"]
ANCHOS_COLUMNAS = [11, 25, 12, 16, 9]


# ---------------------------------------------------------------------------
# Mensajes
# ---------------------------------------------------------------------------

def mostrar_error(mensaje):
    sg.popup_error(f"Error: {mensaje}", title="Error")


def mostrar_mensaje(mensaje, titulo="Información"):
    sg.popup(mensaje, title=titulo)


# ---------------------------------------------------------------------------
# Ventana principal
# ---------------------------------------------------------------------------

def crear_ventana_principal():
    seccion_filtro = [
        sg.Text("Fecha inicio"), sg.Input(key="-FECHA_INICIO-", size=(12, 1)),
        sg.Text("Fecha fin"), sg.Input(key="-FECHA_FIN-", size=(12, 1)),
        sg.Button("Filtrar", key="-FILTRAR-"),
        sg.Button("Mostrar todo", key="-MOSTRAR_TODO-"),
        sg.Text("(dd/mm/yyyy)", text_color="grey"),
    ]
    tabla_movimientos = sg.Table(
        values=[],
        headings=ENCABEZADOS_TABLA,
        key="-TABLA-",
        auto_size_columns=False,
        col_widths=ANCHOS_COLUMNAS,
        justification="left",
        num_rows=15,
        expand_x=True,
        expand_y=True,
    )
    botones_acciones = [
        sg.Button("Agregar categoría", key="-AGREGAR_CATEGORIA-"),
        sg.Button("Agregar gasto", key="-AGREGAR_GASTO-"),
        sg.Button("Agregar ingreso", key="-AGREGAR_INGRESO-"),
        sg.Button("Exportar a CSV", key="-EXPORTAR_CSV-"),
        sg.Push(),
        sg.Button("Salir", key="-SALIR-"),
    ]
    layout = [
        [sg.Text("Gestor de Finanzas Personales", font=("Helvetica", 16, "bold"))],
        seccion_filtro,
        [sg.Text("Mostrando todos los movimientos", key="-ESTADO_FILTRO-", size=(60, 1))],
        [tabla_movimientos],
        [sg.Text("", key="-TOTALES-", font=("Helvetica", 11, "bold"))],
        botones_acciones,
    ]
    return sg.Window("Gestor de Finanzas", layout, resizable=True, finalize=True)


def elegir_color_de_texto(color_fondo):
    """Negro sobre fondos claros y blanco sobre fondos oscuros, para que se pueda leer."""
    rojo = int(color_fondo[1:3], 16)
    verde = int(color_fondo[3:5], 16)
    azul = int(color_fondo[5:7], 16)
    brillo = (rojo * 299 + verde * 587 + azul * 114) / 1000
    return "black" if brillo > 128 else "white"


def convertir_movimiento_a_fila(movimiento):
    return [
        formatear_fecha(movimiento.fecha),
        movimiento.titulo,
        formatear_monto(movimiento.monto_con_signo),
        movimiento.categoria,
        movimiento.tipo,
    ]


def actualizar_ventana_principal(ventana, gestor, movimientos, texto_estado):
    """Muestra los movimientos en la tabla (con el color de su categoría) y los totales."""
    filas = [convertir_movimiento_a_fila(movimiento) for movimiento in movimientos]
    colores_filas = []
    for numero_fila, movimiento in enumerate(movimientos):
        color_fondo = gestor.obtener_color_categoria(movimiento.categoria)
        colores_filas.append((numero_fila, elegir_color_de_texto(color_fondo), color_fondo))

    ventana["-TABLA-"].update(values=filas, row_colors=colores_filas)
    ventana["-ESTADO_FILTRO-"].update(texto_estado)
    ventana["-TOTALES-"].update(
        f"Ingresos: {formatear_monto(calcular_total_ingresos(movimientos))}    "
        f"Gastos: {formatear_monto(calcular_total_gastos(movimientos))}    "
        f"Balance: {formatear_monto(calcular_balance(movimientos))}"
    )


# ---------------------------------------------------------------------------
# Ventanas secundarias (formularios)
# ---------------------------------------------------------------------------

def abrir_ventana_agregar_categoria(gestor):
    """Pide nombre y color de una categoría. Devuelve la categoría creada o None si se cancela."""
    layout = [
        [sg.Text("Nombre de la categoría (ej: Comida, Transporte)")],
        [sg.Input(key="-NOMBRE-", size=(30, 1))],
        [sg.Text("Color"),
         sg.Input(COLOR_POR_DEFECTO, key="-COLOR-", size=(10, 1)),
         sg.ColorChooserButton("Elegir color", target="-COLOR-")],
        [sg.Button("Guardar", key="-GUARDAR-", bind_return_key=True), sg.Button("Cancelar")],
    ]
    ventana = sg.Window("Agregar categoría", layout, modal=True)
    categoria_creada = None
    while True:
        evento, valores = ventana.read()
        if evento in (sg.WIN_CLOSED, "Cancelar"):
            break
        if evento == "-GUARDAR-":
            try:
                categoria_creada = gestor.agregar_categoria(valores["-NOMBRE-"], valores["-COLOR-"])
                break
            except ErrorValidacion as error:
                mostrar_error(error)
    ventana.close()
    return categoria_creada


def abrir_ventana_agregar_movimiento(gestor, tipo):
    """Pide título, monto, categoría y fecha. Devuelve el movimiento creado o None si se cancela."""
    titulo_ventana = "Agregar gasto" if tipo == TIPO_GASTO else "Agregar ingreso"
    layout = [
        [sg.Text("Título", size=(10, 1)), sg.Input(key="-TITULO-", size=(30, 1))],
        [sg.Text("Monto (₡)", size=(10, 1)), sg.Input(key="-MONTO-", size=(30, 1))],
        [sg.Text("Categoría", size=(10, 1)),
         sg.Combo(gestor.obtener_nombres_categorias(), key="-CATEGORIA-", readonly=True, size=(28, 1))],
        [sg.Text("Fecha", size=(10, 1)),
         sg.Input(formatear_fecha(date.today()), key="-FECHA-", size=(30, 1))],
        [sg.Text("Formato de fecha: dd/mm/yyyy", text_color="grey")],
        [sg.Button("Guardar", key="-GUARDAR-", bind_return_key=True), sg.Button("Cancelar")],
    ]
    ventana = sg.Window(titulo_ventana, layout, modal=True)
    movimiento_creado = None
    while True:
        evento, valores = ventana.read()
        if evento in (sg.WIN_CLOSED, "Cancelar"):
            break
        if evento == "-GUARDAR-":
            try:
                movimiento_creado = gestor.agregar_movimiento(
                    titulo=valores["-TITULO-"],
                    monto=valores["-MONTO-"],
                    categoria=valores["-CATEGORIA-"],
                    tipo=tipo,
                    fecha_texto=valores["-FECHA-"],
                )
                break
            except ErrorValidacion as error:
                mostrar_error(error)
    ventana.close()
    return movimiento_creado


def pedir_ruta_csv():
    """Abre un diálogo para elegir dónde guardar el CSV. Devuelve la ruta o None."""
    return sg.popup_get_file(
        "¿Dónde desea guardar el archivo CSV?",
        title="Exportar a CSV",
        save_as=True,
        default_path="movimientos.csv",
        default_extension=".csv",
        file_types=(("Archivos CSV", "*.csv"),),
    )
