import os

from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix


def inject_config(app: Flask) -> None:
    # Direct deployments leave forwarded headers untrusted.
    proxy_hops = int(os.getenv("AUTH_TRUSTED_PROXY_HOPS", "0"))
    if proxy_hops > 0:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=proxy_hops, x_proto=0)
