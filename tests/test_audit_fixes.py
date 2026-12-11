from decimal import Decimal

from app.demo_storage import _conectar, _deserializar, guardar_portafolio, cargar_portafolio
from app.paper_trading import crear_portafolio, comprar_usdt, vender_usdt


def test_sqlite_uses_wal_and_closes_connection(tmp_path):
    ruta = tmp_path / "demo.db"
    conexion = _conectar(ruta)
    try:
        modo = conexion.execute("PRAGMA journal_mode").fetchone()[0]
        assert modo.lower() == "wal"
    finally:
        conexion.close()


def test_deserializar_preserves_timestamp_and_converts_only_numeric_fields():
    data = (
        '{"cop":"1000","usdt":"2","modo":"DEMO","operaciones_reales":false,'
        '"historial":[{"tipo":"VENTA_USDT","precio":"4000",'
        '"ganancia_neta_cop":"250","fecha_utc":"2026-12-11T12:00:00+00:00",'
        '"regimen":"ALCISTA","estrategia":"GRID_DEMO"}]}'
    )
    portafolio = _deserializar(data)
    operacion = portafolio["historial"][0]
    assert operacion["precio"] == Decimal("4000")
    assert operacion["ganancia_neta_cop"] == Decimal("250")
    assert operacion["fecha_utc"] == "2026-12-11T12:00:00+00:00"
    assert operacion["regimen"] == "ALCISTA"
    assert operacion["estrategia"] == "GRID_DEMO"


def test_simulated_orders_have_requested_colors_and_realized_profit():
    portafolio = crear_portafolio("500000", "0")
    comprar_usdt(portafolio, precio="4000", cantidad_cop="100000")
    vender_usdt(portafolio, precio="4500", cantidad_usdt="10")
    assert portafolio["historial"][0]["color"] == "verde"
    assert portafolio["historial"][1]["color"] == "rojo"
    assert portafolio["historial"][1]["ganancia_neta_cop"] is not None
    assert portafolio["historial"][1]["ganancia_neta_cop"] > 0


def test_postgres_style_cost_fields_survive_sqlite_roundtrip(tmp_path):
    portafolio = crear_portafolio("500000", "125")
    portafolio["usdt_costo_cop"] = Decimal("500000")
    portafolio["usdt_costo_conocido"] = Decimal("125")
    guardar_portafolio(portafolio, "demo-roundtrip", tmp_path / "roundtrip.db")
    recuperado = cargar_portafolio("demo-roundtrip", tmp_path / "roundtrip.db")
    assert recuperado["usdt_costo_cop"] == Decimal("500000")
    assert recuperado["usdt_costo_conocido"] == Decimal("125")
