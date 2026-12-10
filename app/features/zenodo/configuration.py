import os
from urllib.parse import urlencode, urljoin, urlsplit, urlunsplit

import requests


def get_zenodo_api_url() -> str:
    if os.getenv("FLASK_ENV", "development") == "production":
        default_url = "https://zenodo.org/api/deposit/depositions"
    else:
        default_url = "https://sandbox.zenodo.org/api/deposit/depositions"
    return os.getenv("ZENODO_API_URL", default_url)


def get_zenodo_record_url(deposition_id: int, dataset_doi: str) -> str | None:
    try:
        api_url = urlsplit(get_zenodo_api_url())
    except ValueError:
        return None

    if api_url.scheme not in ("http", "https") or not api_url.hostname:
        return None
    is_fakenodo = api_url.hostname == "fakenodo"
    if is_fakenodo != dataset_doi.startswith("10.0000/fakenodo."):
        return None
    if is_fakenodo:
        query = urlencode({"doi": dataset_doi})
        return f"/fakenodo/records/{deposition_id}?{query}"

    authority = api_url.netloc.rsplit("@", 1)[-1]
    return urlunsplit((api_url.scheme, authority, f"/records/{deposition_id}", "", ""))


def available_record_url(record_url: str | None) -> str | None:
    if not record_url or not record_url.startswith("/fakenodo/"):
        return record_url

    # Ask the public endpoint, which checks both publication status and DOI.
    target = urljoin(get_zenodo_api_url(), record_url.removeprefix("/fakenodo"))
    try:
        response = requests.head(target, timeout=1, allow_redirects=False)
    except requests.RequestException:
        return None
    return record_url if response.status_code == 200 else None
