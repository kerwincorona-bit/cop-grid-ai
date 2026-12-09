
from decimal import Decimal

from fastapi.testclient import TestClient

import app.main as main


client = TestClient(main.app)


def test_inicio():
    respuesta = client.get("/")

    assert respuesta.status_code == 200
    assert respuesta.json()["proyecto"] == "COP GRID AI"
    assert respuesta.json()["operaciones_reales"] is False


def test_salud():
    respuesta = client.get("/salud")

    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "correcto"
    assert respuesta.json()["operaciones_reales"] is False


def test_analisis(monkeypatch):
    monkeypatch.setattr(
        main,
        "analizar_mercado",
        lambda **kwargs: {
            "analisis": {"regimen": "LATERAL"}
        },
    )

    monkeypatch.setattr(
        main,
        "generar_decision",
        lambda analisis: {"accion": "GRID_DEMO"},
    )

    respuesta = client.get("/analisis")

    assert respuesta.status_code == 200
    assert respuesta.json()["decision"]["accion"] == "GRID_DEMO"
    assert respuesta.json()["operaciones_reales"] is False


def preparar_sesion_nueva(monkeypatch):
    monkeypatch.setattr(
        main,
        "cargar_portafolio",
        lambda session_id: (_ for _ in ()).throw(ValueError("Portafolio no encontrado")),
    )
    monkeypatch.setattr(main, "guardar_portafolio", lambda portafolio, session_id: None)


