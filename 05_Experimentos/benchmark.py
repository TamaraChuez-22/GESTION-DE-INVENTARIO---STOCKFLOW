"""Benchmark imperativo vs funcional (tiempo y memoria en corridas separadas).

Uso (desde la raíz del proyecto):
    python 05_Experimentos/benchmark.py              # todo: tiempo, memoria y consolidación
    python 05_Experimentos/benchmark.py --modo tiempo
    python 05_Experimentos/benchmark.py --modo memoria
    python 05_Experimentos/benchmark.py --tamanos 100 1000   # prueba rápida (no usar para el informe)

Salidas en 06_Resultados/:
    Mediciones_detalladas.csv, Mediciones_consolidadas.csv, entorno.txt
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

TAMANOS = (100, 1_000, 10_000, 100_000, 1_000_000)
REPETICIONES = 3
RES = os.path.join(RAIZ, "06_Resultados")
TMP_TIEMPO = os.path.join(RES, "_tmp_tiempo.csv")
TMP_MEMORIA = os.path.join(RES, "_tmp_memoria.csv")
DETALLE = os.path.join(RES, "Mediciones_detalladas.csv")
CONSOLIDADO = os.path.join(RES, "Mediciones_consolidadas.csv")

FUNCIONES = {
    "imperativo": imperativo.procesar_inventario,
    "funcional": funcional.procesar_inventario,
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modo", choices=("todo", "tiempo", "memoria", "consolidar"), default="todo")
    ap.add_argument("--tamanos", type=int, nargs="+", default=list(TAMANOS))
    ap.add_argument("--repeticiones", type=int, default=REPETICIONES)
    args = ap.parse_args()
    os.makedirs(RES, exist_ok=True)

    if args.modo == "todo":
        medicion.exigir_respaldo(RES, ("Mediciones_detalladas.csv", "Mediciones_consolidadas.csv"))
        with open(os.path.join(RES, "entorno.txt"), "w", encoding="utf-8") as f:
            for k, v in medicion.descripcion_entorno().items():
                f.write(f"{k}: {v}\n")
        extra = ["--tamanos", *map(str, args.tamanos), "--repeticiones", str(args.repeticiones)]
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
