"""Browser tests for the connection check and public record links.

Run against the development app and Selenium grid with rosemary test zenodo --e2e.
The app uses the seeded development database.
"""

import pytest
from selenium.webdriver.common.by import By

from tests.selenium_support import close_driver, get_host_for_selenium_testing, initialize_driver

pytestmark = pytest.mark.e2e

SAMPLE_DOIS = [f"10.1234/dataset{index}" for index in range(1, 5)]

FETCH_CONNECTION_CHECK = """
const done = arguments[arguments.length - 1];
fetch('/zenodo/test')
    .then(response => response.json().then(body => done({status: response.status, body: body})))
    .catch(error => done({status: -1, body: String(error)}));
"""


def _connection_check(driver, host):
    """Ask ``/zenodo/test`` from the app origin, the way the upload page does."""
    driver.get(host)
    driver.set_script_timeout(120)
    return driver.execute_async_script(FETCH_CONNECTION_CHECK)


def test_connection_check_answers_anonymous_callers_with_a_success_flag():
    driver = initialize_driver()
    try:
        host = get_host_for_selenium_testing()
        result = _connection_check(driver, host)

        # No session is established anywhere in this test.
        assert not driver.find_elements(By.CSS_SELECTOR, 'a[href="/logout"]')
        assert result["status"] == 200

        body = result["body"]
        assert isinstance(body, dict), body
        assert isinstance(body["success"], bool)
        assert "messages" in body
    finally:
        close_driver(driver)


def test_connection_check_failure_names_the_rejected_step_and_response_code():
    driver = initialize_driver()
    try:
        host = get_host_for_selenium_testing()
        body = _connection_check(driver, host)["body"]

        if body["success"]:
            pytest.skip("Zenodo is reachable here, so there is no failure message to inspect")

        # messages is a list since the service stopped returning a bare
        # string on the creation-failure branch.
        assert isinstance(body["messages"], list)
        joined = " ".join(body["messages"])
        assert "Failed to create test deposition on Zenodo" in joined
        assert "Response code:" in joined
    finally:
        close_driver(driver)


@pytest.mark.parametrize("doi", SAMPLE_DOIS)
def test_sample_dataset_has_no_external_record_link(doi):
    driver = initialize_driver()
    try:
        host = get_host_for_selenium_testing()
        driver.get(f"{host}/doi/{doi}/")

        assert driver.find_element(By.TAG_NAME, "h1").text == f"Sample dataset {doi[-1]}"
        assert not driver.find_elements(By.CSS_SELECTOR, 'a[href*="/records/"]')
    finally:
        close_driver(driver)
