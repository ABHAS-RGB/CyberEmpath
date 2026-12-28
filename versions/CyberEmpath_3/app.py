import hmac
import re

from flask import Flask, Response, render_template, request

from scoring import (
    DATASET_TYPES, DOMAINS, ITEM_COLUMNS, MAX_FILE_BYTES, SCENARIOS,
    analyse, demo_csv, make_csv, sha256,
)


app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_BYTES + 64 * 1024


def uploaded_csv():
    upload = request.files.get("dataset")
    if not upload or not upload.filename.lower().endswith(".csv"):
        raise ValueError("Choose a .csv file.")
    raw = upload.stream.read(MAX_FILE_BYTES + 1)
    if len(raw) > MAX_FILE_BYTES:
        raise ValueError("Choose a CSV file of 2 MB or less.")
    return raw, upload.filename.replace("\\", "/").rsplit("/", 1)[-1]


def dashboard(data=None, error=None, verification=None):
    return render_template(
        "dashboard.html", data=data, error=error, verification=verification,
        scenarios=SCENARIOS, domains=DOMAINS, dataset_types=DATASET_TYPES,
    )


@app.after_request
def prevent_caching(response):
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/")
def home():
    return render_template("home.html", scenarios=SCENARIOS)


@app.get("/researcher")
def index():
    return dashboard(analyse(demo_csv(), "cyberempath-demo.csv", DATASET_TYPES[0]))


@app.post("/import")
def import_dataset():
    try:
        dataset_type = request.form.get("dataset_type")
        if dataset_type not in DATASET_TYPES:
            raise ValueError("Choose a dataset type before importing.")
        raw, filename = uploaded_csv()
        return dashboard(analyse(raw, filename, dataset_type))
    except ValueError as error:
        return dashboard(error=str(error)), 400


@app.post("/verify")
def verify_dataset():
    try:
        reference = request.form.get("reference", "").strip().lower()
        if not re.fullmatch(r"[a-f0-9]{64}", reference):
            raise ValueError("Enter a 64-character SHA-256 hash.")
        raw, filename = uploaded_csv()
        digest = sha256(raw)
        return dashboard(verification={
            "matched": hmac.compare_digest(digest, reference),
            "digest": digest, "filename": filename,
        })
    except ValueError as error:
        return dashboard(error=str(error)), 400


@app.errorhandler(413)
def file_too_large(_error):
    return dashboard(error="Choose a CSV file of 2 MB or less."), 413


@app.get("/download/template")
def download_template():
    return csv_attachment(make_csv([ITEM_COLUMNS]), "cyberempath-template.csv")


@app.get("/download/demo")
def download_demo():
    return csv_attachment(demo_csv(), "cyberempath-demo.csv")


def csv_attachment(content, filename):
    return Response(content, mimetype="text/csv", headers={
        "Content-Disposition": f'attachment; filename="{filename}"',
    })


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8501)
