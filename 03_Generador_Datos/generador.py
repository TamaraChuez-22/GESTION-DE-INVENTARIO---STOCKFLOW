"""Generador reproducible de productos sintéticos para STOCKFLOW.

Rangos documentados (todos enteros):
- costo_centavos:  500 a 250000   (5,00 a 2.500,00)
- stock_minimo:    0 a 50
- stock_objetivo:  stock_minimo + (10 a 100)   -> siempre >= stock_minimo
- existencias:     escogidas para producir una mezcla de estados:
                   ~10% agotados (0), ~25% bajos (1..stock_minimo),
                   el resto normales (stock_minimo+1 .. stock_objetivo*2)
- categoria:       una de CATEGORIAS
- producto_id:     1..cantidad (únicos y consecutivos)

Se usa random.Random(semilla) local: no se toca el estado aleatorio global.
La misma semilla y cantidad producen exactamente la misma secuencia.
"""

import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "00_Comun"))

from modelo import CATEGORIAS, Producto

COSTO_MIN, COSTO_MAX = 500, 250000
MINIMO_MIN, MINIMO_MAX = 0, 50
EXTRA_OBJETIVO_MIN, EXTRA_OBJETIVO_MAX = 10, 100
PROB_AGOTADO = 0.10
PROB_BAJO = 0.25


def generar_productos(cantidad, semilla=42):
    """Devuelve una tupla de `cantidad` productos válidos y reproducibles."""
    if not isinstance(cantidad, int) or isinstance(cantidad, bool) or cantidad < 0:
        raise ValueError("cantidad debe ser un entero no negativo")

    rng = random.Random(semilla)
    productos = []
    for producto_id in range(1, cantidad + 1):
        categoria = rng.choice(CATEGORIAS)
        costo = rng.randint(COSTO_MIN, COSTO_MAX)
        minimo = rng.randint(MINIMO_MIN, MINIMO_MAX)
        objetivo = minimo + rng.randint(EXTRA_OBJETIVO_MIN, EXTRA_OBJETIVO_MAX)

        sorteo = rng.random()
        if sorteo < PROB_AGOTADO:
            existencias = 0
        elif sorteo < PROB_AGOTADO + PROB_BAJO and minimo >= 1:
            existencias = rng.randint(1, minimo)
        else:
            existencias = rng.randint(minimo + 1, objetivo * 2)

        productos.append(Producto(producto_id, categoria, costo, existencias, minimo, objetivo))
    return tuple(productos)
