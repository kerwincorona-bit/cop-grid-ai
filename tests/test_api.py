from decimal import Decimal

from fastapi.testclient import TestClient

import app.main as main
from app.paper_trading import crear_portafolio


client = TestClient(main.app)


def simular_en_memoria(session_id, inicial, operacion):
    # Sustituye SQLite en pruebas de endpoint; la persistencia real se prueba aparte.
    return operacion(inicial)


def preparar_sesion(monkeypatch):
    monkeypatch.setattr(main, "ejecutar_sesion_demo", simular_en_memoria)


def precio_y_mercado(monkeypatch, accion="ACUMULAR_COP"):
    monkeypatch.setattr(
        main,
        "analizar_mercado",
        lambda **kwargs: {"analisis": {"regimen": "ALCISTA"}},
    )
    monkeypatch.setattr(main, "obtener_precio_actual", lambda **kwargs: Decimal("4000"))
    monkeypatch.setattr(
        main,
        "generar_decision",
        lambda analisis: {
            "accion": accion,
            "modo": "DEMO",
            "operaciones_reales": False,
        },
    )


def test_inicio():
    respuesta = client.get("/")
    assert respuesta.status_code == 200
    assert respuesta.json()["proyecto"] == "COP GRID AI"
    assert respuesta.json()["operaciones_reales"] is False
    assert respuesta.json()["version"] == "0.7.0"


def test_salud():
    respuesta = client.get("/salud")
    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "correcto"
    assert respuesta.json()["operaciones_reales"] is False
    assert respuesta.json()["persistencia"] == "SQLite"
    assert respuesta.json()["conectada"] is True


def test_estado_sesion_demo_recuperada(monkeypatch):
    portafolio = crear_portafolio(cop=Decimal("500000"), usdt=Decimal("125"))
    monkeypatch.setattr(main, "cargar_portafolio", lambda session_id: portafolio)
    monkeypatch.setattr(main, "tipo_persistencia", lambda: "PostgreSQL")
    respuesta = client.get("/sesion/demo-3f9fcf6f-2da6-47f2-9dc2-d7bba61523ef/estado")
    assert respuesta.status_code == 200
    assert respuesta.json()["existe"] is True
    assert respuesta.json()["estado"] == "RECUPERADA"
    assert respuesta.json()["persistencia"] == "PostgreSQL"
    assert respuesta.json()["operaciones_reales"] is False


def test_estado_sesion_demo_nueva(monkeypatch):
    def no_existe(session_id):
        raise ValueError("Portafolio no encontrado")
    monkeypatch.setattr(main, "cargar_portafolio", no_existe)
    monkeypatch.setattr(main, "tipo_persistencia", lambda: "SQLite")
    respuesta = client.get("/sesion/demo-7a2c5f44-5a4e-4d91-8e20-1e5d7c3b9a21/estado")
    assert respuesta.status_code == 200
    assert respuesta.json()["existe"] is False
    assert respuesta.json()["estado"] == "NUEVA"
    assert respuesta.json()["operaciones_reales"] is False


def test_analisis(monkeypatch):
    precio_y_mercado(monkeypatch, "GRID_DEMO")
    respuesta = client.get("/analisis")
    assert respuesta.status_code == 200
    assert respuesta.json()["decision"]["accion"] == "GRID_DEMO"
    assert respuesta.json()["operaciones_reales"] is False


def test_simular_demo(monkeypatch):
    preparar_sesion(monkeypatch)
    precio_y_mercado(monkeypatch)
    monkeypatch.setattr(main, "obtener_filtros_simbolo", lambda *args, **kwargs: {"min_qty": Decimal("0"), "step_size": Decimal("0.00000001"), "min_notional": Decimal("0")})
    respuesta = client.post("/simular", json={
        "cop": "500000",
        "usdt_valor_cop": "500000",
    })
    assert respuesta.status_code == 200
    assert respuesta.json()["modo"] == "DEMO"
    assert respuesta.json()["operaciones_reales"] is False
    assert respuesta.json()["sesion_id"].startswith("demo-")
    assert respuesta.json()["simulacion"]["modo"] == "DEMO"


