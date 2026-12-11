from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

import pytest

from app.demo_storage import (
    guardar_portafolio,
    cargar_portafolio,
    ejecutar_sesion_demo,
)


def crear_portafolio_demo():
    return {
        "cop": Decimal("500000"),
        "usdt": Decimal("125"),
        "modo": "DEMO",
        "operaciones_reales": False,
        "historial": [
            {
                "tipo": "COMPRA_USDT",
                "precio": Decimal("4000"),
                "cop_utilizados": Decimal("100000"),
                "usdt_recibidos": Decimal("24.975"),
                "comision": Decimal("0.001"),
            }
        ],
        "grid_estado": {
            "compra_bloqueada": True,
            "venta_bloqueada": False,
        },
    }


def test_guardar_y_cargar_portafolio(tmp_path):
    ruta_db = tmp_path / "demo.db"
    original = crear_portafolio_demo()
    guardar_portafolio(original, "demo-1", ruta_db)
    recuperado = cargar_portafolio("demo-1", ruta_db)
    assert recuperado == original
    assert recuperado["cop"] == Decimal("500000")
    assert recuperado["usdt"] == Decimal("125")
    assert recuperado["historial"][0]["precio"] == Decimal("4000")
    assert recuperado["grid_estado"]["compra_bloqueada"] is True
    assert recuperado["operaciones_reales"] is False


def test_actualizar_portafolio_existente(tmp_path):
    ruta_db = tmp_path / "demo.db"
    portafolio = crear_portafolio_demo()
    guardar_portafolio(portafolio, "demo-1", ruta_db)
    portafolio["cop"] = Decimal("600000")
    guardar_portafolio(portafolio, "demo-1", ruta_db)
    assert cargar_portafolio("demo-1", ruta_db)["cop"] == Decimal("600000")


def test_rechaza_portafolio_no_demo(tmp_path):
    portafolio = crear_portafolio_demo()
    portafolio["modo"] = "REAL"
    with pytest.raises(ValueError):
        guardar_portafolio(portafolio, "demo-1", tmp_path / "demo.db")


def test_rechaza_operaciones_reales_activadas(tmp_path):
    portafolio = crear_portafolio_demo()
    portafolio["operaciones_reales"] = True
    with pytest.raises(ValueError):
        guardar_portafolio(portafolio, "demo-1", tmp_path / "demo.db")


def test_portafolio_no_encontrado(tmp_path):
    with pytest.raises(ValueError, match="no encontrado"):
        cargar_portafolio("inexistente", tmp_path / "demo.db")


def test_rechaza_identificador_vacio(tmp_path):
    with pytest.raises(ValueError, match="Identificador"):
        guardar_portafolio(crear_portafolio_demo(), " ", tmp_path / "demo.db")


def test_fallo_de_operacion_hace_rollback_completo(tmp_path):
    ruta = tmp_path / "rollback.db"
    inicial = crear_portafolio_demo()

    def falla(portafolio):
        portafolio["cop"] = Decimal("1")
        portafolio["historial"].clear()
        raise RuntimeError("fallo deliberado")

    with pytest.raises(RuntimeError):
        ejecutar_sesion_demo("sesion-rollback", inicial, falla, ruta)

    with pytest.raises(ValueError, match="no encontrado"):
        cargar_portafolio("sesion-rollback", ruta)


def test_fallo_no_corrompe_sesion_existente(tmp_path):
    ruta = tmp_path / "rollback-existing.db"
    inicial = crear_portafolio_demo()
    guardar_portafolio(inicial, "sesion", ruta)

    def falla(portafolio):
        portafolio["cop"] = Decimal("0")
        raise RuntimeError("fallo deliberado")

    with pytest.raises(RuntimeError):
        ejecutar_sesion_demo("sesion", inicial, falla, ruta)
    assert cargar_portafolio("sesion", ruta) == inicial


def test_dos_solicitudes_concurrentes_no_pierden_actualizaciones(tmp_path):
    ruta = tmp_path / "concurrencia.db"
    inicial = crear_portafolio_demo()

    def incrementar(_):
        def operacion(portafolio):
            portafolio["cop"] += Decimal("1")
            return portafolio["cop"]

        return ejecutar_sesion_demo("sesion-compartida", inicial, operacion, ruta)

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(incrementar, range(2)))

    final = cargar_portafolio("sesion-compartida", ruta)
    assert final["cop"] == Decimal("500002")


