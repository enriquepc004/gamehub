from flask import current_app, has_request_context, request


def public_doi_url(endpoint: str, doi: str) -> str:
    """Build a DOI route on the public host, including behind a reverse proxy."""
    config = current_app.config
    if has_request_context():
        host = config["DOMAIN"] or request.host
        scheme = config["PUBLIC_URL_SCHEME"] or request.scheme
        root = request.script_root
    else:
        host = config["DOMAIN"] or config["SERVER_NAME"] or "localhost"
        scheme = config["PUBLIC_URL_SCHEME"] or config["PREFERRED_URL_SCHEME"]
        root = config["APPLICATION_ROOT"]

    adapter = current_app.url_map.bind(host, script_name=root, url_scheme=scheme)
    return adapter.build(endpoint, {"doi": doi}, force_external=True)
