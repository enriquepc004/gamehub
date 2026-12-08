from flask import Blueprint, Flask, jsonify

app = Flask(__name__)
depositions = Blueprint("depositions", __name__, url_prefix="/api/deposit/depositions")


@app.get("/health")
def health():
    return jsonify(status="ok")


@depositions.route("", methods=["GET", "POST"])
@depositions.route("/<int:deposition_id>", methods=["GET", "DELETE"])
@depositions.post("/<int:deposition_id>/files")
@depositions.post("/<int:deposition_id>/actions/publish")
def pending_operation(deposition_id=None):
    return jsonify(message="This deposition operation is not implemented yet."), 501


app.register_blueprint(depositions)
