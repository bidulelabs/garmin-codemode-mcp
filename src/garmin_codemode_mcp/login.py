import getpass
import os
import sys
from collections.abc import Callable

from garminconnect import (
    Garmin,
    GarminConnectAuthenticationError,
    GarminConnectConnectionError,
    GarminConnectTooManyRequestsError,
)
from garminconnect.client import token_file_path

LOGIN_COMMAND = "garmin-codemode-mcp-login"
DEFAULT_TOKEN_DIRECTORY = "~/.garminconnect"
INLINE_TOKENS_MESSAGE = "GARMINTOKENS holds tokens, not a directory: unset it to log in."


def token_store() -> str:
    return os.environ.get("GARMINTOKENS") or DEFAULT_TOKEN_DIRECTORY


def token_store_holds_inline_tokens() -> bool:
    return token_store().lstrip().startswith(("{", "["))


def require_saved_login() -> None:
    if not (token_store_holds_inline_tokens() or token_file_path(token_store()).exists()):
        sys.exit(f"No saved Garmin login in {token_store()}: run `{LOGIN_COMMAND}` first.")


def connect_with_saved_tokens() -> Garmin:
    garmin = Garmin()
    garmin.login(token_store())
    return garmin


def log_in_and_save_tokens(email: str, password: str, ask_mfa_code: Callable[[], str]) -> None:
    Garmin(email=email, password=password, prompt_mfa=ask_mfa_code).login(token_store())


def ask_mfa_code() -> str:
    return input("Garmin MFA code: ").strip()


def main() -> None:
    if token_store_holds_inline_tokens():
        sys.exit(INLINE_TOKENS_MESSAGE)
    email = input("Garmin email: ").strip()
    password = getpass.getpass("Garmin password: ")
    try:
        log_in_and_save_tokens(email, password, ask_mfa_code)
    except (
        GarminConnectAuthenticationError,
        GarminConnectConnectionError,
        GarminConnectTooManyRequestsError,
    ) as error:
        sys.exit(f"Login failed: {error}")
    print(f"Logged in. Tokens saved in {token_store()}")


if __name__ == "__main__":
    main()
