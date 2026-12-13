import io
import json
import os
import secrets
import sqlite3
from contextlib import closing

from flask import Flask, abort, jsonify, render_template, request, send_file
from werkzeug.exceptions import HTTPException

import generator
from analyzer import MAX_CHARS, InputError, analyze
from pdf_export import build_pdf

BASE = os.path.dirname(os.path.abspath(__file__))


app = Flask(
    __name__,
    template_folder=os.path.join(BASE, "templates"),
    static_folder=os.path.join(BASE, "static")
)
app.config["MAX_CONTENT_LENGTH"] = 256 * 1024
app.config["DATABASE"] = os.environ.get("BRIEFREADY_DB", os.path.join(BASE, "briefready.db"))


def db():
    con = sqlite3.connect(app.config["DATABASE"])
    con.execute("CREATE TABLE IF NOT EXISTS briefs (id TEXT PRIMARY KEY, data TEXT NOT NULL, updated TEXT DEFAULT CURRENT_TIMESTAMP)")
    return closing(con)


def payload():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise InputError("Invalid request. Please reload the page and try again.")
    return data


def clean_brief(data):
    """Accept only well-formed brief data from the browser."""
    sections = data.get("sections")
    tasks = data.get("checklist", [])
    if not isinstance(sections, list) or not sections or len(sections) > 12 or not isinstance(tasks, list) or len(tasks) > 200:
        raise InputError("The brief data is invalid.")
    try:
        return {
            "sections": [{"key": str(s["key"])[:40], "title": str(s["title"])[:100], "content": str(s["content"])[:20000]} for s in sections],
            "checklist": [{"task": str(t["task"])[:300], "status": str(t["status"])[:20]} for t in tasks],
        }
    except (KeyError, TypeError):
        raise InputError("The brief data is invalid.")


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/create")
def create():
    return render_template("create.html", max_chars=MAX_CHARS)


@app.get("/results")
def results():
    return render_template("results.html")


@app.post("/api/analyze")
def api_analyze():
    # The text is processed in memory and never stored or logged.
    return jsonify(analyze(payload().get("text")))


@app.post("/api/brief")
def api_brief():
    a = analyze(payload().get("text"))
    return jsonify(analysis=a, sections=generator.brief(a), checklist=generator.checklist(a), questions=generator.questions(a))


@app.post("/api/briefs")
def save_brief():
    data = clean_brief(payload())
    brief_id = secrets.token_urlsafe(16)
    with db() as con, con:
        con.execute("INSERT INTO briefs (id, data) VALUES (?, ?)", (brief_id, json.dumps(data)))
    return jsonify(id=brief_id), 201


@app.put("/api/briefs/<brief_id>")
def update_brief(brief_id):
    data = clean_brief(payload())
    with db() as con, con:
        cur = con.execute("UPDATE briefs SET data = ?, updated = CURRENT_TIMESTAMP WHERE id = ?", (json.dumps(data), brief_id))
    if not cur.rowcount:
        abort(404)
    return jsonify(id=brief_id)


@app.get("/api/briefs/<brief_id>")
def get_brief(brief_id):
    with db() as con:
        row = con.execute("SELECT data FROM briefs WHERE id = ?", (brief_id,)).fetchone()
    if not row:
        abort(404)
    return jsonify(json.loads(row[0]))


@app.delete("/api/briefs/<brief_id>")
def delete_brief(brief_id):
    with db() as con, con:
        con.execute("DELETE FROM briefs WHERE id = ?", (brief_id,))
    return "", 204


@app.post("/api/export/pdf")
def export_pdf():
    data = clean_brief(payload())
    return send_file(io.BytesIO(build_pdf(data["sections"])), mimetype="application/pdf",
                     as_attachment=True, download_name="project-brief.pdf")


@app.errorhandler(InputError)
def input_error(e):
    return jsonify(error=str(e)), 400


@app.errorhandler(Exception)
def any_error(e):
    if isinstance(e, HTTPException):
        if request.path.startswith("/api/"):
            message = {404: "That saved brief was not found.", 413: "The request is too large."}.get(e.code, e.description)
            return jsonify(error=message), e.code
        return e
    app.logger.error("Processing error: %s", type(e).__name__)
    return jsonify(error="Something went wrong while processing. Please try again."), 500


if __name__ == "__main__":
    app.run(port=int(os.environ.get("PORT", 5000)))
