# Gestor de Finanzas Personales (FreeSimpleGUI)

Aplicación de escritorio para registrar ingresos y gastos por categoría.
Proyecto del Módulo 1 de Python Intermedio.

![Ventana principal](capturas/ventana_principal.png)

## Cómo ejecutarlo

Requiere Python 3.10 o superior con `tkinter` (viene incluido en Windows y macOS;
en Linux puede necesitar `sudo apt install python3-tk`).

```bash
pip install -r requirements.txt
python main.py
```

Pruebas unitarias (no abren ninguna ventana):

```bash
python -m unittest test_logica.py -v
```

## Estructura

| Archivo | Responsabilidad |
|---|---|
| `logica.py` | Clases `Categoria`, `Movimiento`, `GestorFinanzas`, validaciones y cálculo de totales. No usa la interfaz ni archivos. |
| `persistencia.py` | Guardar y cargar los datos en `datos_finanzas.json` y exportar a CSV. |
| `interfaces.py` | Ventanas de FreeSimpleGUI: principal, agregar categoría y agregar ingreso/gasto. |
| `main.py` | Punto de entrada: carga los datos, abre la ventana y atiende los eventos. |
| `test_logica.py` | 18 pruebas unitarias de la lógica y la persistencia. |

La idea central es **separar lógica y presentación**: las ventanas solo piden datos y
se los pasan al `GestorFinanzas`, que valida y lanza `ErrorValidacion` si algo está mal.
La ventana atrapa ese error y lo muestra en un mensaje. Así toda la lógica se puede
probar sin abrir la interfaz.

### Modelo de datos

- `Categoria`: nombre y color (`#RRGGBB`).
- `Movimiento`: título, monto, categoría, tipo (`Ingreso` o `Gasto`) y fecha.
  El monto se guarda siempre **positivo**; la propiedad `monto_con_signo` lo devuelve
  negativo para los gastos, que es como se muestra en la tabla y en el CSV.
- `GestorFinanzas`: guarda las categorías (diccionario por nombre) y la lista de movimientos.

Formato del archivo `datos_finanzas.json`:

```json
{
    "categorias": {"Comida": "#FFA500"},
    "movimientos": [
        {"fecha": "03/07/2025", "titulo": "Pizza", "monto": 40.0, "categoria": "Comida", "tipo": "Gasto"}
    ]
}
```

## Funcionalidades

Requisitos obligatorios:

- Tabla con todos los movimientos y totales de ingresos, gastos y balance.
- Botones para agregar categoría, gasto e ingreso, cada uno con su propia ventana.
- Mensaje de error si se intenta agregar un ingreso o gasto sin categorías.
- Guardado automático después de cada cambio y al cerrar; carga automática al abrir.
- Validaciones: título y categoría obligatorios, monto numérico mayor que cero,
  categorías sin repetir (sin importar mayúsculas).

Extras opcionales (los cuatro):

1. **Filtro por fechas**: campos `Fecha inicio` y `Fecha fin` + botón *Filtrar*
   (valida `dd/mm/yyyy` y que el inicio no sea posterior al fin). *Mostrar todo* quita el filtro.
2. **Fecha del movimiento**: el formulario trae la fecha de hoy y permite cambiarla;
   no acepta formatos inválidos ni fechas futuras.
3. **Exportar a CSV**: todos los movimientos con encabezados y, al final, totales de
   ingresos, gastos y balance neto.
4. **Color por categoría**: se elige con `sg.ColorChooserButton`, se guarda en el JSON y
   cada fila de la tabla se pinta con el color de su categoría (el texto cambia a blanco
   en colores oscuros para que se lea).

## Notas y decisiones

- Si `datos_finanzas.json` está dañado, el programa muestra el error y no abre, para que
  el guardado automático no sobrescriba los datos. Revise o mueva el archivo y vuelva a abrirlo.
- El CSV se guarda con codificación `utf-8-sig` para que Excel muestre bien las tildes y el `₡`.
- Las pruebas usan una fecha "de hoy" fija (`HOY_FIJO`) para que la validación de fechas
  futuras dé siempre el mismo resultado.
