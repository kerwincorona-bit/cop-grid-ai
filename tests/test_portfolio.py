from app.portfolio import calcular_portafolio


def test_distribucion_50_50():
    resultado = calcular_portafolio(
        cop=500000,
        usdt=125,
        precio=4000
    )

    assert resultado["porcentaje_cop"] == 50
    assert resultado["porcentaje_usdt"] == 50
    assert resultado["valor_total_cop"] == 1000000


def test_precio_invalido():
    try:
        calcular_portafolio(500000, 125, 0)
        assert False, "Debió rechazar el precio cero"
    except ValueError:
        assert True