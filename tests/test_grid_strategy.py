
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



def test_ciclo_compra_venta_comisiones_saldos_historial_y_bloqueos():
    portafolio = crear_portafolio(500000, 125)
    comision = Decimal("0.001")

    compra = ejecutar_grid_demo(
        portafolio,
        precio=3900,
        limite_inferior=3800,
        limite_superior=4200,
        nivel_compra=3900,
        nivel_venta=4100,
    )

    cop_usados = Decimal("50000")
    usdt_recibidos = (cop_usados / Decimal("3900")) * (
        Decimal("1") - comision
    )
    assert compra["operacion"] == "COMPRA_USDT_GRID_DEMO"
    assert portafolio["cop"] == Decimal("450000")
    assert portafolio["usdt"] == Decimal("125") + usdt_recibidos
    assert portafolio["historial"][0]["tipo"] == "COMPRA_USDT"
    assert portafolio["historial"][0]["cop_utilizados"] == cop_usados
    assert portafolio["historial"][0]["usdt_recibidos"] == usdt_recibidos
    assert portafolio["historial"][0]["comision"] == comision

    venta = ejecutar_grid_demo(
        portafolio,
        precio=4100,
        limite_inferior=3800,
        limite_superior=4200,
        nivel_compra=3900,
        nivel_venta=4100,
    )

    usdt_vendidos = (Decimal("125") + usdt_recibidos) * Decimal("0.10")
    cop_recibidos = usdt_vendidos * Decimal("4100") * (
        Decimal("1") - comision
    )
    assert venta["operacion"] == "VENTA_USDT_GRID_DEMO"
    assert portafolio["usdt"] == Decimal("125") + usdt_recibidos - usdt_vendidos
    assert portafolio["cop"] == Decimal("450000") + cop_recibidos
    assert portafolio["historial"][1]["tipo"] == "VENTA_USDT"
    assert portafolio["historial"][1]["usdt_utilizados"] == usdt_vendidos
    assert portafolio["historial"][1]["cop_recibidos"] == cop_recibidos
    assert portafolio["historial"][1]["comision"] == comision
    assert Decimal("0.40") <= venta["porcentaje_cop"] <= Decimal("0.60")
    assert venta["modo"] == "DEMO"
    assert venta["operaciones_reales"] is False

    repetida = ejecutar_grid_demo(
        portafolio,
        precio=4100,
        limite_inferior=3800,
        limite_superior=4200,
        nivel_compra=3900,
        nivel_venta=4100,
    )
    assert repetida["operacion"] == "NINGUNA"
    assert len(portafolio["historial"]) == 2

    # Alejarse del nivel de venta rearma el bloqueo para un ciclo posterior.
    ejecutar_grid_demo(
        portafolio,
        precio=4000,
        limite_inferior=3800,
        limite_superior=4200,
        nivel_compra=3900,
        nivel_venta=4100,
    )
    nuevo_ciclo = ejecutar_grid_demo(
        portafolio,
        precio=4100,
        limite_inferior=3800,
        limite_superior=4200,
        nivel_compra=3900,
        nivel_venta=4100,
    )
    assert nuevo_ciclo["operacion"] == "VENTA_USDT_GRID_DEMO"
    assert len(portafolio["historial"]) == 3
    assert all(
        registro.get("comision") == comision
        for registro in portafolio["historial"]
    )
    assert portafolio["operaciones_reales"] is False


def test_venta_grid_respeta_tope_60_por_ciento_cuando_limita_el_margen():
    # Cartera inicia en 59% COP; el tope, no el 10% de USDT,
    # determina el tamaño maximo de la venta.
    cop = Decimal("590000")
    total = Decimal("1000000")
    usdt = (total - cop) / Decimal("4100")
    portafolio = crear_portafolio(cop, usdt)

    resultado = ejecutar_grid_demo(
        portafolio,
        precio=4100,
        limite_inferior=3800,
        limite_superior=4200,
        nivel_compra=3900,
        nivel_venta=4100,
    )

    assert resultado["operacion"] == "VENTA_USDT_GRID_DEMO"
    assert resultado["porcentaje_cop"] <= Decimal("0.60")
    assert resultado["porcentaje_cop"] >= Decimal("0.40")
    assert len(portafolio["historial"]) == 1


