import base64
import gzip
import json
import os
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def rle_compress(text: str) -> str:
    if not text:
        return ""
    result = []
    count = 1
    for i in range(1, len(text)):
        if text[i] == text[i - 1]:
            count += 1
        else:
            result.append(f"{count}#{text[i - 1]}")
            count = 1
    result.append(f"{count}#{text[-1]}")
    return "|".join(result)


def rle_decompress(encoded: str) -> str:
    if not encoded:
        return ""
    parts = encoded.split("|")
    decoded = []
    for part in parts:
        count_str, char = part.split("#", 1)
        decoded.append(char * int(count_str))
    return "".join(decoded)


def compress_data(text: str, algorithm: str) -> dict:
    raw_bytes = text.encode("utf-8")
    original_size = len(raw_bytes)

    if algorithm == "rle":
        compressed_str = rle_compress(text)
        compressed_bytes = compressed_str.encode("utf-8")
        output_text = compressed_str
    elif algorithm == "zlib":
        compressed_bytes = zlib.compress(raw_bytes, level=6)
        output_text = base64.b64encode(compressed_bytes).decode("ascii")
    elif algorithm == "gzip":
        compressed_bytes = gzip.compress(raw_bytes, compresslevel=6)
        output_text = base64.b64encode(compressed_bytes).decode("ascii")
    else:
        raise ValueError("Algoritma tidak didukung. Gunakan: rle, zlib, atau gzip.")

    compressed_size = len(compressed_bytes)
    ratio = ((original_size - compressed_size) / original_size * 100) if original_size > 0 else 0.0

    return {
        "ok": True,
        "algorithm": algorithm,
        "output": output_text,
        "original_bytes": original_size,
        "compressed_bytes": compressed_size,
        "saved_percent": round(ratio, 2),
    }


def decompress_data(encoded_text: str, algorithm: str) -> dict:
    if algorithm == "rle":
        restored_text = rle_decompress(encoded_text)
    elif algorithm == "zlib":
        raw_compressed = base64.b64decode(encoded_text.encode("ascii"))
        restored_text = zlib.decompress(raw_compressed).decode("utf-8")
    elif algorithm == "gzip":
        raw_compressed = base64.b64decode(encoded_text.encode("ascii"))
        restored_text = gzip.decompress(raw_compressed).decode("utf-8")
    else:
        raise ValueError("Algoritma tidak didukung. Gunakan: rle, zlib, atau gzip.")

    return {
        "ok": True,
        "algorithm": algorithm,
        "output": restored_text,
        "restored_bytes": len(restored_text.encode("utf-8")),
    }


class CompressionHandler(BaseHTTPRequestHandler):
    def _send_json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, filename: str, content_type: str) -> None:
        filepath = os.path.join(BASE_DIR, filename)
        if not os.path.exists(filepath):
            self.send_error(404, "File not found")
            return
        with open(filepath, "rb") as f:
            content = f.read()
        self.send_response(200)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self) -> None:
        clean_path = self.path.split("?", 1)[0]
        if clean_path in ("/", "/tugasistemberkas.html", "/index.html"):
            self._send_file("tugasistemberkas.html", "text/html")
        elif clean_path in ("/tugasistemberkas.css", "/style.css"):
            self._send_file("tugasistemberkas.css", "text/css")
        elif clean_path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
        else:
            self.send_error(404, "Not Found")

    def do_POST(self) -> None:
        clean_path = self.path.split("?", 1)[0]
        length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(length)
        try:
            data = json.loads(raw_body.decode("utf-8"))
            text = data.get("text", "")
            algorithm = data.get("algorithm", "zlib").lower()

            if clean_path == "/api/compress":
                result = compress_data(text, algorithm)
                self._send_json(result)
            elif clean_path == "/api/decompress":
                result = decompress_data(text, algorithm)
                self._send_json(result)
            else:
                self._send_json({"ok": False, "error": "Endpoint tidak ditemukan"}, 404)
        except Exception as exc:
            self._send_json({"ok": False, "error": str(exc)}, 400)


if __name__ == "__main__":
    host, port = "127.0.0.1", 8000
    server = ThreadingHTTPServer((host, port), CompressionHandler)
    print(f"Data Compression Tools berjalan di http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer dihentikan.")
        server.server_close()