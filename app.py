import os
import shutil
import time
from datetime import datetime
from pathlib import Path

from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "odf-filestorage-test-key")

STORAGE_PATH = Path(os.environ.get("STORAGE_PATH", "./data"))


def get_storage_info():
    """Return disk usage stats for the mounted storage."""
    try:
        usage = shutil.disk_usage(STORAGE_PATH)
        return {
            "total": usage.total,
            "used": usage.used,
            "free": usage.free,
            "percent_used": round((usage.used / usage.total) * 100, 1) if usage.total else 0,
        }
    except OSError:
        return None


def human_size(nbytes):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(nbytes) < 1024:
            return f"{nbytes:.1f} {unit}"
        nbytes /= 1024
    return f"{nbytes:.1f} PB"


def list_files():
    """List all files in the storage directory with metadata."""
    files = []
    if not STORAGE_PATH.exists():
        return files
    for entry in sorted(STORAGE_PATH.iterdir()):
        if entry.is_file():
            stat = entry.stat()
            files.append({
                "name": entry.name,
                "size": stat.st_size,
                "size_human": human_size(stat.st_size),
                "modified": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            })
    return files


@app.route("/")
def index():
    files = list_files()
    storage = get_storage_info()
    return render_template("index.html", files=files, storage=storage, human_size=human_size)


@app.route("/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        flash("No file selected.", "error")
        return redirect(url_for("index"))

    uploaded = request.files["file"]
    if uploaded.filename == "":
        flash("No file selected.", "error")
        return redirect(url_for("index"))

    STORAGE_PATH.mkdir(parents=True, exist_ok=True)
    dest = STORAGE_PATH / uploaded.filename
    uploaded.save(dest)
    flash(f"Uploaded '{uploaded.filename}' successfully.", "success")
    return redirect(url_for("index"))


@app.route("/generate", methods=["POST"])
def generate():
    """Generate a test file of a given size (in KB) to exercise writes."""
    size_kb = int(request.form.get("size_kb", 64))
    filename = request.form.get("filename", f"testfile-{int(time.time())}.bin")

    STORAGE_PATH.mkdir(parents=True, exist_ok=True)
    dest = STORAGE_PATH / filename

    chunk = os.urandom(1024)
    with open(dest, "wb") as f:
        for _ in range(size_kb):
            f.write(chunk)

    flash(f"Generated '{filename}' ({size_kb} KB).", "success")
    return redirect(url_for("index"))


@app.route("/download/<filename>")
def download(filename):
    return send_from_directory(STORAGE_PATH, filename, as_attachment=True)


@app.route("/delete/<filename>", methods=["POST"])
def delete(filename):
    target = STORAGE_PATH / filename
    if target.exists() and target.is_file():
        target.unlink()
        flash(f"Deleted '{filename}'.", "success")
    else:
        flash(f"File '{filename}' not found.", "error")
    return redirect(url_for("index"))


@app.route("/health")
def health():
    storage_ok = STORAGE_PATH.exists() and os.access(STORAGE_PATH, os.W_OK)
    status = "healthy" if storage_ok else "degraded"
    return jsonify({"status": status, "storage_writable": storage_ok}), 200 if storage_ok else 503


if __name__ == "__main__":
    STORAGE_PATH.mkdir(parents=True, exist_ok=True)
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))
