
from decimal import Decimal

import pytest

from app.paper_trading import crear_portafolio
from app.adaptive_trading import ejecutar_decision_demo


PRECISION = Decimal("0.0000000001")


def crear_decision(accion):
    return {
        "accion": accion,
        "modo": "DEMO",
        "operaciones_reales": False,
    }


def test_acumula_usdt_hasta_objetivo_60_40():
    # 75% COP y 25% USDT inicialmente.
    portafolio = crear_portafolio(
        750000,
        Decimal("62.5"),
    )

    resultado = ejecutar_decision_demo(
        portafolio,
        crear_decision("ACUMULAR_USDT"),
        4000,
    )

    assert resultado["operacion"] == "COMPRA_USDT_DEMO"
    assert abs(
        resultado["porcentaje_usdt"] - Decimal("0.60")
    ) < PRECISION

    assert abs(
        resultado["porcentaje_cop"] - Decimal("0.40")
    ) < PRECISION

    assert resultado["modo"] == "DEMO"
    assert resultado["operaciones_reales"] is False


def test_acumula_cop_hasta_objetivo_60_40():
    # 25% COP y 75% USDT inicialmente.
    portafolio = crear_portafolio(
        250000,
        Decimal("187.5"),
    )

    resultado = ejecutar_decision_demo(
        portafolio,
        crear_decision("ACUMULAR_COP"),
        4000,
    )

    assert resultado["operacion"] == "VENTA_USDT_DEMO"
    assert abs(
        resultado["porcentaje_cop"] - Decimal("0.60")
    ) < PRECISION

    assert abs(
        resultado["porcentaje_usdt"] - Decimal("0.40")
    ) < PRECISION

    assert resultado["modo"] == "DEMO"
    assert resultado["operaciones_reales"] is False


def test_no_compra_si_ya_esta_en_objetivo_bajista():
    portafolio = crear_portafolio(
        400000,
        Decimal("150"),
    )

    resultado = ejecutar_decision_demo(
        portafolio,
        crear_decision("ACUMULAR_USDT"),
        4000,
    )

    assert resultado["operacion"] == "NINGUNA"
    assert len(portafolio["historial"]) == 0


def test_no_vende_si_ya_esta_en_objetivo_alcista():
    portafolio = crear_portafolio(
        600000,
        Decimal("100"),
    )

    resultado = ejecutar_decision_demo(
        portafolio,
        crear_decision("ACUMULAR_COP"),
        4000,
    )

    assert resultado["operacion"] == "NINGUNA"
    assert len(portafolio["historial"]) == 0


def test_grid_lateral_rebalancea_hacia_50_50():
    portafolio = crear_portafolio(750000, Decimal("62.5"))
    resultado = ejecutar_decision_demo(
        portafolio, crear_decision("GRID_DEMO"), 4000
    )
    assert resultado["operacion"] == "COMPRA_USDT_DEMO"
    assert abs(resultado["porcentaje_cop"] - Decimal("0.50")) < PRECISION
    assert resultado["operaciones_reales"] is False


def test_esperar_no_modifica_portafolio():
    portafolio = crear_portafolio(750000, Decimal("62.5"))
    resultado = ejecutar_decision_demo(
        portafolio, crear_decision("ESPERAR"), 4000
    )
    assert resultado["operacion"] == "NINGUNA"
    assert len(portafolio["historial"]) == 0
    assert resultado["operaciones_reales"] is False


def test_rechaza_portafolio_no_demo():
    portafolio = crear_portafolio(500000, 125)
    portafolio["modo"] = "REAL"

    with pytest.raises(ValueError):
        ejecutar_decision_demo(
            portafolio,
            crear_decision("ACUMULAR_USDT"),
            4000,
        )


def test_rechaza_decision_no_demo():
    portafolio = crear_portafolio(500000, 125)

    decision = crear_decision("ACUMULAR_USDT")
    decision["operaciones_reales"] = True

    with pytest.raises(ValueError):
        ejecutar_decision_demo(
            portafolio,
            decision,
            4000,
        )


def test_rechaza_accion_desconocida():
    portafolio = crear_portafolio(500000, 125)

    with pytest.raises(ValueError):
        ejecutar_decision_demo(
            portafolio,
            crear_decision("OPERAR_REAL"),
            4000,
        )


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
    portafolio = crear_portafolio(500000, 125)

    with pytest.raises(ValueError):
        ejecutar_decision_demo(
            portafolio,
            crear_decision("ACUMULAR_USDT"),
            precio,
        )


def test_no_opera_sin_capital():
    portafolio = crear_portafolio(0, 0)

    resultado = ejecutar_decision_demo(
        portafolio,
        crear_decision("ACUMULAR_USDT"),
        4000,
    )

    assert resultado["estado"] == "SIN_CAPITAL"
    assert resultado["operacion"] == "NINGUNA"


