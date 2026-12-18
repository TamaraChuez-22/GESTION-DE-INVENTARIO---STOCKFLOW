"""Utilidades de medición compartidas por benchmark.py y benchmark_lazy.py.

Metodología (la misma para todas las mediciones):
- Tiempo: time.perf_counter(), con gc.collect() antes y recolector de basura
  desactivado SOLO durante la región medida (como hace timeit). Se mide
  únicamente la llamada a la función de procesamiento.
- Memoria: tracemalloc. Mide la memoria asignada y trazada por Python, no toda
  la memoria residente del proceso (RSS). Se inicia DESPUÉS de generar los
  datos, así que el pico (peak) es la memoria ADICIONAL que el procesamiento
  necesita sobre la entrada. Se reinicia el trazado en cada ejecución. 1 MB = 1024*1024 bytes.
- Tiempo y memoria se miden en procesos separados (tracemalloc ralentiza el código).
- Generación de datos, validación, verificación de equivalencia e impresión
  quedan fuera de la región medida.
- Las repeticiones alternan el orden de los paradigmas para no favorecer a uno.
"""

import csv
import gc
import os
import platform
import statistics
import sys
import time
import tracemalloc

MB = 1024 * 1024


def medir_tiempo_ms(funcion, datos):
    """Devuelve (tiempo_ms, resultado). El resultado se retorna fuera de la región medida."""
    gc.collect()
    gc.disable()
    try:
        inicio = time.perf_counter()
        resultado = funcion(datos)
        fin = time.perf_counter()
    finally:
        gc.enable()
    return (fin - inicio) * 1000.0, resultado


def medir_pico_mb(funcion, datos):
    """Devuelve (pico_MB, resultado) con tracemalloc iniciado justo antes de la llamada."""
    gc.collect()
    tracemalloc.start()
    try:
        resultado = funcion(datos)
        _, pico = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return pico / MB, resultado


def correr(modo, tamanos, funciones, repeticiones, generar, validar, columna):
    """Ejecuta todas las mediciones de un modo ('tiempo' o 'memoria') y devuelve filas.

    funciones: dict nombre -> callable(datos) con el mismo contrato de resultado.
    columna:   nombre de la columna 'tiempo_ms' o 'memoria_peak_MB'.
    """
    filas = []
    nombres = list(funciones)

    muestra = generar(200)
    for f in funciones.values():
        f(muestra)

    for n in tamanos:
        print(f"[{modo}] N={n:,}: generando datos...", flush=True)
        datos = generar(n)
        validar(datos)

        equivalencia = ""
        if modo == "tiempo":
            resultados = [funciones[nombre](datos) for nombre in nombres]
            equivalencia = all(r == resultados[0] for r in resultados[1:])
            del resultados
            gc.collect()

        for rep in range(1, repeticiones + 1):
            orden = nombres if rep % 2 == 1 else nombres[::-1]
            for nombre in orden:
                nota = ""
                try:
                    if modo == "tiempo":
                        valor, resultado = medir_tiempo_ms(funciones[nombre], datos)
                        nota = "gc desactivado durante la medición"
                    else:
                        valor, resultado = medir_pico_mb(funciones[nombre], datos)
                        nota = "tracemalloc: pico adicional a la entrada"
                    del resultado
                except MemoryError:
                    valor, nota = "", "MemoryError: sin medición"
                filas.append(
                    {
                        "paradigma": nombre,
                        "N": n,
                        "repeticion": rep,
                        columna: valor if valor == "" else round(valor, 4),
                        "equivalencia": equivalencia,
                        "notas": nota,
                    }
                )
                gc.collect()
        print(f"[{modo}] N={n:,}: listo", flush=True)
        del datos
        gc.collect()
    return filas


def exigir_respaldo(carpeta_resultados, archivos):
    """Evita sobrescribir mediciones previas sin respaldo.

    Si ya existe alguno de `archivos` en `carpeta_resultados` y no existe la
    carpeta hermana `06_Resultados_nube` (respaldo de la primera tanda), se
    detiene con un mensaje claro en lugar de sobrescribir.
    """
    existentes = [a for a in archivos if os.path.exists(os.path.join(carpeta_resultados, a))]
    respaldo = os.path.join(os.path.dirname(os.path.abspath(carpeta_resultados)), "06_Resultados_nube")
    if existentes and not os.path.isdir(respaldo):
        sys.exit(
            "DETENIDO: ya hay mediciones en 06_Resultados y no existe el respaldo 06_Resultados_nube.\n"
            "Copia la carpeta 06_Resultados a 06_Resultados_nube antes de medir de nuevo."
        )


