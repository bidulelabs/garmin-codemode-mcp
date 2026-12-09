import asyncio
import http.client
import logging
import re
import socket
import threading
import time
from typing import ClassVar
from urllib.parse import urlencode, urljoin, urlsplit

import pytest
from garminconnect import (
    GarminConnectAuthenticationError,
    GarminConnectConnectionError,
    GarminConnectTooManyRequestsError,
)
from mcp import Client

from garmin_codemode_mcp import login
from garmin_codemode_mcp.login_page import (
    MAX_FORM_BYTES,
    REQUEST_TIMEOUT_SECONDS,
    LoginAttempt,
    LoginPage,
    LoginRequestHandler,
)
from garmin_codemode_mcp.server import build_server

PASSWORD = "hunter2-correct-horse"
WRONG_PASSWORD = "wrong-battery-staple"
MFA_EMAIL = "mfa-runner@example.com"
EMAIL = "runner@example.com"
MFA_CODE = "123456"
WRONG_MFA_CODE = "000000"


class FakeLoginGarmin:
    instances: ClassVar[list["FakeLoginGarmin"]] = []
    release_slow_login: ClassVar[threading.Event] = threading.Event()
    saved_token_stores: ClassVar[list[str]] = []

    def __init__(self, email=None, password=None, prompt_mfa=None):
        self.email, self.password, self.prompt_mfa = email, password, prompt_mfa
        FakeLoginGarmin.instances.append(self)

    def login(self, token_store):
        if self.password == WRONG_PASSWORD:
            raise GarminConnectAuthenticationError(f"401 for {self.password}")
        if self.password == "rate-limited":
            raise GarminConnectTooManyRequestsError("429")
        if self.password == "offline":
            raise GarminConnectConnectionError("no route")
        if self.password == "slow":
            FakeLoginGarmin.release_slow_login.wait(timeout=10)
        if self.password == "explodes":
            raise ValueError(f"bad value {self.password}")
        if self.email == MFA_EMAIL:
            assert self.prompt_mfa is not None
            if self.prompt_mfa() != MFA_CODE:
                raise GarminConnectAuthenticationError("MFA code refused")
        FakeLoginGarmin.saved_token_stores.append(token_store)


@pytest.fixture(autouse=True)
def fake_login_garmin(monkeypatch):
    FakeLoginGarmin.instances, FakeLoginGarmin.saved_token_stores = [], []
    FakeLoginGarmin.release_slow_login = threading.Event()
    monkeypatch.setattr(login, "Garmin", FakeLoginGarmin)
    monkeypatch.delenv("GARMINTOKENS", raising=False)


@pytest.fixture
def opened_urls():
    return []


@pytest.fixture
def page(opened_urls):
    login_page = LoginPage(open_browser=lambda url: opened_urls.append(url) or True)
    yield login_page
    login_page.close()


def text_of(tool_result):
    return tool_result.content[0].text


def request(url, method="GET", fields=None, headers=None, body=None):
    parts = urlsplit(url)
    connection = http.client.HTTPConnection(parts.hostname, parts.port, timeout=10)
    payload = body if body is not None else (urlencode(fields) if fields is not None else None)
    connection.request(method, parts.path, body=payload, headers=headers or {})
    response = connection.getresponse()
    text = response.read().decode()
    connection.close()
    return response.status, text


def post(url, **fields):
    return request(url, "POST", fields, {"Content-Type": "application/x-www-form-urlencoded"})


def log_in(url, email=EMAIL, password=PASSWORD):
    return post(url, email=email, password=password)


def test_open_gives_a_one_time_url_on_loopback_and_opens_the_browser(page, opened_urls):
    url = page.open()
    assert re.fullmatch(r"http://127\.0\.0\.1:\d+/login/[\w-]{43}", url)
    assert opened_urls == [url]


def test_open_again_while_the_page_is_open_opens_the_same_url_in_a_new_tab(page, opened_urls):
    url = page.open()
    assert page.open() == url
    assert opened_urls == [url, url]


