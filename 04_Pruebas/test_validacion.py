"""Pruebas de STOCKFLOW (pytest).

Cada prueba decide primero el comportamiento esperado (según las reglas de
negocio de la especificación) y luego lo comprueba contra las dos versiones.
Numeración de casos = sección 9 de la especificación.

Ejecutar desde la carpeta raíz del proyecto:
    python -m pytest 04_Pruebas -v
"""

import copy
import inspect
import os
import sys

import pytest

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
for carpeta in ("00_Comun", "01_Imperativo", "02_Funcional", "03_Generador_Datos"):
    sys.path.insert(0, os.path.join(RAIZ, carpeta))

import funcional
import imperativo
from generador import generar_productos
from modelo import (
    CATEGORIAS,
    FIXTURE,
    FIXTURE_ESPERADO,
    AgregadoCategoria,
    ConteoEstados,
    ErrorValidacion,
    Producto,
    Resumen,
)


@pytest.fixture(params=[imperativo, funcional], ids=["imperativo", "funcional"])
def impl(request):
    """Cada prueba que use `impl` se ejecuta con ambas versiones."""
    return request.param


def test_01_coleccion_vacia(impl):
    r = impl.procesar_inventario(())
    assert r.productos_procesados == 0
    assert r.unidades_totales == 0
    assert r.valor_total_centavos == 0
    assert r.conteo_estados == ConteoEstados(0, 0, 0)
    assert r.reposicion_total == 0
    assert r.productos == () and r.alertas == () and r.por_categoria == ()


def test_02_producto_normal(impl):
    r = impl.procesar_inventario((Producto(1, "Redes", 1000, 20, 5, 30),))
    (p,) = r.productos
    assert (p.valor_centavos, p.estado, p.reposicion) == (20000, "normal", 0)
    assert r.alertas == ()
    assert r.conteo_estados == ConteoEstados(0, 0, 1)
    assert r.reposicion_total == 0


def test_03_limite_exacto_del_minimo(impl):
    r = impl.procesar_inventario((Producto(1, "Redes", 1000, 5, 5, 30),))
    (p,) = r.productos
    assert p.estado == "bajo"
    assert p.reposicion == 25
    assert r.alertas == r.productos

    r2 = impl.procesar_inventario((Producto(1, "Redes", 1000, 6, 5, 30),))
    assert r2.productos[0].estado == "normal"
    assert r2.alertas == ()


def test_04_cero_existencias(impl):
    r = impl.procesar_inventario((Producto(1, "Redes", 1000, 0, 5, 30),))
    (p,) = r.productos
    assert (p.estado, p.valor_centavos, p.reposicion) == ("agotado", 0, 30)
    assert len(r.alertas) == 1

    r0 = impl.procesar_inventario((Producto(1, "Redes", 1000, 0, 0, 10),))
    assert r0.productos[0].estado == "agotado"
    assert r0.productos[0].reposicion == 10


INVALIDOS = {
    "costo negativo": ((Producto(1, "Redes", -1, 5, 5, 30),), "costo_centavos"),
    "existencias negativas": ((Producto(1, "Redes", 10, -5, 5, 30),), "existencias"),
    "minimo negativo": ((Producto(1, "Redes", 10, 5, -5, 30),), "stock_minimo"),
    "tipo incorrecto (str)": ((Producto(1, "Redes", "10", 5, 5, 30),), "costo_centavos"),
    "tipo incorrecto (float)": ((Producto(1, "Redes", 10, 5.0, 5, 30),), "existencias"),
    "tipo incorrecto (bool)": ((Producto(1, "Redes", 10, True, 5, 30),), "existencias"),
    "objetivo menor al minimo": ((Producto(1, "Redes", 10, 5, 8, 3),), "stock_objetivo"),
    "categoria vacia": ((Producto(1, "", 10, 5, 5, 30),), "categoria"),
    "categoria solo espacios": ((Producto(1, "   ", 10, 5, 5, 30),), "categoria"),
    "id duplicado": (
        (Producto(1, "Redes", 10, 5, 5, 30), Producto(1, "Redes", 10, 5, 5, 30)),
        "duplicado",
    ),
    "id cero": ((Producto(0, "Redes", 10, 5, 5, 30),), "producto_id"),
    "id negativo": ((Producto(-3, "Redes", 10, 5, 5, 30),), "producto_id"),
    "campos faltantes": (((1, "Redes", 10),), "campos"),
    "tipo de registro invalido": (({"producto_id": 1},), "tipo inválido"),
}


