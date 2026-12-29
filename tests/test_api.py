import io
import json
import tempfile
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch

from werewolf_arena.cli import main
from werewolf_arena.evaluation.judge import DIMENSIONS, validate
from werewolf_arena.players.agent import parse_decision
from werewolf_arena.players.human import DemoPlayer
from werewolf_arena.providers.openai_compatible import Client


class Endpoint(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        payload = json.loads(body["messages"][1]["content"])
        self.server.requests.append((body["model"], payload))
        if "events" in payload:
            reply = {
                "seats": [
                    {
                        "seat": r["seat"],
                        "scores": dict.fromkeys(DIMENSIONS, 75),
                        "attempts": [],
                        "evidence": [1],
                        "assessment": "Example",
                    }
                    for r in payload["roles"]
                ]
            }
            if self.server.fail:
                reply = {}
        elif len(self.server.requests) == 1:
            reply = {"action": "999"}
        else:
            reply = asdict(DemoPlayer().decide(payload))
        response = json.dumps(
            {
                "choices": [{"message": {"content": json.dumps(reply)}}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 2, "total_tokens": 12},
            }
        ).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        self.wfile.write(response)


class ApiTest(unittest.TestCase):
    def test_invalid(self):
        for a in ("99", True, 1, None, "1.0"):
            with self.assertRaises(ValueError):
                parse_decision({"action": a, "speech": "", "summary": "x"}, ["1"])
        with self.assertRaises(ValueError):
            parse_decision({"action": "1", "speech": "leak", "summary": "x"}, ["1"])
        with self.assertRaises(ValueError):
            Client("test", "http://example.org", "")
        with self.assertRaises(ValueError):
            validate(
                {
                    "seats": [
                        {
                            "seat": 1,
                            "scores": dict.fromkeys(DIMENSIONS, 75),
                            "attempts": [],
                            "evidence": [999],
                            "assessment": "x",
                        }
                    ]
                },
                [{"id": 1}],
                1,
            )

    @patch("werewolf_arena.providers.openai_compatible.time.sleep", return_value=None)
    def test_round_trip(self, _):
        with (
            tempfile.TemporaryDirectory() as temp,
            HTTPServer(("127.0.0.1", 0), Endpoint) as server,
        ):
            server.requests = []
            server.fail = True
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            root = Path(temp)
            config = root / "example.toml"
            config.write_text(f"""models=["mock:alpha","mock:beta"]
judge="mock:review"
[providers.mock]
base_url="http://127.0.0.1:{server.server_port}/v1"
key_env=""
""")
            args = ["--config", str(config), "--out", temp, "--quiet", "--seed", "42"]
            try:
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                    self.assertEqual(main(args), 3)
                    path = next(root.glob("*/game-*.json"))
                    original = json.loads(path.read_text())
                    self.assertEqual(original["judge"]["status"], "pending")
                    self.assertEqual(
                        original["seats"][server.requests[0][1]["seat"] - 1]["calls"][0]["status"],
                        "invalid",
                    )
                    server.fail = False
                    self.assertEqual(main(args + ["--rejudge", str(path)]), 0)
                review = server.requests[-1][1]
                self.assertNotIn("mock:", str(review))
                self.assertEqual(review["events"], original["events"])
                self.assertEqual({m for m, v in server.requests}, {"alpha", "beta", "review"})
                for m, v in server.requests:
                    if m != "review" and v["side"] == "good":
                        self.assertNotIn("pack_chat", str(v))
                        self.assertFalse(v["pack"])
                reports = [json.loads(p.read_text()) for p in root.glob("*/leaderboard.json")]
                self.assertEqual(
                    max(
                        sum(r["judged"] for r in b["rows"] if r["group"] == "model")
                        for b in reports
                    ),
                    6,
                )
                self.assertEqual(json.loads(path.read_text()), original)
            finally:
                server.shutdown()
                thread.join()

    def test_mixed(self):
        output = io.StringIO()
        with (
            tempfile.TemporaryDirectory() as temp,
            redirect_stdout(output),
            patch("builtins.input", return_value="pass"),
        ):
            self.assertEqual(
                main(["--mode", "mixed", "--offline", "--seed", "42", "--out", temp]), 0
            )
            self.assertNotIn("Offline default", output.getvalue())
            r = json.loads(next(Path(temp).glob("*/game-*.json")).read_text())
            self.assertIn("Offline default", str(r))
            self.assertEqual(r["seats"][0]["model"], "human")
