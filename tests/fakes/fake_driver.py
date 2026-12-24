#!/usr/bin/env python3
from __future__ import annotations

import argparse
import ast
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["run"])
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--blender")
    parser.add_argument("--width")
    parser.add_argument("--height")
    parser.add_argument("--host", required=True)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--environment-id", required=True)
    parser.add_argument("--state-dir")
    parser.add_argument("--render-policy")
    parser.add_argument("--code-error-recovery")
    parser.add_argument("--command-timeout-seconds")
    parser.add_argument("--owner-fd", type=int)
    parser.add_argument("--no-desktop-input", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = arguments()
    args.workspace.mkdir(parents=True, exist_ok=True)
    (args.workspace / "trace").mkdir(parents=True, exist_ok=True)
    state = {"value": "running", "loaded_document": None}

    def record_lifecycle(event: str, **fields: object) -> None:
        with (args.workspace / "trace/fake-environments.jsonl").open(
            "a", encoding="utf-8"
        ) as stream:
            stream.write(
                json.dumps({"event": event, "environment_id": args.environment_id, **fields}) + "\n"
            )

    record_lifecycle("start")
    base_url = f"http://{args.host}:{args.port}"
    connection = {
        "schema": "blender-driver-connection/v2",
        "service_url": base_url,
    }

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def _reply(self, document: dict[str, object], status: int = 200) -> None:
            payload = json.dumps(document).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self) -> None:
            if self.path == "/health":
                self._reply(
                    {
                        "status": "ok",
                        "environment_id": args.environment_id,
                        "state": state["value"],
                        "failure": None,
                    }
                )
                return
            if self.path == "/scene":
                with (args.workspace / "trace/fake-events.txt").open(
                    "a", encoding="utf-8"
                ) as stream:
                    stream.write("submission\n")
                record_lifecycle("capture", loaded_document=state["loaded_document"])
                self._reply({
                    "scene_revision": 1,
                    "object_count": 1,
                    "loaded_document": state["loaded_document"],
                })
                return
            self._reply({"error": "not found"}, 404)

        def do_POST(self) -> None:
            if self.path == "/execute":
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                tree = ast.parse(body["code"])
                for node in ast.walk(tree):
                    if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
                        continue
                    action = node.func.attr
                    if action not in {"save_as_mainfile", "open_mainfile"}:
                        continue
                    keyword = next(item for item in node.keywords if item.arg == "filepath")
                    document = Path(ast.literal_eval(keyword.value))
                    if action == "save_as_mainfile":
                        document.parent.mkdir(parents=True, exist_ok=True)
                        document.write_text(
                            json.dumps({"producer_environment_id": args.environment_id}),
                            encoding="utf-8",
                        )
                        record_lifecycle("save", document=str(document))
                    else:
                        if not document.is_file():
                            self._reply({"executed": False, "error": "missing document"})
                            return
                        state["loaded_document"] = str(document)
                        record_lifecycle("load", document=str(document))
                self._reply({"executed": True})
                return
            if self.path == "/stop":
                record_lifecycle("stop")
                with (args.workspace / "trace/fake-events.txt").open(
                    "a", encoding="utf-8"
                ) as stream:
                    stream.write("stop\n")
                state["value"] = "stopping"
                self._reply({"state": "stopping"})
                threading.Thread(target=server.shutdown, daemon=True).start()
                return
            self._reply({"error": "not found"}, 404)

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    connection_path = args.workspace / "trace/connection.json"
    connection_path.write_text(json.dumps(connection, indent=2) + "\n", encoding="utf-8")
    server.serve_forever()
    server.server_close()


if __name__ == "__main__":
    main()
