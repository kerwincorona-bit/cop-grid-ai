from decimal import Decimal

from fastapi.testclient import TestClient

import app.main as main


client = TestClient(main.app)


def preparar_pendientes(monkeypatch, portafolio):
    monkeypatch.setattr(
        main, "obtener_precio_actual", lambda **kwargs: Decimal("4000")
    )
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
    monkeypatch.setattr(main, "cargar_portafolio", lambda session_id: portafolio)


def test_grid_pendientes_devuelve_compra_y_venta_sin_ejecutar(monkeypatch):
    preparar_pendientes(monkeypatch, {"grid_estado": {
        "compra_bloqueada": False,
        "venta_bloqueada": False,
    }})
    respuesta = client.get("/grid/pendientes?sesion_id=demo-3f9fcf6f-2da6-47f2-9dc2-d7bba61523ef")
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert [orden["tipo"] for orden in datos["ordenes_pendientes"]] == [
        "COMPRA", "VENTA"
    ]
    assert datos["ordenes_pendientes"][0]["precio"] == 3900
    assert datos["ordenes_pendientes"][1]["precio"] == 4100
    assert datos["modo"] == "DEMO"
    assert datos["operaciones_reales"] is False


def test_grid_pendientes_oculta_nivel_ya_ejecutado(monkeypatch):
    preparar_pendientes(monkeypatch, {"grid_estado": {
        "compra_bloqueada": True,
        "venta_bloqueada": False,
    }})
    respuesta = client.get("/grid/pendientes?sesion_id=demo-3f9fcf6f-2da6-47f2-9dc2-d7bba61523ef")
    assert respuesta.status_code == 200
    assert [orden["tipo"] for orden in respuesta.json()["ordenes_pendientes"]] == [
        "VENTA"
    ]


def test_grid_pendientes_sesion_nueva_muestra_ambos_niveles(monkeypatch):
    preparar_pendientes(monkeypatch, {})
    respuesta = client.get("/grid/pendientes?sesion_id=demo-7a2c5f44-5a4e-4d91-8e20-1e5d7c3b9a21")
    assert respuesta.status_code == 200
    assert len(respuesta.json()["ordenes_pendientes"]) == 2
