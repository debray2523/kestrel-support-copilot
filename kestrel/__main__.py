"""Command line entry point.

  python -m kestrel chat              interactive chat in the terminal
  python -m kestrel ask "question"    one question, JSON out
  python -m kestrel serve --port 8080 tiny HTTP API: POST /chat {"message": "...", "urgent": false}

Add --offline to use the key-free stand-in model.
"""
import argparse
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .copilot import build


def show(r):
    print(f"\nKestrel> {r.text}")
    for c in r.citations:
        print(f"   source: {c['title']} [{c['id']}, updated {c['updated']}]")
    if r.handoff:
        print(f"   -> handed to a human. Summary: {r.handoff['summary']}")
    print(f"   ({r.status}, {r.latency_ms:.0f} ms, ₹{r.cost_inr:.4f})")


def serve(copilot, port):
    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            if self.path != "/chat":
                self.send_error(404); return
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            r = copilot.ask(str(body.get("message", ""))[:2000], urgent=bool(body.get("urgent")))
            out = json.dumps(r.to_dict(), ensure_ascii=False).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(out)
    print(f"Listening on http://127.0.0.1:{port}/chat")
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()


def main(argv=None):
    p = argparse.ArgumentParser(prog="kestrel")
    p.add_argument("command", choices=["chat", "ask", "serve"])
    p.add_argument("question", nargs="?")
    p.add_argument("--offline", action="store_true", help="use the key-free stand-in model")
    p.add_argument("--urgent", action="store_true", help="customer marked the chat urgent")
    p.add_argument("--port", type=int, default=8080)
    a = p.parse_args(argv)
    copilot, _ = build(offline=a.offline)
    if a.command == "ask":
        print(json.dumps(copilot.ask(a.question or "", urgent=a.urgent).to_dict(), ensure_ascii=False, indent=2))
    elif a.command == "serve":
        serve(copilot, a.port)
    else:
        print("Kestrel support copilot. Type a question, or 'quit'. Start a message with ! to mark it urgent.")
        for line in sys.stdin if not sys.stdin.isatty() else iter(lambda: input("\nYou> "), None):
            line = line.strip()
            if line.lower() in {"quit", "exit"}:
                break
            if line:
                urgent = line.startswith("!")
                show(copilot.ask(line.lstrip("!"), urgent=urgent))


if __name__ == "__main__":
    main()
