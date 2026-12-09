"""Almacenamiento transaccional de portafolios DEMO con SQLite."""

import json
import sqlite3
from decimal import Decimal
from pathlib import Path
from typing import Callable


DB_PATH = Path("data/cop_grid_demo.db")
TIMEOUT_SECONDS = 30


def _conectar(ruta_db):
    ruta = Path(ruta_db)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    conexion = sqlite3.connect(
        ruta,
        timeout=TIMEOUT_SECONDS,
        isolation_level=None,
    )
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
        if portafolio["cop"] < 0 or portafolio["usdt"] < 0:
            raise ValueError
        if not isinstance(portafolio.get("historial"), list):
            raise ValueError
        for operacion in portafolio["historial"]:
            if not isinstance(operacion, dict):
                raise ValueError
            for campo, valor in operacion.items():
                if campo != "tipo" and isinstance(valor, str):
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
    conexion.execute(
        """
        INSERT INTO portafolios (id, datos)
        VALUES (?, ?)
        ON CONFLICT(id) DO UPDATE SET datos = excluded.datos
        """,
        (portafolio_id, datos),
    )


def guardar_portafolio(portafolio, portafolio_id, ruta_db=DB_PATH):
    _validar_identificador(portafolio_id)
    _validar_demo(portafolio)
    conexion = _conectar(ruta_db)
    try:
        conexion.execute("BEGIN IMMEDIATE")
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
        fila = conexion.execute(
            "SELECT datos FROM portafolios WHERE id = ?",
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
    """Lee, simula y guarda una sesión bajo un único bloqueo/commit SQLite.

    BEGIN IMMEDIATE serializa las escrituras de sesiones, evitando que dos
    solicitudes lean el mismo saldo y se sobrescriban. Cualquier excepción
    revierte la transacción completa.
    """
    _validar_identificador(portafolio_id)
    _validar_demo(portafolio_inicial)
    if not callable(operacion):
        raise ValueError("Operación DEMO inválida")

    conexion = _conectar(ruta_db)
    try:
        conexion.execute("BEGIN IMMEDIATE")
        fila = conexion.execute(
            "SELECT datos FROM portafolios WHERE id = ?",
            (portafolio_id,),
        ).fetchone()
        if fila is None:
            portafolio = {
                **portafolio_inicial,
                "historial": list(portafolio_inicial["historial"]),
            }
        else:
            portafolio = _deserializar(fila[0])

        resultado = operacion(portafolio)
        _validar_demo(portafolio)
        _guardar_en_conexion(conexion, portafolio, portafolio_id)
        conexion.commit()
        return resultado
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()