def test_no_rearma_compra_con_oscilacion_minima():
    portafolio = crear_portafolio(500000, 125)
    primera = ejecutar_grid_demo(portafolio, 3900, 3800, 4200, 3900, 4100)
    segunda = ejecutar_grid_demo(portafolio, 3901, 3800, 4200, 3900, 4100)
    assert primera["operacion"] == "COMPRA_USDT_GRID_DEMO"
    assert segunda["operacion"] == "NINGUNA"
    assert len(portafolio["historial"]) == 1


def test_rearma_compra_despues_de_distancia_suficiente():
    portafolio = crear_portafolio(500000, 125)
    ejecutar_grid_demo(portafolio, 3900, 3800, 4200, 3900, 4100)
    ejecutar_grid_demo(portafolio, 3950, 3800, 4200, 3900, 4100)
    resultado = ejecutar_grid_demo(portafolio, 3900, 3800, 4200, 3900, 4100)
    assert resultado["operacion"] == "COMPRA_USDT_GRID_DEMO"
    assert len(portafolio["historial"]) == 2


def test_ejecuta_niveles_grid_independientes():
    portafolio = crear_portafolio(500000, 125)
    kwargs = dict(
        limite_inferior=3800, limite_superior=4200,
        nivel_compra=3900, nivel_venta=4100,
        niveles_compra=[Decimal("3900"), Decimal("3950")],
        niveles_venta=[Decimal("4050"), Decimal("4100")],
    )
    primera = ejecutar_grid_demo(portafolio, precio=3950, **kwargs)
    segunda = ejecutar_grid_demo(portafolio, precio=3950, **kwargs)
    assert primera["operacion"] == "COMPRA_USDT_GRID_DEMO"
    assert segunda["operacion"] == "NINGUNA"
    assert len(portafolio["historial"]) == 1
    assert portafolio["grid_niveles_estado"]["C:3950"] is True


def test_rearma_nivel_grid_solo_tras_distancia():
    portafolio = crear_portafolio(500000, 125)
    kwargs = dict(
        limite_inferior=3800, limite_superior=4200,
        nivel_compra=3900, nivel_venta=4100,
        niveles_compra=[Decimal("3900"), Decimal("3950")],
        niveles_venta=[Decimal("4050"), Decimal("4100")],
    )
    ejecutar_grid_demo(portafolio, precio=3950, **kwargs)
    ejecutar_grid_demo(portafolio, precio=3960, **kwargs)
    assert ejecutar_grid_demo(portafolio, precio=3950, **kwargs)["operacion"] == "NINGUNA"
    ejecutar_grid_demo(portafolio, precio=3975, **kwargs)
    resultado = ejecutar_grid_demo(portafolio, precio=3950, **kwargs)
    assert resultado["operacion"] == "COMPRA_USDT_GRID_DEMO"


def test_aplica_step_size_y_slippage_estimado_en_compra():
    portafolio = crear_portafolio(500000, 125)
    resultado = ejecutar_grid_demo(
        portafolio, precio=3900, limite_inferior=3800, limite_superior=4200,
        nivel_compra=3900, nivel_venta=4100,
        reglas_simbolo={
            "min_qty": Decimal("0.01"),
            "step_size": Decimal("0.01"),
            "min_notional": Decimal("10"),
        },
        slippage=Decimal("0.0005"),
    )
    assert resultado["operacion"] == "COMPRA_USDT_GRID_DEMO"
    assert portafolio["historial"][0]["precio"] == Decimal("3900") * Decimal("1.0005")
    assert portafolio["historial"][0]["usdt_recibidos"] == Decimal("12.81") * Decimal("0.999")
    assert Decimal("0.40") <= resultado["porcentaje_cop"] <= Decimal("0.60")


def test_no_ejecuta_grid_bajo_notional_minimo():
    portafolio = crear_portafolio(500000, 125)
    resultado = ejecutar_grid_demo(
        portafolio, precio=3900, limite_inferior=3800, limite_superior=4200,
        nivel_compra=3900, nivel_venta=4100,
        reglas_simbolo={
            "min_qty": Decimal("1000"),
            "step_size": Decimal("1"),
            "min_notional": Decimal("100000000"),
        },
    )
    assert resultado["operacion"] == "NINGUNA"
    assert portafolio["historial"] == []
