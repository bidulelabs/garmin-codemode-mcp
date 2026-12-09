import getpass
import os
import sys

from garminconnect import (
    Garmin,
    GarminConnectAuthenticationError,
    GarminConnectConnectionError,
    GarminConnectTooManyRequestsError,
)

DEFAULT_TOKEN_DIRECTORY = "~/.garminconnect"


def token_store() -> str:
    return os.environ.get("GARMINTOKENS") or DEFAULT_TOKEN_DIRECTORY


def connect_with_saved_tokens() -> Garmin:
    garmin = Garmin()
    garmin.login(token_store())
    return garmin


def ask_mfa_code() -> str:
    return input("Garmin MFA code: ").strip()


def main() -> None:
    if token_store().lstrip().startswith(("{", "[")):
        sys.exit("GARMINTOKENS holds tokens, not a directory: unset it to log in.")
    email = input("Garmin email: ").strip()
    password = getpass.getpass("Garmin password: ")
    garmin = Garmin(email=email, password=password, prompt_mfa=ask_mfa_code)
    try:
        garmin.login(token_store())
    except (
        GarminConnectAuthenticationError,
        GarminConnectConnectionError,
        GarminConnectTooManyRequestsError,
    ) as error:
        sys.exit(f"Login failed: {error}")
    print(f"Logged in. Tokens saved in {token_store()}")


if __name__ == "__main__":
    main()
