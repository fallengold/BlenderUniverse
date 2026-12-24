"""Exercise plugin compression through the actual SDK's HTTP streaming parser."""

from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import httpx
from openai import OpenAI

from blender_universe.runners.hermes import single_task_compression as plugin


def test_summary_stream_can_outlive_read_timeout_and_keeps_audit(tmp_path, monkeypatch):
    import hermes_cli.config
    from agent import auxiliary_client as auxiliary

    requests = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests.append(request)
            if not request.get("stream"):
                response = {
                    "id": "non-streaming",
                    "object": "chat.completion",
                    "created": 0,
                    "model": "test-model",
                    "choices": [
                        {
                            "index": 0,
                            "finish_reason": "stop",
                            "message": {"role": "assistant", "content": "Recorded facts."},
                        }
                    ],
                }
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(json.dumps(response).encode())
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Connection", "close")
            self.end_headers()
            # Every chunk arrives well inside the read timeout, while the whole
            # summary takes longer than that timeout. A non-streaming response
            # withheld until completion would time out on the same schedule.
            for i in range(12):
                chunk = {
                    "id": "summary-stream",
                    "object": "chat.completion.chunk",
                    "created": 0,
                    "model": "test-model",
                    "choices": [
                        {
                            "index": 0,
                            "delta": {"content": "Recorded facts. "},
                            "finish_reason": "stop" if i == 11 else None,
                        }
                    ],
                }
                self.wfile.write(("data: " + json.dumps(chunk) + "\n\n").encode())
                self.wfile.flush()
                if i < 11:
                    time.sleep(0.04)
            self.wfile.write(b"data: [DONE]\n\n")
            self.wfile.flush()

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    config = {
        "model": {"max_tokens": 4096},
        "agent": {"system_prompt": "Build the scene."},
        "compression": {
            "threshold": 0.85,
            "target_ratio": 0.1,
            "protect_first_n": 1,
            "protect_last_n": 3,
            "abort_on_summary_failure": True,
            "supports_vision": False,
        },
        "auxiliary": {"compression": {
            "context_length": 16000, "max_output_tokens": 6553,
            "timeout": 0.25, "stream": True,
        }},
    }
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    monkeypatch.setattr(hermes_cli.config, "load_config", lambda: config)
    try:
        with OpenAI(
            api_key="test-key",
            base_url=f"http://127.0.0.1:{server.server_port}/v1",
            http_client=httpx.Client(trust_env=False),
            max_retries=0,
        ) as client:
            monkeypatch.setattr(
                auxiliary, "_get_cached_client", lambda *args, **kwargs: (client, "test-model")
            )
            engine = plugin.SingleTaskCompressor(config)
            engine.update_model(
                "test-model",
                131072,
                api_key="test-key",
                provider="custom",
                api_mode="chat_completions",
            )
            engine.bind_session_state(None, "stream-test")
            engine.on_session_start("stream-test", hermes_home=str(tmp_path))
            history = [{"role": "user", "content": "Build a complete scene."}]
            for i in range(24):
                history.extend([
                    {"role": "assistant", "content": f"Inspect {i}."},
                    {"role": "user", "content": "Observed scene facts. " * 240},
                ])
            history.append({"role": "assistant", "content": "Last observed state."})
            compressed = engine.compress(history, current_tokens=120000)
    finally:
        server.shutdown()
        server.server_close()
        worker.join(timeout=2)

    assert requests and all(r.get("stream") is True for r in requests)
    assert len(compressed) < len(history)
    assert compressed[0]["content"] == history[0]["content"]
    results = [json.loads(p.read_text()) for p in (tmp_path / "compression").glob("*/result.json")]
    assert results and all(r["metadata"]["status"] == "complete" for r in results)
    physical = [
        json.loads(p.read_text())[0] for p in (tmp_path / "compression").glob("*/*-attempt-*.json")
    ]
    assert physical and all(r["metadata"]["status"] == "response" for r in physical)
    assert all(r["metadata"]["raw_request"]["stream"] is True for r in physical)
    assert all(r["metadata"]["raw_response"] for r in physical)
