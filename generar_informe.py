"""Genera 07_Informe.pdf a partir de los CSV REALES de 06_Resultados.

Todas las cifras del informe se leen de los CSV, de entorno.txt, de
Perfil_etapas.csv y de salida_pruebas.txt; las frases que comparan paradigmas
se eligen según esos datos (no están escritas "a mano" para un resultado fijo).
Si vuelves a ejecutar los benchmarks en tu equipo, vuelve a ejecutar este script
y el informe se actualiza solo.

También regenera Apoyo_Video_y_Foro.md (guion y conclusión del foro) con las mismas
cifras, para que no queden números de mediciones anteriores.

La reflexión 8 (mantenibilidad) es personal: se lee de Reflexion_8_estudiante.txt
(carpeta raíz). Si ese archivo no existe, el informe muestra un marcador PENDIENTE en rojo.

Uso (desde la raíz del proyecto):  python 05_Experimentos/generar_informe.py
"""

import csv
import os
import re
import sys
import textwrap

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ESTUDIANTE = "Tamara Chuez Sanchez"
INSTITUCION = "Universidad Estatal Península de Santa Elena (UPSE)"

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, ".."))
RES = os.path.join(RAIZ, "06_Resultados")
GRAF = os.path.join(RES, "Graficos")
SALIDA = os.path.join(RAIZ, "07_Informe.pdf")


