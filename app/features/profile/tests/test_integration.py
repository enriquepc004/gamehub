"""HTTP integration tests for profile via the Flask test client."""

from datetime import datetime, timedelta

import pytest

from app import db
from app.features.dataset.models import DataSet, DSMetaData, PublicationType
from app.features.profile.repositories import UserProfileRepository

pytestmark = pytest.mark.integration

BASE_TIME = datetime(2024, 1, 1, 12, 0, 0)


def signup(test_client, email="profile-user@example.com", name="Ada", surname="Lovelace", **kwargs):
    """Register and log in a user, returning the response of the signup POST."""
    return test_client.post(
        "/signup/",
        data={"email": email, "password": "profilepass", "name": name, "surname": surname},
        follow_redirects=False,
        **kwargs,
    )


def make_dataset(user_id, title, created_at):
    meta = DSMetaData(
        title=title,
        description=f"Description for {title}",
        publication_type=PublicationType.NONE,
    )
    db.session.add(meta)
    db.session.flush()
    db.session.add(DataSet(user_id=user_id, ds_meta_data_id=meta.id, created_at=created_at))
    db.session.commit()


def test_summary_requires_login(test_client):
    response = test_client.get("/profile/summary", follow_redirects=False)
    assert response.status_code in (302, 303)
    assert "/login" in response.headers["Location"]


def test_edit_requires_login(test_client):
    response = test_client.get("/profile/edit", follow_redirects=False)
    assert response.status_code in (302, 303)
    assert "/login" in response.headers["Location"]


def test_change_password_requires_login(test_client):
    response = test_client.get("/profile/change-password", follow_redirects=False)

    assert response.status_code in (302, 303)
    assert "/login" in response.headers["Location"]


def test_active_sessions_page_requires_login(test_client):
    response = test_client.get("/profile/sessions", follow_redirects=False)

    assert response.status_code in (302, 303)
    assert "/login" in response.headers["Location"]


def test_summary_renders_profile_details(test_app, test_client):
    signup(test_client, email="summary@example.com", name="Ada", surname="Lovelace")

    response = test_client.get("/profile/summary")

    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "Ada" in body
    assert "Lovelace" in body
    assert "summary@example.com" in body
    assert "0 datasets" in body


def test_active_sessions_page_shows_current_session_details(test_client):
    signup(
        test_client,
        email="sessions-page@example.com",
        headers={"User-Agent": "Session page browser"},
        environ_overrides={"REMOTE_ADDR": "192.0.2.10"},
    )

    response = test_client.get("/profile/sessions")

    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "Session page browser" in body
    assert "192.0.2.10" in body
    assert "Current session" in body
    assert "Created" in body
    assert "Last activity" in body
    assert "Close all other sessions" in body
    assert 'class="btn btn-sm btn-outline-danger">Close</button>' in body
    assert "UTC" in body


def test_closing_another_session_from_profile_updates_the_list(test_app, test_client):
    test_client.preserve_context = False
    signup(test_client, email="close-session@example.com")
    other_client = test_app.test_client()
    other_client.preserve_context = False
    assert (
        other_client.post(
            "/login",
            data={"email": "close-session@example.com", "password": "profilepass"},
        ).status_code
        == 302
    )
    other_session = next(record for record in other_client.get("/sessions").get_json() if record["is_current"])

    response = test_client.post(f"/profile/sessions/{other_session['id']}/close")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/profile/sessions")
    assert other_client.get("/profile/edit").status_code == 302
    remaining = test_client.get("/sessions").get_json()
    assert len(remaining) == 1
    assert remaining[0]["is_current"]


def test_close_all_other_sessions_keeps_current_session(test_app, test_client):
    test_client.preserve_context = False
    signup(test_client, email="close-others@example.com")
    other_client = test_app.test_client()
    other_client.preserve_context = False
    assert (
        other_client.post(
            "/login",
            data={"email": "close-others@example.com", "password": "profilepass"},
        ).status_code
        == 302
    )

    response = test_client.post("/profile/sessions/close-others")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/profile/sessions")
    assert other_client.get("/profile/edit").status_code == 302
    remaining = test_client.get("/sessions").get_json()
    assert len(remaining) == 1
    assert remaining[0]["is_current"]


