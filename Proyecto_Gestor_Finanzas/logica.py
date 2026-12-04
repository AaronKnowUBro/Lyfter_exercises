"""Lógica del gestor de finanzas: clases, validaciones y cálculos.

Este módulo no sabe nada de la interfaz gráfica ni de archivos.
Por eso se puede probar por separado (ver test_logica.py).
"""

from datetime import date, datetime

FORMATO_FECHA = "%d/%m/%Y"
TIPO_INGRESO = "Ingreso"
TIPO_GASTO = "Gasto"
TIPOS_VALIDOS = (TIPO_INGRESO, TIPO_GASTO)
COLOR_POR_DEFECTO = "#FFFFFF"


class ErrorValidacion(ValueError):
    """Error que se lanza cuando un dato ingresado por el usuario no es válido."""


# ---------------------------------------------------------------------------
# Validaciones (funciones pequeñas y reutilizables)
# ---------------------------------------------------------------------------

def validar_texto_obligatorio(texto, nombre_campo):
    """Devuelve el texto sin espacios sobrantes o lanza error si está vacío."""
    texto_limpio = (texto or "").strip()
    if not texto_limpio:
        raise ErrorValidacion(f"El campo '{nombre_campo}' no puede estar vacío")
    return texto_limpio


def validar_monto(monto_texto):
    """Convierte el monto a número y verifica que sea mayor que cero."""
    texto_limpio = str(monto_texto).strip().replace(",", ".")
    try:
        monto = float(texto_limpio)
    except ValueError:
        raise ErrorValidacion("El monto debe ser un número (ej: 1500 o 25.50)")
    if monto <= 0:
        raise ErrorValidacion("El monto debe ser mayor que cero")
    return round(monto, 2)


def convertir_texto_a_fecha(fecha_texto):
    """Convierte un texto dd/mm/yyyy a un objeto date."""
    try:
        return datetime.strptime(str(fecha_texto).strip(), FORMATO_FECHA).date()
    except ValueError:
        raise ErrorValidacion("Formato de fecha inválido (use dd/mm/yyyy)")


def validar_fecha_movimiento(fecha_texto, hoy=None):
    """Valida el formato de la fecha y que no esté en el futuro.

    El parámetro `hoy` permite fijar la fecha actual en las pruebas.
    """
    fecha = convertir_texto_a_fecha(fecha_texto)
    hoy = hoy or date.today()
    if fecha > hoy:
        raise ErrorValidacion("La fecha no puede ser en el futuro")
    return fecha


def validar_rango_fechas(fecha_inicio_texto, fecha_fin_texto):
    """Valida las dos fechas del filtro y que la de inicio no sea posterior a la de fin."""
    fecha_inicio = convertir_texto_a_fecha(fecha_inicio_texto)
    fecha_fin = convertir_texto_a_fecha(fecha_fin_texto)
    if fecha_inicio > fecha_fin:
        raise ErrorValidacion("La fecha de inicio no puede ser posterior a la fecha de fin")
    return fecha_inicio, fecha_fin


def validar_color(color_texto):
    """Acepta colores en formato #RRGGBB. Si viene vacío, usa el color por defecto."""
    color = (color_texto or "").strip().upper()
    if not color:
        return COLOR_POR_DEFECTO
    es_hexadecimal = all(caracter in "0123456789ABCDEF" for caracter in color[1:])
    if len(color) != 7 or not color.startswith("#") or not es_hexadecimal:
        raise ErrorValidacion("El color debe tener el formato #RRGGBB (ej: #FFA500)")
    return color


def formatear_fecha(fecha):
    return fecha.strftime(FORMATO_FECHA)


def formatear_monto(monto):
    """Muestra el monto en colones, sin decimales si no hacen falta: ₡1000, ₡-20.5."""
    if monto == int(monto):
        return f"₡{int(monto)}"
    return f"₡{monto:.2f}"


# ---------------------------------------------------------------------------
# Clases principales
# ---------------------------------------------------------------------------

class Categoria:
    """Una categoría de movimientos, por ejemplo 'Comida', con su color."""

    def __init__(self, nombre, color=COLOR_POR_DEFECTO):
        self.nombre = validar_texto_obligatorio(nombre, "Categoría")
        self.color = validar_color(color)


