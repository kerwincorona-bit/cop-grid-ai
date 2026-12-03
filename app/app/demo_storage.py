"""Almacenamiento persistente de portafolios DEMO con SQLite.

Guarda y recupera saldos, historial y estado GRID.
No almacena credenciales ni ejecuta operaciones reales.
"""

import json
import sqlite3
from decimal import Decimal
from pathlib import Path


DB_PATH = Path("data/cop_grid_demo.db")


def _conectar(ruta_db):
    """Abre la base de datos y crea la tabla si no existe."""

    ruta = Path(ruta_db)
    ruta.parent.mkdir(parents=True, exist_ok=True)

    conexion = sqlite3.connect(ruta)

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
    """Convierte Decimal y estructuras compatibles a JSON."""

    if isinstance(valor, Decimal):
        return str(valor)

    raise TypeError(
        f"Tipo de dato no compatible: {type(valor).__name__}"
    )


def guardar_portafolio(portafolio, portafolio_id, ruta_db=DB_PATH):
    """Guarda un portafolio DEMO de forma persistente."""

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

    with _conectar(ruta_db) as conexion:
        conexion.execute(
            """
            INSERT INTO portafolios (id, datos)
            VALUES (?, ?)
            ON CONFLICT(id)
            DO UPDATE SET datos = excluded.datos
            """,
            (portafolio_id, datos),
        )

    return {
        "id": portafolio_id,
        "guardado": True,
        "modo": "DEMO",
        "operaciones_reales": False,
    }


def cargar_portafolio(portafolio_id, ruta_db=DB_PATH):
    """Recupera un portafolio DEMO desde SQLite."""

    if not isinstance(portafolio_id, str) or not portafolio_id.strip():
        raise ValueError("Identificador inválido")

    with _conectar(ruta_db) as conexion:
        fila = conexion.execute(
            "SELECT datos FROM portafolios WHERE id = ?",
            (portafolio_id,),
        ).fetchone()

    if fila is None:
        raise ValueError("Portafolio no encontrado")

    portafolio = json.loads(
        fila[0],
        parse_float=Decimal,
        parse_int=Decimal,
    )

    # Restaurar como Decimal los valores financieros guardados como texto.
    for campo in ("cop", "usdt"):
        portafolio[campo] = Decimal(portafolio[campo])

    for operacion in portafolio["historial"]:
        for campo, valor in operacion.items():
            if campo != "tipo" and isinstance(valor, str):
                try:
                    operacion[campo] = Decimal(valor)
                except Exception:
                    pass

    if (
        portafolio.get("modo") != "DEMO"
        or portafolio.get("operaciones_reales") is not False
    ):
        raise ValueError("Datos de portafolio inválidos")

    return portafolio