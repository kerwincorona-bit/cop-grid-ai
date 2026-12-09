import pytest

from app.decision_engine import generar_decision


@pytest.mark.parametrize(
    "regimen, accion",
    [
        ("ALCISTA", "ACUMULAR_COP"),
        ("BAJISTA", "ACUMULAR_USDT"),
        ("LATERAL", "GRID_DEMO"),
        ("TRANSICION", "EVALUAR_GRID_DEMO"),
        ("INCIERTO", "ESPERAR"),
    ],
)
def test_decisiones_por_regimen(regimen, accion):
    resultado = generar_decision({"regimen": regimen})

    assert resultado["regimen"] == regimen
    assert resultado["accion"] == accion
    assert resultado["modo"] == "DEMO"
    assert resultado["operaciones_reales"] is False


def test_acepta_regimen_en_minusculas():
    resultado = generar_decision({"regimen": "alcista"})

    assert resultado["accion"] == "ACUMULAR_COP"


@pytest.mark.parametrize(
    "analisis",
    [
        None,
        [],
        "ALCISTA",
        123,
    ],
)
def test_rechaza_analisis_invalido(analisis):
    with pytest.raises(ValueError):
        generar_decision(analisis)


@pytest.mark.parametrize(
    "analisis",
    [
        {},
        {"regimen": None},
        {"regimen": 123},
    ],
)
def test_rechaza_regimen_invalido(analisis):
    with pytest.raises(ValueError):
        generar_decision(analisis)


def test_rechaza_regimen_desconocido():
    with pytest.raises(ValueError):
        generar_decision({"regimen": "DESCONOCIDO"})


def test_decision_no_ejecuta_operaciones():
    resultado = generar_decision({"regimen": "LATERAL"})

    assert resultado["modo"] == "DEMO"
    assert resultado["operaciones_reales"] is False
    assert "orden" not in resultado