def test_simular_lateral_ejecuta_grid(monkeypatch):
    preparar_sesion(monkeypatch)
    precio_y_mercado(monkeypatch, "GRID_DEMO")
    monkeypatch.setattr(main, "obtener_precio_actual", lambda **kwargs: Decimal("3900"))
    monkeypatch.setattr(main, "obtener_filtros_simbolo", lambda *args, **kwargs: {"min_qty": Decimal("0"), "step_size": Decimal("0.00000001"), "min_notional": Decimal("0")})
    monkeypatch.setattr(
        main,
        "obtener_rango_grid_binance",
        lambda **kwargs: {
            "limite_inferior": Decimal("3800"),
            "limite_superior": Decimal("4200"),
            "nivel_compra": Decimal("3900"),
            "nivel_venta": Decimal("4100"),
        },
    )
    respuesta = client.post("/simular", json={
        "cop": "500000",
        "usdt_valor_cop": "500000",
    })
    assert respuesta.status_code == 200
    assert respuesta.json()["decision"]["accion"] == "GRID_DEMO"
    assert respuesta.json()["simulacion"]["operacion"] == "COMPRA_USDT_GRID_DEMO"
    assert respuesta.json()["operaciones_reales"] is False


def test_simular_grid_demo(monkeypatch):
    preparar_sesion(monkeypatch)
    monkeypatch.setattr(main, "obtener_precio_actual", lambda **kwargs: Decimal("3900"))
    monkeypatch.setattr(main, "obtener_filtros_simbolo", lambda *args, **kwargs: {"min_qty": Decimal("0"), "step_size": Decimal("0.00000001"), "min_notional": Decimal("0")})
    monkeypatch.setattr(
        main,
        "obtener_rango_grid_binance",
        lambda **kwargs: {
            "limite_inferior": Decimal("3800"),
            "limite_superior": Decimal("4200"),
            "nivel_compra": Decimal("3900"),
            "nivel_venta": Decimal("4100"),
        },
    )
    respuesta = client.post("/simular/grid", json={
        "cop": "500000",
        "usdt_valor_cop": "500000",
    })
    assert respuesta.status_code == 200
    assert respuesta.json()["simulacion"]["operacion"] == "COMPRA_USDT_GRID_DEMO"
    assert respuesta.json()["operaciones_reales"] is False


def test_rechaza_saldos_negativos_en_ambas_rutas():
    for ruta in ("/simular", "/simular/grid"):
        respuesta = client.post(ruta, json={
            "cop": "-100",
            "usdt_valor_cop": "500000",
        })
        assert respuesta.status_code == 422


def test_rechaza_portafolio_vacio():
    respuesta = client.post("/simular", json={
        "cop": "0",
        "usdt_valor_cop": "0",
    })
    assert respuesta.status_code == 422


def test_rechaza_identificador_sesion_largo():
    respuesta = client.post("/simular", json={
        "cop": "500000",
        "usdt_valor_cop": "500000",
        "sesion_id": "x" * 81,
    })
    assert respuesta.status_code == 422


def test_error_de_binance_no_expone_detalles(monkeypatch):
    monkeypatch.setattr(
        main,
        "analizar_mercado",
        lambda **kwargs: (_ for _ in ()).throw(RuntimeError("secreto interno")),
    )
    respuesta = client.get("/analisis")
    assert respuesta.status_code == 503
    assert respuesta.json()["detail"] == (
        "No fue posible completar la simulación DEMO. Inténtalo de nuevo."
    )
    assert "secreto interno" not in respuesta.text


def test_simular_grid_falla_sin_guardar_si_no_hay_rango(monkeypatch):
    preparar_sesion(monkeypatch)
    monkeypatch.setattr(main, "obtener_precio_actual", lambda **kwargs: Decimal("3900"))
    monkeypatch.setattr(
        main,
        "obtener_rango_grid_binance",
        lambda **kwargs: (_ for _ in ()).throw(RuntimeError("fallo interno")),
    )
    respuesta = client.post("/simular/grid", json={
        "cop": "500000",
        "usdt_valor_cop": "500000",
    })
    assert respuesta.status_code == 503
    assert "fallo interno" not in respuesta.text

def test_panel_demo_disponible():
    respuesta = client.get("/demo")
    assert respuesta.status_code == 200
    assert "COP GRID AI" in respuesta.text
    assert "Simular estrategia" in respuesta.text
    assert "No envía órdenes a Binance" in respuesta.text


def test_simular_transicion_ejecuta_grid_solo_con_rango_valido(monkeypatch):
    preparar_sesion(monkeypatch)
    monkeypatch.setattr(main, "obtener_filtros_simbolo", lambda *args, **kwargs: {"min_qty": Decimal("0"), "step_size": Decimal("0.00000001"), "min_notional": Decimal("0")})
    monkeypatch.setattr(
        main,
        "analizar_mercado",
        lambda **kwargs: {"analisis": {"regimen": "TRANSICION"}},
    )
    monkeypatch.setattr(main, "obtener_precio_actual", lambda **kwargs: Decimal("3900"))
    monkeypatch.setattr(
        main,
        "obtener_rango_grid_binance",
        lambda **kwargs: {
            "limite_inferior": Decimal("3800"),
            "limite_superior": Decimal("4200"),
            "nivel_compra": Decimal("3900"),
            "nivel_venta": Decimal("4100"),
        },
    )
    respuesta = client.post("/simular", json={
        "cop": "500000",
        "usdt_valor_cop": "500000",
    })
    assert respuesta.status_code == 200
    assert respuesta.json()["decision"]["accion"] == "GRID_CONDICIONAL_DEMO"
    assert respuesta.json()["simulacion"]["operacion"] == "COMPRA_USDT_GRID_DEMO"
    assert respuesta.json()["operaciones_reales"] is False


