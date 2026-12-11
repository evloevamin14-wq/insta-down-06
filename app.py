from flask import Flask, render_template, request, jsonify, send_file
from urllib.parse import urlparse
from pathlib import Path
import yt_dlp, uuid, os, time, threading

app = Flask(__name__)
DOWNLOAD_DIR = Path("downloads")
DOWNLOAD_DIR.mkdir(exist_ok=True)
MAX_AGE = 30 * 60
MAX_SIZE = 200 * 1024 * 1024
jobs = {}
lock = threading.Lock()

def valid_instagram_url(raw):
    try:
        p = urlparse(raw.strip())
        host = (p.hostname or "").lower()
        return p.scheme == "https" and host in {"instagram.com", "www.instagram.com"} and p.path.startswith(("/reel/", "/p/", "/tv/"))
    except Exception:
        return False

def cleanup():
    now = time.time()
    for f in DOWNLOAD_DIR.iterdir():
        try:
            if f.is_file() and now - f.stat().st_mtime > MAX_AGE:
                f.unlink()
        except OSError:
            pass

@app.get("/")
def index():
    return render_template("index.html")

@app.post("/api/download")
def download():
    cleanup()
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    if not valid_instagram_url(url):
        return jsonify(error="Вставь корректную HTTPS-ссылку на публичный Reel или публикацию Instagram."), 400

    job_id = uuid.uuid4().hex
    outtmpl = str(DOWNLOAD_DIR / (job_id + ".%(ext)s"))
    try:
        opts = {
            "outtmpl": outtmpl,
            "format": "best[ext=mp4]/best",
            "merge_output_format": "mp4",
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "socket_timeout": 20,
            "max_filesize": MAX_SIZE,
            "restrictfilenames": True,
        }
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
            final = Path(filename)
            if not final.exists():
                candidates = list(DOWNLOAD_DIR.glob(job_id + ".*"))
                if not candidates:
                    raise RuntimeError("Instagram не вернул файл.")
                final = candidates[0]
            if final.stat().st_size > MAX_SIZE:
                final.unlink(missing_ok=True)
                raise RuntimeError("Файл больше допустимого лимита 200 МБ.")
            with lock:
                jobs[job_id] = {"path": str(final), "title": info.get("title") or "instagram-video"}
        return jsonify(download_url=f"/file/{job_id}", title=info.get("title") or "Видео готово")
    except Exception as e:
        return jsonify(error="Не удалось скачать. Возможно, публикация закрытая, Instagram требует вход или временно ограничил доступ. " + str(e)[:240]), 422

@app.get("/file/<job_id>")
def get_file(job_id):
    with lock:
        item = jobs.get(job_id)
    if not item:
        return "Файл не найден или срок хранения истёк.", 404
    path = Path(item["path"])
    if not path.exists():
        return "Файл уже удалён.", 404
    return send_file(path, as_attachment=True, download_name="instagram-video" + path.suffix)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