def test_closing_current_session_from_profile_signs_out(test_client):
    signup(test_client, email="close-current@example.com")
    current_session = test_client.get("/sessions").get_json()[0]

    response = test_client.post(f"/profile/sessions/{current_session['id']}/close")

    assert response.status_code == 302
    assert test_client.get("/profile/sessions").status_code == 302
    assert test_client.get_cookie("remember_token") is None


def test_summary_lists_owned_datasets_and_paginates(test_app, test_client):
    signup(test_client, email="datasets@example.com")
    with test_app.app_context():
        profile = UserProfileRepository().get_by_column("user_id", 1)[0]
        for index in range(7):
            make_dataset(profile.user_id, f"dataset-{index}", BASE_TIME + timedelta(minutes=index))

    first = test_client.get("/profile/summary")
    second = test_client.get("/profile/summary?page=2")

    first_body = first.get_data(as_text=True)
    second_body = second.get_data(as_text=True)
    assert "7 datasets" in first_body
    # Default page size is 5, newest first.
    assert "dataset-6" in first_body
    assert "dataset-0" not in first_body
    assert "dataset-0" in second_body
    assert "dataset-1" in second_body
    assert "dataset-6" not in second_body


def test_edit_page_renders_form_fields(test_client):
    signup(test_client, email="editpage@example.com")

    response = test_client.get("/profile/edit")

    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert 'name="name"' in body
    assert 'name="surname"' in body
    assert 'name="orcid"' in body


def test_change_password_page_renders_form_fields(test_client):
    signup(test_client, email="changepassword-page@example.com")

    response = test_client.get("/profile/change-password")

    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert 'name="current_password"' in body
    assert 'name="new_password"' in body
    assert 'name="confirm_password"' in body


def test_successful_password_change_revokes_other_sessions_and_keeps_current_login(test_app, test_client):
    test_client.preserve_context = False
    signup(test_client, email="changepassword@example.com")
    other_client = test_app.test_client()
    other_client.preserve_context = False
    assert (
        other_client.post(
            "/login",
            data={"email": "changepassword@example.com", "password": "profilepass"},
        ).status_code
        == 302
    )
    other_session_id = next(record["id"] for record in other_client.get("/sessions").get_json() if record["is_current"])
    session_cookie = other_client.get_cookie(test_app.config["SESSION_COOKIE_NAME"])
    remember_cookie = other_client.get_cookie("remember_token")
    assert session_cookie is not None and remember_cookie is not None

    response = test_client.post(
        "/profile/change-password",
        data={
            "current_password": "profilepass",
            "new_password": "new-profilepass",
            "confirm_password": "new-profilepass",
        },
    )

    assert response.status_code in (302, 303)
    assert "/profile/change-password" in response.headers["Location"]
    assert test_client.get("/profile/edit").status_code == 200
    remaining_sessions = test_client.get("/sessions").get_json()
    assert len(remaining_sessions) == 1
    assert remaining_sessions[0]["is_current"]

    assert other_client.get("/profile/edit").status_code == 302
    for cookie in (session_cookie, remember_cookie):
        browser = test_app.test_client()
        browser.set_cookie(cookie.key, cookie.value)
        assert browser.get("/profile/edit").status_code == 302

    old_password_client = test_app.test_client()
    assert (
        old_password_client.post(
            "/login",
            data={"email": "changepassword@example.com", "password": "profilepass"},
        ).status_code
        == 200
    )
    new_password_client = test_app.test_client()
    assert (
        new_password_client.post(
            "/login",
            data={"email": "changepassword@example.com", "password": "new-profilepass"},
        ).status_code
        == 302
    )
    assert other_session_id not in {record["id"] for record in remaining_sessions}