def test_get_with_the_token_shows_the_login_form(page):
    status, body = request(page.open())
    assert status == 200
    assert 'name="email"' in body
    assert 'type="password"' in body


def test_login_page_forbids_caching_referrers_and_framing(page):
    parts = urlsplit(page.open())
    connection = http.client.HTTPConnection(parts.hostname, parts.port, timeout=10)
    connection.request("GET", parts.path)
    headers = dict(connection.getresponse().getheaders())
    connection.close()
    assert headers["Cache-Control"] == "no-store"
    assert headers["Referrer-Policy"] == "same-origin"
    assert "frame-ancestors 'none'" in headers["Content-Security-Policy"]


@pytest.mark.parametrize("path", ["/", "/login", "/login/", "/login/not-the-token", "/login/mfa", "/anything"])
def test_get_without_the_token_is_not_found(page, path):
    root = urlsplit(page.open())
    status, body = request(f"http://{root.netloc}{path}")
    assert status == 404
    assert "password" not in body


def test_post_without_the_token_does_not_try_to_log_in(page):
    root = urlsplit(page.open())
    for path in ["/login", "/login/not-the-token", "/login/not-the-token/mfa"]:
        status, _ = post(f"http://{root.netloc}{path}", email=EMAIL, password=PASSWORD, code=MFA_CODE)
        assert status == 404
    assert FakeLoginGarmin.instances == []


def test_request_with_a_foreign_host_is_not_found(page):
    status, _ = request(page.open(), headers={"Host": "attacker.example:80"})
    assert status == 404


def test_post_from_another_site_does_not_try_to_log_in(page):
    status, _ = request(
        page.open(),
        "POST",
        {"email": EMAIL, "password": PASSWORD},
        {"Content-Type": "application/x-www-form-urlencoded", "Origin": "https://attacker.example"},
    )
    assert status == 404
    assert FakeLoginGarmin.instances == []


def test_post_from_the_page_itself_is_accepted(page):
    parts = urlsplit(page.open())
    status, body = request(
        page.url,
        "POST",
        {"email": EMAIL, "password": PASSWORD},
        {"Content-Type": "application/x-www-form-urlencoded", "Origin": f"http://{parts.netloc}"},
    )
    assert status == 200
    assert "Logged in" in body


def test_login_saves_tokens_in_the_token_store_and_closes_the_page(page, monkeypatch):
    monkeypatch.setenv("GARMINTOKENS", "/tmp/garmin-tokens")
    url = page.open()
    status, body = log_in(url, email=f" {EMAIL} ")
    assert (status, "Logged in" in body) == (200, True)
    garmin = FakeLoginGarmin.instances[0]
    assert (garmin.email, garmin.password) == (EMAIL, PASSWORD)
    assert FakeLoginGarmin.saved_token_stores == ["/tmp/garmin-tokens"]
    assert not page.is_open
    with pytest.raises(ConnectionError):
        request(url)


def test_open_after_a_login_gives_a_new_url(page, opened_urls):
    first_url = page.open()
    log_in(first_url)
    second_url = page.open()
    assert second_url != first_url
    assert opened_urls == [first_url, second_url]


def test_wrong_password_shows_the_refusal_and_allows_another_try(page):
    url = page.open()
    status, body = log_in(url, password=WRONG_PASSWORD)
    assert status == 200
    assert "Garmin refused the login" in body
    assert f'value="{EMAIL}"' in body
    assert WRONG_PASSWORD not in body
    assert page.is_open
    assert "Logged in" in log_in(url)[1]
    assert FakeLoginGarmin.saved_token_stores == ["~/.garminconnect"]


@pytest.mark.parametrize(
    ("password", "message"),
    [
        ("rate-limited", "rate limiting"),
        ("offline", "Could not reach Garmin"),
        ("explodes", "unexpected reason"),
    ],
)
def test_garmin_failures_show_a_plain_message_and_keep_the_page_open(page, password, message, caplog):
    caplog.set_level(logging.DEBUG)
    status, body = log_in(page.open(), password=password)
    assert status == 200
    assert message in body
    assert password not in body
    assert password not in caplog.text
    assert FakeLoginGarmin.saved_token_stores == []
    assert page.is_open


