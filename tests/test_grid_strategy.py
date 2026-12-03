
from decimal import Decimal

import pytest

from app.paper_trading import crear_portafolio
from app.grid_strategy import ejecutar_grid_demo


def test_compra_usdt_en_nivel_inferior():
    portafolio = crear_portafolio(500000, 125)

    resultado = ejecutar_grid_demo(
        portafolio,
        precio=3900,
        limite_inferior=3800,
        limite_superior=4200,
        nivel_compra=3900,
        nivel_venta=4100,
    )

    assert resultado["operacion"] == "COMPRA_USDT_GRID_DEMO"
    assert len(portafolio["historial"]) == 1
    assert resultado["operaciones_reales"] is False


def test_venta_usdt_en_nivel_superior():
    portafolio = crear_portafolio(500000, 125)

    resultado = ejecutar_grid_demo(
        portafolio,
        precio=4100,
        limite_inferior=3800,
        limite_superior=4200,
        nivel_compra=3900,
        nivel_venta=4100,
    )

    assert resultado["operacion"] == "VENTA_USDT_GRID_DEMO"
    assert len(portafolio["historial"]) == 1
    assert resultado["operaciones_reales"] is False


def test_no_opera_dentro_de_los_niveles():
    portafolio = crear_portafolio(500000, 125)

    resultado = ejecutar_grid_demo(
        portafolio,
        precio=4000,
        limite_inferior=3800,
        limite_superior=4200,
        nivel_compra=3900,
        nivel_venta=4100,
    )

    assert resultado["operacion"] == "NINGUNA"
    assert len(portafolio["historial"]) == 0


@pytest.mark.parametrize("precio", [3700, 4300])
def test_no_opera_fuera_del_rango(precio):
    portafolio = crear_portafolio(500000, 125)

    resultado = ejecutar_grid_demo(
        portafolio,
        precio=precio,
        limite_inferior=3800,
        limite_superior=4200,
        nivel_compra=3900,
        nivel_venta=4100,
    )

    assert resultado["estado"] == "FUERA_DE_RANGO"
    assert resultado["operacion"] == "NINGUNA"
    assert len(portafolio["historial"]) == 0


def test_no_compra_si_cop_esta_en_limite_minimo():
    # 40% COP y 60% USDT exactamente a 3900.
    portafolio = crear_portafolio(390000, 150)

    resultado = ejecutar_grid_demo(
        portafolio,
        precio=3900,
        limite_inferior=3800,
        limite_superior=4200,
        nivel_compra=3900,
        nivel_venta=4100,
    )

    assert resultado["operacion"] == "NINGUNA"
    assert len(portafolio["historial"]) == 0


def test_no_vende_si_cop_esta_en_limite_maximo():
    # 60% COP y 40% USDT exactamente a 4100.
    portafolio = crear_portafolio(615000, 100)

    resultado = ejecutar_grid_demo(
        portafolio,
        precio=4100,
        limite_inferior=3800,
        limite_superior=4200,
        nivel_compra=3900,
        nivel_venta=4100,
    )

    assert resultado["operacion"] == "NINGUNA"
    assert len(portafolio["historial"]) == 0


def test_rechaza_portafolio_no_demo():
    portafolio = crear_portafolio(500000, 125)
    portafolio["modo"] = "REAL"

    with pytest.raises(ValueError):
        ejecutar_grid_demo(
            portafolio,
            4000,
            3800,
            4200,
            3900,
            4100,
        )


@pytest.mark.parametrize(
    "precio",
    [0, -1, True, "incorrecto", Decimal("NaN")],
)
def test_rechaza_precio_invalido(precio):
    portafolio = crear_portafolio(500000, 125)

    with pytest.raises(ValueError):
        ejecutar_grid_demo(
            portafolio,
            precio,
            3800,
            4200,
            3900,
            4100,
        )


def test_rechaza_rango_invalido():
    portafolio = crear_portafolio(500000, 125)

    with pytest.raises(ValueError):
        ejecutar_grid_demo(
            portafolio,
            4000,
            4200,
            3800,
            3900,
            4100,
        )


def test_rechaza_niveles_invertidos():
    portafolio = crear_portafolio(500000, 125)

    with pytest.raises(ValueError):
        ejecutar_grid_demo(
            portafolio,
            4000,
            3800,
            4200,
            4100,
            3900,
        )

def test_no_repite_compra_en_el_mismo_nivel():
    portafolio = crear_portafolio(500000, 125)

    primera = ejecutar_grid_demo(
        portafolio,
        precio=3900,
        limite_inferior=3800,
        limite_superior=4200,
        nivel_compra=3900,
        nivel_venta=4100,
    )

    segunda = ejecutar_grid_demo(
        portafolio,
        precio=3900,
        limite_inferior=3800,
        limite_superior=4200,
        nivel_compra=3900,
        nivel_venta=4100,
    )

    assert primera["operacion"] == "COMPRA_USDT_GRID_DEMO"
    assert segunda["operacion"] == "NINGUNA"
    assert len(portafolio["historial"]) == 1

def test_no_repite_venta_en_el_mismo_nivel():
    portafolio = crear_portafolio(500000, 125)

    primera = ejecutar_grid_demo(
        portafolio,
        precio=4100,
        limite_inferior=3800,
        limite_superior=4200,
        nivel_compra=3900,
        nivel_venta=4100,
    )

    segunda = ejecutar_grid_demo(
        portafolio,
        precio=4100,
        limite_inferior=3800,
        limite_superior=4200,
        nivel_compra=3900,
        nivel_venta=4100,
    )

    assert primera["operacion"] == "VENTA_USDT_GRID_DEMO"
    assert segunda["operacion"] == "NINGUNA"
    assert len(portafolio["historial"]) == 1

def test_compra_no_supera_limite_minimo_con_comision():
    portafolio = crear_portafolio(500000, 125)

    resultado = ejecutar_grid_demo(
        portafolio,
        precio=3900,
        limite_inferior=3800,
        limite_superior=4200,
        nivel_compra=3900,
        nivel_venta=4100,
    )

    assert resultado["operacion"] == "COMPRA_USDT_GRID_DEMO"
    assert resultado["porcentaje_cop"] >= Decimal("0.40")
    assert resultado["porcentaje_cop"] <= Decimal("0.60")

def test_venta_no_supera_limite_maximo_con_comision():
    portafolio = crear_portafolio(500000, 125)

    resultado = ejecutar_grid_demo(
        portafolio,
        precio=4100,
        limite_inferior=3800,
        limite_superior=4200,
        nivel_compra=3900,
        nivel_venta=4100,
    )

    assert resultado["operacion"] == "VENTA_USDT_GRID_DEMO"
    assert resultado["porcentaje_cop"] >= Decimal("0.40")
    assert resultado["porcentaje_cop"] <= Decimal("0.60")

