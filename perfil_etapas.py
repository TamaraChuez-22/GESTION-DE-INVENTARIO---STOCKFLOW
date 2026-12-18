"""Desglose complementario por etapas de la versión funcional (N=100.000).

NO sustituye al benchmark principal: sirve para explicar DÓNDE se va el tiempo
de la versión funcional, en vez de suponerlo. Mide cada etapa por separado con
la misma metodología de tiempo (perf_counter, gc desactivado) y toma la mediana
de 5 repeticiones.

Uso: python 05_Experimentos/perfil_etapas.py
Salida: 06_Resultados/Perfil_etapas.csv
"""

import os
import statistics
import sys
from functools import reduce

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
for carpeta in ("00_Comun", "01_Imperativo", "02_Funcional", "03_Generador_Datos", "05_Experimentos"):
    sys.path.insert(0, os.path.join(RAIZ, carpeta))

import funcional as fun
import imperativo as imp
import medicion
from generador import generar_productos

N = 100_000
REPS = 5


def mediana_ms(funcion, entrada):
    tiempos = [medicion.medir_tiempo_ms(funcion, entrada)[0] for _ in range(REPS)]
    return statistics.median(tiempos)


def main():
    datos = generar_productos(N)
    calculados = fun.enriquecer_todos(datos)

    etapas = [
        ("imperativo completo (referencia)", imp.procesar_inventario, datos),
        ("funcional completo", fun.procesar_inventario, datos),
        ("funcional: map enriquecer_producto", fun.enriquecer_todos, datos),
        ("funcional: reduce totales", lambda c: reduce(fun.paso_totales, c, fun.TOTALES_INICIALES), calculados),
        ("funcional: reduce por categoría", lambda c: reduce(fun.paso_categoria, c, {}), calculados),
        ("funcional: generador de alertas", lambda c: tuple(fun.generar_alertas(c)), calculados),
    ]
    filas = []
    for nombre, funcion, entrada in etapas:
        filas.append({"etapa": nombre, "N": N, "tiempo_ms_mediana": round(mediana_ms(funcion, entrada), 3)})
        print(f"{nombre:40s} {filas[-1]['tiempo_ms_mediana']:>10.3f} ms")

    medicion.escribir_csv(
        os.path.join(RAIZ, "06_Resultados", "Perfil_etapas.csv"), filas, ["etapa", "N", "tiempo_ms_mediana"]
    )


if __name__ == "__main__":
    main()
