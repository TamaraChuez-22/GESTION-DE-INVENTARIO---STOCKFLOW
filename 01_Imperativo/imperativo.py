"""STOCKFLOW — versión imperativa.

Estilo: ciclo `for`, `if/elif/else`, acumuladores explícitos y estado local
que se va actualizando paso a paso. No imprime nada: devuelve un `Resultado`
(ver 00_Comun/modelo.py) que la versión funcional también debe producir.
"""

import os
import sys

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
)

CAMPOS_ENTERO_NO_NEGATIVO = ("costo_centavos", "existencias", "stock_minimo")


def _es_entero(valor):
    """True solo para int reales: `bool` es subclase de int y se rechaza."""
    return isinstance(valor, int) and not isinstance(valor, bool)


def validar_productos(productos):
    """Valida la entrada completa. Lanza ErrorValidacion con mensaje claro.

    No devuelve nada: si no lanza, los datos son válidos. Se llama antes del
    procesamiento, de modo que `procesar_inventario` no mezcla validación con
    cálculo.
    """
    ids_vistos = set()
    for posicion, p in enumerate(productos):
        if not isinstance(p, Producto):
            if isinstance(p, tuple):
                raise ErrorValidacion(
                    f"registro {posicion}: se esperaban {len(Producto._fields)} campos "
                    f"({', '.join(Producto._fields)}) y llegaron {len(p)}"
                )
            raise ErrorValidacion(
                f"registro {posicion}: tipo inválido {type(p).__name__}, se esperaba Producto"
            )

        if not _es_entero(p.producto_id) or p.producto_id <= 0:
            raise ErrorValidacion(
                f"registro {posicion}: producto_id debe ser un entero positivo, llegó {p.producto_id!r}"
            )
        if p.producto_id in ids_vistos:
            raise ErrorValidacion(f"registro {posicion}: producto_id {p.producto_id} duplicado")
        ids_vistos.add(p.producto_id)

        if not isinstance(p.categoria, str) or not p.categoria.strip():
            raise ErrorValidacion(
                f"producto {p.producto_id}: categoria debe ser un texto no vacío, llegó {p.categoria!r}"
            )

        for campo in CAMPOS_ENTERO_NO_NEGATIVO:
            valor = getattr(p, campo)
            if not _es_entero(valor):
                raise ErrorValidacion(
                    f"producto {p.producto_id}: {campo} debe ser un entero, llegó {valor!r}"
                )
            if valor < 0:
                raise ErrorValidacion(
                    f"producto {p.producto_id}: {campo} no puede ser negativo, llegó {valor}"
                )

        if not _es_entero(p.stock_objetivo):
            raise ErrorValidacion(
                f"producto {p.producto_id}: stock_objetivo debe ser un entero, llegó {p.stock_objetivo!r}"
            )
        if p.stock_objetivo < p.stock_minimo:
            raise ErrorValidacion(
                f"producto {p.producto_id}: stock_objetivo ({p.stock_objetivo}) "
                f"no puede ser menor que stock_minimo ({p.stock_minimo})"
            )


def procesar_inventario(productos):
    """Procesa el inventario con un único ciclo y acumuladores explícitos.

    Asume datos ya validados (ver `validar_productos`). Devuelve un Resultado.
    """
    unidades_totales = 0
    valor_total = 0
    agotados = 0
    bajos = 0
    normales = 0
    reposicion_total = 0
    procesados = 0
    lista_productos = []
    lista_alertas = []
    categorias = {}

    for p in productos:
        valor = p.costo_centavos * p.existencias

        if p.existencias == 0:
            estado = AGOTADO
            agotados += 1
        elif p.existencias <= p.stock_minimo:
            estado = BAJO
            bajos += 1
        else:
            estado = NORMAL
            normales += 1

        if estado == NORMAL:
            reposicion = 0
        else:
            reposicion = max(0, p.stock_objetivo - p.existencias)

        calculado = ProductoCalculado(
            p.producto_id, p.categoria, p.existencias, valor, estado, reposicion
        )
        lista_productos.append(calculado)
        if estado != NORMAL:
            lista_alertas.append(calculado)

        procesados += 1
        unidades_totales += p.existencias
        valor_total += valor
        reposicion_total += reposicion

        if p.categoria not in categorias:
            categorias[p.categoria] = [0, 0, 0]
        acumulado = categorias[p.categoria]
        acumulado[0] += 1
        acumulado[1] += p.existencias
        acumulado[2] += valor

    por_categoria = []
    for nombre in sorted(categorias):
        cantidad, unidades, valor_cat = categorias[nombre]
        por_categoria.append(AgregadoCategoria(nombre, cantidad, unidades, valor_cat))

    return Resultado(
        productos_procesados=procesados,
        unidades_totales=unidades_totales,
        valor_total_centavos=valor_total,
        conteo_estados=ConteoEstados(agotados, bajos, normales),
        reposicion_total=reposicion_total,
        productos=tuple(lista_productos),
        alertas=tuple(lista_alertas),
        por_categoria=tuple(por_categoria),
    )


def procesar_inventario_validado(productos):
    """Conveniencia: valida y luego procesa."""
    validar_productos(productos)
    return procesar_inventario(productos)