def test_simular_demo(monkeypatch):
    preparar_sesion_nueva(monkeypatch)
    monkeypatch.setattr(
        main,
        "analizar_mercado",
        lambda **kwargs: {
            "analisis": {"regimen": "ALCISTA"}
        },
    )

    monkeypatch.setattr(
        main,
        "obtener_precio_cerrado",
        lambda: Decimal("4000"),
    )

    monkeypatch.setattr(
        main,
        "generar_decision",
        lambda analisis: {"accion": "ACUMULAR_COP"},
    )

    monkeypatch.setattr(
        main,
        "crear_portafolio",
        lambda **kwargs: {
            "cop": kwargs["cop"],
            "usdt": kwargs["usdt"],
        },
    )

    monkeypatch.setattr(
        main,
        "ejecutar_decision_demo",
        lambda **kwargs: {"estado": "simulado"},
    )

    respuesta = client.post(
        "/simular",
        json={
            "cop": "500000",
            "usdt_valor_cop": "500000",
        },
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["modo"] == "DEMO"
    assert respuesta.json()["operaciones_reales"] is False
    assert respuesta.json()["sesion_id"] == "demo-principal"
    assert respuesta.json()["simulacion"]["estado"] == "simulado"


def test_simular_rechaza_saldo_negativo():
    respuesta = client.post(
        "/simular",
        json={
            "cop": "-100",
            "usdt_valor_cop": "500000",
        },
    )

    assert respuesta.status_code == 422


def test_simular_rechaza_portafolio_vacio():
    respuesta = client.post(
        "/simular",
        json={
            "cop": "0",
            "usdt_valor_cop": "0",
        },
    )

    assert respuesta.status_code == 422
def test_simular_grid_demo(monkeypatch):
    preparar_sesion_nueva(monkeypatch)
    monkeypatch.setattr(
        main,
        "obtener_precio_cerrado",
        lambda: Decimal("3900"),
    )

    monkeypatch.setattr(
        main,
        "crear_portafolio",
        lambda **kwargs: {
            "cop": kwargs["cop"],
            "usdt": kwargs["usdt"],
            "modo": "DEMO",
            "operaciones_reales": False,
        },
    )

    monkeypatch.setattr(
        main,
        "ejecutar_grid_automatico_demo",
        lambda **kwargs: {
            "estado": "COMPRA_SIMULADA",
            "operacion": "COMPRA_USDT_GRID_DEMO",
            "modo": "DEMO",
            "operaciones_reales": False,
        },
    )

    respuesta = client.post(
        "/simular/grid",
        json={
            "cop": "500000",
            "usdt_valor_cop": "500000",
        },
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["modo"] == "DEMO"
    assert respuesta.json()["operaciones_reales"] is False
    assert (
        respuesta.json()["simulacion"]["operacion"]
        == "COMPRA_USDT_GRID_DEMO"
    )
def test_simular_grid_rechaza_saldo_negativo():
    respuesta = client.post(
        "/simular/grid",
        json={
            "cop": "-100",
            "usdt_valor_cop": "500000",
        },
    )

    assert respuesta.status_code == 422


def test_simular_grid_rechaza_portafolio_vacio():
    respuesta = client.post(
        "/simular/grid",
        json={
            "cop": "0",
            "usdt_valor_cop": "0",
        },
    )

    assert respuesta.status_code == 422


def test_simular_grid_maneja_error_del_motor(monkeypatch):
    monkeypatch.setattr(
        main,
        "obtener_precio_cerrado",
        lambda: Decimal("3900"),
    )

    def error_grid(**kwargs):
        raise RuntimeError("Error simulado al obtener el rango")

    monkeypatch.setattr(
        main,
        "ejecutar_grid_automatico_demo",
        error_grid,
    )

    respuesta = client.post(
        "/simular/grid",
        json={
            "cop": "500000",
            "usdt_valor_cop": "500000",
        },
    )

    assert respuesta.status_code == 503
    assert "Error simulado" in respuesta.json()["detail"]


def test_simular_lateral_ejecuta_grid_demo(monkeypatch):
    preparar_sesion_nueva(monkeypatch)
    llamadas = {}

    monkeypatch.setattr(
        main,
        "analizar_mercado",
        lambda **kwargs: {"analisis": {"regimen": "LATERAL"}},
    )
    monkeypatch.setattr(
        main,
        "obtener_precio_cerrado",
        lambda: Decimal("4000"),
    )
    monkeypatch.setattr(
        main,
        "generar_decision",
        lambda analisis: {
            "regimen": "LATERAL",
            "accion": "GRID_DEMO",
            "modo": "DEMO",
            "operaciones_reales": False,
        },
    )

    def grid_demo(**kwargs):
        llamadas.update(kwargs)
        return {
            "estado": "COMPRA_SIMULADA",
            "operacion": "COMPRA_USDT_GRID_DEMO",
            "modo": "DEMO",
            "operaciones_reales": False,
        }

    monkeypatch.setattr(main, "ejecutar_grid_automatico_demo", grid_demo)

    respuesta = client.post(
        "/simular",
        json={"cop": "500000", "usdt_valor_cop": "500000"},
    )

    assert respuesta.status_code == 200
    assert llamadas["simbolo"] == "USDTCOP"
    assert respuesta.json()["decision"]["accion"] == "GRID_DEMO"
    assert respuesta.json()["simulacion"]["operacion"] == "COMPRA_USDT_GRID_DEMO"
    assert respuesta.json()["operaciones_reales"] is False



def test_simular_reutiliza_y_guarda_sesion_existente(monkeypatch):
    portafolio = {
        "cop": Decimal("500000"),
        "usdt": Decimal("125"),
        "modo": "DEMO",
        "operaciones_reales": False,
        "historial": [],
    }
    guardados = []
    monkeypatch.setattr(main, "analizar_mercado", lambda **kwargs: {"analisis": {"regimen": "TRANSICION"}})
    monkeypatch.setattr(main, "obtener_precio_cerrado", lambda: Decimal("4000"))
    monkeypatch.setattr(main, "generar_decision", lambda analisis: {
        "accion": "ESPERAR", "modo": "DEMO", "operaciones_reales": False
    })
    monkeypatch.setattr(main, "cargar_portafolio", lambda session_id: portafolio)
    monkeypatch.setattr(main, "guardar_portafolio", lambda valor, session_id: guardados.append((valor, session_id)))

    respuesta = client.post("/simular", json={
        "cop": "1",
        "usdt_valor_cop": "1",
        "sesion_id": "prueba-persistencia",
    })

    assert respuesta.status_code == 200
    assert guardados == [(portafolio, "prueba-persistencia")]
    assert respuesta.json()["sesion_id"] == "prueba-persistencia"
