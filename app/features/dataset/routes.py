import csv
import logging
import uuid
from threading import Lock

from flask import (
    Response,
    abort,
    current_app,
    flash,
    jsonify,
    make_response,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from flask_login import current_user, login_required

from app import db
from app.features.dataset import BADGE_CACHE_SECONDS, dataset_bp
from app.features.dataset.badge import render_dataset_badge
from app.features.dataset.forms import DataSetForm, GameDataSetForm
from app.features.dataset.game_csv_preview import PREVIEW_COLUMNS, PREVIEW_LIMIT, game_csv_path, read_game_csv_preview
from app.features.dataset.game_csv_validator import GAMEHUB_COLUMNS, MANDATORY_COLUMNS
from app.features.dataset.models import GameDataset, GameDatasetFile
from app.features.dataset.services import (
    DataSetService,
    DOIMappingService,
    DSDownloadRecordService,
    DSMetaDataService,
    DSViewRecordService,
    GameDataSetService,
)
from app.features.dataset.urls import public_doi_url
from app.features.zenodo.configuration import available_record_url

logger = logging.getLogger(__name__)


dataset_service = DataSetService()
game_dataset_service = GameDataSetService()
dsmetadata_service = DSMetaDataService()
doi_mapping_service = DOIMappingService()
ds_view_record_service = DSViewRecordService()
ds_download_record_service = DSDownloadRecordService()
badge_cache_lock = Lock()


@dataset_bp.route("/dataset/upload", methods=["GET"])
@login_required
def create_dataset():
    return render_template("dataset/upload_dataset.html", form=DataSetForm())


@dataset_bp.route("/dataset/upload", methods=["POST"])
@login_required
def upload_dataset():
    form = DataSetForm()
    if not form.validate_on_submit():
        return jsonify({"message": form.errors}), 400

    result = dataset_service.upload_dataset(form=form, current_user=current_user)
    return jsonify({"message": result["message"]}), result["code"]


@dataset_bp.route("/dataset/game/upload", methods=["GET"])
@login_required
def create_game_dataset():
    return render_template(
        "dataset/upload_game_dataset.html",
        form=GameDataSetForm(),
        mandatory_columns=MANDATORY_COLUMNS,
        optional_columns=[column for column in GAMEHUB_COLUMNS if column not in MANDATORY_COLUMNS],
    )


def _flatten_errors(errors):
    """Yield the plain messages nested in WTForms' errors (subforms and field lists nest dicts/lists)."""
    if isinstance(errors, dict):
        errors = errors.values()
    if isinstance(errors, (list, tuple, type({}.values()))):
        for item in errors:
            yield from _flatten_errors(item)
    else:
        yield str(errors)


def _form_errors_as_text(errors) -> str:
    messages = []
    for field, field_errors in errors.items():
        if field == "csv_files":
            messages.append("at least one valid CSV file must be uploaded")
        else:
            messages.extend(f"{field}: {message}" for message in dict.fromkeys(_flatten_errors(field_errors)))
    return "; ".join(messages)


@dataset_bp.route("/dataset/game/upload", methods=["POST"])
@login_required
def upload_game_dataset():
    form = GameDataSetForm()
    if not form.validate_on_submit():
        return jsonify({"message": _form_errors_as_text(form.errors)}), 400

    result = game_dataset_service.upload_game_dataset(form=form, current_user=current_user)
    payload = {"message": result["message"]}
    if result["status"] == "ok":
        payload["redirect_url"] = url_for("dataset.subdomain_index", doi=result["doi"])
    elif result["status"] == "partial":
        flash(result["message"], "warning")
        payload["redirect_url"] = url_for("dataset.view_owned_game_dataset", dataset_id=result["dataset_id"])
    return jsonify(payload), result["code"]


@dataset_bp.route("/dataset/game/file/upload", methods=["POST"])
@login_required
def upload_game_csv():
    result = game_dataset_service.save_temp_csv(request.files.get("file"), current_user)
    payload = {k: result[k] for k in ("message", "filename", "errors") if k in result}
    return jsonify(payload), result["code"]


@dataset_bp.route("/dataset/list", methods=["GET", "POST"])
@login_required
def list_dataset():
    return render_template(
        "dataset/list_datasets.html",
        datasets=dataset_service.get_synchronized(current_user.id),
        local_datasets=dataset_service.get_unsynchronized(current_user.id),
    )


@dataset_bp.route("/dataset/file/upload", methods=["POST"])
@login_required
def upload():
    result = dataset_service.save_temp_uvl(request.files.get("file"), current_user)
    payload = {"message": result["message"]}
    if "filename" in result:
        payload["filename"] = result["filename"]
    return jsonify(payload), result["code"]


@dataset_bp.route("/dataset/file/delete", methods=["POST"])
@login_required
def delete():
    filename = (request.get_json() or {}).get("file")
    result = dataset_service.delete_temp_file(filename, current_user)
    payload = {k: result[k] for k in ("message", "error") if k in result}
    return jsonify(payload), result["code"]


def _record_dataset_download(response, dataset_id, *, is_game=False):
    if request.method == "HEAD":
        return response

    cookie = request.cookies.get("download_cookie")
    if not cookie:
        cookie = str(uuid.uuid4())
        # Two years, matching hubfile: a session cookie made the download
        # dedupe reset whenever the browser closed.
        response.set_cookie("download_cookie", cookie, max_age=60 * 60 * 24 * 365 * 2)

    ds_download_record_service.record_download(current_user, dataset_id, cookie, is_game=is_game)
    return response


@dataset_bp.route("/dataset/download/<int:dataset_id>", methods=["GET"])
def download_dataset(dataset_id):
    dataset = dataset_service.get_or_404(dataset_id)
    tmp_dir, zip_name = dataset_service.build_download_archive(dataset)
    response = send_from_directory(tmp_dir, zip_name, as_attachment=True, mimetype="application/zip")
    return _record_dataset_download(response, dataset_id)


def _get_downloadable_game_dataset(dataset_id):
    dataset = db.get_or_404(GameDataset, dataset_id)
    if not dataset.ds_meta_data.dataset_doi and current_user.get_id() != str(dataset.user_id):
        abort(404)
    return dataset


@dataset_bp.route("/dataset/game/download/<int:dataset_id>", methods=["GET"])
def download_game_dataset(dataset_id):
    dataset = _get_downloadable_game_dataset(dataset_id)
    tmp_dir, zip_name = dataset_service.build_download_archive(dataset, f"game_dataset_{dataset.id}")
    response = send_from_directory(tmp_dir, zip_name, as_attachment=True, mimetype="application/zip")
    return _record_dataset_download(response, dataset_id, is_game=True)


@dataset_bp.route("/dataset/game/download/<int:dataset_id>/files/<int:file_id>", methods=["GET"])
def download_game_dataset_file(dataset_id, file_id):
    dataset = _get_downloadable_game_dataset(dataset_id)
    file = GameDatasetFile.query.filter_by(id=file_id, game_dataset_id=dataset_id).first_or_404()
    try:
        path = game_csv_path(dataset, file)
    except ValueError:
        abort(404)
    response = send_from_directory(path.parent.resolve(), path.name, as_attachment=True, mimetype="text/csv")
    return _record_dataset_download(response, dataset_id, is_game=True)


def _get_dataset_by_doi(doi):
    metadata = dsmetadata_service.filter_by_doi(doi)
    if metadata is None:
        abort(404)

    return metadata.data_set or GameDataset.query.filter_by(ds_meta_data_id=metadata.id).first_or_404()


@dataset_bp.route("/doi/<path:doi>/badge.svg", methods=["GET"])
def dataset_badge(doi):
    cache = current_app.extensions["dataset_badge_cache"]
    with badge_cache_lock:
        svg = cache.get(doi)

    if svg is None:
        new_doi = doi_mapping_service.get_new_doi(doi)
        if new_doi:
            return redirect(url_for("dataset.dataset_badge", doi=new_doi), code=302)

        dataset = _get_dataset_by_doi(doi)
        metadata = dataset.ds_meta_data
        downloads = ds_download_record_service.count_for_dataset(dataset)
        svg = render_dataset_badge(metadata.title, metadata.dataset_doi, downloads)
        with badge_cache_lock:
            cache.set(doi, svg)

    response = Response(svg, mimetype="image/svg+xml")
    response.cache_control.public = True
    response.cache_control.max_age = BADGE_CACHE_SECONDS
    return response


@dataset_bp.route("/doi/<path:doi>/", methods=["GET"], strict_slashes=False)
def subdomain_index(doi):

    # Check if the DOI is an old DOI
    new_doi = doi_mapping_service.get_new_doi(doi)
    if new_doi:
        # Redirect to the same path with the new DOI
        return redirect(url_for("dataset.subdomain_index", doi=new_doi), code=302)

    dataset = _get_dataset_by_doi(doi)
    doi = dataset.ds_meta_data.dataset_doi
    record_url = available_record_url(dataset.get_zenodo_url())
    badge = {
        "image_url": public_doi_url("dataset.dataset_badge", doi),
        "dataset_url": public_doi_url("dataset.subdomain_index", doi),
    }
    if isinstance(dataset, GameDataset):
        # DSViewRecord points at data_set, so GameHub views are not recorded yet
        return render_game_csv_preview(dataset, "dataset/view_game_dataset.html", badge=badge, record_url=record_url)

    # Save the cookie to the user's browser
    user_cookie = ds_view_record_service.create_cookie(dataset=dataset)
    resp = make_response(
        render_template("dataset/view_dataset.html", dataset=dataset, badge=badge, record_url=record_url)
    )
    resp.set_cookie("view_cookie", user_cookie, max_age=60 * 60 * 24 * 365 * 2)

    return resp


@dataset_bp.route("/dataset/unsynchronized/<int:dataset_id>/", methods=["GET"])
@login_required
def get_unsynchronized_dataset(dataset_id):

    # Get dataset
    dataset = dataset_service.get_unsynchronized_dataset(current_user.id, dataset_id)

    if not dataset:
        abort(404)

    return render_template("dataset/view_dataset.html", dataset=dataset)


@dataset_bp.route("/dataset/game/<int:dataset_id>/", methods=["GET"])
@login_required
def view_owned_game_dataset(dataset_id):
    dataset = GameDataset.query.filter_by(id=dataset_id, user_id=current_user.id).first_or_404()
    return render_game_csv_preview(dataset, "dataset/view_game_csv_preview.html")


def render_game_csv_preview(dataset, template, *, badge=None, record_url=None):
    files = sorted(dataset.files, key=lambda file: (file.name.casefold(), file.id))
    selected_id = request.args.get("csv")
    selected_file = next((file for file in files if str(file.id) == selected_id), None)
    if selected_id is None and files:
        selected_file = files[0]
    elif selected_id is not None and selected_file is None:
        abort(404)

    rows, has_more = [], False
    unavailable = False
    if selected_file is not None:
        try:
            rows, has_more = read_game_csv_preview(dataset, selected_file)
        except (OSError, ValueError, csv.Error):
            logger.warning("Could not preview GameHub CSV %s", selected_file.id, exc_info=True)
            unavailable = True

    return render_template(
        template,
        dataset=dataset,
        badge=badge,
        record_url=record_url,
        files=files,
        selected_file=selected_file,
        columns=PREVIEW_COLUMNS,
        rows=rows,
        has_more=has_more,
        preview_limit=PREVIEW_LIMIT,
        unavailable=unavailable,
    )
