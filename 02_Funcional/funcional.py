"""STOCKFLOW — versión funcional.

Mapa de los nueve conceptos obligatorios (busca la etiqueta [N] en el código):

  [1] Funciones puras ........ calcular_valor, clasificar_stock, calcular_reposicion
  [2] Inmutabilidad .......... Producto/ProductoCalculado son NamedTuple; la entrada es
                               una tuple y nada la modifica; cada etapa devuelve datos nuevos
  [3] Orden superior ......... crear_filtro(predicado) -> función de filtrado
  [4] map .................... enriquecer_todos (map + enriquecer_producto)
  [5] filter ................. predicados es_agotado / es_bajo / es_normal / es_alerta + crear_filtro
  [6] reduce ................. paso_totales y paso_categoria con functools.reduce
  [7] Closure ................ crear_predicado_stock(limite)
  [8] Generador (lazy) ....... generar_alertas (usa yield)
  [9] Composición ............ componer(...) y el pipeline enriquecer_todos -> ensamblar_resultado

Nota de honestidad sobre Python: no tiene composición automática de funciones.
`componer` es una función escrita a mano que encadena las etapas.

La validación de entrada es propia (no reutiliza la imperativa) y se hace en la
frontera, fuera del núcleo puro. Sus reglas y mensajes son los mismos.
"""

import os
import sys
from functools import reduce

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "00_Comun"))

from modelo import (
    AGOTADO,
    BAJO,
    NORMAL,
    AgregadoCategoria,
    ConteoEstados,
    ErrorValidacion,
    Producto,
    ProductoCalculado,
    Resultado,
    Resumen,
)


def calcular_valor(producto):
    """valor = costo en centavos * existencias."""
    return producto.costo_centavos * producto.existencias


def clasificar_stock(producto):
    """Agotado, bajo o normal según existencias y stock mínimo."""
    if producto.existencias == 0:
        return AGOTADO
    if producto.existencias <= producto.stock_minimo:
        return BAJO
    return NORMAL


def calcular_reposicion(estado, producto):
    """Unidades sugeridas para llegar al objetivo; 0 si el stock es normal."""
    return 0 if estado == NORMAL else max(0, producto.stock_objetivo - producto.existencias)


def enriquecer_producto(producto):
    """Producto -> ProductoCalculado (valor, estado y reposición). Pura y sin mutar."""
    estado = clasificar_stock(producto)
    return ProductoCalculado(
        producto.producto_id,
        producto.categoria,
        producto.existencias,
        calcular_valor(producto),
        estado,
        calcular_reposicion(estado, producto),
    )


def es_agotado(calculado):
    return calculado.estado == AGOTADO


def es_bajo(calculado):
    return calculado.estado == BAJO


def es_normal(calculado):
    return calculado.estado == NORMAL


def es_alerta(calculado):
    """Alerta = agotado o stock bajo."""
    return calculado.estado != NORMAL


def crear_filtro(predicado):
    def filtrar(coleccion):
        return tuple(filter(predicado, coleccion))

    return filtrar


def crear_predicado_stock(limite):
    def requiere_alerta_critica(producto):
        return producto.existencias <= limite

    return requiere_alerta_critica


def generar_alertas(calculados):
    for calculado in calculados:
        if es_alerta(calculado):
            yield calculado


TOTALES_INICIALES = (0, 0, 0, 0, 0, 0, 0)


def paso_totales(acc, c):
    procesados, unidades, valor, ag, ba, no, repo = acc
    return (
        procesados + 1,
        unidades + c.existencias,
        valor + c.valor_centavos,
        ag + (c.estado == AGOTADO),
        ba + (c.estado == BAJO),
        no + (c.estado == NORMAL),
        repo + c.reposicion,
    )


def paso_categoria(acc, c):
    """Acumulador: dict categoria -> (cantidad, unidades, valor).

    Devuelve un dict NUEVO ({**acc, ...}); nunca modifica el recibido. Con pocas
    categorías copiar es barato; con muchísimas sería más caro (ver README).
    """
    cantidad, unidades, valor = acc.get(c.categoria, (0, 0, 0))
    return {**acc, c.categoria: (cantidad + 1, unidades + c.existencias, valor + c.valor_centavos)}


def _agregados_ordenados(por_categoria):
    return tuple(
        AgregadoCategoria(nombre, *por_categoria[nombre]) for nombre in sorted(por_categoria)
    )


def enriquecer_todos(productos):
    return tuple(map(enriquecer_producto, productos))


def resumir(fuente):
    """Consolida totales, alertas y agregados por categoría.

    `fuente` es una función sin argumentos que devuelve un iterable NUEVO de
    ProductoCalculado cada vez que se llama. Así la misma lógica sirve para
    una tuple ya materializada (inmediata) o para un `map` perezoso.
    """
    procesados, unidades, valor, ag, ba, no, repo = reduce(paso_totales, fuente(), TOTALES_INICIALES)
    por_categoria = reduce(paso_categoria, fuente(), {})
    alertas = tuple(generar_alertas(fuente()))
    return Resumen(
        procesados,
        unidades,
        valor,
        ConteoEstados(ag, ba, no),
        repo,
        alertas,
        _agregados_ordenados(por_categoria),
    )


