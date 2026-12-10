import pytest
import requests

from app.background_worker import WorkerConfig, load_config, run_once


def config():
    return WorkerConfig(
        api_url="https://cop-grid-ai-demo.onrender.com",
        token="x" * 40,
        interval_seconds=5,
    )


def test_load_config_requires_https_and_long_token():
    with pytest.raises(ValueError):
        load_config({
            "DEMO_API_URL": "http://example.com",
            "DEMO_WORKER_TOKEN": "x" * 40,
            "DEMO_WORKER_INTERVAL_SECONDS": "5",
        })
    with pytest.raises(ValueError):
        load_config({
            "DEMO_API_URL": "https://example.com",
            "DEMO_WORKER_TOKEN": "short",
            "DEMO_WORKER_INTERVAL_SECONDS": "5",
        })


def test_load_config_rejects_interval_below_five_seconds():
    with pytest.raises(ValueError):
        load_config({
            "DEMO_API_URL": "https://example.com",
            "DEMO_WORKER_TOKEN": "x" * 40,
            "DEMO_WORKER_INTERVAL_SECONDS": "1",
        })


def test_run_once_requires_explicit_demo_confirmation():
    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return {"modo": "REAL", "operaciones_reales": True}

    class Http:
        def post(self, *args, **kwargs):
            return Response()

    with pytest.raises(RuntimeError):
        run_once(config(), http=Http())


def test_run_once_sends_token_and_uses_safe_timeout():
    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return {"modo": "DEMO", "operaciones_reales": False}

    class Http:
        def __init__(self):
            self.args = None

        def post(self, *args, **kwargs):
            self.args = (args, kwargs)
            return Response()

    http = Http()
    result = run_once(config(), http=http)
    assert result["modo"] == "DEMO"
    args, kwargs = http.args
    assert args[0].endswith("/background/tick")
    assert kwargs["headers"]["Authorization"] == "Bearer " + "x" * 40
    assert kwargs["timeout"] == (5, 25)
