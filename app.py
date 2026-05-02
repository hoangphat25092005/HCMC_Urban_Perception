import os
import shutil
import uuid
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, redirect, render_template, request, url_for
from supabase import Client, create_client

load_dotenv()

SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "")
if not SUPABASE_URL or not SUPABASE_KEY:
    raise RuntimeError(
        "SUPABASE_URL and SUPABASE_KEY must be set. "
    )

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

CITY = "HoChiMinhCity"
CONTINENT = "Asia"

# (key, label, question)
CRITERIA = [
    ("safe",       "Safety",     "Which place looks safer?"),
    ("lively",     "Lively",     "Which place looks more lively?"),
    ("depressing", "Depressing", "Which place looks more depressing?"),
    ("wealthy",    "Wealthy",    "Which place looks wealthier?"),
    ("boring",     "Boring",     "Which place looks more boring?"),
    ("happy",      "Happy",      "Which place looks happier?"),
]

ICONS = {
    "safe": "🛡️", "lively": "🎉", "depressing": "😔",
    "wealthy": "💰", "boring": "😴", "happy": "😊",
}

ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".webp"}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 40 * 1024 * 1024  # 40 MB

UPLOAD_DIR = Path(__file__).parent / "static" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def allowed(filename: str) -> bool:
    return Path(filename).suffix.lower() in ALLOWED_EXT


def record_vote(criterion: str, left: str, right: str, winner: str):
    supabase.table("votes").insert({
        "criterion": criterion,
        "left_img":  left,
        "right_img": right,
        "winner":    winner,
        "city":      CITY,
        "continent": CONTINENT,
    }).execute()


def vote_counts() -> dict[str, int]:
    counts = {k: 0 for k, _, _ in CRITERIA}
    for key in counts:
        resp = (
            supabase.table("votes")
            .select("id", count="exact")
            .eq("criterion", key)
            .execute()
        )
        counts[key] = resp.count or 0
    return counts


def vote_details() -> dict[str, list]:
    details = {}
    for key, _, _ in CRITERIA:
        resp = (
            supabase.table("votes")
            .select("left_img, right_img, winner")
            .eq("criterion", key)
            .order("created_at", desc=True)
            .limit(10)
            .execute()
        )
        details[key] = resp.data or []
    return details


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    counts = vote_counts()
    return render_template("index.html", criteria=CRITERIA, icons=ICONS, counts=counts)


@app.route("/upload", methods=["POST"])
def upload():
    file_a = request.files.get("image_a")
    file_b = request.files.get("image_b")

    errors = []
    if not file_a or not file_a.filename:
        errors.append("Please select Image A.")
    elif not allowed(file_a.filename):
        errors.append("Image A must be JPG, PNG, or WebP.")

    if not file_b or not file_b.filename:
        errors.append("Please select Image B.")
    elif not allowed(file_b.filename):
        errors.append("Image B must be JPG, PNG, or WebP.")

    if errors:
        counts = vote_counts()
        return render_template("index.html", criteria=CRITERIA, icons=ICONS,
                               counts=counts, errors=errors)

    session_id = uuid.uuid4().hex
    session_dir = UPLOAD_DIR / session_id
    session_dir.mkdir()

    ext_a = Path(file_a.filename).suffix.lower()
    ext_b = Path(file_b.filename).suffix.lower()
    file_a.save(session_dir / f"a{ext_a}")
    file_b.save(session_dir / f"b{ext_b}")

    return redirect(url_for("vote_session", session_id=session_id))


@app.route("/vote/<session_id>")
def vote_session(session_id: str):
    if not session_id.isalnum() or len(session_id) != 32:
        return redirect(url_for("index"))

    session_dir = UPLOAD_DIR / session_id
    if not session_dir.exists():
        return redirect(url_for("index"))

    files = list(session_dir.iterdir())
    img_a = next((f for f in files if f.stem == "a"), None)
    img_b = next((f for f in files if f.stem == "b"), None)
    if not img_a or not img_b:
        return redirect(url_for("index"))

    return render_template(
        "vote_session.html",
        session_id=session_id,
        img_a=f"uploads/{session_id}/{img_a.name}",
        img_b=f"uploads/{session_id}/{img_b.name}",
        criteria=CRITERIA,
        icons=ICONS,
    )


@app.route("/submit_session", methods=["POST"])
def submit_session():
    session_id = request.form.get("session_id", "")
    if not session_id.isalnum() or len(session_id) != 32:
        return redirect(url_for("index"))

    img_a = request.form.get("img_a", "")
    img_b = request.form.get("img_b", "")

    votes_recorded = 0
    for key, _, _ in CRITERIA:
        choice = request.form.get(f"vote_{key}")
        if choice == "a":
            record_vote(key, img_a, img_b, img_a)
            votes_recorded += 1
        elif choice == "b":
            record_vote(key, img_a, img_b, img_b)
            votes_recorded += 1

    session_dir = UPLOAD_DIR / session_id
    if session_dir.exists():
        shutil.rmtree(session_dir)

    return redirect(url_for("done", votes=votes_recorded))


@app.route("/done")
def done():
    votes = request.args.get("votes", 0, type=int)
    counts = vote_counts()
    total = sum(counts.values())
    return render_template("done.html", votes=votes, criteria=CRITERIA,
                           icons=ICONS, counts=counts, total=total)


@app.route("/stats")
def stats():
    counts = vote_counts()
    details = vote_details()
    return render_template("stats.html", criteria=CRITERIA, icons=ICONS,
                           counts=counts, details=details)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=5001)
    args = parser.parse_args()

    print(f"Running at http://{args.host}:{args.port}")
    app.run(host=args.host, port=args.port, debug=False)
