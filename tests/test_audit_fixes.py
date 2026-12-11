from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.adaptive_trading import ejecutar_decision_demo
from app.demo_storage import (
    PortafolioNoEncontrado,
    cargar_portafolio,
    guardar_portafolio,
    listar_portafolios,
)
from app.paper_trading import comprar_usdt, crear_portafolio, valorar_portafolio, vender_usdt


client = TestClient(main.app)


def test_historial_colores_y_ganancia():
    portafolio = crear_portafolio("500000", "0")
    comprar_usdt(portafolio, precio="4000", cantidad_cop="400000", comision="0.001")
    vender_usdt(portafolio, precio="4400", cantidad_usdt="50", comision="0.001")

    assert portafolio["historial"][0]["color"] == "verde"
    assert portafolio["historial"][1]["color"] == "rojo"
    assert portafolio["historial"][1]["ganancia_cop"] > Decimal("0")

    valoracion = valorar_portafolio(portafolio, precio="4400")
    assert valoracion["ganancia_realizada_cop"] == portafolio["historial"][1]["ganancia_cop"]


def test_adaptive_grid_demo_con_rango():
    portafolio = crear_portafolio("500000", "125")
    decision = {
        "regimen": "LATERAL",
        "accion": "GRID_DEMO",
        "modo": "DEMO",
        "operaciones_reales": False,
    }
    rango = {
        "limite_inferior": Decimal("3800"),
        "limite_superior": Decimal("4200"),
        "nivel_compra": Decimal("3880"),
        "nivel_venta": Decimal("4120"),
    }
    res = ejecutar_decision_demo(portafolio, decision, precio="3850", rango_grid=rango)
    assert res["operacion"] == "COMPRA_USDT_GRID_DEMO"
    assert res["operaciones_reales"] is False


def test_demo_storage_preserva_timestamp_y_lista(tmp_path):
    ruta = tmp_path / "demo.db"
    portafolio = crear_portafolio("500000", "0")
    comprar_usdt(portafolio, precio="4000", cantidad_cop="100000")
    guardar_portafolio(portafolio, "sesion_1", ruta_db=ruta)

    cargado = cargar_portafolio("sesion_1", ruta_db=ruta)
    assert isinstance(cargado["historial"][0]["timestamp"], str)
    assert isinstance(cargado["historial"][0]["precio"], Decimal)
    assert listar_portafolios(ruta_db=ruta) == ["sesion_1"]


def test_panel_demo_html():
    res = client.get("/demo")
    assert res.status_code == 200
    assert "MODO DEMO" in res.text
    assert "op-compra" in res.text
    assert "op-venta" in res.text


def test_background_tick_rechaza_token_invalido(monkeypatch):
    monkeypatch.setenv("DEMO_WORKER_TOKEN", "secreto-demo")
    res = client.post("/background/tick", headers={"Authorization": "Bearer incorrecto"})
    assert res.status_code == 401


def test_background_tick_ejecuta_con_token_valido(monkeypatch, tmp_path):
    monkeypatch.setenv("DEMO_WORKER_TOKEN", "secreto-demo")
    ruta = tmp_path / "tick.db"

    monkeypatch.setattr(main, "cargar_portafolio", lambda sid: cargar_portafolio(sid, ruta_db=ruta))
    monkeypatch.setattr(main, "guardar_portafolio", lambda p, sid: guardar_portafolio(p, sid, ruta_db=ruta))
    monkeypatch.setattr(main, "analizar_mercado", lambda **kw: {"analisis": {"regimen": "ALCISTA"}})
    monkeypatch.setattr(main, "obtener_precio_cerrado", lambda: Decimal("4000"))

    res = client.post("/background/tick", headers={"Authorization": "Bearer secreto-demo"})
    assert res.status_code == 200
    data = res.json()
    assert data["modo"] == "DEMO"
    assert data["operaciones_reales"] is False
    assert "sesion_1" not in listar_portafolios(ruta_db=ruta)
    assert "default" in listar_portafolios(ruta_db=ruta)


def test_costo_base_inicial_usdt_calcula_pnl_correcto():
    portafolio = crear_portafolio(
        "500000", "125", costo_base_usdt_cop="500000"
    )
    vender_usdt(
        portafolio,
        precio="4400",
        cantidad_usdt="10",
        comision="0.001",
    )
    venta = portafolio["historial"][-1]
    assert venta["costo_base_cop"] == Decimal("40000")
    assert venta["ganancia_cop"] == Decimal("3956.000")
    assert portafolio["costo_base_usdt_cop"] == Decimal("460000")


def test_usdt_inicial_sin_costo_conocido_no_inventa_ganancia():
    portafolio = crear_portafolio("0", "100")
    vender_usdt(
        portafolio,
        precio="4400",
        cantidad_usdt="10",
        comision="0.001",
    )
    assert portafolio["historial"][-1]["ganancia_cop"] is None
    assert valorar_portafolio(portafolio, "4400")["ganancia_realizada_cop"] == 0


def test_nueva_sesion_respeta_capital_inicial_solicitado(monkeypatch):
    guardado = {}
    def no_existe(_sesion_id):
        raise PortafolioNoEncontrado("no encontrado")
    monkeypatch.setattr(main, "cargar_portafolio", no_existe)
    monkeypatch.setattr(main, "guardar_portafolio", lambda p, sid: guardado.update({"p": p, "id": sid}))
    portafolio = main._obtener_o_crear_sesion_demo(
        "personalizada", Decimal("4000"),
        cop_inicial=Decimal("200000"),
        usdt_valor_cop_inicial=Decimal("300000"),
    )
    assert portafolio["cop"] == Decimal("200000")
    assert portafolio["usdt"] == Decimal("75")
    assert portafolio["costo_base_usdt_cop"] == Decimal("300000")
    assert guardado["id"] == "personalizada"


def test_sesion_corrupta_no_se_reemplaza_como_si_no_existiera(monkeypatch):
    monkeypatch.setattr(
        main, "cargar_portafolio",
        lambda _sid: (_ for _ in ()).throw(ValueError("datos corruptos")),
    )
    monkeypatch.setattr(
        main, "guardar_portafolio",
        lambda *_args: pytest.fail("No debe sobrescribirse la sesión corrupta"),
    )
    with pytest.raises(ValueError, match="datos corruptos"):
        main._obtener_o_crear_sesion_demo("default", Decimal("4000"))