@pytest.mark.parametrize("nombre", list(INVALIDOS))
def test_05_datos_invalidos_se_rechazan(impl, nombre):
    datos, fragmento = INVALIDOS[nombre]
    with pytest.raises(ErrorValidacion) as exc:
        impl.validar_productos(datos)
    assert fragmento in str(exc.value)


def test_05_validaciones_coinciden_en_mensaje_y_aceptacion():
    """Ambas versiones aceptan y rechazan exactamente lo mismo, con el mismo mensaje."""

    def resultado(modulo, datos):
        try:
            modulo.validar_productos(datos)
            return "OK"
        except ErrorValidacion as exc:
            return str(exc)

    validos = (FIXTURE, (), generar_productos(500))
    for datos in validos + tuple(d for d, _ in INVALIDOS.values()):
        assert resultado(imperativo, datos) == resultado(funcional, datos)


def test_05_datos_validos_se_aceptan(impl):
    impl.validar_productos(FIXTURE)
    impl.validar_productos(())
    impl.validar_productos(generar_productos(1000))


def test_fixture_totales_y_alertas(impl):
    r = impl.procesar_inventario(FIXTURE)
    e = FIXTURE_ESPERADO
    assert r.productos_procesados == 5
    assert r.unidades_totales == e["unidades_totales"] == 68
    assert r.valor_total_centavos == e["valor_total_centavos"] == 406000
    assert r.conteo_estados == ConteoEstados(e["agotados"], e["bajos"], e["normales"])
    assert r.reposicion_total == e["reposicion_total"] == 50
    assert tuple(a.producto_id for a in r.alertas) == e["ids_alerta"] == (1, 3, 4)
    assert [p.reposicion for p in r.productos] == [12, 0, 20, 18, 0]


def test_fixture_agregados_por_categoria(impl):
    r = impl.procesar_inventario(FIXTURE)
    assert r.por_categoria == (
        AgregadoCategoria("Accesorios", 1, 18, 27000),
        AgregadoCategoria("Almacenamiento", 1, 0, 0),
        AgregadoCategoria("Computación", 1, 3, 195000),
        AgregadoCategoria("Periféricos", 1, 40, 100000),
        AgregadoCategoria("Redes", 1, 7, 84000),
    )
    assert sum(c.valor_centavos for c in r.por_categoria) == r.valor_total_centavos
    assert sum(c.unidades for c in r.por_categoria) == r.unidades_totales


def test_categoria_con_varios_productos(impl):
    datos = (
        Producto(1, "Redes", 100, 10, 2, 20),
        Producto(2, "Redes", 200, 0, 2, 20),
        Producto(3, "Accesorios", 50, 4, 2, 20),
    )
    r = impl.procesar_inventario(datos)
    assert r.por_categoria == (
        AgregadoCategoria("Accesorios", 1, 4, 200),
        AgregadoCategoria("Redes", 2, 10, 1000),
    )


def test_06_equivalencia_en_fixture():
    assert imperativo.procesar_inventario(FIXTURE) == funcional.procesar_inventario(FIXTURE)


@pytest.mark.parametrize("cantidad,semilla", [(0, 42), (1, 42), (10, 42), (100, 42), (1000, 42), (500, 7), (500, 123)])
def test_06_equivalencia_en_datos_generados(cantidad, semilla):
    datos = generar_productos(cantidad, semilla)
    assert imperativo.procesar_inventario(datos) == funcional.procesar_inventario(datos)


def test_06_invariantes_del_resultado(impl):
    datos = generar_productos(2000)
    r = impl.procesar_inventario(datos)
    assert r.productos_procesados == len(datos) == sum(r.conteo_estados)
    assert len(r.alertas) == r.conteo_estados.agotados + r.conteo_estados.bajos
    assert r.reposicion_total == sum(p.reposicion for p in r.productos)
    assert r.valor_total_centavos == sum(p.costo_centavos * p.existencias for p in datos)
    assert tuple(p.producto_id for p in r.productos) == tuple(p.producto_id for p in datos)
    assert set(r.alertas) <= set(r.productos)


def test_07_la_entrada_no_cambia(impl):
    datos = generar_productos(3000)
    copia = copy.deepcopy(datos)
    impl.procesar_inventario(datos)
    assert datos == copia


def test_07_funcional_no_muta_en_ninguna_etapa():
    datos = generar_productos(3000)
    copia = copy.deepcopy(datos)
    funcional.procesar_inventario(datos)
    funcional.resumen_inmediato(datos)
    funcional.resumen_perezoso(datos)
    funcional.enriquecer_todos(datos)
    assert datos == copia


