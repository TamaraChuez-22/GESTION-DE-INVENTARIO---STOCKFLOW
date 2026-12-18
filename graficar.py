"""Genera los gráficos a partir de los CSV consolidados REALES (no hay cifras manuales).

Uso (desde la raíz del proyecto):
    python 05_Experimentos/graficar.py

Salidas en 06_Resultados/Graficos/:
    tiempo_vs_registros.png, memoria_vs_registros.png, lazy_tiempo_memoria.png
Los ejes usan escala logarítmica (rotulada) porque N va de 100 a 1.000.000.
"""

import csv
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

AQUI = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(AQUI, "..", "06_Resultados")
GRAF = os.path.join(RES, "Graficos")
COLORES = {"imperativo": "#1f77b4", "funcional": "#d95f02", "inmediata": "#1f77b4", "perezosa": "#d95f02"}


def leer(ruta):
    with open(ruta, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def series(filas, columna):
    datos = {}
    for fila in filas:
        if fila[columna] == "":
            continue
        datos.setdefault(fila["paradigma"], []).append((int(fila["N"]), float(fila[columna])))
    return {k: sorted(v) for k, v in datos.items()}


def grafico_lineas(filas, columna, titulo, etiqueta_y, archivo):
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    for nombre, puntos in series(filas, columna).items():
        xs, ys = zip(*puntos)
        ax.plot(xs, ys, marker="o", linewidth=2, label=nombre.capitalize(), color=COLORES.get(nombre))
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Número de registros N (escala logarítmica)")
    ax.set_ylabel(etiqueta_y + " (escala logarítmica)")
    ax.set_title(titulo)
    ax.grid(True, which="both", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(GRAF, archivo), dpi=150)
    plt.close(fig)


def grafico_lazy(filas, archivo):
    """Barras agrupadas por N: tiempo y memoria de inmediata vs perezosa."""
    tamanos = sorted({int(f["N"]) for f in filas})
    estrategias = ["inmediata", "perezosa"]
    fig, ejes = plt.subplots(1, 2, figsize=(10, 4.6))
    for ax, columna, etiqueta in (
        (ejes[0], "tiempo_ms_promedio", "Tiempo promedio (ms)"),
        (ejes[1], "memoria_peak_MB_promedio", "Memoria pico (MB, tracemalloc)"),
    ):
        ancho = 0.38
        for i, est in enumerate(estrategias):
            valores = [
                next(float(f[columna]) for f in filas if f["paradigma"] == est and int(f["N"]) == n)
                for n in tamanos
            ]
            posiciones = [j + (i - 0.5) * ancho for j in range(len(tamanos))]
            ax.bar(posiciones, valores, ancho, label=est.capitalize(), color=COLORES[est])
        ax.set_xticks(range(len(tamanos)))
        ax.set_xticklabels([f"{n:,}".replace(",", ".") for n in tamanos])
        ax.set_xlabel("Número de registros N")
        ax.set_ylabel(etiqueta)
        ax.grid(True, axis="y", alpha=0.3)
        ax.legend()
    fig.suptitle("Evaluación inmediata vs perezosa")
    fig.tight_layout()
    fig.savefig(os.path.join(GRAF, archivo), dpi=150)
    plt.close(fig)


def main():
    os.makedirs(GRAF, exist_ok=True)
    consolidado = leer(os.path.join(RES, "Mediciones_consolidadas.csv"))
    grafico_lineas(
        consolidado, "tiempo_ms_promedio", "Tiempo de procesamiento vs número de registros",
        "Tiempo promedio (ms)", "tiempo_vs_registros.png",
    )
    grafico_lineas(
        consolidado, "memoria_peak_MB_promedio", "Memoria pico vs número de registros",
        "Memoria pico (MB, tracemalloc)", "memoria_vs_registros.png",
    )
    ruta_lazy = os.path.join(RES, "Mediciones_lazy_consolidadas.csv")
    if os.path.exists(ruta_lazy):
        grafico_lazy(leer(ruta_lazy), "lazy_tiempo_memoria.png")
    print("Gráficos escritos en", os.path.abspath(GRAF))


if __name__ == "__main__":
    main()