@pytest.mark.parametrize(
    "fields",
    [{"email": "", "password": PASSWORD}, {"email": " ", "password": PASSWORD}, {"email": EMAIL, "password": ""}],
)
def test_blank_email_or_password_is_asked_again_without_calling_garmin(page, fields):
    status, body = post(page.open(), **fields)
    assert (status, "Enter the email and the password" in body) == (200, True)
    assert FakeLoginGarmin.instances == []


def test_missing_fields_are_asked_again_without_calling_garmin(page):
    _, body = request(page.open(), "POST", {"unrelated": "x"}, {"Content-Type": "application/x-www-form-urlencoded"})
    assert "Enter the email and the password" in body
    assert FakeLoginGarmin.instances == []


def test_form_over_the_size_limit_is_refused(page):
    status, _ = post(page.open(), email=EMAIL, password="x" * MAX_FORM_BYTES)
    assert status == 404
    assert FakeLoginGarmin.instances == []


def test_form_without_a_length_is_refused(page):
    status, _ = request(page.open(), "POST", headers={})
    assert status == 404


def test_form_with_a_non_ascii_digit_as_length_is_refused(page):
    status, _ = request(page.open(), "POST", headers={"Content-Length": "\u00b2"}, body="")
    assert status == 404
    assert FakeLoginGarmin.instances == []


def test_idle_connection_is_closed_after_the_request_timeout(page, monkeypatch):
    assert LoginRequestHandler.timeout == REQUEST_TIMEOUT_SECONDS
    monkeypatch.setattr(LoginRequestHandler, "timeout", 0.2)
    parts = urlsplit(page.open())
    with socket.create_connection((parts.hostname, parts.port), timeout=5) as idle_connection:
        assert idle_connection.recv(1) == b""


def test_second_mfa_code_sent_at_the_same_moment_is_refused_instead_of_blocking():
    attempt = LoginAttempt()
    attempt._waiting_for_mfa_code.set()
    attempt._mfa_codes.put(MFA_CODE)
    submitted = []
    sender = threading.Thread(target=lambda: submitted.append(attempt.submit_mfa_code(MFA_CODE)), daemon=True)
    sender.start()
    sender.join(timeout=2)
    assert submitted == [False]


def test_mfa_code_is_asked_in_the_browser_then_login_completes(page):
    url = page.open()
    _, body = log_in(url, email=MFA_EMAIL)
    assert 'name="code"' in body
    assert FakeLoginGarmin.saved_token_stores == []
    status, body = post(f"{url}/mfa", code=f" {MFA_CODE} ")
    assert (status, "Logged in" in body) == (200, True)
    assert FakeLoginGarmin.saved_token_stores == ["~/.garminconnect"]
    assert not page.is_open


def test_mfa_form_posts_to_the_mfa_address_of_the_page(page):
    url = page.open()
    _, body = log_in(url, email=MFA_EMAIL)
    action = re.search(r'<form method="post" action="([^"]+)"', body)
    assert action is not None
    assert urljoin(url, action.group(1)) == f"{url}/mfa"


def test_second_login_while_one_waits_for_its_mfa_code_shows_the_code_form(page):
    url = page.open()
    log_in(url, email=MFA_EMAIL)
    _, body = log_in(url, email=MFA_EMAIL)
    assert 'name="code"' in body
    assert len(FakeLoginGarmin.instances) == 1


def test_second_login_while_one_is_running_is_refused_without_calling_garmin_again(page):
    url = page.open()
    first = threading.Thread(target=log_in, args=(url, EMAIL, "slow"))
    first.start()
    deadline = time.monotonic() + 5
    while not FakeLoginGarmin.instances and time.monotonic() < deadline:
        time.sleep(0.01)
    _, body = log_in(url)
    FakeLoginGarmin.release_slow_login.set()
    first.join(timeout=10)
    assert "already running" in body
    assert len(FakeLoginGarmin.instances) == 1


