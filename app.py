import json
import os
import re
import shutil
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import BoundedSemaphore
from urllib.parse import parse_qs, urlsplit


PAGE = Path(__file__).with_name("index.html")
HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8765"))
PUBLIC_HOST = os.environ.get("RENDER_EXTERNAL_HOSTNAME")
CONVERSIONS = BoundedSemaphore(2)
FORMATS = {"mp4": "video/mp4", "mp3": "audio/mpeg"}


def video_id(link):
    parts = urlsplit(link.strip())
    if parts.scheme not in ("http", "https"):
        return None
    path = parts.path.strip("/").split("/")
    if parts.hostname == "youtu.be" and len(path) == 1:
        candidate = path[0]
    elif parts.hostname in ("youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"):
        if path == ["watch"]:
            candidate = parse_qs(parts.query).get("v", [""])[0]
        elif len(path) == 2 and path[0] in ("shorts", "live", "embed"):
            candidate = path[1]
        else:
            return None
    else:
        return None
    return candidate if re.fullmatch(r"[A-Za-z0-9_-]{11}", candidate) else None


class Site(BaseHTTPRequestHandler):
    def send_headers(self, status, mime, size, filename=None):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(size))
        self.send_header("Cache-Control", "no-store")
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()

    def message(self, status, message):
        body = json.dumps({"error": message}, ensure_ascii=False).encode("utf-8")
        self.send_headers(status, "application/json; charset=utf-8", len(body))
        self.wfile.write(body)

    def do_GET(self):
        if self.path != "/":
            self.send_error(404)
            return
        body = PAGE.read_bytes()
        self.send_headers(200, "text/html; charset=utf-8", len(body))
        self.wfile.write(body)

    def do_HEAD(self):
        if self.path != "/":
            self.send_error(404)
            return
        self.send_headers(200, "text/html; charset=utf-8", PAGE.stat().st_size)

    def do_POST(self):
        if self.path != "/convert":
            self.send_error(404)
            return
        allowed_hosts = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
        if PUBLIC_HOST:
            allowed_hosts.add(PUBLIC_HOST)
        if self.headers.get("Host") not in allowed_hosts:
            self.send_error(403)
            return
        if self.headers.get_content_type() != "application/json":
            self.message(415, "Envie o link pelo formulário.")
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 8192:
                raise ValueError
            data = json.loads(self.rfile.read(size))
            identifier = video_id(data["url"])
            extension = data["format"]
            if not identifier or extension not in FORMATS:
                raise ValueError
        except (ValueError, TypeError, KeyError, AttributeError):
            self.message(400, "Cole um link de vídeo do YouTube e escolha MP4 ou MP3.")
            return

        if not CONVERSIONS.acquire(blocking=False):
            self.message(503, "O conversor está ocupado. Tente novamente em alguns instantes.")
            return
        try:
            self.convert(identifier, extension)
        finally:
            CONVERSIONS.release()

    def convert(self, identifier, extension):
        video_filter = "!is_live & duration <= 900" if PUBLIC_HOST else "!is_live"
        with TemporaryDirectory(prefix="youtube-conversor-") as directory:
            target = Path(directory)
            command = [
                sys.executable, "-m", "yt_dlp", "--ignore-config", "--no-playlist",
                "--no-progress", "--no-colors", "--socket-timeout", "20",
                "--js-runtimes", "node", "--match-filter", video_filter,
                "--preset-alias", extension, "-o", str(target / "video.%(ext)s"),
            ]
            if PUBLIC_HOST:
                command.extend(["--max-filesize", "150M"])
            command.extend(["--", f"https://www.youtube.com/watch?v={identifier}"])
            try:
                job = subprocess.run(command, capture_output=True, timeout=600)
            except subprocess.TimeoutExpired:
                self.message(504, "A conversão demorou demais. Tente um vídeo mais curto.")
                return
            output = target / f"video.{extension}"
            if job.returncode or not output.is_file():
                details = job.stderr.decode("utf-8", errors="replace")
                self.log_error("%s", details.strip())
                normalized_details = details.lower().replace("’", "'")
                if "confirm you're not a bot" in normalized_details or "captcha" in normalized_details or "http error 429" in normalized_details:
                    message = "O YouTube bloqueou o acesso do servidor. Tente novamente mais tarde."
                    if PUBLIC_HOST:
                        message += " Você também pode usar a versão local disponível no GitHub."
                else:
                    message = "Não foi possível converter este vídeo. Verifique se ele está disponível e tente novamente."
                self.message(502, message)
                return
            with output.open("rb") as media:
                self.send_headers(200, FORMATS[extension], output.stat().st_size, f"{identifier}.{extension}")
                try:
                    shutil.copyfileobj(media, self.wfile)
                except (BrokenPipeError, ConnectionResetError):
                    pass


if __name__ == "__main__":
    with ThreadingHTTPServer((HOST, PORT), Site) as server:
        print(f"Abra http://{HOST}:{PORT}", flush=True)
        server.serve_forever()