def test_simular_transicion_espera_si_no_hay_rango_valido(monkeypatch):
    preparar_sesion(monkeypatch)
    monkeypatch.setattr(
        main,
        "analizar_mercado",
        lambda **kwargs: {"analisis": {"regimen": "TRANSICION"}},
    )
    monkeypatch.setattr(main, "obtener_precio_actual", lambda **kwargs: Decimal("3900"))
    monkeypatch.setattr(
        main,
        "obtener_rango_grid_binance",
        lambda **kwargs: (_ for _ in ()).throw(RuntimeError("sin rango")),
    )
    respuesta = client.post("/simular", json={
        "cop": "500000",
        "usdt_valor_cop": "500000",
    })
    assert respuesta.status_code == 200
    assert respuesta.json()["decision"]["accion"] == "ESPERAR"
    assert respuesta.json()["simulacion"]["operacion"] == "NINGUNA"
    assert respuesta.json()["simulacion"]["portafolio"]["historial"] == []
    assert respuesta.json()["operaciones_reales"] is False


def test_mercado_grafica_solo_lectura(monkeypatch):
    monkeypatch.setattr(
        main,
        "obtener_velas",
        lambda **kwargs: [{
            "open_time": 1700000000000,
            "close_time": 1700000001000,
            "open": Decimal("3900"),
            "high": Decimal("4000"),
            "low": Decimal("3800"),
            "close": Decimal("3950"),
            "volume": Decimal("12"),
        }, {
            "open_time": 9999999990000,
            "close_time": 9999999999999,
            "open": Decimal("3950"),
            "high": Decimal("4050"),
            "low": Decimal("3900"),
            "close": Decimal("4000"),
            "volume": Decimal("15"),
        }],
    )
    monkeypatch.setattr(
        main, "obtener_precio_actual", lambda **kwargs: Decimal("3955")
    )
    respuesta = client.get("/mercado/grafica")
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["simbolo"] == "USDTCOP"
    assert datos["precio_actual"] == 3955
    assert len(datos["velas"]) == 1
    assert datos["velas"][0]["close"] == 3950
    assert datos["modo"] == "DEMO"
    assert datos["operaciones_reales"] is False


def test_resumen_sesion_demo(monkeypatch):
    portafolio = crear_portafolio(
        cop=Decimal("500000"), usdt=Decimal("125")
    )
    monkeypatch.setattr(
        main, "cargar_portafolio", lambda session_id: portafolio
    )
    monkeypatch.setattr(
        main, "tipo_persistencia", lambda: "PostgreSQL"
    )
    respuesta = client.get("/sesion/demo-3f9fcf6f-2da6-47f2-9dc2-d7bba61523ef/resumen")
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["portafolio"]["cop"] == 500000
    assert datos["portafolio"]["usdt"] == 125
    assert datos["persistencia"] == "PostgreSQL"
    assert datos["modo"] == "DEMO"
    assert datos["operaciones_reales"] is False

def test_mercado_grafica_falla_si_no_hay_velas_cerradas(monkeypatch):
    monkeypatch.setattr(
        main,
        "obtener_velas",
        lambda **kwargs: [{
            "open_time": 9999999990000,
            "close_time": 9999999999999,
            "open": Decimal("3950"),
            "high": Decimal("4050"),
            "low": Decimal("3900"),
            "close": Decimal("4000"),
            "volume": Decimal("15"),
        }],
    )
    monkeypatch.setattr(
        main,
        "obtener_precio_actual",
        lambda **kwargs: (_ for _ in ()).throw(
            AssertionError("No debe consultar el precio si no hay velas cerradas")
        ),
    )
    respuesta = client.get("/mercado/grafica")
    assert respuesta.status_code == 503
    assert respuesta.json()["detail"] == (
        "No fue posible completar la simulación DEMO. Inténtalo de nuevo."
    )


