"""Pruebas de integración opcionales contra PostgreSQL real.

Configurar TEST_DATABASE_URL solo en un entorno de pruebas aislado.
Nunca apuntar estas pruebas a una base con datos de usuarios.
"""
import os
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from uuid import uuid4

import psycopg
import pytest

from app.demo_storage import DB_PATH, cargar_portafolio, ejecutar_sesion_demo, guardar_portafolio


@pytest.fixture
def postgres_url(monkeypatch):
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL no está configurada")
    monkeypatch.setenv("DATABASE_URL", url)
    yield url


def crear_portafolio():
    return {
        "cop": Decimal("500000"),
        "usdt": Decimal("125"),
        "modo": "DEMO",
        "operaciones_reales": False,
        "historial": [],
        "grid_estado": {
            "compra_bloqueada": False,
            "venta_bloqueada": False,
        },
    }


def test_postgres_conserva_sesion_al_reconectar(postgres_url):
    session_id = f"test-restart-{uuid4().hex}"
    try:
        guardar_portafolio(crear_portafolio(), session_id)
        recuperado = cargar_portafolio(session_id)
        assert recuperado["cop"] == Decimal("500000")
        assert recuperado["usdt"] == Decimal("125")
        assert recuperado["modo"] == "DEMO"
        assert recuperado["operaciones_reales"] is False
    finally:
        with psycopg.connect(postgres_url) as conexion:
            conexion.execute(
                "DELETE FROM portafolios WHERE id = %s",
                (session_id,),
            )


def test_postgres_serializa_escrituras_concurrentes(postgres_url):
    session_id = f"test-concurrency-{uuid4().hex}"
    inicial = crear_portafolio()
    try:
        guardar_portafolio(inicial, session_id)

        def incrementar(_):
            def operacion(portafolio):
                portafolio["cop"] += Decimal("1")
                return portafolio["cop"]

            return ejecutar_sesion_demo(session_id, inicial, operacion)

        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(incrementar, range(12)))

        final = cargar_portafolio(session_id)
        assert final["cop"] == Decimal("500012")
        assert final["operaciones_reales"] is False
    finally:
        with psycopg.connect(postgres_url) as conexion:
            conexion.execute(
                "DELETE FROM portafolios WHERE id = %s",
                (session_id,),
            )


def test_postgres_hace_rollback_si_falla_operacion(postgres_url):
    session_id = f"test-rollback-{uuid4().hex}"
    inicial = crear_portafolio()
    try:
        guardar_portafolio(inicial, session_id)

        def falla(portafolio):
            portafolio["cop"] = Decimal("1")
            raise RuntimeError("fallo de prueba")

        with pytest.raises(RuntimeError):
            ejecutar_sesion_demo(session_id, inicial, falla)

        assert cargar_portafolio(session_id)["cop"] == Decimal("500000")
    finally:
        with psycopg.connect(postgres_url) as conexion:
            conexion.execute(
                "DELETE FROM portafolios WHERE id = %s",
                (session_id,),
            )