def test_dos_sesiones_demo_mantienen_saldos_e_historial_independientes(tmp_path):
    ruta = tmp_path / "sesiones-independientes.db"
    inicial_a = crear_portafolio_demo()
    inicial_b = crear_portafolio_demo()

    def modificar_a(portafolio):
        portafolio["cop"] -= Decimal("25000")
        portafolio["historial"].append({
            "tipo": "COMPRA_USDT",
            "precio": Decimal("3900"),
            "cop_utilizados": Decimal("25000"),
            "usdt_recibidos": Decimal("6.403"),
            "comision": Decimal("0.001"),
        })
        return portafolio

    def modificar_b(portafolio):
        portafolio["cop"] += Decimal("10000")
        return portafolio

    ejecutar_sesion_demo("sesion-A", inicial_a, modificar_a, ruta)
    ejecutar_sesion_demo("sesion-B", inicial_b, modificar_b, ruta)

    sesion_a = cargar_portafolio("sesion-A", ruta)
    sesion_b = cargar_portafolio("sesion-B", ruta)

    assert sesion_a["cop"] == Decimal("475000")
    assert len(sesion_a["historial"]) == 2
    assert sesion_b["cop"] == Decimal("510000")
    assert len(sesion_b["historial"]) == 1
    assert sesion_a["operaciones_reales"] is False
    assert sesion_b["operaciones_reales"] is False


def test_persistencia_conserva_historial_y_bloqueos_grid(tmp_path):
    ruta = tmp_path / "grid-persistente.db"
    inicial = crear_portafolio_demo()

    def registrar_operacion(portafolio):
        portafolio["cop"] -= Decimal("50000")
        portafolio["usdt"] += Decimal("12.48")
        portafolio["historial"].append({
            "tipo": "COMPRA_USDT",
            "precio": Decimal("4000"),
            "cop_utilizados": Decimal("50000"),
            "usdt_recibidos": Decimal("12.48"),
            "comision": Decimal("0.001"),
        })
        portafolio["grid_estado"] = {
            "compra_bloqueada": True,
            "venta_bloqueada": False,
        }
        return {"guardado": True}

    ejecutar_sesion_demo("grid-1", inicial, registrar_operacion, ruta)
    recuperado = cargar_portafolio("grid-1", ruta)

    assert recuperado["cop"] == Decimal("450000")
    assert recuperado["usdt"] == Decimal("137.48")
    assert len(recuperado["historial"]) == 2
    assert recuperado["historial"][-1]["tipo"] == "COMPRA_USDT"
    assert recuperado["historial"][-1]["comision"] == Decimal("0.001")
    assert recuperado["grid_estado"] == {
        "compra_bloqueada": True,
        "venta_bloqueada": False,
    }
    assert recuperado["modo"] == "DEMO"
    assert recuperado["operaciones_reales"] is False


def test_sesion_nueva_no_reutiliza_datos_de_otra_sesion(tmp_path):
    ruta = tmp_path / "sesion-nueva.db"
    inicial = crear_portafolio_demo()

    def gastar(portafolio):
        portafolio["cop"] = Decimal("123")
        return portafolio

    ejecutar_sesion_demo("sesion-anterior", inicial, gastar, ruta)
    ejecutar_sesion_demo(
        "sesion-nueva",
        crear_portafolio_demo(),
        lambda portafolio: portafolio,
        ruta,
    )

    assert cargar_portafolio("sesion-anterior", ruta)["cop"] == Decimal("123")
    assert cargar_portafolio("sesion-nueva", ruta)["cop"] == Decimal("500000")


def test_render_sin_database_url_no_usa_sqlite(tmp_path, monkeypatch):
    import app.demo_storage as storage
    monkeypatch.setenv("RENDER_SERVICE_ID", "srv-test")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="DATABASE_URL es obligatoria"):
        storage._conectar()



def test_ciclo_sin_cambios_no_reescribe_portafolio(tmp_path, monkeypatch):
    import app.demo_storage as storage

    ruta = tmp_path / "sin-cambios.db"
    inicial = crear_portafolio_demo()
    ejecutar_sesion_demo("sesion-sin-cambios", inicial, lambda p: {"estado": "ESPERAR"}, ruta)

    def no_debe_guardar(*args, **kwargs):
        raise AssertionError("No debe reescribir una cartera que no cambió")

    monkeypatch.setattr(storage, "_guardar_en_conexion", no_debe_guardar)
    resultado = ejecutar_sesion_demo(
        "sesion-sin-cambios",
        inicial,
        lambda p: {"estado": "ESPERAR"},
        ruta,
    )
    assert resultado == {"estado": "ESPERAR"}
    assert cargar_portafolio("sesion-sin-cambios", ruta) == inicial
