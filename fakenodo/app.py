from copy import deepcopy
from hashlib import sha256
from itertools import count
from threading import Lock
from uuid import uuid4

from flask import Blueprint, Flask, jsonify, request, url_for

app = Flask(__name__)
depositions = Blueprint("depositions", __name__, url_prefix="/api/deposit/depositions")
records = {}
deposition_ids = count(1)
records_lock = Lock()


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.get("/records/<int:deposition_id>")
def public_record(deposition_id):
    expected_doi = request.args.get("doi")
    with records_lock:
        record = records.get(deposition_id)
        if record is None or not record["submitted"]:
            return jsonify(message="Record not found."), 404
        if expected_doi is not None and record["doi"] != expected_doi:
            return jsonify(message="Record not found."), 404
        return jsonify(record)


@depositions.post("")
def create_deposition():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or not isinstance(payload.get("metadata", {}), dict):
        return jsonify(message="Expected a JSON object with optional metadata of type object."), 400

    with records_lock:
        deposition_id = next(deposition_ids)
        concept_id = uuid4()
        record = {
            "id": deposition_id,
            "metadata": payload.get("metadata", {}),
            "submitted": False,
            "files": [],
            "conceptdoi": f"10.0000/fakenodo.concept.{concept_id.hex}",
            "conceptrecid": str(concept_id.int),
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
        if "previous_version_id" in record:
            record["files"] = [file for file in record["files"] if file["filename"] != filename]
        record["files"].append(file_record)
        return jsonify(file_record), 201


def file_fingerprints(files):
    return sorted((file["filename"], file["checksum"]) for file in files)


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

        if "previous_version_id" in record:
            previous = records[record["previous_version_id"]]
            if file_fingerprints(record["files"]) == file_fingerprints(previous["files"]):
                return jsonify(message="A new version requires new or modified files."), 409

        record.update(submitted=True, doi=f"10.0000/fakenodo.{uuid4().hex}")
        return jsonify(record), 202


@depositions.post("/<int:deposition_id>/actions/newversion")
def create_version_draft(deposition_id):
    with records_lock:
        original = records.get(deposition_id)
        if original is None:
            return jsonify(message="Deposition not found."), 404
        if not original["submitted"]:
            return jsonify(message="Only published depositions can be versioned."), 400

        concept_doi = original["conceptdoi"]
        latest = max(
            (record for record in records.values() if record["conceptdoi"] == concept_doi),
            key=lambda record: record["id"],
        )
        latest_published_id = latest["id"] if latest["submitted"] else latest["previous_version_id"]
        if latest_published_id != deposition_id:
            return jsonify(message="Create new versions from the latest published deposition."), 409

        if latest["submitted"]:
            draft_id = next(deposition_ids)
            records[draft_id] = {
                "id": draft_id,
                "metadata": deepcopy(original["metadata"]),
                "submitted": False,
                "files": deepcopy(original["files"]),
                "conceptdoi": concept_doi,
                "conceptrecid": original["conceptrecid"],
                "previous_version_id": deposition_id,
            }
        else:
            draft_id = latest["id"]

        draft_url = url_for(".deposition_detail", deposition_id=draft_id, _external=True)
        return jsonify({**original, "links": {"latest_draft": draft_url}}), 201


app.register_blueprint(depositions)
