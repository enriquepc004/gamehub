from datetime import datetime, timedelta, timezone

import pytest
from bs4 import BeautifulSoup
from flask_login import encode_cookie

from app import db
from app.features.auth import sessions
from app.features.auth.models import User, UserSession

pytestmark = pytest.mark.integration

EMAIL = "sessions@example.com"
PASSWORD = "a-test-password"


def signup(client, email=EMAIL, **kwargs):
    response = client.post(
        "/signup/",
        data={"email": email, "password": PASSWORD, "name": "Session", "surname": "Test"},
        **kwargs,
    )
    assert response.status_code == 302


def test_signup_and_login_create_distinct_sessions_for_each_user(test_app, test_client):
    test_client.preserve_context = False
    signup(test_client, headers={"User-Agent": "First browser"}, environ_overrides={"REMOTE_ADDR": "2001:db8::1"})
    first_response = test_client.get("/sessions")
    first = first_response.get_json()[0]
    assert first_response.cache_control.no_store
    assert first["is_current"]
    assert first["user_agent"] == "First browser"
    assert first["ip_address"] == "2001:db8::1"
    assert datetime.fromisoformat(first["created_at"]).tzinfo == timezone.utc

    second_client = test_app.test_client()
    login = second_client.post("/login", data={"email": EMAIL, "password": PASSWORD})
    assert login.status_code == 302
    second_view = {record["id"]: record["is_current"] for record in second_client.get("/sessions").get_json()}
    assert len(second_view) == 2
    assert second_view[first["id"]] is False
    second_id = next(session_id for session_id, is_current in second_view.items() if is_current)

    other_user = test_app.test_client()
    signup(other_user, email="other@example.com")
    other_id = other_user.get("/sessions").get_json()[0]["id"]
    assert other_id not in {record["id"] for record in second_client.get("/sessions").get_json()}

    assert second_client.get("/logout").status_code == 302
    assert [record["id"] for record in test_client.get("/sessions").get_json()] == [first["id"]]
    with test_app.app_context():
        assert db.session.get(UserSession, second_id).ended_at is not None


def test_remember_cookie_reuses_session_and_authenticated_requests_update_activity(test_app, test_client, monkeypatch):
    now = datetime(2026, 1, 1)
    monkeypatch.setattr(sessions, "_utcnow", lambda: now)
    signup(test_client)
    original_session_id = test_client.get("/sessions").get_json()[0]["id"]
    remember_cookie = test_client.get_cookie("remember_token")
    test_client.delete_cookie(test_app.config["SESSION_COOKIE_NAME"])

    # Even a view without auth checks should update the existing session restored by Flask-Login.
    now += timedelta(minutes=5)
    assert test_client.get("/static/css/own.css").status_code == 200
    with test_app.app_context():
        record = db.session.get(UserSession, original_session_id)
        assert record.last_activity_at == now
        assert UserSession.query.count() == 1

    # Logging out invalidates the remembered session on the server.
    assert test_client.get("/logout").status_code == 302
    test_client.set_cookie(remember_cookie.key, remember_cookie.value)
    assert test_client.get("/sessions").status_code == 302


def test_expired_sessions_are_excluded_and_cannot_authenticate(test_app, test_client, monkeypatch):
    test_client.preserve_context = False
    now = datetime(2026, 1, 1)
    monkeypatch.setattr(sessions, "_utcnow", lambda: now)
    signup(test_client)
    expired_session_id = test_client.get("/sessions").get_json()[0]["id"]

    now += timedelta(seconds=10)
    other_client = test_app.test_client()
    assert other_client.post("/login", data={"email": EMAIL, "password": PASSWORD}).status_code == 302
    assert len(other_client.get("/sessions").get_json()) == 2

    with test_app.app_context():
        now = db.session.get(UserSession, expired_session_id).expires_at

    active_sessions = other_client.get("/sessions").get_json()
    assert len(active_sessions) == 1
    assert active_sessions[0]["id"] != expired_session_id
    assert active_sessions[0]["is_current"]
    assert test_client.get("/sessions").status_code == 302


def test_legacy_cookie_requires_signing_in_again(test_app, test_client):
    with test_app.app_context():
        user = User(email=EMAIL, password=PASSWORD)
        db.session.add(user)
        db.session.commit()
        test_client.set_cookie("remember_token", encode_cookie(str(user.id)))

    assert test_client.get("/sessions").status_code == 302
    assert test_client.get_cookie("remember_token") is None
    assert test_client.post("/login", data={"email": EMAIL, "password": PASSWORD}).status_code == 302
    assert test_client.get("/sessions").get_json()[0]["is_current"]


def test_revoking_one_session_rejects_both_cookies_and_keeps_other_sessions(test_app, test_client):
    test_client.preserve_context = False
    signup(test_client)
    target_client = test_app.test_client()
    other_client = test_app.test_client()
    credentials = {"email": EMAIL, "password": PASSWORD}
    assert target_client.post("/login", data=credentials).status_code == 302
    assert other_client.post("/login", data=credentials).status_code == 302

    target_id = next(record["id"] for record in target_client.get("/sessions").get_json() if record["is_current"])
    session_cookie = target_client.get_cookie(test_app.config["SESSION_COOKIE_NAME"])
    remember_cookie = target_client.get_cookie("remember_token")
    assert session_cookie is not None and remember_cookie is not None

    assert test_client.post(f"/sessions/{target_id}/revoke").status_code == 204
    assert target_client.get("/profile/edit").status_code == 302
    for cookie in (session_cookie, remember_cookie):
        browser = test_app.test_client()
        browser.set_cookie(cookie.key, cookie.value)
        assert browser.get("/profile/edit").status_code == 302

    assert other_client.get("/profile/edit").status_code == 200
    active_sessions = test_client.get("/sessions").get_json()
    assert len(active_sessions) == 2
    assert target_id not in {record["id"] for record in active_sessions}


def test_cannot_revoke_a_session_from_another_account(test_app, test_client):
    test_client.preserve_context = False
    signup(test_client)
    other_user = test_app.test_client()
    signup(other_user, email="other@example.com")
    other_id = other_user.get("/sessions").get_json()[0]["id"]

    assert test_client.post(f"/sessions/{other_id}/revoke").status_code == 404
    assert other_user.get("/profile/edit").status_code == 200


def test_revoking_current_session_requires_csrf_token_and_clears_cookies(test_app, test_client, monkeypatch):
    signup(test_client)
    session_id = test_client.get("/sessions").get_json()[0]["id"]
    monkeypatch.setitem(test_app.config, "WTF_CSRF_ENABLED", True)
    revoke_url = f"/sessions/{session_id}/revoke"

    assert test_client.post(revoke_url).status_code == 400
    profile = test_client.get("/profile/edit")
    assert profile.status_code == 200
    csrf_token = BeautifulSoup(profile.text, "html.parser").select_one("#csrf_token")["value"]

    assert test_client.post(revoke_url, data={"csrf_token": csrf_token}).status_code == 204
    assert test_client.get_cookie("remember_token") is None
    assert test_client.get("/sessions").status_code == 302
