"""Almacenamiento transaccional de portafolios DEMO.

Usa PostgreSQL cuando DATABASE_URL está configurada (Render) y SQLite
para desarrollo local y pruebas unitarias. Nunca permite modo REAL.
"""

import json
import os
import sqlite3
import threading
from decimal import Decimal
from pathlib import Path
from typing import Callable

import psycopg


DB_PATH = Path("data/cop_grid_demo.db")
TIMEOUT_SECONDS = 30
_SQLITE_INIT_LOCK = threading.Lock()
_CAMPOS_DECIMALES_HISTORIAL = {
    "precio",
    "cop_utilizados",
    "usdt_recibidos",
    "usdt_utilizados",
    "cop_recibidos",
    "comision",
    "comision_cop",
    "costo_base_cop",
    "ganancia_neta_cop",
    "rentabilidad_pct",
    "deslizamiento_estimado",
}
_CAMPOS_DECIMALES_PORTAFOLIO = {
    "usdt_costo_cop",
    "usdt_costo_conocido",
}


def _usar_postgres(ruta_db):
    return ruta_db == DB_PATH and bool(os.getenv("DATABASE_URL"))


def _conectar(ruta_db=DB_PATH):
    if ruta_db == DB_PATH and os.getenv("RENDER_SERVICE_ID") and not os.getenv("DATABASE_URL"):
        raise RuntimeError("DATABASE_URL es obligatoria en Render; se bloquea el fallback SQLite")
    if _usar_postgres(ruta_db):
        url = os.environ["DATABASE_URL"].strip()
        if url.startswith("postgres://"):
            url = "postgresql://" + url[len("postgres://"):]
        conexion = psycopg.connect(url, connect_timeout=10)
        try:
            conexion.execute(
                """
                CREATE TABLE IF NOT EXISTS portafolios (
                    id TEXT PRIMARY KEY,
                    datos TEXT NOT NULL
                )
                """
            )
            conexion.commit()
        except Exception:
            conexion.rollback()
            conexion.close()
            raise
        return conexion

    ruta = Path(ruta_db)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    conexion = sqlite3.connect(
        ruta,
        timeout=TIMEOUT_SECONDS,
        isolation_level=None,
    )
    with _SQLITE_INIT_LOCK:
        modo_actual = conexion.execute("PRAGMA journal_mode").fetchone()[0]
        if str(modo_actual).lower() != "wal":
            conexion.execute("PRAGMA journal_mode=WAL")
    conexion.execute(f"PRAGMA busy_timeout = {TIMEOUT_SECONDS * 1000}")
    conexion.execute("PRAGMA foreign_keys = ON")
    conexion.execute(
        """
        CREATE TABLE IF NOT EXISTS portafolios (
            id TEXT PRIMARY KEY,
            datos TEXT NOT NULL
        )
        """
    )
    return conexion


def tipo_persistencia():
    return "PostgreSQL" if _usar_postgres(DB_PATH) else "SQLite"


def comprobar_persistencia():
    conexion = _conectar()
    try:
        conexion.execute("SELECT 1").fetchone()
    finally:
        conexion.close()
    return {
        "persistencia": tipo_persistencia(),
        "conectada": True,
    }


def _serializar(valor):
    if isinstance(valor, Decimal):
        return str(valor)
    raise TypeError(f"Tipo de dato no compatible: {type(valor).__name__}")


def _validar_identificador(portafolio_id):
    if (
        not isinstance(portafolio_id, str)
        or not portafolio_id.strip()
        or len(portafolio_id) > 80
    ):
        raise ValueError("Identificador inválido")


def _validar_demo(portafolio):
    if not isinstance(portafolio, dict):
        raise ValueError("Portafolio inválido")
    if (
        portafolio.get("modo") != "DEMO"
        or portafolio.get("operaciones_reales") is not False
    ):
        raise ValueError("Solo se permiten portafolios DEMO")
    if not isinstance(portafolio.get("historial"), list):
        raise ValueError("Historial inválido")


