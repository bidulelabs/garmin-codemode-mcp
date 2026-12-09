from typing import ClassVar

import pytest
from garminconnect import GarminConnectAuthenticationError, GarminConnectTooManyRequestsError

from garmin_codemode_mcp import login


class RecordingGarmin:
    instances: ClassVar[list["RecordingGarmin"]] = []
    login_error: ClassVar[Exception | None] = None

    def __init__(self, email=None, password=None, prompt_mfa=None):
        self.email, self.password, self.prompt_mfa = email, password, prompt_mfa
        self.token_stores: list[str] = []
        RecordingGarmin.instances.append(self)

    def login(self, token_store):
        if RecordingGarmin.login_error is not None:
            raise RecordingGarmin.login_error
        self.token_stores.append(token_store)


@pytest.fixture(autouse=True)
def recording_garmin(monkeypatch):
    RecordingGarmin.instances, RecordingGarmin.login_error = [], None
    monkeypatch.setattr(login, "Garmin", RecordingGarmin)
    monkeypatch.delenv("GARMINTOKENS", raising=False)
    monkeypatch.setattr(
        "builtins.input", lambda prompt: {"Garmin email: ": " runner@example.com "}.get(prompt, "123456")
    )
    monkeypatch.setattr(login.getpass, "getpass", lambda prompt: "password")


def test_login_saves_tokens_in_the_default_directory(capsys):
    login.main()
    garmin = RecordingGarmin.instances[0]
    assert (garmin.email, garmin.password) == ("runner@example.com", "password")
    assert garmin.token_stores == ["~/.garminconnect"]
    assert "~/.garminconnect" in capsys.readouterr().out


def test_login_asks_for_the_mfa_code_when_garmin_requires_it():
    login.main()
    prompt_mfa = RecordingGarmin.instances[0].prompt_mfa
    assert prompt_mfa is not None
    assert prompt_mfa() == "123456"


def test_login_uses_garmintokens_directory(monkeypatch):
    monkeypatch.setenv("GARMINTOKENS", "/tmp/garmin-tokens")
    login.main()
    assert RecordingGarmin.instances[0].token_stores == ["/tmp/garmin-tokens"]


@pytest.mark.parametrize(
    "error",
    [GarminConnectAuthenticationError("401 Unauthorized"), GarminConnectTooManyRequestsError("429 Too Many Requests")],
)
def test_failed_login_exits_with_the_reason(error):
    RecordingGarmin.login_error = error
    with pytest.raises(SystemExit, match=f"Login failed: {error}"):
        login.main()


@pytest.mark.parametrize("inline_tokens", ['{"di_token": "x"}', ' [{"di_token": "x"}]'])
def test_login_refuses_inline_tokens(monkeypatch, inline_tokens):
    monkeypatch.setenv("GARMINTOKENS", inline_tokens)
    with pytest.raises(SystemExit, match="unset it to log in"):
        login.main()
    assert RecordingGarmin.instances == []


def test_connect_with_saved_tokens_logs_in_with_the_token_store(monkeypatch):
    monkeypatch.setenv("GARMINTOKENS", "/tmp/garmin-tokens")
    login.connect_with_saved_tokens()
    garmin = RecordingGarmin.instances[0]
    assert (garmin.email, garmin.token_stores) == (None, ["/tmp/garmin-tokens"])