def test_failed_password_change_does_not_update_password_or_sign_out(test_app, test_client):
    test_client.preserve_context = False
    signup(test_client, email="failedpasswordchange@example.com")
    other_client = test_app.test_client()
    other_client.preserve_context = False
    assert (
        other_client.post(
            "/login",
            data={"email": "failedpasswordchange@example.com", "password": "profilepass"},
        ).status_code
        == 302
    )

    response = test_client.post(
        "/profile/change-password",
        data={
            "current_password": "incorrect",
            "new_password": "new-profilepass",
            "confirm_password": "new-profilepass",
        },
    )

    assert response.status_code == 200
    assert "Current password is incorrect." in response.get_data(as_text=True)
    assert test_client.get("/profile/edit").status_code == 200
    assert other_client.get("/profile/edit").status_code == 200
    assert len(test_client.get("/sessions").get_json()) == 2
    old_password_client = test_app.test_client()
    assert (
        old_password_client.post(
            "/login",
            data={"email": "failedpasswordchange@example.com", "password": "profilepass"},
        ).status_code
        == 302
    )


def test_password_change_rejects_mismatched_confirmation(test_client):
    signup(test_client, email="mismatchedpassword@example.com")

    response = test_client.post(
        "/profile/change-password",
        data={
            "current_password": "profilepass",
            "new_password": "new-profilepass",
            "confirm_password": "different-password",
        },
    )

    assert response.status_code == 200
    assert "New passwords must match." in response.get_data(as_text=True)
    assert test_client.get("/profile/edit").status_code == 200


def test_edit_form_is_prefilled_with_stored_profile(test_app, test_client):
    signup(test_client, email="prefilled@example.com", name="Ada", surname="Lovelace")
    with test_app.app_context():
        repo = UserProfileRepository()
        profile = repo.get_by_column("user_id", 1)[0]
        repo.update(profile.id, orcid="0000-0001-2345-6789", affiliation="Analytical Engine Lab")

    response = test_client.get("/profile/edit")

    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert 'value="Ada"' in body
    assert 'value="Lovelace"' in body
    assert 'value="0000-0001-2345-6789"' in body
    assert 'value="Analytical Engine Lab"' in body


def test_edit_partial_post_preserves_fields_left_out_of_the_form(test_app, test_client):
    signup(test_client, email="partialedit@example.com", name="Ada", surname="Lovelace")
    with test_app.app_context():
        repo = UserProfileRepository()
        profile = repo.get_by_column("user_id", 1)[0]
        repo.update(profile.id, orcid="0000-0001-2345-6789", affiliation="Analytical Engine Lab")

    response = test_client.post(
        "/profile/edit",
        data={"name": "Augusta", "surname": "King"},
        follow_redirects=False,
    )

    assert response.status_code in (302, 303)
    with test_app.app_context():
        profile = UserProfileRepository().get_by_column("user_id", 1)[0]
        assert profile.name == "Augusta"
        assert profile.surname == "King"
        # Fields absent from the submitted data keep their stored values.
        assert profile.orcid == "0000-0001-2345-6789"
        assert profile.affiliation == "Analytical Engine Lab"


def test_edit_post_updates_profile_and_redirects(test_app, test_client):
    signup(test_client, email="editpost@example.com", name="Ada", surname="Lovelace")

    response = test_client.post(
        "/profile/edit",
        data={
            "name": "Augusta",
            "surname": "King",
            "orcid": "0000-0001-2345-6789",
            "affiliation": "Analytical Engine Lab",
        },
        follow_redirects=False,
    )

    assert response.status_code in (302, 303)
    assert "/profile/edit" in response.headers["Location"]
    with test_app.app_context():
        profile = UserProfileRepository().get_by_column("user_id", 1)[0]
        assert profile.name == "Augusta"
        assert profile.surname == "King"
        assert profile.orcid == "0000-0001-2345-6789"


def test_edit_post_with_invalid_orcid_rerenders_with_error(test_app, test_client):
    signup(test_client, email="editbad@example.com", name="Ada", surname="Lovelace")

    response = test_client.post(
        "/profile/edit",
        data={"name": "Augusta", "surname": "King", "orcid": "123"},
        follow_redirects=False,
    )

    assert response.status_code == 200
    assert "orcid" in response.get_data(as_text=True).lower()
    with test_app.app_context():
        profile = UserProfileRepository().get_by_column("user_id", 1)[0]
        assert profile.name == "Ada"
        assert profile.orcid is None