def test_07_registros_y_coleccion_son_inmutables():
    datos = generar_productos(5)
    assert isinstance(datos, tuple)
    with pytest.raises(AttributeError):
        datos[0].existencias = 999
    with pytest.raises(TypeError):
        datos[0] = None
    calculado = funcional.enriquecer_producto(datos[0])
    with pytest.raises(AttributeError):
        calculado.valor_centavos = 0


def test_08_misma_semilla_mismos_datos():
    assert generar_productos(2000, 42) == generar_productos(2000, 42)
    assert generar_productos(2000) == generar_productos(2000, semilla=42)


def test_08_semilla_distinta_datos_distintos():
    assert generar_productos(2000, 1) != generar_productos(2000, 2)


def test_08_no_toca_el_estado_aleatorio_global():
    import random

    random.seed(99)
    esperado = random.random()
    random.seed(99)
    generar_productos(1000)
    assert random.random() == esperado


def test_08_datos_generados_son_validos_y_unicos():
    datos = generar_productos(5000)
    imperativo.validar_productos(datos)
    assert len({p.producto_id for p in datos}) == 5000
    assert all(p.categoria in CATEGORIAS for p in datos)
    assert all(p.stock_objetivo >= p.stock_minimo for p in datos)


@pytest.mark.parametrize(
    "limite,ids_esperados",
    [(0, [3]), (3, [1, 3]), (7, [1, 3, 4]), (18, [1, 3, 4, 5]), (100, [1, 2, 3, 4, 5])],
)
def test_09_closure_con_distintos_limites(limite, ids_esperados):
    predicado = funcional.crear_predicado_stock(limite)
    assert [p.producto_id for p in FIXTURE if predicado(p)] == ids_esperados


def test_09_closures_son_independientes():
    bajo = funcional.crear_predicado_stock(5)
    alto = funcional.crear_predicado_stock(20)
    producto = FIXTURE[4]
    assert bajo(producto) is False
    assert alto(producto) is True
    assert bajo.__closure__[0].cell_contents == 5
    assert alto.__closure__[0].cell_contents == 20


def test_orden_superior_crear_filtro_devuelve_funcion():
    filtro = funcional.crear_filtro(funcional.es_alerta)
    assert callable(filtro)
    calculados = funcional.enriquecer_todos(FIXTURE)
    assert [c.producto_id for c in filtro(calculados)] == [1, 3, 4]
    assert [c.producto_id for c in funcional.crear_filtro(funcional.es_agotado)(calculados)] == [3]
    assert [c.producto_id for c in funcional.crear_filtro(funcional.es_bajo)(calculados)] == [1, 4]
    assert [c.producto_id for c in funcional.crear_filtro(funcional.es_normal)(calculados)] == [2, 5]


def test_generador_se_consume_completo_y_coincide_con_filter():
    calculados = funcional.enriquecer_todos(generar_productos(1000))
    gen = funcional.generar_alertas(calculados)
    assert inspect.isgenerator(gen)
    emitidas = tuple(gen)
    assert emitidas == tuple(filter(funcional.es_alerta, calculados))
    assert tuple(gen) == ()


def test_composicion_aplica_funciones_en_orden():
    f = funcional.componer(lambda x: x + 1, lambda x: x * 2)
    assert f(3) == 8
    assert funcional.procesar_inventario_pipeline(FIXTURE) == funcional.procesar_inventario(FIXTURE)


def test_funciones_puras_son_deterministas():
    p = FIXTURE[0]
    assert funcional.calcular_valor(p) == funcional.calcular_valor(p) == 195000
    assert funcional.clasificar_stock(p) == funcional.clasificar_stock(p) == "bajo"
    assert funcional.calcular_reposicion("bajo", p) == funcional.calcular_reposicion("bajo", p) == 12
    assert funcional.calcular_reposicion("normal", p) == 0


def test_reduce_no_modifica_acumulador_recibido():
    acc = {"Redes": (1, 2, 3)}
    copia = dict(acc)
    c = funcional.enriquecer_producto(Producto(1, "Redes", 10, 5, 2, 20))
    nuevo = funcional.paso_categoria(acc, c)
    assert acc == copia and nuevo is not acc and nuevo["Redes"] == (2, 7, 53)


def test_resumenes_inmediato_y_perezoso_coinciden_con_resultado():
    datos = generar_productos(3000)
    r = funcional.procesar_inventario(datos)
    esperado = Resumen(
        r.productos_procesados, r.unidades_totales, r.valor_total_centavos,
        r.conteo_estados, r.reposicion_total, r.alertas, r.por_categoria,
    )
    assert funcional.resumen_inmediato(datos) == esperado
    assert funcional.resumen_perezoso(datos) == esperado
