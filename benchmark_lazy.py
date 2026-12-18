"""Experimento: evaluación inmediata vs perezosa.

Misma fuente de datos, mismas reglas y mismas funciones de transformación
(`funcional.resumir`); solo cambia la fuente de ProductoCalculado:
  - inmediata: materializa la etapa intermedia en una tuple (tuple(map(...)))
  - perezosa : encadena map -> reduce / generador sin guardar la etapa intermedia
Ambas consumen la secuencia por completo y devuelven un `Resumen` (ver modelo.py),
que es el resultado sin la lista completa de productos, para que esa lista no
oculte la diferencia entre estrategias.

Uso (desde la raíz del proyecto):
    python 05_Experimentos/benchmark_lazy.py
    python 05_Experimentos/benchmark_lazy.py --tamanos 1000 10000   # prueba rápida
"""

import argparse
import os
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
for carpeta in ("00_Comun", "01_Imperativo", "02_Funcional", "03_Generador_Datos", "05_Experimentos"):
    sys.path.insert(0, os.path.join(RAIZ, carpeta))

import funcional
import imperativo
import medicion
from generador import generar_productos

TAMANOS = (100_000, 1_000_000)
REPETICIONES = 3
RES = os.path.join(RAIZ, "06_Resultados")
TMP_TIEMPO = os.path.join(RES, "_tmp_lazy_tiempo.csv")
TMP_MEMORIA = os.path.join(RES, "_tmp_lazy_memoria.csv")
DETALLE = os.path.join(RES, "Mediciones_lazy_detalladas.csv")
CONSOLIDADO = os.path.join(RES, "Mediciones_lazy_consolidadas.csv")

FUNCIONES = {
    "inmediata": funcional.resumen_inmediato,
    "perezosa": funcional.resumen_perezoso,
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modo", choices=("todo", "tiempo", "memoria", "consolidar"), default="todo")
    ap.add_argument("--tamanos", type=int, nargs="+", default=list(TAMANOS))
    ap.add_argument("--repeticiones", type=int, default=REPETICIONES)
    args = ap.parse_args()
    os.makedirs(RES, exist_ok=True)

    if args.modo == "todo":
        medicion.exigir_respaldo(RES, ("Mediciones_lazy_detalladas.csv", "Mediciones_lazy_consolidadas.csv"))
        extra =["--tamanos", *map(str, args.tamanos), "--repeticiones", str(args.repeticiones)]
        for modo in ("tiempo", "memoria"):
            subprocess.run([sys.executable, os.path.abspath(__file__), "--modo", modo, *extra], check=True)
        subprocess.run([sys.executable, os.path.abspath(__file__), "--modo", "consolidar"], check=True)
        return

    if args.modo == "consolidar":
        detalle, consolidado = medicion.consolidar(TMP_TIEMPO, TMP_MEMORIA, DETALLE, CONSOLIDADO)
        os.remove(TMP_TIEMPO)
        os.remove(TMP_MEMORIA)
        print(f"Escritos {DETALLE} ({len(detalle)} filas) y {CONSOLIDADO} ({len(consolidado)} filas)")
        return

    columna = "tiempo_ms" if args.modo == "tiempo" else "memoria_peak_MB"
    filas = medicion.correr(
        args.modo,
        args.tamanos,
        FUNCIONES,
        args.repeticiones,
        generar=generar_productos,
        validar=imperativo.validar_productos,
        columna=columna,
    )
    destino = TMP_TIEMPO if args.modo == "tiempo" else TMP_MEMORIA
    medicion.escribir_csv(
        destino, filas, ["paradigma", "N", "repeticion", columna, "equivalencia", "notas"]
    )


if __name__ == "__main__":
    main()
