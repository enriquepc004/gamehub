import os
from urllib.parse import urlsplit, urlunsplit


def get_zenodo_api_url() -> str:
    if os.getenv("FLASK_ENV", "development") == "production":
        default_url = "https://zenodo.org/api/deposit/depositions"
    else:
        default_url = "https://sandbox.zenodo.org/api/deposit/depositions"
    return os.getenv("ZENODO_API_URL", default_url)


def get_zenodo_record_url(deposition_id: int) -> str | None:
    try:
        api_url = urlsplit(get_zenodo_api_url())
    except ValueError:
        return None

    if api_url.scheme not in ("http", "https") or not api_url.hostname:
        return None
    if api_url.hostname == "fakenodo":
        return f"/fakenodo/records/{deposition_id}"

    authority = api_url.netloc.rsplit("@", 1)[-1]
    return urlunsplit((api_url.scheme, authority, f"/records/{deposition_id}", "", ""))