def _deserializar(datos):
    try:
        portafolio = json.loads(datos)
        if not isinstance(portafolio, dict):
            raise ValueError
        portafolio["cop"] = Decimal(portafolio["cop"])
        portafolio["usdt"] = Decimal(portafolio["usdt"])
        if not portafolio["cop"].is_finite() or not portafolio["usdt"].is_finite():
            raise ValueError
        for campo in _CAMPOS_DECIMALES_PORTAFOLIO:
            valor = portafolio.get(campo)
            if valor is not None:
                portafolio[campo] = Decimal(valor)
                if not portafolio[campo].is_finite():
                    raise ValueError
        if portafolio["cop"] < 0 or portafolio["usdt"] < 0:
            raise ValueError
        if not isinstance(portafolio.get("historial"), list):
            raise ValueError
        for operacion in portafolio["historial"]:
            if not isinstance(operacion, dict):
                raise ValueError
            for campo, valor in operacion.items():
                if campo in _CAMPOS_DECIMALES_HISTORIAL and isinstance(valor, str):
                    try:
                        operacion[campo] = Decimal(valor)
                    except (ValueError, ArithmeticError):
                        pass
        _validar_demo(portafolio)
        return portafolio
    except (KeyError, TypeError, ValueError, ArithmeticError, json.JSONDecodeError):
        raise ValueError("Datos de portafolio inválidos o corruptos") from None


def _guardar_en_conexion(conexion, portafolio, portafolio_id):
    _validar_demo(portafolio)
    datos = json.dumps(portafolio, default=_serializar, ensure_ascii=False)
    marcador = "%s" if isinstance(conexion, psycopg.Connection) else "?"
    conexion.execute(
        f"""
        INSERT INTO portafolios (id, datos)
        VALUES ({marcador}, {marcador})
        ON CONFLICT(id) DO UPDATE SET datos = excluded.datos
        """,
        (portafolio_id, datos),
    )


def _iniciar_transaccion(conexion, portafolio_id=None):
    if isinstance(conexion, psycopg.Connection):
        # Bloqueo transaccional por sesión: también protege la primera escritura,
        # cuando todavía no existe una fila que pueda bloquearse con FOR UPDATE.
        conexion.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
            (portafolio_id,),
        )
    else:
        conexion.execute("BEGIN IMMEDIATE")


def guardar_portafolio(portafolio, portafolio_id, ruta_db=DB_PATH):
    _validar_identificador(portafolio_id)
    _validar_demo(portafolio)
    conexion = _conectar(ruta_db)
    try:
        _iniciar_transaccion(conexion, portafolio_id)
        _guardar_en_conexion(conexion, portafolio, portafolio_id)
        conexion.commit()
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()
    return {
        "id": portafolio_id,
        "guardado": True,
        "modo": "DEMO",
        "operaciones_reales": False,
    }


def cargar_portafolio(portafolio_id, ruta_db=DB_PATH):
    _validar_identificador(portafolio_id)
    conexion = _conectar(ruta_db)
    try:
        marcador = "%s" if isinstance(conexion, psycopg.Connection) else "?"
        fila = conexion.execute(
            f"SELECT datos FROM portafolios WHERE id = {marcador}",
            (portafolio_id,),
        ).fetchone()
    finally:
        conexion.close()
    if fila is None:
        raise ValueError("Portafolio no encontrado")
    return _deserializar(fila[0])


def ejecutar_sesion_demo(
    portafolio_id: str,
    portafolio_inicial: dict,
    operacion: Callable[[dict], dict],
    ruta_db=DB_PATH,
):
    """Lee, simula y guarda una sesión dentro de una transacción atómica.

    PostgreSQL usa un advisory lock transaccional por ID, incluso para
    sesiones nuevas. SQLite conserva BEGIN IMMEDIATE para pruebas locales.
    Cualquier excepción revierte la transacción completa.
    """
    _validar_identificador(portafolio_id)
    _validar_demo(portafolio_inicial)
    if not callable(operacion):
        raise ValueError("Operación DEMO inválida")

    conexion = _conectar(ruta_db)
    try:
        _iniciar_transaccion(conexion, portafolio_id)
        marcador = "%s" if isinstance(conexion, psycopg.Connection) else "?"
        fila = conexion.execute(
            f"SELECT datos FROM portafolios WHERE id = {marcador}",
            (portafolio_id,),
        ).fetchone()
        datos_anteriores = fila[0] if fila is not None else None
        if fila is None:
            portafolio = {
                **portafolio_inicial,
                "historial": list(portafolio_inicial["historial"]),
            }
        else:
            portafolio = _deserializar(fila[0])

        resultado = operacion(portafolio)
        _validar_demo(portafolio)
        datos_nuevos = json.dumps(portafolio, default=_serializar, ensure_ascii=False)
        # Evita reescribir el JSON completo en cada ciclo de 5 segundos cuando
        # el precio no activa niveles y la estrategia no modifica la cartera.
        if datos_nuevos != datos_anteriores:
            _guardar_en_conexion(conexion, portafolio, portafolio_id)
        conexion.commit()
        return resultado
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()
