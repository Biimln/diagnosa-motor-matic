"""Server web (hanya pustaka standar Python). Jalankan dari folder proyek: python -m app.web"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from engine.inference_engine import diagnose, load_knowledge_base, result_to_dict

HOST, PORT = "127.0.0.1", 8000
PAGE = (Path(__file__).resolve().parent / "index.html").read_bytes()
KB = load_knowledge_base()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            self._send(200, PAGE, "text/html; charset=utf-8")
        elif self.path == "/api/knowledge":  # data untuk membangun form gejala
            self._send_json(200, {
                "symptoms": list(KB.symptoms.values()),
                "levels": list(KB.levels),
                "references": list(KB.references),
                "disclaimer": KB.disclaimer,
            })
        else:
            self._send_json(404, {"error": "Halaman tidak ditemukan."})

    def do_POST(self):
        if self.path != "/api/diagnose":
            return self._send_json(404, {"error": "Halaman tidak ditemukan."})
        try:
            length = int(self.headers.get("Content-Length", 0))
            answers = json.loads(self.rfile.read(length) or b"{}")
            result = diagnose(KB, answers)
        except json.JSONDecodeError:
            return self._send_json(400, {"error": "Data yang dikirim bukan JSON yang valid."})
        except ValueError as error:  # termasuk InvalidInputError
            return self._send_json(400, {"error": str(error)})
        self._send_json(200, result_to_dict(result))

    def _send_json(self, status, data):
        self._send(status, json.dumps(data).encode("utf-8"), "application/json; charset=utf-8")

    def _send(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass  # matikan log per-request agar terminal bersih


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Buka http://{HOST}:{PORT} di browser. Tekan Ctrl+C untuk berhenti.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer dihentikan.")
