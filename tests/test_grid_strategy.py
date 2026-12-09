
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

import app.grid_strategy as grid_strategy


def test_ejecuta_grid_automatico_con_rango_binance(monkeypatch):
    llamadas = {}

    def rango_falso(**kwargs):
        llamadas.update(kwargs)

        return {
            "limite_inferior": Decimal("3800"),
            "limite_superior": Decimal("4200"),
            "nivel_compra": Decimal("3900"),
            "nivel_venta": Decimal("4100"),
            "modo": "DEMO",
            "operaciones_reales": False,
        }

    monkeypatch.setattr(
        grid_strategy,
        "obtener_rango_grid_binance",
        rango_falso,
    )

    portafolio = crear_portafolio(500000, 125)

    resultado = grid_strategy.ejecutar_grid_automatico_demo(
        portafolio,
        precio=3900,
    )

    assert llamadas["simbolo"] == "USDTCOP"
    assert llamadas["intervalo"] == "1h"
    assert llamadas["limite"] == 100
    assert resultado["operacion"] == "COMPRA_USDT_GRID_DEMO"
    assert resultado["modo"] == "DEMO"
    assert resultado["operaciones_reales"] is False
    assert resultado["rango_grid"]["nivel_compra"] == Decimal("3900")


def test_grid_automatico_no_modifica_portafolio_si_falla_rango(
    monkeypatch,
):
    def rango_fallido(**kwargs):
        raise RuntimeError("Error simulado de Binance")

    monkeypatch.setattr(
        grid_strategy,
        "obtener_rango_grid_binance",
        rango_fallido,
    )

    portafolio = crear_portafolio(500000, 125)
    historial_original = portafolio["historial"].copy()

    with pytest.raises(RuntimeError):
        grid_strategy.ejecutar_grid_automatico_demo(
            portafolio,
            precio=3900,
        )

    assert portafolio["historial"] == historial_original




@pytest.mark.parametrize(
    "porcentaje_inicial,precio,esperada",
    [
        ("0.39999", 4100, "VENTA_USDT_GRID_DEMO"),
        ("0.60001", 3900, "COMPRA_USDT_GRID_DEMO"),
        ("0.39999", 3900, "NINGUNA"),
        ("0.60001", 4100, "NINGUNA"),
    ],
)
def test_limites_grid_ligeramente_fuera_del_rango(
    porcentaje_inicial, precio, esperada
):
    cop = Decimal("500000")
    porcentaje = Decimal(porcentaje_inicial)
    total = cop / porcentaje
    usdt = (total - cop) / Decimal(precio)
    portafolio = crear_portafolio(cop, usdt)

    resultado = ejecutar_grid_demo(
        portafolio,
        precio=precio,
        limite_inferior=3800,
        limite_superior=4200,
        nivel_compra=3900,
        nivel_venta=4100,
    )
    assert resultado["operacion"] == esperada
    if esperada == "NINGUNA":
        assert abs(resultado["porcentaje_cop"] - porcentaje) < Decimal("1e-20")
    else:
        assert Decimal("0.40") <= resultado["porcentaje_cop"] <= Decimal("0.60")


def test_bloqueo_grid_se_conserva_despues_de_rebalanceo_adaptativo():
    from app.adaptive_trading import ejecutar_decision_demo

    portafolio = crear_portafolio(300000, Decimal("175"))
    portafolio["grid_estado"] = {
        "compra_bloqueada": True,
        "venta_bloqueada": False,
    }
    decision = {
        "accion": "ACUMULAR_COP",
        "modo": "DEMO",
        "operaciones_reales": False,
    }
    ejecutar_decision_demo(portafolio, decision, 4000)
    assert portafolio["grid_estado"] == {
        "compra_bloqueada": True,
        "venta_bloqueada": False,
    }
