import os
import sqlite3
import uuid
from functools import wraps

from flask import Flask, request, jsonify, send_file, render_template, session, redirect, url_for
from werkzeug.security import generate_password_hash, check_password_hash
import yt_dlp

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-change-in-production")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOWNLOAD_DIR = os.path.join(BASE_DIR, "downloads")
DB_PATH = os.path.join(BASE_DIR, "users.db")
os.makedirs(DOWNLOAD_DIR, exist_ok=True)


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )"""
    )
    conn.commit()
    conn.close()


init_db()


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


# ---------- Auth routes ----------

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "GET":
        return render_template("signup.html")

    name = (request.form.get("name") or "").strip()
    email = (request.form.get("email") or "").strip().lower()
    password = request.form.get("password") or ""

    if not name or not email or len(password) < 6:
        return render_template("signup.html", error="Naam, email theek se bharein aur password kam se kam 6 characters ka rakhein.")

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (name, email, generate_password_hash(password)),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return render_template("signup.html", error="Ye email pehle se registered hai.")

    user = conn.execute("SELECT id, name FROM users WHERE email=?", (email,)).fetchone()
    conn.close()

    session["user_id"] = user[0]
    session["user_name"] = user[1]
    return redirect(url_for("index"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    email = (request.form.get("email") or "").strip().lower()
    password = request.form.get("password") or ""

    conn = sqlite3.connect(DB_PATH)
    user = conn.execute("SELECT id, name, password_hash FROM users WHERE email=?", (email,)).fetchone()
    conn.close()

    if not user or not check_password_hash(user[2], password):
        return render_template("login.html", error="Email ya password galat hai.")

    session["user_id"] = user[0]
    session["user_name"] = user[1]
    return redirect(url_for("index"))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------- Main app routes ----------

@app.route("/")
@login_required
def index():
    return render_template("index.html", user_name=session.get("user_name", ""))


@app.route("/api/info", methods=["POST"])
@login_required
def info():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    if not url:
        return jsonify({"error": "Pehle YouTube link daalein."}), 400

    try:
        ydl_opts = {"quiet": True, "skip_download": True, "noplaylist": True}
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            video_info = ydl.extract_info(url, download=False)

        resolutions = sorted(
            {
                f["height"]
                for f in video_info.get("formats", [])
                if f.get("height") and f.get("vcodec") not in (None, "none")
            },
            reverse=True,
        )

        return jsonify(
            {
                "title": video_info.get("title"),
                "duration": video_info.get("duration"),
                "thumbnail": video_info.get("thumbnail"),
                "resolutions": resolutions,
            }
        )
    except Exception as e:
        return jsonify({"error": f"Video load nahi ho saka: {str(e)}"}), 500


@app.route("/api/clip", methods=["POST"])
@login_required
def clip():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    try:
        start = float(data.get("start", 0))
        end = float(data.get("end", 0))
    except (TypeError, ValueError):
        return jsonify({"error": "Duration values galat hain."}), 400
    resolution = data.get("resolution")

    if not url or end <= start:
        return jsonify({"error": "Valid clip range select karein."}), 400
    if end - start > 60 * 20:
        return jsonify({"error": "Ek clip max 20 minute ki ho sakti hai."}), 400

    clip_id = uuid.uuid4().hex[:10]
    out_template = os.path.join(DOWNLOAD_DIR, f"{clip_id}.%(ext)s")

    if resolution:
        fmt = f"bestvideo[height<={resolution}]+bestaudio/best[height<={resolution}]"
    else:
        fmt = "bestvideo+bestaudio/best"

    ydl_opts = {
        "format": fmt,
        "outtmpl": out_template,
        "download_ranges": yt_dlp.utils.download_range_func(None, [(start, end)]),
        "force_keyframes_at_cuts": True,
        "merge_output_format": "mp4",
        "quiet": True,
        "noplaylist": True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
    except Exception as e:
        return jsonify({"error": f"Clip banane mein masla hua: {str(e)}"}), 500

    for fname in os.listdir(DOWNLOAD_DIR):
        if fname.startswith(clip_id):
            return jsonify({"file": fname})

    return jsonify({"error": "Clip file nahi mili, dobara try karein."}), 500


@app.route("/download/<path:filename>")
@login_required
def download_file(filename):
    safe_path = os.path.join(DOWNLOAD_DIR, filename)
    if not os.path.abspath(safe_path).startswith(os.path.abspath(DOWNLOAD_DIR)):
        return "Invalid file", 400
    if not os.path.exists(safe_path):
        return "File nahi mili", 404
    return send_file(safe_path, as_attachment=True)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