def test_wrong_mfa_code_sends_the_user_back_to_the_form(page):
    url = page.open()
    log_in(url, email=MFA_EMAIL)
    _, body = post(f"{url}/mfa", code=WRONG_MFA_CODE)
    assert "Garmin refused the login" in body
    assert 'name="password"' in body
    assert page.is_open
    assert FakeLoginGarmin.saved_token_stores == []


def test_blank_mfa_code_is_asked_again_and_the_login_keeps_waiting(page):
    url = page.open()
    log_in(url, email=MFA_EMAIL)
    _, body = post(f"{url}/mfa", code=" ")
    assert "Enter the code Garmin sent you" in body
    assert "Logged in" in post(f"{url}/mfa", code=MFA_CODE)[1]


def test_mfa_code_without_a_login_waiting_for_it_restarts_the_form(page):
    url = page.open()
    _, body = post(f"{url}/mfa", code=MFA_CODE)
    assert "That login ended" in body
    log_in(url, password=WRONG_PASSWORD)
    _, body = post(f"{url}/mfa", code=MFA_CODE)
    assert "That login ended" in body
    assert FakeLoginGarmin.saved_token_stores == []


def test_page_closes_after_its_lifetime():
    page = LoginPage(open_browser=lambda url: True, lifetime_seconds=0.05)
    url = page.open()
    deadline = time.monotonic() + 5
    while page.is_open and time.monotonic() < deadline:
        time.sleep(0.01)
    assert not page.is_open
    with pytest.raises(ConnectionError):
        request(url)


def test_expiry_of_a_closed_page_does_not_close_the_next_page():
    page = LoginPage(open_browser=lambda url: True, lifetime_seconds=0.6)
    try:
        first_url = page.open()
        log_in(first_url)
        time.sleep(0.3)
        page.open()
        time.sleep(0.5)
        assert page.is_open
    finally:
        page.close()


def test_password_and_token_are_not_written_to_logs_stdout_or_stderr(page, caplog, capsys):
    caplog.set_level(logging.DEBUG)
    url = page.open()
    log_in(url, password=WRONG_PASSWORD)
    log_in(url, email=MFA_EMAIL)
    post(f"{url}/mfa", code=MFA_CODE)
    output = capsys.readouterr()
    token = url.rsplit("/", 1)[1]
    for text in (caplog.text, output.out, output.err):
        assert WRONG_PASSWORD not in text
        assert PASSWORD not in text
        assert MFA_CODE not in text
        assert token not in text


async def test_expired_login_is_fixed_through_the_page_and_the_password_never_reaches_the_model(
    opened_urls, fake_garmin, caplog, capsys
):
    caplog.set_level(logging.DEBUG)
    page = LoginPage(open_browser=lambda url: opened_urls.append(url) or True)
    logged_in = []

    def connect():
        if not FakeLoginGarmin.saved_token_stores:
            raise GarminConnectAuthenticationError("no tokens")
        logged_in.append(True)
        return fake_garmin

    try:
        async with Client(build_server(connect=connect, open_login_page=page.open)) as client:
            first = await client.call_tool("execute", {"code": 'await get_hrv_data("2026-12-01")'})
            assert first.is_error
            assert len(opened_urls) == 1
            assert opened_urls[0] not in text_of(first)
            _, body = await asyncio.to_thread(log_in, opened_urls[0], EMAIL, PASSWORD)
            assert "Logged in" in body
            second = await client.call_tool(
                "execute", {"code": 'return (await get_hrv_data("2026-12-01"))["hrvSummary"]'}
            )
    finally:
        page.close()
    assert not second.is_error
    assert logged_in == [True]
    transcript = text_of(first) + text_of(second)
    output = capsys.readouterr()
    for text in (transcript, caplog.text, output.out, output.err):
        assert PASSWORD not in text


def test_page_is_closed_before_the_logged_in_reply(page, opened_urls, monkeypatch):
    close_now = page.close

    def slow_close():
        time.sleep(0.3)
        close_now()

    monkeypatch.setattr(page, "close", slow_close)
    first_url = page.open()
    log_in(first_url)
    assert page.open() != first_url
