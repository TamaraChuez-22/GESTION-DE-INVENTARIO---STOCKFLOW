"""Ejecuta las pruebas con pytest y guarda la salida REAL en 06_Resultados/salida_pruebas.txt.

Existe para que el archivo se guarde siempre en UTF-8, en cualquier sistema:
en Windows PowerShell 5.1 la redirección con `>` escribe UTF-16 y el informe
no podría leerlo. La salida de pytest no se modifica.

Uso (desde la raíz del proyecto):  python 05_Experimentos/ejecutar_pruebas.py
Devuelve el mismo código de salida que pytest (0 si todo pasó).
"""

import os
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, ".."))
SALIDA = os.path.join(RAIZ, "06_Resultados", "salida_pruebas.txt")


def main():
    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    entorno = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    proceso = subprocess.run(
        [sys.executable, "-m", "pytest", "04_Pruebas", "-v", "-p", "no:cacheprovider", "--color=no"],
        cwd=RAIZ,
        capture_output=True,
        env=entorno,
    )
    texto = proceso.stdout.decode("utf-8", errors="replace") + proceso.stderr.decode("utf-8", errors="replace")
    with open(SALIDA, "w", encoding="utf-8", newline="\n") as f:
        f.write(texto)
    ultimas = [linea for linea in texto.strip().splitlines() if linea.strip()]
    print(ultimas[-1] if ultimas else "(sin salida)")
    print("Salida completa guardada en", SALIDA)
    return proceso.returncode


if __name__ == "__main__":
    sys.exit(main())
