from decimal import Decimal

import pytest

from app.paper_trading import (
    crear_portafolio,
    comprar_usdt,
    vender_usdt,
    valorar_portafolio,
)


def test_crea_portafolio_demo():
    portafolio = crear_portafolio(500000, 500000)

    assert portafolio["cop"] == Decimal("500000")
    assert portafolio["usdt"] == Decimal("500000")
    assert portafolio["modo"] == "DEMO"
    assert portafolio["operaciones_reales"] is False
    assert portafolio["historial"] == []


def test_compra_usdt_con_comision():
    portafolio = crear_portafolio(500000, 0)

    comprar_usdt(
        portafolio,
        precio=4000,
        cantidad_cop=100000,
        comision=Decimal("0.001"),
    )

    esperado = Decimal("100000") / Decimal("4000")
    esperado *= Decimal("0.999")

    assert portafolio["cop"] == Decimal("400000")
    assert portafolio["usdt"] == esperado
    assert len(portafolio["historial"]) == 1


def test_venta_usdt_con_comision():
    portafolio = crear_portafolio(0, 100)

    vender_usdt(
        portafolio,
        precio=4000,
        cantidad_usdt=10,
        comision=Decimal("0.001"),
    )

    assert portafolio["usdt"] == Decimal("90")
    assert portafolio["cop"] == Decimal("39960")
    assert len(portafolio["historial"]) == 1


def test_valora_portafolio_en_cop():
    portafolio = crear_portafolio(100000, 25)

    resultado = valorar_portafolio(portafolio, 4000)

    assert resultado["valor_usdt_cop"] == Decimal("100000")
    assert resultado["valor_total_cop"] == Decimal("200000")
    assert resultado["operaciones_reales"] is False


def test_rechaza_saldo_cop_insuficiente():
    portafolio = crear_portafolio(1000, 0)

    with pytest.raises(ValueError):
        comprar_usdt(portafolio, 4000, 2000)


def test_rechaza_saldo_usdt_insuficiente():
    portafolio = crear_portafolio(0, 1)

    with pytest.raises(ValueError):
        vender_usdt(portafolio, 4000, 2)


@pytest.mark.parametrize(
    "precio",
    [
        0,
        -1,
        "incorrecto",
        True,
    ],
)
def test_rechaza_precio_invalido(precio):
    portafolio = crear_portafolio(500000, 100)

    with pytest.raises(ValueError):
        comprar_usdt(portafolio, precio, 1000)


@pytest.mark.parametrize(
    "comision",
    [
        -0.01,
        1,
        1.5,
        "incorrecto",
        True,
    ],
)
def test_rechaza_comision_invalida(comision):
    portafolio = crear_portafolio(500000, 0)

    with pytest.raises(ValueError):
        comprar_usdt(
            portafolio,
            4000,
            1000,
            comision,
        )


@pytest.mark.parametrize(
    "cop, usdt",
    [
        (-1, 0),
        (0, -1),
        ("incorrecto", 0),
        (True, 0),
    ],
)
def test_rechaza_saldos_invalidos(cop, usdt):
    with pytest.raises(ValueError):
        crear_portafolio(cop, usdt)


def test_rechaza_cantidad_cop_cero():
    portafolio = crear_portafolio(500000, 0)

    with pytest.raises(ValueError):
        comprar_usdt(portafolio, 4000, 0)


def test_rechaza_cantidad_usdt_cero():
    portafolio = crear_portafolio(0, 100)

    with pytest.raises(ValueError):
        vender_usdt(portafolio, 4000, 0)


def test_operaciones_no_son_reales():
    portafolio = crear_portafolio(500000, 500000)

    comprar_usdt(portafolio, 4000, 1000)

    assert portafolio["modo"] == "DEMO"
    assert portafolio["operaciones_reales"] is False
    assert "orden" not in portafolio

@pytest.mark.parametrize("cop,usdt", [
    ("1e999999", "0"),
    ("0", "1e999999"),
    ("1000000000000001", "0"),
])
def test_rechaza_saldos_fuera_de_limites(cop, usdt):
    with pytest.raises(ValueError):
        crear_portafolio(cop, usdt)


def test_rechaza_precio_extremo():
    portafolio = crear_portafolio(500000, 125)
    with pytest.raises(ValueError):
        valorar_portafolio(portafolio, "1e999999")


def test_venta_calcula_ganancia_neta_y_comision():
    portafolio = crear_portafolio(0, 100)
    portafolio["usdt_costo_cop"] = Decimal("400000")
    portafolio["usdt_costo_conocido"] = Decimal("100")

    vender_usdt(
        portafolio,
        precio=4500,
        cantidad_usdt=10,
        comision=Decimal("0.001"),
    )

    venta = portafolio["historial"][-1]
    assert venta["comision_cop"] == Decimal("45.000")
    assert venta["costo_base_cop"] == Decimal("40000")
    assert venta["ganancia_neta_cop"] == Decimal("4955.000")
    assert venta["rentabilidad_pct"] == Decimal("12.387500")


def test_venta_de_saldo_antiguo_sin_costo_no_inventa_ganancia():
    portafolio = crear_portafolio(0, 100)
    portafolio.pop("usdt_costo_cop")
    portafolio.pop("usdt_costo_conocido")

    vender_usdt(portafolio, precio=4500, cantidad_usdt=10)

    venta = portafolio["historial"][-1]
    assert venta["ganancia_neta_cop"] is None
    assert venta["rentabilidad_pct"] is None