class Movimiento:
    """Un ingreso o un gasto.

    El monto se guarda siempre positivo; el tipo indica si suma o resta.
    """

    def __init__(self, titulo, monto, categoria, tipo, fecha):
        if tipo not in TIPOS_VALIDOS:
            raise ErrorValidacion(f"Tipo de movimiento inválido: {tipo}")
        self.titulo = validar_texto_obligatorio(titulo, "Título")
        self.monto = validar_monto(monto)
        self.categoria = validar_texto_obligatorio(categoria, "Categoría")
        self.tipo = tipo
        self.fecha = fecha  # objeto date

    @property
    def es_gasto(self):
        return self.tipo == TIPO_GASTO

    @property
    def monto_con_signo(self):
        """Positivo para ingresos y negativo para gastos (ej: -20 para un gasto de 20)."""
        return -self.monto if self.es_gasto else self.monto

    def describir(self):
        return (f"Fecha: {formatear_fecha(self.fecha)} | Título: {self.titulo} | "
                f"Monto: {formatear_monto(self.monto)} | Tipo: {self.tipo}")


class GestorFinanzas:
    """Guarda en memoria las categorías y movimientos y ofrece las operaciones del sistema."""

    def __init__(self):
        self.categorias = {}   # nombre -> Categoria
        self.movimientos = []  # lista de Movimiento

    # --- Categorías ---

    def agregar_categoria(self, nombre, color=COLOR_POR_DEFECTO):
        categoria = Categoria(nombre, color)
        if self.existe_categoria(categoria.nombre):
            raise ErrorValidacion(f"La categoría '{categoria.nombre}' ya existe")
        self.categorias[categoria.nombre] = categoria
        return categoria

    def existe_categoria(self, nombre):
        nombres_en_minuscula = {nombre_existente.lower() for nombre_existente in self.categorias}
        return nombre.strip().lower() in nombres_en_minuscula

    def hay_categorias(self):
        return len(self.categorias) > 0

    def obtener_nombres_categorias(self):
        return sorted(self.categorias)

    def obtener_color_categoria(self, nombre):
        categoria = self.categorias.get(nombre)
        return categoria.color if categoria else COLOR_POR_DEFECTO

    # --- Movimientos ---

    def agregar_movimiento(self, titulo, monto, categoria, tipo, fecha_texto=None, hoy=None):
        """Valida los datos y agrega un ingreso o gasto. Sin fecha, usa la de hoy."""
        if not self.hay_categorias():
            raise ErrorValidacion("Primero debe agregar al menos una categoría")
        if categoria not in self.categorias:
            raise ErrorValidacion("Seleccione una categoría válida")
        hoy = hoy or date.today()
        fecha = validar_fecha_movimiento(fecha_texto, hoy) if fecha_texto else hoy
        movimiento = Movimiento(titulo, monto, categoria, tipo, fecha)
        self.movimientos.append(movimiento)
        return movimiento

    def agregar_ingreso(self, titulo, monto, categoria, fecha_texto=None, hoy=None):
        return self.agregar_movimiento(titulo, monto, categoria, TIPO_INGRESO, fecha_texto, hoy)

    def agregar_gasto(self, titulo, monto, categoria, fecha_texto=None, hoy=None):
        return self.agregar_movimiento(titulo, monto, categoria, TIPO_GASTO, fecha_texto, hoy)

    def obtener_movimientos_ordenados(self):
        """Movimientos del más antiguo al más reciente."""
        return sorted(self.movimientos, key=lambda movimiento: movimiento.fecha)

    def filtrar_por_fechas(self, fecha_inicio_texto, fecha_fin_texto):
        """Devuelve los movimientos entre las dos fechas (ambas incluidas)."""
        fecha_inicio, fecha_fin = validar_rango_fechas(fecha_inicio_texto, fecha_fin_texto)
        return [movimiento for movimiento in self.obtener_movimientos_ordenados()
                if fecha_inicio <= movimiento.fecha <= fecha_fin]


# ---------------------------------------------------------------------------
# Cálculos sobre listas de movimientos
# ---------------------------------------------------------------------------

def calcular_total_ingresos(movimientos):
    return sum(movimiento.monto for movimiento in movimientos if not movimiento.es_gasto)


def calcular_total_gastos(movimientos):
    """Total de gastos como número positivo (ej: 100, no -100)."""
    return sum(movimiento.monto for movimiento in movimientos if movimiento.es_gasto)


def calcular_balance(movimientos):
    return calcular_total_ingresos(movimientos) - calcular_total_gastos(movimientos)
