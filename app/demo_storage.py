"""Almacenamiento persistente de portafolios DEMO con SQLite."""

import json
import sqlite3
from contextlib import closing
from decimal import Decimal
from pathlib import Path


DB_PATH = Path("data/cop_grid_demo.db")


class PortafolioNoEncontrado(ValueError):
    """La sesión no existe; no confundir con datos corruptos o inválidos."""

_CAMPOS_DECIMALES_HISTORIAL = {
    "precio",
    "cop_utilizados",
    "usdt_recibidos",
    "usdt_utilizados",
    "cop_recibidos",
    "comision",
    "comision_cop",
    "costo_base_cop",
    "ganancia_cop",
    "ganancia_porcentaje",
}


def _conectar(ruta_db):
    ruta = Path(ruta_db)
    ruta.parent.mkdir(parents=True, exist_ok=True)

    conexion = sqlite3.connect(ruta, timeout=10.0, isolation_level=None)
    conexion.execute("PRAGMA journal_mode=WAL")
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


def guardar_portafolio(portafolio, portafolio_id, ruta_db=DB_PATH):
    if not isinstance(portafolio, dict):
        raise ValueError("Portafolio inválido")

    if not isinstance(portafolio_id, str) or not portafolio_id.strip():
        raise ValueError("Identificador inválido")

    if (
        portafolio.get("modo") != "DEMO"
        or portafolio.get("operaciones_reales") is not False
    ):
        raise ValueError("Solo se permiten portafolios DEMO")

    if not isinstance(portafolio.get("historial"), list):
        raise ValueError("Historial inválido")

    datos = json.dumps(
        portafolio,
        default=_serializar,
        ensure_ascii=False,
    )

    with closing(_conectar(ruta_db)) as conexion:
        conexion.execute("BEGIN IMMEDIATE")
        try:
            conexion.execute(
                """
                INSERT INTO portafolios (id, datos)
                VALUES (?, ?)
                ON CONFLICT(id)
                DO UPDATE SET datos = excluded.datos
                """,
                (portafolio_id, datos),
            )
            conexion.execute("COMMIT")
        except Exception:
            conexion.execute("ROLLBACK")
            raise

    return {
        "id": portafolio_id,
        "guardado": True,
        "modo": "DEMO",
        "operaciones_reales": False,
    }


def cargar_portafolio(portafolio_id, ruta_db=DB_PATH):
    if not isinstance(portafolio_id, str) or not portafolio_id.strip():
        raise ValueError("Identificador inválido")

    with closing(_conectar(ruta_db)) as conexion:
        fila = conexion.execute(
            "SELECT datos FROM portafolios WHERE id = ?",
            (portafolio_id,),
        ).fetchone()

    if fila is None:
        raise PortafolioNoEncontrado("Portafolio no encontrado")

    portafolio = json.loads(fila[0])
    portafolio["cop"] = Decimal(portafolio["cop"])
    portafolio["usdt"] = Decimal(portafolio["usdt"])
    if "costo_base_usdt_cop" in portafolio:
        if portafolio["costo_base_usdt_cop"] is not None:
            portafolio["costo_base_usdt_cop"] = Decimal(
                portafolio["costo_base_usdt_cop"]
            )

    for operacion in portafolio["historial"]:
        if not isinstance(operacion, dict):
            continue
        for campo, valor in operacion.items():
            if campo in _CAMPOS_DECIMALES_HISTORIAL and isinstance(valor, str):
                try:
                    operacion[campo] = Decimal(valor)
                except (ValueError, ArithmeticError):
                    pass

    if (
        portafolio.get("modo") != "DEMO"
        or portafolio.get("operaciones_reales") is not False
    ):
        raise ValueError("Datos de portafolio inválidos")

    return portafolio


def listar_portafolios(ruta_db=DB_PATH):
    with closing(_conectar(ruta_db)) as conexion:
        filas = conexion.execute(
            "SELECT id FROM portafolios ORDER BY id ASC"
        ).fetchall()

    return [fila[0] for fila in filas]