def test_mercado_grafica_acepta_intervalo_seleccionado(monkeypatch):
    monkeypatch.setattr(
        main,
        "obtener_velas",
        lambda **kwargs: [{
            "open_time": 1700000000000,
            "close_time": 1700000001000,
            "open": Decimal("3900"),
            "high": Decimal("4100"),
            "low": Decimal("3800"),
            "close": Decimal("4000"),
            "volume": Decimal("10"),
        }],
    )
    monkeypatch.setattr(
        main,
        "obtener_precio_actual",
        lambda **kwargs: Decimal("4001"),
    )
    respuesta = client.get("/mercado/grafica?intervalo=5m")
    assert respuesta.status_code == 200
    assert respuesta.json()["intervalo"] == "5m"
    assert respuesta.json()["velas"][0]["close"] == 4000
    assert respuesta.json()["operaciones_reales"] is False


def test_mercado_libro_publico_solo_lectura(monkeypatch):
    monkeypatch.setattr(
        main,
        "obtener_libro_ordenes",
        lambda **kwargs: {
            "simbolo": "USDTCOP",
            "bids": [{"precio": Decimal("4000"), "cantidad": Decimal("2")}],
            "asks": [{"precio": Decimal("4001"), "cantidad": Decimal("3")}],
            "modo": "DATOS_PUBLICOS",
            "operaciones_reales": False,
        },
    )
    respuesta = client.get("/mercado/libro")
    assert respuesta.status_code == 200
    assert respuesta.json()["simbolo"] == "USDTCOP"
    assert respuesta.json()["bids"][0]["precio"] == 4000
    assert respuesta.json()["operaciones_reales"] is False



def test_mercado_velas_un_segundo_solo_lectura(monkeypatch):
    monkeypatch.setattr(main, "obtener_velas_un_segundo", lambda **kwargs: [{
        "open_time": 1700000000000,
        "close_time": 1700000000999,
        "open": Decimal("4000"),
        "high": Decimal("4002"),
        "low": Decimal("3999"),
        "close": Decimal("4001"),
        "volume": Decimal("3"),
    }])
    monkeypatch.setattr(main, "obtener_precio_actual", lambda **kwargs: Decimal("4001"))
    respuesta = client.get("/mercado/velas/1s?segundos=10")
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["intervalo"] == "1s"
    assert len(datos["velas"]) == 1
    assert datos["velas"][0]["close"] == 4001
    assert datos["operaciones_reales"] is False


def test_mercado_velas_cinco_segundos_solo_lectura(monkeypatch):
    def velas(**kwargs):
        assert kwargs["tamano_vela"] == 5
        return [{
            "open_time": 1700000000000,
            "close_time": 1700000004999,
            "open": Decimal("4000"),
            "high": Decimal("4002"),
            "low": Decimal("3999"),
            "close": Decimal("4001"),
            "volume": Decimal("3"),
        }]
    monkeypatch.setattr(main, "obtener_velas_un_segundo", velas)
    monkeypatch.setattr(main, "obtener_precio_actual", lambda **kwargs: Decimal("4001"))
    respuesta = client.get("/mercado/velas/5s?segundos=60")
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["intervalo"] == "5s"
    assert len(datos["velas"]) == 1
    assert datos["velas"][0]["close_time"] == 1700000004999
    assert datos["operaciones_reales"] is False


def test_rechaza_id_sesion_predecible(monkeypatch):
    respuesta = client.get("/sesion/demo-1/estado")
    assert respuesta.status_code == 422


def test_historial_incluye_fecha_regimen_y_estrategia(monkeypatch):
    preparar_sesion(monkeypatch)
    precio_y_mercado(monkeypatch, "ACUMULAR_COP")
    monkeypatch.setattr(main, "obtener_filtros_simbolo", lambda *args, **kwargs: {"min_qty": Decimal("0"), "step_size": Decimal("0.00000001"), "min_notional": Decimal("0")})
    respuesta = client.post("/simular", json={
        "cop": "750000", "usdt_valor_cop": "250000",
        "sesion_id": "demo-3f9fcf6f-2da6-47f2-9dc2-d7bba61523ef",
    })
    assert respuesta.status_code == 200
    historial = respuesta.json()["simulacion"]["portafolio"]["historial"]
    assert historial
    assert historial[-1]["fecha_utc"]
    assert historial[-1]["regimen"] == "ALCISTA"
    assert historial[-1]["estrategia"] == "ACUMULAR_COP"


def test_historial_sesion_paginado(monkeypatch):
    portafolio = crear_portafolio(500000, Decimal("125"))
    portafolio["historial"] = [
        {"tipo": "COMPRA_USDT", "precio": Decimal(str(3900 + i))}
        for i in range(3)
    ]
    monkeypatch.setattr(main, "cargar_portafolio", lambda session_id: portafolio)
    respuesta = client.get("/sesion/demo-3f9fcf6f-2da6-47f2-9dc2-d7bba61523ef/historial?limite=2&desplazamiento=1")
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["total"] == 3
    assert len(datos["registros"]) == 1
    assert datos["registros"][0]["precio"] == 3900
    assert datos["operaciones_reales"] is False
