# STOCKFLOW — Del código imperativo al código funcional

Actividad UPSE, escenario **C: gestión de inventario**, en Python.
Dos programas equivalentes que procesan el mismo inventario: uno **imperativo** (ciclos, condiciones, acumuladores) y uno **funcional** (funciones puras, inmutabilidad, `map`/`filter`/`reduce`, closure, generador y composición), con pruebas, benchmarks, gráficos e informe.

## Estructura

```text
00_Comun/modelo.py              Producto (NamedTuple), fixture y contrato de resultado compartido por ambas versiones
01_Imperativo/imperativo.py     validar_productos, procesar_inventario
02_Funcional/funcional.py       nueve conceptos funcionales, validación propia, resúmenes inmediato/perezoso
03_Generador_Datos/generador.py generar_productos(cantidad, semilla=42)
04_Pruebas/test_validacion.py   75 pruebas con pytest
05_Experimentos/                benchmark.py, benchmark_lazy.py, perfil_etapas.py, graficar.py,
                                generar_informe.py, ejecutar_pruebas.py, medicion.py
06_Resultados/                  CSV de mediciones, entorno.txt, salida_pruebas.txt y Graficos/
07_Informe.pdf
Dependencias/                   requirements.txt y LEEME.txt
```

`00_Comun/` es una adición propia: contiene el módulo que las dos versiones comparten para garantizar el mismo contrato de resultado.

## Versión de Python y dependencias

- Las 75 pruebas pasaron con CPython 3.13.18 (primera ejecución, en la nube) y con CPython 3.14.5 en Windows 11. No las probé con otras versiones.
- La lógica, el generador y los benchmarks usan solo la biblioteca estándar.
- Auxiliares (`Dependencias/requirements.txt`): `pytest`, `matplotlib` (gráficos) y `reportlab` (PDF del informe).

## Cómo ejecutar en Windows 11

Desde la carpeta raíz del proyecto, en el Símbolo del sistema:

```bat
py -3 -m venv .venv
.venv\Scripts\activate
pip install -r Dependencias\requirements.txt
python --version

python 05_Experimentos\ejecutar_pruebas.py
python 05_Experimentos\benchmark.py
python 05_Experimentos\benchmark_lazy.py
python 05_Experimentos\perfil_etapas.py
python 05_Experimentos\graficar.py
python 05_Experimentos\generar_informe.py
```

En Linux o macOS es lo mismo con `python3 -m venv .venv`, `source .venv/bin/activate` y `/` en las rutas.

Notas:

- **Resultados ya incluidos.** `06_Resultados/` trae las mediciones del informe. Si vuelves a medir, `benchmark.py` y `benchmark_lazy.py` se detienen con un mensaje mientras no exista el respaldo: copia antes `06_Resultados` a una carpeta `06_Resultados_nube` (así no se pisan las mediciones originales).
- **Medición justa (recomendación general):** cierra otros programas y conecta el cargador mientras corre. Si N = 1.000.000 falla por memoria, documenta la excepción en lugar de inventar la fila.
- `generar_informe.py` reescribe `07_Informe.pdf` con las cifras de `06_Resultados/`. La reflexión 8 (mantenibilidad) es personal: se lee de un archivo `Reflexion_8_estudiante.txt` en la carpeta raíz; si no existe, el informe muestra un marcador rojo PENDIENTE en esa respuesta. Este script también escribe un archivo de apoyo adicional en la raíz, que no forma parte de la entrega.

## Uso de las funciones

```python
from imperativo import validar_productos, procesar_inventario
import funcional
from generador import generar_productos

datos = generar_productos(1000, semilla=42)
validar_productos(datos)
r1 = procesar_inventario(datos)
r2 = funcional.procesar_inventario(datos)
assert r1 == r2
```

## Decisiones de diseño

- **Dinero en centavos enteros**; solo se convierte a moneda para mostrar (`centavos_a_moneda`).
- **Contrato de resultado común sin diccionarios**, para comparar con `==` sin depender del orden. Productos y alertas siguen el orden de entrada; categorías, orden alfabético.
- **Validación fuera del núcleo** y fuera de la región medida. Cada versión tiene su propia validación; las pruebas comprueban que aceptan y rechazan lo mismo, con el mismo mensaje.
- **`reduce` con acumuladores inmutables** (tupla para los totales; `dict` nuevo con `{**acc, ...}` para categorías).
- **Experimento perezoso con `Resumen`**: se compara el resultado sin la lista completa de productos enriquecidos, porque esa lista dominaría la memoria en ambas estrategias. La estrategia perezosa vuelve a enriquecer cada producto en cada una de sus tres pasadas.
- **No se usan** concurrencia, asyncio, decoradores ni framework: la actividad no los exige.

## Metodología de medición (resumen)

- `time.perf_counter()`, con `gc.collect()` antes y recolector de basura desactivado solo durante la región medida.
- Generación de datos, validación, verificación de equivalencia e impresión quedan fuera de lo medido.
- Memoria con `tracemalloc`: mide memoria asignada y trazada por Python, **no** toda la memoria residente del proceso. Se inicia después de generar los datos (1 MB = 1024·1024 bytes).
- 5 tamaños (100 a 1.000.000), 3 repeticiones por paradigma y tamaño; tiempo y memoria en procesos separados; las repeticiones alternan el orden de los paradigmas.
- `06_Resultados/entorno.txt` registra el equipo de las mediciones vigentes.

## Límites conocidos

- Las mediciones salen de un solo equipo (ver `06_Resultados/entorno.txt`) y 3 repeticiones por punto; la variabilidad aparece en el informe. No se hizo análisis estadístico formal.
- `tracemalloc` no mide la memoria total del proceso.
- El desglose por etapas es una ejecución aparte y complementaria; sus totales no coinciden exactamente con el benchmark principal.
- La explicación de las diferencias de tiempo y memoria en el informe es una interpretación, no una causa medida por separado.
