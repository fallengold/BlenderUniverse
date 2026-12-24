from __future__ import annotations

from pathlib import Path

from starlette.testclient import TestClient

from blender_universe.blendkit.server import create_app

ROOT = Path(__file__).resolve().parents[2]


def test_blendkit_context_is_independent_from_driver_and_pipeline() -> None:
    sources = list((ROOT / "src/blender_universe/blendkit").glob("*.py"))
    assert sources
    combined = "\n".join(path.read_text(encoding="utf-8") for path in sources)
    for forbidden in (
        "import blender_driver", "from blender_driver",
        "import blender_harness", "from blender_harness",
        "blender_universe.runners", "blender_universe.providers",
        "blender_universe.evaluators",
    ):
        assert forbidden not in combined, forbidden


def test_blendkit_exposes_role_neutral_http_service() -> None:
    class Service:
        async def start(self) -> None:
            return None

        async def close(self) -> None:
            return None

        async def search(self, query: str, limit: int):
            return {"query": query, "limit": limit, "candidates": []}

    with TestClient(create_app(Service())) as client:  # type: ignore[arg-type]
        health = client.get("/health")
        search = client.post("/search", json={"query": "chair", "limit": 3})

    assert health.json() == {"status": "ok"}
    assert search.json() == {"query": "chair", "limit": 3, "candidates": []}