def test_rebalancea_a_la_baja_si_cop_supera_objetivo_alcista():
    # 75% COP: el régimen alcista debe volver al objetivo del 60%.
    portafolio = crear_portafolio(750000, Decimal("62.5"))
    resultado = ejecutar_decision_demo(
        portafolio, crear_decision("ACUMULAR_COP"), 4000
    )
    assert resultado["operacion"] == "COMPRA_USDT_DEMO"
    assert abs(resultado["porcentaje_cop"] - Decimal("0.60")) < PRECISION


def test_rebalancea_al_alza_si_cop_esta_bajo_minimo_alcista():
    # 30% COP: el régimen alcista debe recuperar el objetivo del 60%.
    portafolio = crear_portafolio(300000, Decimal("175"))
    resultado = ejecutar_decision_demo(
        portafolio, crear_decision("ACUMULAR_COP"), 4000
    )
    assert resultado["operacion"] == "VENTA_USDT_DEMO"
    assert abs(resultado["porcentaje_cop"] - Decimal("0.60")) < PRECISION


def test_rebalancea_a_la_baja_si_cop_supera_objetivo_bajista():
    # 70% COP: el régimen bajista debe regresar al objetivo del 40%.
    portafolio = crear_portafolio(700000, Decimal("75"))
    resultado = ejecutar_decision_demo(
        portafolio, crear_decision("ACUMULAR_USDT"), 4000
    )
    assert resultado["operacion"] == "COMPRA_USDT_DEMO"
    assert abs(resultado["porcentaje_cop"] - Decimal("0.40")) < PRECISION


def test_rebalancea_al_alza_si_cop_esta_bajo_objetivo_bajista():
    # 25% COP: el régimen bajista debe recuperar el objetivo del 40%.
    portafolio = crear_portafolio(250000, Decimal("187.5"))
    resultado = ejecutar_decision_demo(
        portafolio, crear_decision("ACUMULAR_USDT"), 4000
    )
    assert resultado["operacion"] == "VENTA_USDT_DEMO"
    assert abs(resultado["porcentaje_cop"] - Decimal("0.40")) < PRECISION


def test_720_ciclos_con_ruido_pequeno_no_operan():
    portafolio = crear_portafolio(600000, Decimal("100"))
    decision = crear_decision("ACUMULAR_COP")
    for precio in [3999, 4000, 4001] * 240:
        resultado = ejecutar_decision_demo(portafolio, decision, precio)
        assert resultado["operacion"] == "NINGUNA"
    assert portafolio["historial"] == []


def test_segunda_evaluacion_al_mismo_precio_no_agrega_polvo():
    portafolio = crear_portafolio(750000, Decimal("62.5"))
    decision = crear_decision("ACUMULAR_USDT")
    primera = ejecutar_decision_demo(portafolio, decision, 4000)
    cantidad = len(portafolio["historial"])
    segunda = ejecutar_decision_demo(portafolio, decision, 4000)
    assert primera["operacion"] == "COMPRA_USDT_DEMO"
    assert segunda["operacion"] == "NINGUNA"
    assert len(portafolio["historial"]) == cantidad


def test_no_ejecuta_rebalanceo_inferior_a_1000_cop():
    portafolio = crear_portafolio(6250, Decimal("0.9375"))
    resultado = ejecutar_decision_demo(
        portafolio, crear_decision("ACUMULAR_COP"), 4000
    )
    assert resultado["operacion"] == "NINGUNA"
    assert resultado["estado"] == "IMPORTE_INFERIOR_MINIMO"
    assert portafolio["historial"] == []


def test_panel_automatico_inicia_pausado():
    from app.demo_ui import DEMO_HTML
    assert "let autoEnabled=false" in DEMO_HTML
    inicio = DEMO_HTML.split("backgroundStatus().then(async()=>", 1)[1]
    assert "startAutomatic();" not in inicio
    assert "Pausado por seguridad" in inicio

def test_rebalanceo_adaptativo_con_slippage_respeta_limites():
    from app.adaptive_trading import ejecutar_decision_demo
    portafolio = crear_portafolio(Decimal("300000"), Decimal("175"))
    decision = {"accion": "ACUMULAR_COP", "modo": "DEMO", "operaciones_reales": False}
    resultado = ejecutar_decision_demo(portafolio, decision, 4000, slippage=Decimal("0.0005"))
    assert resultado["operacion"] in ("VENTA_USDT_DEMO", "NINGUNA")
    if resultado["operacion"] != "NINGUNA":
        assert Decimal("0.40") <= resultado["porcentaje_cop"] <= Decimal("0.60")


def test_rebalanceo_con_step_size_no_cruza_limite_cop():
    portafolio = crear_portafolio(750000, Decimal("62.5"))
    decision = crear_decision("ACUMULAR_COP")
    resultado = ejecutar_decision_demo(
        portafolio, decision, 4000,
        slippage=Decimal("0.0005"),
        reglas_simbolo={
            "min_qty": Decimal("0.001"),
            "step_size": Decimal("0.001"),
            "min_notional": Decimal("10"),
        },
    )
    assert resultado["operacion"] == "COMPRA_USDT_DEMO"
    assert Decimal("0.40") <= resultado["porcentaje_cop"] <= Decimal("0.60")