def leer(nombre):
    with open(os.path.join(RES, nombre), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def leer_entorno():
    datos = {}
    with open(os.path.join(RES, "entorno.txt"), encoding="utf-8") as f:
        for linea in f:
            clave, _, valor = linea.partition(":")
            datos[clave.strip()] = valor.strip()
    return datos


def resumen_pytest():
    with open(os.path.join(RES, "salida_pruebas.txt"), encoding="utf-8") as f:
        texto = f.read()
    m = re.search(r"=+ (.*(?:passed|failed).*) =+\s*$", texto.strip(), re.M)
    return m.group(1) if m else "ver salida_pruebas.txt"


def num(x, dec=2):
    """Formato español: 1.234,56"""
    s = f"{x:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def entero(n):
    return f"{int(n):,}".replace(",", ".")


CONS = leer("Mediciones_consolidadas.csv")
LAZY = leer("Mediciones_lazy_consolidadas.csv")
PERFIL = leer("Perfil_etapas.csv")
ENTORNO = leer_entorno()
PRUEBAS = resumen_pytest()


def _lineas_pytest():
    with open(os.path.join(RES, "salida_pruebas.txt"), encoding="utf-8", errors="replace") as f:
        return f.read().splitlines()


LINEAS_PYTEST = _lineas_pytest()
RE_RESULTADO = re.compile(r"test_validacion\.py::(.+?) (PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS)\b")
RESULTADOS_PYTEST = [(m.group(1), m.group(2)) for m in map(RE_RESULTADO.search, LINEAS_PYTEST) if m]
LINEA_PLATAFORMA = next(
    (" -- ".join(l.split(" -- ")[:2]) for l in LINEAS_PYTEST if l.startswith("platform ")),
    "platform (no registrada)",
)
PLATAFORMA_PYTEST = LINEA_PLATAFORMA.replace("platform ", "", 1).replace(" -- ", ", ")


def conteo_por_caso(prefijo):
    """(pasaron, total) de las pruebas 'test_<prefijo>_*'; prefijo None = las demás."""
    if prefijo is None:
        elegidas = [r for n, r in RESULTADOS_PYTEST if not re.match(r"test_\d\d_", n)]
    else:
        elegidas = [r for n, r in RESULTADOS_PYTEST if n.startswith(f"test_{prefijo}_")]
    return sum(r == "PASSED" for r in elegidas), len(elegidas)


def _texto_conteo(p, t):
    if t == 0:
        return "sin pruebas"
    return f"{p}/{t} PASSED" if p == t else f"{p}/{t} PASSED (HAY FALLOS)"


def agregar_salida_real(filas):
    """Añade a la tabla de casos la columna 'Salida real (pytest)', leída de salida_pruebas.txt."""
    nueva = [filas[0] + ["Salida real (pytest)"]]
    for fila in filas[1:]:
        m = re.match(r"(\d)\.", fila[0])
        p, t = conteo_por_caso(f"0{m.group(1)}") if m else (0, 0)
        nueva.append(fila + [_texto_conteo(p, t)])
    p, t = conteo_por_caso(None)
    nueva.append([
        "Extra",
        "Fixture, agregados por categoría y conceptos funcionales",
        "Totales del fixture (68 / 406000 / 1-2-2 / 50 / IDs 1, 3, 4); orden superior, filter, generador, composición, pureza, reduce",
        _texto_conteo(p, t),
    ])
    return nueva


def extracto_pytest():
    """Líneas textuales de la salida de pytest (sin rootdir, plugins ni rutas del equipo)."""
    sal = []
    if LINEAS_PYTEST:
        sal.append(LINEAS_PYTEST[0])
    sal.append(LINEA_PLATAFORMA)
    sal += [l for l in LINEAS_PYTEST if "collected" in l][:1]
    sal.append("")
    for prefijo in ("01", "02", "03", "04", "05", "06", "07", "08", "09"):
        sal += [l for l in LINEAS_PYTEST if f"::test_{prefijo}_" in l and RE_RESULTADO.search(l)][:1]
    sal.append("...")
    finales = [l for l in LINEAS_PYTEST if l.strip()]
    if finales:
        sal.append(finales[-1])
    ajustadas = []
    for linea in sal:
        ajustadas += textwrap.wrap(linea, 112, subsequent_indent="    ") or [""]
    return "\n".join(ajustadas)


def valor(filas, paradigma, n, columna):
    return float(next(f[columna] for f in filas if f["paradigma"] == paradigma and int(f["N"]) == n))


TAMANOS = sorted({int(f["N"]) for f in CONS})
NMAX = TAMANOS[-1]
razon_tiempo = {n: valor(CONS, "funcional", n, "tiempo_ms_promedio") / valor(CONS, "imperativo", n, "tiempo_ms_promedio") for n in TAMANOS}
razon_mem = {n: valor(CONS, "funcional", n, "memoria_peak_MB_promedio") / valor(CONS, "imperativo", n, "memoria_peak_MB_promedio") for n in TAMANOS}
funcional_mas_lenta_siempre = all(r > 1 for r in razon_tiempo.values())
funcional_mas_rapida_siempre = all(r < 1 for r in razon_tiempo.values())
NL = sorted({int(f["N"]) for f in LAZY})
NLMAX = NL[-1]
lazy_t = {n: valor(LAZY, "perezosa", n, "tiempo_ms_promedio") / valor(LAZY, "inmediata", n, "tiempo_ms_promedio") for n in NL}
lazy_m = {n: valor(LAZY, "perezosa", n, "memoria_peak_MB_promedio") / valor(LAZY, "inmediata", n, "memoria_peak_MB_promedio") for n in NL}

if funcional_mas_lenta_siempre:
    FRASE_TIEMPO = (
        f"En esta máquina la versión funcional fue más lenta que la imperativa en los {len(TAMANOS)} tamaños medidos: "
        f"entre {num(min(razon_tiempo.values()))} y {num(max(razon_tiempo.values()))} veces el tiempo de la imperativa "
        f"(con N = {entero(NMAX)}: {num(valor(CONS, 'funcional', NMAX, 'tiempo_ms_promedio'), 0)} ms frente a "
        f"{num(valor(CONS, 'imperativo', NMAX, 'tiempo_ms_promedio'), 0)} ms)."
    )
elif funcional_mas_rapida_siempre:
    FRASE_TIEMPO = (
        f"En esta máquina la versión funcional fue más rápida que la imperativa en los {len(TAMANOS)} tamaños medidos "
        f"(razón funcional/imperativa entre {num(min(razon_tiempo.values()))} y {num(max(razon_tiempo.values()))})."
    )
else:
    FRASE_TIEMPO = (
        "Ninguna versión fue consistentemente más rápida en todos los tamaños medidos "
        f"(razón funcional/imperativa entre {num(min(razon_tiempo.values()))} y {num(max(razon_tiempo.values()))})."
    )

FRASE_MEMORIA = (
    f"El pico de memoria fue muy parecido: con N = {entero(NMAX)} la funcional alcanzó "
    f"{num(valor(CONS, 'funcional', NMAX, 'memoria_peak_MB_promedio'), 1)} MB y la imperativa "
    f"{num(valor(CONS, 'imperativo', NMAX, 'memoria_peak_MB_promedio'), 1)} MB (razón {num(razon_mem[NMAX], 2)})."
    if 0.8 <= razon_mem[NMAX] <= 1.25
    else f"Con N = {entero(NMAX)} la razón de memoria funcional/imperativa fue {num(razon_mem[NMAX], 2)}."
)

FRASE_LAZY = (
    f"Con N = {entero(NLMAX)}, la evaluación perezosa usó {num(valor(LAZY, 'perezosa', NLMAX, 'memoria_peak_MB_promedio'), 1)} MB de pico "
    f"frente a {num(valor(LAZY, 'inmediata', NLMAX, 'memoria_peak_MB_promedio'), 1)} MB de la inmediata (razón {num(lazy_m[NLMAX], 2)}), "
    f"y tardó {num(valor(LAZY, 'perezosa', NLMAX, 'tiempo_ms_promedio'), 0)} ms frente a "
    f"{num(valor(LAZY, 'inmediata', NLMAX, 'tiempo_ms_promedio'), 0)} ms (razón {num(lazy_t[NLMAX], 2)})."
)

if not all(f["equivalencia"] == "True" for f in CONS + LAZY):
    sys.exit("DETENIDO: algún CSV marca equivalencia distinta de True; revisa las mediciones antes de generar el informe.")

REPS = CONS[0]["repeticiones"]
LISTA_N = ", ".join(entero(n) for n in TAMANOS)
R_T = f"{num(min(razon_tiempo.values()))} y {num(max(razon_tiempo.values()))}"
_MEM = "memoria_peak_MB_promedio"


def _rango(paradigma):
    prom = valor(CONS, paradigma, NMAX, "tiempo_ms_promedio")
    mn = valor(CONS, paradigma, NMAX, "tiempo_ms_min")
    mx = valor(CONS, paradigma, NMAX, "tiempo_ms_max")
    return mn, mx, 100 * (mx - mn) / prom


_fmn, _fmx, _fp = _rango("funcional")
_imn, _imx, _ip = _rango("imperativo")
FRASE_VAR = (
    f"Con N = {entero(NMAX)} los tiempos de las {REPS} repeticiones variaron entre {num(_fmn, 0)} y {num(_fmx, 0)} ms en la funcional "
    f"(rango = {num(_fp, 0)} % del promedio) y entre {num(_imn, 0)} y {num(_imx, 0)} ms en la imperativa (rango = {num(_ip, 0)} %); "
    "conviene leer las cifras como órdenes de magnitud y relaciones, no como valores exactos."
)

lazy_menos_mem = lazy_m[NLMAX] < 0.95
lazy_mas_lenta = lazy_t[NLMAX] > 1.05
if lazy_menos_mem and lazy_mas_lenta:
    LECTURA_LAZY = (
        "En esta implementación la perezosa ahorra memoria a cambio de más tiempo. Es coherente con su diseño, donde cada una de las tres "
        "pasadas (totales, categorías y alertas) vuelve a calcular el enriquecimiento de cada producto; no aislé ese efecto por separado."
    )
elif lazy_menos_mem:
    LECTURA_LAZY = f"En estas mediciones la perezosa usó menos memoria sin tardar apreciablemente más (razón de tiempo {num(lazy_t[NLMAX])})."
else:
    LECTURA_LAZY = (
        f"En estas mediciones la perezosa no redujo la memoria (razón {num(lazy_m[NLMAX])}); este resultado es una medición y no la "
        "expectativa teórica."
    )

if funcional_mas_lenta_siempre:
    CLAUSULA_CAUSAS = (
        "Esto es coherente con que la funcional hace varias pasadas sobre los datos, llama a varias funciones por registro y crea tuplas y "
        "diccionarios nuevos en cada paso de <i>reduce</i>; no aislé cada causa por separado, así que lo presento como explicación "
        "probable y no como demostrada."
    )
    FRASE_COMBINAR = (
        f"Como la versión funcional costó entre {R_T} veces el tiempo de la imperativa en este equipo, para volúmenes muy grandes y código "
        "crítico en tiempo puede convenir la imperativa, y para claridad y pruebas la funcional."
    )
elif funcional_mas_rapida_siempre:
    CLAUSULA_CAUSAS = "Con estos resultados no propongo una causa para la diferencia de tiempo entre paradigmas."
    FRASE_COMBINAR = (
        f"Como la versión funcional fue más rápida en estas mediciones (entre {R_T} veces el tiempo de la imperativa), el rendimiento no es "
        "aquí un argumento en su contra; la elección puede basarse en claridad y pruebas."
    )
else:
    CLAUSULA_CAUSAS = "Con estos resultados no propongo una causa para la diferencia de tiempo entre paradigmas."
    FRASE_COMBINAR = (
        "Como ninguna versión fue consistentemente más rápida en estas mediciones, la elección puede basarse sobre todo en claridad y pruebas."
    )

_n0 = TAMANOS[0]
_dif_kb = (valor(CONS, "funcional", _n0, _MEM) - valor(CONS, "imperativo", _n0, _MEM)) * 1024
if razon_mem[_n0] > 1.05:
    FRASE_N_PEQUENO = (
        f"Con N = {entero(_n0)} la funcional usó más memoria (razón {num(razon_mem[_n0])}, unos {num(abs(_dif_kb), 0)} KB de diferencia "
        "absoluta); no investigué la causa de esa diferencia."
    )
elif razon_mem[_n0] < 0.95:
    FRASE_N_PEQUENO = (
        f"Con N = {entero(_n0)} la funcional usó menos memoria (razón {num(razon_mem[_n0])}, unos {num(abs(_dif_kb), 0)} KB de diferencia "
        "absoluta); no investigué la causa de esa diferencia."
    )
else:
    FRASE_N_PEQUENO = f"Con N = {entero(_n0)} los picos de memoria fueron similares (razón {num(razon_mem[_n0])})."

INTERPRETACION_MEMORIA = (
    "Una interpretación posible (no una causa medida directamente): ambas versiones devuelven el resultado completo, con un producto "
    "enriquecido por cada registro de entrada, y esa estructura podría explicar buena parte del pico."
)
if NLMAX in TAMANOS:
    _mf = valor(CONS, "funcional", NLMAX, _MEM)
    _mi = valor(LAZY, "inmediata", NLMAX, _MEM)
    if 0.9 <= _mi / _mf <= 1.1:
        INTERPRETACION_MEMORIA += (
            f" Es consistente con esa lectura que, con N = {entero(NLMAX)}, la funcional completa ({num(_mf, 1)} MB) y la estrategia "
            f"inmediata del experimento lazy ({num(_mi, 1)} MB), que también materializa los productos enriquecidos, dieran picos casi "
            "iguales, pero eso no la demuestra."
        )
    else:
        INTERPRETACION_MEMORIA += (
            f" Sin embargo, con N = {entero(NLMAX)} la funcional completa ({num(_mf, 1)} MB) y la estrategia inmediata del experimento "
            f"lazy ({num(_mi, 1)} MB) difirieron más de lo esperable bajo esa lectura, así que no la respaldo con estos datos."
        )


def reflexion_8():
    """Texto personal de la estudiante (Reflexion_8_estudiante.txt) o marcador PENDIENTE."""
    ruta = os.path.join(RAIZ, "Reflexion_8_estudiante.txt")
    texto = ""
    if os.path.exists(ruta):
        with open(ruta, encoding="utf-8-sig") as f:
            texto = f.read().strip()
    if not texto:
        return (
            "<font color='#c00000'><b>[PENDIENTE - reflexión personal de la estudiante. Escríbela en el archivo "
            "Reflexion_8_estudiante.txt (carpeta raíz del proyecto) y vuelve a ejecutar generar_informe.py.]</b></font>",
            True,
        )
    limpio = texto.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    parrafos = [p.strip().replace("\n", " ") for p in re.split(r"\n\s*\n", limpio) if p.strip()]
    return "<br/><br/>".join(parrafos), False


REFLEXION_8, REFLEXION_8_PENDIENTE = reflexion_8()

ss = getSampleStyleSheet()
CUERPO = ParagraphStyle("cuerpo", parent=ss["BodyText"], fontSize=10, leading=14, alignment=TA_LEFT, spaceAfter=6)
H1 = ParagraphStyle("h1", parent=ss["Heading1"], fontSize=15, spaceBefore=12, spaceAfter=8, textColor=colors.HexColor("#1f3a5f"))
H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=12, spaceBefore=8, spaceAfter=5, textColor=colors.HexColor("#1f3a5f"))
CELDA = ParagraphStyle("celda", parent=ss["BodyText"], fontSize=8.5, leading=11)
CELDA_B = ParagraphStyle("celdab", parent=CELDA, fontName="Helvetica-Bold")
CODIGO = ParagraphStyle("codigo", fontName="Courier", fontSize=8, leading=10, backColor=colors.HexColor("#f2f2f2"), borderPadding=4, spaceAfter=8)
TITULO = ParagraphStyle("titulo", parent=ss["Title"], fontSize=22, leading=27, textColor=colors.HexColor("#1f3a5f"))
CODIGO_PEQ = ParagraphStyle("codigopeq", fontName="Courier", fontSize=6.8, leading=8.4, backColor=colors.HexColor("#f2f2f2"), borderPadding=4, spaceAfter=8)
PORTADA = ParagraphStyle("portada", parent=ss["BodyText"], fontSize=12, leading=18, alignment=1)


