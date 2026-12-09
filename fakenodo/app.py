from hashlib import sha256
from itertools import count
from threading import Lock
from uuid import uuid4

from flask import Blueprint, Flask, jsonify, request

app = Flask(__name__)
depositions = Blueprint("depositions", __name__, url_prefix="/api/deposit/depositions")
records = {}
deposition_ids = count(1)
records_lock = Lock()


@app.get("/health")
def health():
    return jsonify(status="ok")


@depositions.post("")
def create_deposition():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or not isinstance(payload.get("metadata", {}), dict):
        return jsonify(message="Expected a JSON object with optional metadata of type object."), 400

    with records_lock:
        deposition_id = next(deposition_ids)
        record = {
            "id": deposition_id,
            "metadata": payload.get("metadata", {}),
            "submitted": False,
            "files": [],
            "conceptdoi": f"10.0000/fakenodo.concept.{uuid4().hex}",
        }
        records[deposition_id] = record
    return jsonify(record), 201


@depositions.get("")
def list_depositions():
    with records_lock:
        return jsonify(list(records.values()))


@depositions.route("/<int:deposition_id>", methods=["GET", "DELETE"])
def deposition_detail(deposition_id):
    with records_lock:
        record = records.get(deposition_id)
        if record is None:
            return jsonify(message="Deposition not found."), 404
        if request.method == "DELETE":
            if record["submitted"]:
                return jsonify(message="Cannot delete a published deposition."), 403
            del records[deposition_id]
            return "", 204
        return jsonify(record)


@depositions.put("/<int:deposition_id>")
def update_deposition_metadata(deposition_id):
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or not isinstance(payload.get("metadata"), dict):
        return jsonify(message="Expected a JSON object with metadata of type object."), 400

    with records_lock:
        record = records.get(deposition_id)
        if record is None:
            return jsonify(message="Deposition not found."), 404
        record["metadata"] = payload["metadata"]
        return jsonify(record)


@depositions.post("/<int:deposition_id>/files")
def upload_deposition_file(deposition_id):
    uploaded_file = request.files.get("file")
    filename = request.form.get("name", "").strip()
    if uploaded_file is None or not uploaded_file.filename or not filename:
        return jsonify(message="Expected a multipart upload with name and file fields."), 400

    checksum = sha256()
    filesize = 0
    for chunk in iter(lambda: uploaded_file.stream.read(64 * 1024), b""):
        checksum.update(chunk)
        filesize += len(chunk)
    file_record = {"filename": filename, "filesize": filesize, "checksum": f"sha256:{checksum.hexdigest()}"}

    with records_lock:
        record = records.get(deposition_id)
        if record is None:
            return jsonify(message="Deposition not found."), 404
        if record["submitted"]:
            return jsonify(message="Cannot upload files to a published deposition."), 403
        record["files"].append(file_record)
        return jsonify(file_record), 201


@depositions.post("/<int:deposition_id>/actions/publish")
def publish_deposition(deposition_id):
    with records_lock:
        record = records.get(deposition_id)
        if record is None:
            return jsonify(message="Deposition not found."), 404
        if record["submitted"]:
            return jsonify(message="Deposition is already published."), 409
        if not record["files"]:
            return jsonify(message="Cannot publish a deposition without files."), 400

        record.update(submitted=True, doi=f"10.0000/fakenodo.{uuid4().hex}")
        return jsonify(record), 202


app.register_blueprint(depositions)
