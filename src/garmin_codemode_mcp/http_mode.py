import argparse
import os
import secrets
import sys

from mcp.server.auth.provider import AccessToken
from mcp.server.auth.settings import AuthSettings

from garmin_codemode_mcp.login_page import LOOPBACK_ADDRESS

HTTP_TOKEN_ENV_VAR = "GARMIN_CODEMODE_HTTP_TOKEN"
MIN_HTTP_TOKEN_CHARS = 32
BEARER_AUTH_SETTINGS = AuthSettings(issuer_url=f"http://{LOOPBACK_ADDRESS}", resource_server_url=None)


class StaticTokenVerifier:
    def __init__(self, token: str) -> None:
        self._token = token.encode()

    async def verify_token(self, token: str) -> AccessToken | None:
        if secrets.compare_digest(token.encode(), self._token):
            return AccessToken(token=token, client_id="static-token", scopes=[])
        return None


def http_port_from_command_line() -> int | None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--http-port",
        type=int,
        help=f"serve streamable HTTP on 127.0.0.1 at this port instead of stdio; needs {HTTP_TOKEN_ENV_VAR}",
    )
    known_arguments, _ = parser.parse_known_args()
    return known_arguments.http_port


def read_http_token() -> str:
    token = os.environ.get(HTTP_TOKEN_ENV_VAR, "")
    if len(token) < MIN_HTTP_TOKEN_CHARS:
        sys.exit(f"Set {HTTP_TOKEN_ENV_VAR} to a secret of at least {MIN_HTTP_TOKEN_CHARS} characters.")
    return token