def escribir_csv(ruta, filas, columnas):
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columnas)
        w.writeheader()
        w.writerows(filas)


def leer_csv(ruta):
    with open(ruta, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def consolidar(ruta_tiempo, ruta_memoria, ruta_detalle, ruta_consolidado):
    """Une tiempo y memoria en el CSV de detalle y calcula promedios por (paradigma, N)."""
    tiempos = {(r["paradigma"], int(r["N"]), int(r["repeticion"])): r for r in leer_csv(ruta_tiempo)}
    memorias = {(r["paradigma"], int(r["N"]), int(r["repeticion"])): r for r in leer_csv(ruta_memoria)}

    detalle = []
    for clave in sorted(tiempos, key=lambda k: (k[1], k[0], k[2])):
        t = tiempos[clave]
        m = memorias.get(clave, {})
        notas = "; ".join(x for x in (t.get("notas", ""), m.get("notas", "")) if x)
        detalle.append(
            {
                "paradigma": clave[0],
                "N": clave[1],
                "repeticion": clave[2],
                "tiempo_ms": t["tiempo_ms"],
                "memoria_peak_MB": m.get("memoria_peak_MB", ""),
                "equivalencia": t["equivalencia"],
                "notas": notas,
            }
        )
    escribir_csv(
        ruta_detalle,
        detalle,
        ["paradigma", "N", "repeticion", "tiempo_ms", "memoria_peak_MB", "equivalencia", "notas"],
    )

    grupos = {}
    for fila in detalle:
        grupos.setdefault((fila["paradigma"], fila["N"]), []).append(fila)
    consolidado = []
    for (paradigma, n), filas in sorted(grupos.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        ts = [float(f["tiempo_ms"]) for f in filas if f["tiempo_ms"] != ""]
        ms = [float(f["memoria_peak_MB"]) for f in filas if f["memoria_peak_MB"] != ""]
        consolidado.append(
            {
                "paradigma": paradigma,
                "N": n,
                "repeticiones": len(filas),
                "tiempo_ms_promedio": round(statistics.mean(ts), 4) if ts else "",
                "tiempo_ms_min": round(min(ts), 4) if ts else "",
                "tiempo_ms_max": round(max(ts), 4) if ts else "",
                "memoria_peak_MB_promedio": round(statistics.mean(ms), 4) if ms else "",
                "equivalencia": all(f["equivalencia"] in ("True", True) for f in filas),
            }
        )
    escribir_csv(
        ruta_consolidado,
        consolidado,
        [
            "paradigma",
            "N",
            "repeticiones",
            "tiempo_ms_promedio",
            "tiempo_ms_min",
            "tiempo_ms_max",
            "memoria_peak_MB_promedio",
            "equivalencia",
        ],
    )
    return detalle, consolidado


def _cpu_ram_windows():
    """Modelo de CPU (registro de Windows) y RAM total (GlobalMemoryStatusEx).

    Solo biblioteca estándar. Si algo falla devuelve (None, None) y se usan los
    valores de respaldo de `descripcion_entorno`.
    """
    cpu = ram = None
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
        ) as clave:
            cpu = str(winreg.QueryValueEx(clave, "ProcessorNameString")[0]).strip()
    except Exception:
        pass
    try:
        import ctypes

        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        estado = MEMORYSTATUSEX()
        estado.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(estado)):
            ram = f"{estado.ullTotalPhys / 1024 ** 3:.1f} GiB"
    except Exception:
        pass
    return cpu, ram


def descripcion_entorno():
    """Datos reales del equipo donde se ejecuta (para documentar las mediciones)."""
    cpu = platform.processor() or "desconocido"
    ram = "desconocida"
    if sys.platform == "win32":
        cpu_w, ram_w = _cpu_ram_windows()
        cpu = cpu_w or cpu
        ram = ram_w or ram
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as f:
            for linea in f:
                if linea.startswith("model name"):
                    cpu = linea.split(":", 1)[1].strip()
                    break
    except OSError:
        pass
    try:
        with open("/proc/meminfo", encoding="utf-8") as f:
            ram = f"{int(f.readline().split()[1]) / 1024 / 1024:.1f} GiB"
    except (OSError, ValueError):
        pass
    return {
        "fecha": time.strftime("%Y-%m-%d %H:%M:%S"),
        "python": sys.version.split()[0],
        "implementacion": platform.python_implementation(),
        "sistema": platform.platform(),
        "cpu": cpu,
        "nucleos_logicos": os.cpu_count(),
        "ram": ram,
    }