def P(texto, estilo=CUERPO):
    return Paragraph(texto, estilo)


def tabla(filas, anchos, encabezado=True):
    datos = [[Paragraph(str(c), CELDA_B if (encabezado and i == 0) else CELDA) for c in fila] for i, fila in enumerate(filas)]
    t = Table(datos, colWidths=anchos, repeatRows=1 if encabezado else 0)
    estilo = [
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#999999")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]
    if encabezado:
        estilo.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dde6f2")))
    t.setStyle(TableStyle(estilo))
    return t


def imagen(nombre, ancho_cm=15):
    ruta = os.path.join(GRAF, nombre)
    from reportlab.lib.utils import ImageReader

    w, h = ImageReader(ruta).getSize()
    ancho = ancho_cm * cm
    return Image(ruta, width=ancho, height=ancho * h / w)


def construir():
    c = []
    c += [Spacer(1, 3 * cm), P("STOCKFLOW", TITULO), P("Del código imperativo al código funcional", PORTADA), Spacer(1, 0.6 * cm)]
    c += [P("Escenario C: gestión de inventario &nbsp;|&nbsp; Lenguaje: Python", PORTADA), Spacer(1, 1.2 * cm)]
    c += [P(f"<b>Estudiante:</b> {ESTUDIANTE}", PORTADA), P(INSTITUCION, PORTADA), P("Actividad individual - Programación Funcional", PORTADA)]
    c += [P("Diciembre de 2026", PORTADA), Spacer(1, 1.5 * cm)]
    c += [P(
        "<b>Nota de transparencia.</b> Todas las cifras de rendimiento y memoria de este informe provienen de "
        "ejecuciones reales de los scripts incluidos (carpeta 06_Resultados) y se leen automáticamente de los CSV. "
        "El equipo donde se ejecutaron se describe en la sección 5.", CUERPO)]
    c.append(PageBreak())

    c += [P("1. Problema y reglas de negocio", H1)]
    c += [P("STOCKFLOW es un procesador analítico de inventario. Recibe productos y calcula valor, estado de existencias, "
            "reposición sugerida, alertas y agregados por categoría. El dinero se maneja en centavos enteros para evitar "
            "errores de punto flotante.")]
    c += [tabla([
        ["Regla", "Definición"],
        ["Valor del producto", "costo_centavos * existencias"],
        ["Agotado", "existencias == 0"],
        ["Stock bajo", "0 &lt; existencias &lt;= stock_minimo"],
        ["Stock normal", "existencias &gt; stock_minimo"],
        ["Reposición sugerida", "max(0, stock_objetivo - existencias) si está agotado o bajo; 0 si es normal"],
        ["Alerta", "producto agotado o con stock bajo"],
        ["Consolidado por categoría", "cantidad de productos, unidades totales y valor total"],
    ], [4.5 * cm, 12 * cm])]
    c += [Spacer(1, 6), P("Validaciones de entrada: ID entero positivo y único; categoría no vacía; costo, existencias y stock mínimo "
                          "enteros no negativos; stock objetivo entero y mayor o igual al mínimo. Los tipos incorrectos (incluido "
                          "<i>bool</i>), negativos, campos faltantes y duplicados se rechazan con un mensaje claro.")]

    c += [P("2. Diseño y contrato de equivalencia", H1)]
    c += [P("Ambas versiones comparten el módulo <font name='Courier'>00_Comun/modelo.py</font>, que define el registro inmutable "
            "<font name='Courier'>Producto</font> (NamedTuple) y un contrato de resultado construido solo con NamedTuple, tuplas y enteros: "
            "<font name='Courier'>Resultado</font> con productos procesados, unidades, valor total, conteo por estado, reposición total, "
            "productos enriquecidos, alertas y agregados por categoría. Como no usa diccionarios, las dos versiones se comparan con "
            "<font name='Courier'>==</font> sobre el resultado completo. El orden es estable: productos y alertas siguen el orden de la "
            "entrada y las categorías van ordenadas alfabéticamente.")]
    c += [tabla([
        ["Archivo", "Contenido"],
        ["00_Comun/modelo.py", "Producto, constantes, fixture manual y contrato de resultado (adición propia al árbol orientativo)"],
        ["01_Imperativo/imperativo.py", "validar_productos y procesar_inventario con for, if/elif/else y acumuladores"],
        ["02_Funcional/funcional.py", "Los nueve conceptos funcionales, validación propia y resúmenes inmediato/perezoso"],
        ["03_Generador_Datos/generador.py", "generar_productos(cantidad, semilla=42) con random.Random local"],
        ["04_Pruebas/test_validacion.py", "Pruebas con pytest"],
        ["05_Experimentos/", "benchmark.py, benchmark_lazy.py, graficar.py, perfil_etapas.py, generar_informe.py"],
    ], [5.5 * cm, 11 * cm])]

    c += [P("3. Las dos implementaciones", H1)]
    c += [P("3.1 Versión imperativa", H2)]
    c += [P("Un único ciclo <font name='Courier'>for</font> recorre la colección. Por cada producto calcula el valor, clasifica con "
            "<font name='Courier'>if/elif/else</font> y actualiza acumuladores explícitos (unidades, valor, conteos por estado, reposición, "
            "listas de productos y alertas, y un diccionario por categoría). La validación está en una función aparte y "
            "<font name='Courier'>procesar_inventario</font> no imprime nada.")]
    c += [P("3.2 Versión funcional: los nueve conceptos", H2)]
    c += [tabla([
        ["#", "Concepto", "Dónde está en funcional.py", "Cómo se aplica"],
        ["1", "Funciones puras", "calcular_valor, clasificar_stock, calcular_reposicion", "Mismos argumentos, mismo resultado; sin imprimir ni tocar estado externo"],
        ["2", "Inmutabilidad", "Producto y ProductoCalculado (NamedTuple); entrada en tuple", "Nada se modifica; cada etapa devuelve datos nuevos. Las pruebas comparan la entrada antes y después"],
        ["3", "Función de orden superior", "crear_filtro(predicado)", "Recibe un predicado y devuelve una función que filtra una colección"],
        ["4", "map", "enriquecer_todos", "Convierte cada Producto en ProductoCalculado (valor, estado, reposición)"],
        ["5", "filter", "es_agotado, es_bajo, es_normal, es_alerta + crear_filtro", "Selección por predicados puros"],
        ["6", "reduce", "paso_totales, paso_categoria con functools.reduce", "Acumuladores inmutables: cada paso devuelve una tupla o dict nuevo"],
        ["7", "Closure", "crear_predicado_stock(limite)", "La función interna recuerda el límite; mismo filtro con distintos umbrales"],
        ["8", "Generador / evaluación perezosa", "generar_alertas (yield)", "Emite alertas una a una; se consume por completo con tuple()"],
        ["9", "Composición", "componer(...) y procesar_inventario_pipeline", "Encadena enriquecer_todos y ensamblar_resultado. En Python la composición se escribe a mano: no es automática"],
    ], [0.7 * cm, 3.2 * cm, 5.6 * cm, 7 * cm])]
    c += [Spacer(1, 6), P("Fragmentos clave:")]
    c += [Preformatted(
        "def crear_predicado_stock(limite):          # closure\n"
        "    def requiere_alerta_critica(producto):\n"
        "        return producto.existencias <= limite\n"
        "    return requiere_alerta_critica\n\n"
        "def crear_filtro(predicado):                # orden superior\n"
        "    def filtrar(coleccion):\n"
        "        return tuple(filter(predicado, coleccion))\n"
        "    return filtrar\n\n"
        "procesar_inventario_pipeline = componer(enriquecer_todos, ensamblar_resultado)", CODIGO)]
    c += [P("La validación funcional es propia: cada regla es una función pura que devuelve un mensaje de error o <i>None</i> "
            "(estilo Optional), se evalúan en orden y de forma perezosa, y solo en la frontera se lanza la excepción. Las pruebas "
            "comprueban que ambas versiones aceptan y rechazan exactamente lo mismo y con el mismo mensaje.")]

    c += [P("4. Pruebas", H1)]
    c += [P(f"Resultado real de <font name='Courier'>python -m pytest 04_Pruebas -v</font>: <b>{PRUEBAS}</b> "
            f"(ejecutado con {PLATAFORMA_PYTEST}; salida completa en 06_Resultados/salida_pruebas.txt). Los casos cubren las nueve categorías de la especificación; "
            "las pruebas de comportamiento se ejecutan con ambas versiones.")]
    filas_casos = ([
        ["Caso", "Datos", "Resultado esperado"],
        ["1. Colección vacía", "()", "Todos los totales y conteos en cero; tuplas vacías"],
        ["2. Producto normal", "Producto(1,'Redes',1000,20,5,30)", "Valor 20000, estado normal, reposición 0"],
        ["3. Límite del mínimo", "existencias = stock_minimo = 5", "Estado bajo, alerta, reposición 25; con 6 existencias es normal"],
        ["4. Cero existencias", "existencias 0, mínimo 5, objetivo 30", "Agotado, alerta, reposición 30; con mínimo 0 sigue siendo agotado"],
        ["5. Datos inválidos", "14 casos (negativos, str, float, bool, objetivo &lt; mínimo, categoría vacía, ID duplicado, ID 0, tupla corta, tipo inválido)", "ErrorValidacion con mensaje claro, en ambas versiones"],
        ["6. Equivalencia", "Fixture y datos generados (N=0 a 1000, semillas 42, 7, 123)", "imperativo == funcional (resultado completo)"],
        ["7. Inmutabilidad", "3.000 productos generados", "La entrada es idéntica antes y después; los registros no se pueden modificar"],
        ["8. Reproducibilidad", "Misma semilla y cantidad", "Mismos datos; semilla distinta, datos distintos; estado aleatorio global intacto"],
        ["9. Closure", "Límites 0, 3, 7, 18 y 100 sobre el fixture", "IDs seleccionados: [3], [1,3], [1,3,4], [1,3,4,5], [1,2,3,4,5]"],
    ])
    c += [tabla(agregar_salida_real(filas_casos), [3.1 * cm, 4.0 * cm, 4.9 * cm, 3.4 * cm])]
    c += [Spacer(1, 6), P("<b>Extracto textual de la salida de pytest</b> (primera prueba de cada caso; se omiten la ruta del intérprete, "
                          "rootdir y plugins; la salida completa está en 06_Resultados/salida_pruebas.txt):")]
    c += [Preformatted(extracto_pytest(), CODIGO_PEQ)]
    c += [Spacer(1, 6), P("Fixture manual de referencia (sección 4 de la especificación): unidades 68, valor total 406000 centavos "
                          "(4.060,00), 1 agotado, 2 bajos, 2 normales, reposición sugerida 50 (12 + 20 + 18) y alertas en los IDs 1, 3 y 4. "
                          "Las pruebas también verifican los agregados por categoría.")]

    c += [P("5. Metodología de medición", H1)]
    c += [P(f"Escenarios: N = {LISTA_N}, con {REPS} repeticiones por paradigma y tamaño. El conjunto se genera una "
            "vez por escenario (semilla 42) y se entrega sin cambios a ambas versiones. Quedan fuera de la medición la generación de datos, "
            "la validación, la verificación de equivalencia y la impresión. El tiempo usa <font name='Courier'>time.perf_counter()</font> con "
            "el recolector de basura desactivado solo durante la región medida, y las repeticiones alternan el orden de los paradigmas. "
            "La memoria usa <font name='Courier'>tracemalloc</font> en procesos separados: mide la memoria asignada y trazada por Python, "
            "no necesariamente toda la memoria residente del proceso; se inicia después de generar los datos, por lo que el pico (peak) es "
            "la memoria adicional que necesita el procesamiento (1 MB = 1024*1024 bytes).")]
    c += [tabla([
        ["Dato del entorno", "Valor"],
        ["Fecha de ejecución", ENTORNO.get("fecha", "")],
        ["Python", f"{ENTORNO.get('implementacion', '')} {ENTORNO.get('python', '')}"],
        ["Sistema", ENTORNO.get("sistema", "")],
        ["CPU", ENTORNO.get("cpu", "")],
        ["Núcleos lógicos / RAM", f"{ENTORNO.get('nucleos_logicos', '')} / {ENTORNO.get('ram', '')}"],
    ], [5 * cm, 11.5 * cm])]
    c += [Spacer(1, 4), P("Las mediciones se tomaron en el equipo descrito arriba, con la carga y la configuración que tenía en ese momento. "
                          "Los valores absolutos cambiarán en otro equipo (o en el mismo con otra carga); lo comparable es la relación "
                          "entre paradigmas y la tendencia con N.")]

    c += [P("6. Resultados", H1)]
    filas = [["Paradigma", "N", "Tiempo prom. (ms)", "Mín. (ms)", "Máx. (ms)", "Memoria pico prom. (MB)", "Equiv."]]
    for f in sorted(CONS, key=lambda f: (int(f["N"]), f["paradigma"])):
        filas.append([
            f["paradigma"].capitalize(), entero(f["N"]), num(float(f["tiempo_ms_promedio"]), 3), num(float(f["tiempo_ms_min"]), 3),
            num(float(f["tiempo_ms_max"]), 3), num(float(f["memoria_peak_MB_promedio"]), 3), "Sí" if f["equivalencia"] == "True" else "NO",
        ])
    c += [tabla(filas, [2.5 * cm, 2.2 * cm, 2.9 * cm, 2.2 * cm, 2.2 * cm, 3.4 * cm, 1.2 * cm])]
    c += [Spacer(1, 8), imagen("tiempo_vs_registros.png"), Spacer(1, 6), imagen("memoria_vs_registros.png")]
    c += [P(f"<b>Lectura de los datos.</b> {FRASE_TIEMPO} {FRASE_MEMORIA} {FRASE_VAR}")]

    c += [P("6.1 Desglose por etapas de la versión funcional (N = 100.000)", H2)]
    total_etapas = sum(float(f["tiempo_ms_mediana"]) for f in PERFIL if f["etapa"].startswith("funcional:"))
    filas = [["Etapa", "Mediana de 5 repeticiones (ms)", "% de la suma de etapas"]]
    for f in PERFIL:
        pct = ""
        if f["etapa"].startswith("funcional:"):
            pct = num(100 * float(f["tiempo_ms_mediana"]) / total_etapas, 1) + " %"
        filas.append([f["etapa"], num(float(f["tiempo_ms_mediana"]), 3), pct])
    c += [tabla(filas, [7.5 * cm, 5 * cm, 4 * cm])]
    c += [Spacer(1, 4), P("Esta medición complementaria se hizo en otra ejecución (perfil_etapas.py), por lo que sus totales no coinciden "
                          "exactamente con la tabla principal: es un indicio de dónde se va el tiempo, no una medición del benchmark.")]

    c += [P("7. Evaluación inmediata vs perezosa", H1)]
    c += [P("Misma fuente, mismas reglas y mismas funciones (<font name='Courier'>resumir</font>); solo cambia de dónde salen los productos "
            "calculados. La estrategia <b>inmediata</b> materializa la etapa intermedia en una tuple; la <b>perezosa</b> encadena "
            "<font name='Courier'>map</font> con <font name='Courier'>reduce</font> y el generador sin guardarla. Ambas consumen la secuencia por "
            "completo y devuelven un <i>Resumen</i> (el resultado sin la lista completa de productos enriquecidos): si el resultado "
            "final retuviera esa lista de N elementos, dominaría la memoria y taparía la diferencia que se quiere estudiar. "
            "La igualdad de ambos resúmenes se comprobó en cada tamaño.")]
    filas = [["Estrategia", "N", "Tiempo prom. (ms)", "Memoria pico prom. (MB)", "Equiv."]]
    for f in sorted(LAZY, key=lambda f: (int(f["N"]), f["paradigma"])):
        filas.append([f["paradigma"].capitalize(), entero(f["N"]), num(float(f["tiempo_ms_promedio"]), 2),
                      num(float(f["memoria_peak_MB_promedio"]), 2), "Sí" if f["equivalencia"] == "True" else "NO"])
    c += [tabla(filas, [3.2 * cm, 2.8 * cm, 3.6 * cm, 4.4 * cm, 1.6 * cm]), Spacer(1, 8), imagen("lazy_tiempo_memoria.png", 15.5)]
    c += [P(f"<b>Lectura de los datos.</b> {FRASE_LAZY} {LECTURA_LAZY} "
            "El resultado depende del proceso concreto, y por eso se midió en lugar de suponerlo.")]

    c += [P("8. Reflexiones", H1)]
    r_t = f"{num(min(razon_tiempo.values()))} y {num(max(razon_tiempo.values()))}"
    pasos = {f["etapa"]: float(f["tiempo_ms_mediana"]) for f in PERFIL}
    p_map = 100 * pasos["funcional: map enriquecer_producto"] / total_etapas
    p_tot = 100 * pasos["funcional: reduce totales"] / total_etapas
    p_cat = 100 * pasos["funcional: reduce por categoría"] / total_etapas
    reflexiones = [
        ("1. ¿Qué diferencias identificó entre la implementación imperativa y la funcional?",
         "La imperativa describe <i>cómo</i> hacerlo paso a paso: un ciclo, condiciones y acumuladores que se van modificando. La funcional "
         "describe <i>qué</i> se calcula con funciones pequeñas que no modifican nada: <i>map</i> transforma, <i>filter</i> selecciona y "
         "<i>reduce</i> consolida, y las etapas se encadenan. Las dos devuelven exactamente el mismo resultado (comprobado con <font name='Courier'>==</font> "
         "sobre el resultado completo), así que la diferencia está en la forma de construirlo, no en el resultado."),
        ("2. ¿Cuál presentó mejores tiempos de ejecución y bajo qué condiciones?",
         f"{FRASE_TIEMPO} Las condiciones fueron las de la sección 5 (mismo equipo, Python, datos y metodología, {REPS} repeticiones, "
         f"recolector de basura desactivado durante la medición). En el desglose por etapas de la funcional, <i>map</i> concentró alrededor del "
         f"{num(p_map, 0)} % del tiempo, el <i>reduce</i> de totales {num(p_tot, 0)} % y el de categorías {num(p_cat, 0)} %. {CLAUSULA_CAUSAS}"),
        ("3. ¿Qué diferencias observó respecto al consumo de memoria?",
         f"{FRASE_MEMORIA} {FRASE_N_PEQUENO} {INTERPRETACION_MEMORIA} La memoria medida es la asignada y trazada por Python "
         "(tracemalloc), no la memoria total del proceso."),
        ("4. ¿Cómo contribuye la inmutabilidad a reducir posibles errores?",
         "Con registros y colecciones inmutables, una función no puede alterar los datos de quien la llama. Las pruebas lo demuestran: la entrada es "
         "idéntica antes y después de procesar, e intentar modificar un registro o la tuple lanza un error. Eso hace los resultados reproducibles y "
         "facilita razonar sobre el código. El costo es crear objetos nuevos en cada etapa."),
        ("5. ¿Qué ventajas obtuvo mediante la utilización de funciones puras?",
         "Son deterministas y no tienen efectos secundarios, así que se prueban con datos de entrada y salida sin preparar estado ni simular nada "
         "(por ejemplo, <font name='Courier'>clasificar_stock</font> se prueba con un producto). También se pueden reutilizar y componer con confianza."),
        ("6. ¿Qué problema resolvió mediante el uso de closures?",
         "<font name='Courier'>crear_predicado_stock(limite)</font> permite construir filtros para distintos umbrales sin duplicar la lógica: la función "
         "interna recuerda el límite. Se probó con los límites 0, 3, 7, 18 y 100 y cada closure conserva su propio valor. En la validación se usó la misma "
         "idea (<font name='Courier'>crear_chequeo_entero_no_negativo</font>) para no repetir el chequeo de cada campo."),
        ("7. ¿Qué diferencias encontró entre la evaluación inmediata y la evaluación perezosa?",
         f"{FRASE_LAZY} {LECTURA_LAZY} Que gane en memoria o en tiempo depende del proceso, y por eso se midió."),
        ("8. ¿Cuál implementación considera más fácil de mantener y por qué?", REFLEXION_8),
        ("9. ¿En qué escenarios profesionales utilizaría programación funcional?",
         "Como ejemplos generales: transformación y análisis de datos por etapas, cálculos donde importa la trazabilidad y la reproducibilidad (informes, "
         "auditoría), y código que comparte datos entre varias tareas, donde la inmutabilidad evita modificaciones accidentales. Esto último lo planteo solo "
         "como reflexión: en este proyecto no se usó concurrencia."),
        ("10. ¿Considera conveniente combinar ambos paradigmas dentro de un mismo proyecto? Justifique su respuesta.",
         f"En este proyecto la combinación ya ocurre: el núcleo de cálculo es funcional y puro, y la frontera (validación con excepciones, generación de datos, "
         f"benchmarks) usa estilo imperativo. {FRASE_COMBINAR} Python permite elegir en cada parte."),
    ]
    for pregunta, respuesta in reflexiones:
        c += [P(f"<b>{pregunta}</b>", CUERPO), P(respuesta)]

    c += [P("9. Limitaciones", H1)]
    c += [P(f"Las mediciones salen de un solo equipo y {REPS} repeticiones por punto (la variabilidad se muestra en la sección 6). No se aplicó ninguna "
            "prueba estadística formal. tracemalloc mide solo memoria de Python. En el experimento perezoso se comparó un resumen y no el resultado "
            "completo, por la razón explicada en la sección 7. No se usó concurrencia, asincronía ni decoradores, porque la actividad no los exige.")]
    return c


APOYO = os.path.join(RAIZ, "Apoyo_Video_y_Foro.md")


def conclusion_foro():
    """Borrador de conclusión del foro, con cifras leídas de los CSV (no escritas a mano)."""
    if funcional_mas_lenta_siempre:
        t = f"En mis mediciones, la versión funcional fue entre {R_T} veces más lenta que la imperativa"
    elif funcional_mas_rapida_siempre:
        t = f"En mis mediciones, la versión funcional fue más rápida que la imperativa (entre {R_T} veces su tiempo)"
    else:
        t = "En mis mediciones ninguna de las dos versiones fue consistentemente más rápida"
    if 0.8 <= razon_mem[NMAX] <= 1.25:
        m = ", y el pico de memoria fue muy parecido."
    else:
        m = f", y con N = {entero(NMAX)} la funcional usó {num(razon_mem[NMAX])} veces la memoria de la imperativa."
    if lazy_menos_mem and lazy_mas_lenta:
        z = (f"En el experimento de evaluación perezosa, con N = {entero(NLMAX)} la memoria bajó al {num(100 * lazy_m[NLMAX], 0)} % de la "
             f"inmediata, pero el tiempo subió ({num(lazy_t[NLMAX])} veces), porque en mi implementación cada pasada repite el cálculo.")
    elif lazy_menos_mem:
        z = (f"En el experimento de evaluación perezosa, con N = {entero(NLMAX)} la memoria bajó al {num(100 * lazy_m[NLMAX], 0)} % de la "
             f"inmediata sin un aumento apreciable del tiempo ({num(lazy_t[NLMAX])} veces).")
    else:
        z = (f"En el experimento de evaluación perezosa, con N = {entero(NLMAX)} la memoria no bajó (razón {num(lazy_m[NLMAX])}) y el "
             f"tiempo fue {num(lazy_t[NLMAX])} veces el de la inmediata.")
    if funcional_mas_lenta_siempre:
        fin = ("Mi conclusión es que conviene combinar ambos estilos: un núcleo funcional claro y fácil de probar, y ciclos imperativos "
               "donde el rendimiento sea crítico.")
    else:
        fin = "Mi conclusión es que conviene elegir el estilo por claridad y facilidad de prueba, y comprobar el rendimiento con mediciones."
    return (
        "Implementé STOCKFLOW de dos formas y comprobé que ambas dan exactamente el mismo resultado. "
        f"{t}{m} {z} Aprendí que la inmutabilidad y las funciones puras facilitan las pruebas y el razonamiento, aunque tienen un costo. {fin}"
    )


def escribir_apoyo():
    foro = conclusion_foro()
    palabras = len(foro.split())
    md = f"""# Apoyo para el video (3–5 minutos) y el foro

> **Generado automáticamente** por `05_Experimentos/generar_informe.py` con las mediciones de `06_Resultados/`.
> Equipo de esas mediciones: {ENTORNO.get('cpu', '')} · {ENTORNO.get('nucleos_logicos', '')} núcleos lógicos · {ENTORNO.get('ram', '')} · {ENTORNO.get('sistema', '')} · Python {ENTORNO.get('python', '')} · medido el {ENTORNO.get('fecha', '')}.
> Si vuelves a medir, ejecuta de nuevo ese script y las cifras de abajo se actualizan solas.
> Es un borrador: adáptalo con tus palabras.

## Guion del video (≈ 4 min 30 s)

Antes de grabar, abre una terminal en la carpeta raíz y ten listos los comandos.

| Tiempo | Qué mostrar | Qué decir (resumen) |
|---|---|---|
| 0:00–0:25 | Portada del informe o README | Tu nombre, UPSE y el escenario: STOCKFLOW, gestión de inventario en Python; dos versiones que deben dar el mismo resultado. |
| 0:25–1:05 | `01_Imperativo/imperativo.py` | Un ciclo `for`, `if/elif/else` y acumuladores que se actualizan paso a paso; la validación está en una función aparte. |
| 1:05–2:00 | `02_Funcional/funcional.py` (usa el mapa de nueve conceptos del inicio del archivo) | Funciones puras, inmutabilidad, orden superior (`crear_filtro`), `map`, `filter`, `reduce`, closure (`crear_predicado_stock`), generador (`generar_alertas`) y composición (`componer`). Aclara que en Python la composición se escribe a mano. |
| 2:00–2:40 | Ejecuta `python 05_Experimentos/ejecutar_pruebas.py` | Muestra que pasan las pruebas ({PRUEBAS}) y que imperativa == funcional. Fixture: 68 unidades, 4.060,00, 1 agotado, 2 bajos, 2 normales, reposición 50, alertas 1, 3 y 4. |
| 2:40–3:40 | `tiempo_vs_registros.png`, `memoria_vs_registros.png` y la tabla consolidada | {FRASE_TIEMPO} {FRASE_MEMORIA} Aclara el equipo, las {REPS} repeticiones y que `tracemalloc` mide solo memoria de Python. |
| 3:40–4:10 | `lazy_tiempo_memoria.png` | {FRASE_LAZY} {LECTURA_LAZY} |
| 4:10–4:30 | Tu cara o el informe | Conclusión personal (con tus palabras): qué aprendiste y cuándo usarías cada estilo. |

Consejos: muestra código ejecutándose (no solo diapositivas), no leas el guion textualmente y, si algún número te parece raro, revisa el CSV antes de decirlo.

## Borrador de conclusión para el foro (100–150 palabras)

> **Importante:** aún falta la plantilla exacta del foro del enunciado; aquí va solo el texto de la conclusión. Faltan tus enlaces (video, repositorio o carpeta), que deben abrir sin pedir permisos: pruébalos en una ventana de incógnito.
> Conteo de palabras de este borrador: **{palabras}** (se piden 100–150).

{foro}
"""
    with open(APOYO, "w", encoding="utf-8", newline="\n") as f:
        f.write(md)
    return palabras


def pie(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.grey)
    canvas.drawString(2 * cm, 1.2 * cm, f"STOCKFLOW - {ESTUDIANTE}")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Página {doc.page}")
    canvas.restoreState()


def main():
    doc = SimpleDocTemplate(
        SALIDA, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
        title="STOCKFLOW - Informe", author=ESTUDIANTE,
    )
    doc.build(construir(), onFirstPage=pie, onLaterPages=pie)
    print("Informe escrito en", SALIDA)
    palabras = escribir_apoyo()
    print(f"Apoyo escrito en {APOYO} (conclusión del foro: {palabras} palabras; se piden 100-150)")
    if not 100 <= palabras <= 150:
        print("AVISO: la conclusión del foro está fuera de 100-150 palabras; ajústala.")
    if REFLEXION_8_PENDIENTE:
        print("AVISO: la reflexión 8 sigue PENDIENTE. Escríbela en Reflexion_8_estudiante.txt y vuelve a ejecutar este script.")


if __name__ == "__main__":
    main()
