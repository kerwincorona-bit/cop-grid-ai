"""Proceso continuo de simulación DEMO fuera del navegador.

Se ejecuta como Render Background Worker (servicio separado). No envía
órdenes a Binance; únicamente invoca el endpoint DEMO autenticado.
"""
import logging
import os
import re
import time
from dataclasses import dataclass

import requests

LOGGER = logging.getLogger("cop_grid_ai.background_worker")
SESSION_RE = re.compile(
    r"^demo-[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-4[0-9a-fA-F]{3}-[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}$"
)


@dataclass(frozen=True)
class WorkerConfig:
    api_url: str
    token: str
    interval_seconds: int


def load_config(env=None):
    env = os.environ if env is None else env
    api_url = str(env.get("DEMO_API_URL", "")).strip().rstrip("/")
    token = str(env.get("DEMO_WORKER_TOKEN", "")).strip()
    interval = int(env.get("DEMO_WORKER_INTERVAL_SECONDS", "5"))
    if not api_url.startswith("https://"):
        raise ValueError("DEMO_API_URL debe ser una URL HTTPS")
    if len(token) < 32:
        raise ValueError("DEMO_WORKER_TOKEN debe tener al menos 32 caracteres")
    if not 5 <= interval <= 300:
        raise ValueError("El intervalo DEMO debe estar entre 5 y 300 segundos")
    return WorkerConfig(api_url=api_url, token=token, interval_seconds=interval)


def run_once(config, http=requests):
    response = http.post(
        config.api_url + "/background/tick",
        headers={"Authorization": "Bearer " + config.token},
        json={},
        timeout=(5, 25),
    )
    response.raise_for_status()
    data = response.json()
    if data.get("modo") != "DEMO" or data.get("operaciones_reales") is not False:
        raise RuntimeError("Respuesta insegura: el servidor no confirmó modo DEMO")
    return data


def run_forever(config=None, http=requests, sleep=time.sleep, max_cycles=None):
    config = config or load_config()
    ciclos = 0
    while max_cycles is None or ciclos < max_cycles:
        inicio = time.monotonic()
        try:
            resultado = run_once(config, http=http)
            LOGGER.info(
                "Ciclo DEMO completado; accion=%s operacion=%s",
                resultado.get("decision", {}).get("accion"),
                resultado.get("simulacion", {}).get("operacion"),
            )
        except requests.HTTPError as error:
            status = error.response.status_code if error.response is not None else None
            if status in (400, 401, 403, 404, 422):
                LOGGER.exception("Error no recuperable del trabajador DEMO")
                raise
            LOGGER.exception("Error HTTP temporal al ejecutar el ciclo DEMO")
        except requests.RequestException:
            LOGGER.exception("Fallo de conexión al ejecutar el ciclo DEMO")
        except (ValueError, RuntimeError):
            LOGGER.exception("El ciclo DEMO se detuvo por una respuesta inválida")
            raise
        ciclos += 1
        restante = max(0, config.interval_seconds - (time.monotonic() - inicio))
        if max_cycles is None or ciclos < max_cycles:
            sleep(restante)


def main():
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    run_forever()


if __name__ == "__main__":
    main()