def ensamblar_resultado(calculados):
    """Etapa final del pipeline: ProductoCalculado* -> Resultado completo."""
    r = resumir(lambda: calculados)
    return Resultado(
        r.productos_procesados,
        r.unidades_totales,
        r.valor_total_centavos,
        r.conteo_estados,
        r.reposicion_total,
        calculados,
        r.alertas,
        r.por_categoria,
    )


def componer(*funciones):
    def compuesta(valor):
        return reduce(lambda acc, f: f(acc), funciones, valor)

    return compuesta


procesar_inventario_pipeline = componer(enriquecer_todos, ensamblar_resultado)


def procesar_inventario(productos):
    """Función principal del benchmark: consume todas las etapas y devuelve Resultado."""
    return procesar_inventario_pipeline(productos)


def resumen_inmediato(productos):
    """Materializa explícitamente la etapa intermedia (tuple de calculados)."""
    calculados = tuple(map(enriquecer_producto, productos))
    return resumir(lambda: calculados)


def resumen_perezoso(productos):
    """No materializa los calculados: cada pasada encadena map -> reduce/generador."""
    return resumir(lambda: map(enriquecer_producto, productos))


def _es_entero(valor):
    return isinstance(valor, int) and not isinstance(valor, bool)


def _chequeo_tipo(posicion, p, es_dup):
    if isinstance(p, Producto):
        return None
    if isinstance(p, tuple):
        return (
            f"registro {posicion}: se esperaban {len(Producto._fields)} campos "
            f"({', '.join(Producto._fields)}) y llegaron {len(p)}"
        )
    return f"registro {posicion}: tipo inválido {type(p).__name__}, se esperaba Producto"


def _chequeo_id(posicion, p, es_dup):
    if not _es_entero(p.producto_id) or p.producto_id <= 0:
        return f"registro {posicion}: producto_id debe ser un entero positivo, llegó {p.producto_id!r}"
    return None


def _chequeo_duplicado(posicion, p, es_dup):
    return f"registro {posicion}: producto_id {p.producto_id} duplicado" if es_dup else None


def _chequeo_categoria(posicion, p, es_dup):
    if not isinstance(p.categoria, str) or not p.categoria.strip():
        return f"producto {p.producto_id}: categoria debe ser un texto no vacío, llegó {p.categoria!r}"
    return None


def crear_chequeo_entero_no_negativo(campo):
    """Closure: fabrica un chequeo para un campo entero >= 0."""

    def chequeo(posicion, p, es_dup):
        valor = getattr(p, campo)
        if not _es_entero(valor):
            return f"producto {p.producto_id}: {campo} debe ser un entero, llegó {valor!r}"
        if valor < 0:
            return f"producto {p.producto_id}: {campo} no puede ser negativo, llegó {valor}"
        return None

    return chequeo


def _chequeo_objetivo(posicion, p, es_dup):
    if not _es_entero(p.stock_objetivo):
        return f"producto {p.producto_id}: stock_objetivo debe ser un entero, llegó {p.stock_objetivo!r}"
    if p.stock_objetivo < p.stock_minimo:
        return (
            f"producto {p.producto_id}: stock_objetivo ({p.stock_objetivo}) "
            f"no puede ser menor que stock_minimo ({p.stock_minimo})"
        )
    return None


CHEQUEOS = (
    _chequeo_tipo,
    _chequeo_id,
    _chequeo_duplicado,
    _chequeo_categoria,
    crear_chequeo_entero_no_negativo("costo_centavos"),
    crear_chequeo_entero_no_negativo("existencias"),
    crear_chequeo_entero_no_negativo("stock_minimo"),
    _chequeo_objetivo,
)


def _posiciones_duplicadas(productos):
    """Posiciones cuyo ID ya apareció antes (set local al generador, no compartido)."""
    vistos = set()
    for posicion, p in enumerate(productos):
        if isinstance(p, Producto) and _es_entero(p.producto_id) and p.producto_id > 0:
            if p.producto_id in vistos:
                yield posicion
            vistos.add(p.producto_id)


def primer_error_registro(posicion, p, es_dup):
    """Primer mensaje de error de un registro, o None si es válido (lazy: map + next)."""
    mensajes = map(lambda chequeo: chequeo(posicion, p, es_dup), CHEQUEOS)
    return next(filter(None, mensajes), None)


def buscar_primer_error(productos):
    """Devuelve el primer mensaje de error de la colección, o None (estilo Optional)."""
    duplicadas = frozenset(_posiciones_duplicadas(productos))
    errores = (
        primer_error_registro(posicion, p, posicion in duplicadas)
        for posicion, p in enumerate(productos)
    )
    return next(filter(None, errores), None)


def validar_productos(productos):
    """Frontera de entrada: lanza ErrorValidacion si hay algún error."""
    error = buscar_primer_error(productos)
    if error is not None:
        raise ErrorValidacion(error)


def procesar_inventario_validado(productos):
    validar_productos(productos)
    return procesar_inventario(productos)
