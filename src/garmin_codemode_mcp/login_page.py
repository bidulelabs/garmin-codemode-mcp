import html
import logging
import queue
import secrets
import threading
import webbrowser
from collections.abc import Callable
from enum import StrEnum
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

from garminconnect import (
    GarminConnectAuthenticationError,
    GarminConnectConnectionError,
    GarminConnectTooManyRequestsError,
)

from garmin_codemode_mcp.login import log_in_and_save_tokens, token_store

LOGIN_PAGE_LIFETIME_SECONDS = 600.0
MFA_CODE_WAIT_SECONDS = 300.0
MAX_FORM_BYTES = 4096
REQUEST_TIMEOUT_SECONDS = 10.0
LOOPBACK_ADDRESS = "127.0.0.1"

logger = logging.getLogger("garmin_codemode_mcp")


class LoginOutcome(StrEnum):
    LOGGED_IN = "logged_in"
    MFA_NEEDED = "mfa_needed"
    REFUSED = "refused"
    RATE_LIMITED = "rate_limited"
    CONNECTION_FAILED = "connection_failed"
    UNEXPECTED_ERROR = "unexpected_error"


FAILURE_MESSAGES = {
    LoginOutcome.REFUSED: "Garmin refused the login: check the email, password and MFA code.",
    LoginOutcome.RATE_LIMITED: "Garmin is rate limiting logins: wait a few minutes, then try again.",
    LoginOutcome.CONNECTION_FAILED: "Could not reach Garmin: check the internet connection, then try again.",
    LoginOutcome.UNEXPECTED_ERROR: "The login failed for an unexpected reason: try again.",
}
BLANK_CREDENTIALS_MESSAGE = "Enter the email and the password."
BLANK_MFA_CODE_MESSAGE = "Enter the code Garmin sent you."
ENDED_ATTEMPT_MESSAGE = "That login ended: enter the email and the password again."
LOGIN_RUNNING_MESSAGE = "A login is already running: wait a few seconds, then try again."

PAGE_STYLE = (
    "body{font:16px system-ui,sans-serif;max-width:26rem;margin:4rem auto;padding:0 1rem}"
    "label{display:block;margin-top:1rem}input{width:100%;padding:.5rem;box-sizing:border-box;font-size:1rem}"
    "button{margin-top:1.5rem;padding:.6rem 1.2rem;font-size:1rem}.error{color:#b00020}.note{color:#555}"
)
PAGE_SECURITY_HEADERS = {
    "Cache-Control": "no-store",
    "Referrer-Policy": "same-origin",
    "Content-Security-Policy": (
        "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'"
    ),
}


def render_page(body: str) -> bytes:
    return (
        "<!doctype html><html lang=en><meta charset=utf-8>"
        "<meta name=viewport content='width=device-width,initial-scale=1'>"
        f"<title>Garmin login</title><style>{PAGE_STYLE}</style><body>{body}</body></html>"
    ).encode()


def render_error(message: str) -> str:
    return f'<p class="error" role="alert">{html.escape(message)}</p>' if message else ""


def render_credentials_form(message: str = "", email: str = "") -> bytes:
    return render_page(
        "<h1>Log in to Garmin</h1>"
        '<p class="note">Your password goes from this page to Garmin only. The AI assistant never sees it, '
        f"and it is not saved: only the login tokens are, in {html.escape(token_store())}.</p>"
        f"{render_error(message)}"
        '<form method="post" autocomplete="on">'
        '<label>Garmin email<input name="email" type="email" autocomplete="username" required '
        f'value="{html.escape(email, quote=True)}"></label>'
        '<label>Garmin password<input name="password" type="password" autocomplete="current-password" '
        "required></label>"
        "<button>Log in</button></form>"
    )


def render_mfa_form(page_path: str, message: str = "") -> bytes:
    return render_page(
        "<h1>Enter your Garmin code</h1>"
        f"{render_error(message)}"
        f'<form method="post" action="{page_path}/mfa">'
        '<label>MFA code<input name="code" inputmode="numeric" autocomplete="one-time-code" required></label>'
        "<button>Continue</button></form>"
    )


def render_logged_in() -> bytes:
    return render_page("<h1>Logged in</h1><p>You can close this tab and go back to the chat.</p>")


class LoginAttempt:
    def __init__(self) -> None:
        self._outcomes: queue.Queue[LoginOutcome] = queue.Queue()
        self._mfa_codes: queue.Queue[str] = queue.Queue(maxsize=1)
        self._waiting_for_mfa_code = threading.Event()
        self._finished = threading.Event()

    @property
    def is_running(self) -> bool:
        return not self._finished.is_set()

    @property
    def is_waiting_for_mfa_code(self) -> bool:
        return self._waiting_for_mfa_code.is_set()

    def start(self, email: str, password: str) -> None:
        threading.Thread(target=self._log_in, args=(email, password), daemon=True).start()

    def next_outcome(self) -> LoginOutcome:
        return self._outcomes.get()

    def submit_mfa_code(self, code: str) -> bool:
        if not self._waiting_for_mfa_code.is_set():
            return False
        self._waiting_for_mfa_code.clear()
        try:
            self._mfa_codes.put_nowait(code)
        except queue.Full:
            return False
        return True

    def _ask_mfa_code(self) -> str:
        self._waiting_for_mfa_code.set()
        self._outcomes.put(LoginOutcome.MFA_NEEDED)
        return self._mfa_codes.get(timeout=MFA_CODE_WAIT_SECONDS)

    def _log_in(self, email: str, password: str) -> None:
        try:
            log_in_and_save_tokens(email, password, self._ask_mfa_code)
            outcome = LoginOutcome.LOGGED_IN
        except GarminConnectAuthenticationError:
            outcome = LoginOutcome.REFUSED
        except GarminConnectTooManyRequestsError:
            outcome = LoginOutcome.RATE_LIMITED
        except GarminConnectConnectionError:
            outcome = LoginOutcome.CONNECTION_FAILED
        except Exception as error:
            logger.warning("login page: unexpected %s", type(error).__name__)
            outcome = LoginOutcome.UNEXPECTED_ERROR
        self._waiting_for_mfa_code.clear()
        self._finished.set()
        self._outcomes.put(outcome)


class LoginPage:
    def __init__(
        self,
        open_browser: Callable[[str], bool] = webbrowser.open,
        lifetime_seconds: float = LOGIN_PAGE_LIFETIME_SECONDS,
    ) -> None:
        self._open_browser = open_browser
        self._lifetime_seconds = lifetime_seconds
        self._lock = threading.Lock()
        self._running: tuple[ThreadingHTTPServer, threading.Timer] | None = None
        self.token = ""
        self.port = 0
        self.url = ""
        self.attempt: LoginAttempt | None = None

    @property
    def is_open(self) -> bool:
        return self._running is not None

    def open(self) -> str:
        with self._lock:
            if self._running is None:
                self.token = secrets.token_urlsafe(32)
                self.attempt = None
                server = ThreadingHTTPServer((LOOPBACK_ADDRESS, 0), partial(LoginRequestHandler, page=self))
                self.port = server.server_port
                self.url = f"http://{LOOPBACK_ADDRESS}:{self.port}/login/{self.token}"
                threading.Thread(target=server.serve_forever, daemon=True).start()
                expiry = threading.Timer(self._lifetime_seconds, self.close)
                expiry.daemon = True
                expiry.start()
                self._running = server, expiry
            url = self.url
        self._open_browser(url)
        return url

    def close(self) -> None:
        with self._lock:
            running, self._running = self._running, None
        if running is None:
            return
        server, expiry = running
        expiry.cancel()
        server.shutdown()
        server.server_close()


class LoginRequestHandler(BaseHTTPRequestHandler):
    timeout = REQUEST_TIMEOUT_SECONDS

    def __init__(self, *args, page: LoginPage, **kwargs) -> None:
        self.page = page
        super().__init__(*args, **kwargs)

    def log_message(self, format: str, *args) -> None:
        pass

    def do_GET(self) -> None:
        if self._is_request_to_this_page(""):
            self._send(200, render_credentials_form())
        else:
            self._send_not_found()

    def do_POST(self) -> None:
        if self._is_request_to_this_page(""):
            self._handle_credentials(self._read_form())
        elif self._is_request_to_this_page("/mfa"):
            self._handle_mfa_code(self._read_form())
        else:
            self._send_not_found()

    @property
    def _page_path(self) -> str:
        return f"/login/{self.page.token}"

    def _is_request_to_this_page(self, path_end: str) -> bool:
        own_host = f"{LOOPBACK_ADDRESS}:{self.page.port}"
        if self.headers.get("Host") != own_host or self.headers.get("Origin") not in (None, f"http://{own_host}"):
            return False
        return secrets.compare_digest(self.path.encode(), f"{self._page_path}{path_end}".encode())

    def _read_form(self) -> dict[str, str] | None:
        length_text = self.headers.get("Content-Length", "")
        if not (length_text.isascii() and length_text.isdigit()) or not 0 < int(length_text) <= MAX_FORM_BYTES:
            return None
        fields = parse_qs(self.rfile.read(int(length_text)).decode(errors="replace"))
        return {name: values[0] for name, values in fields.items()}

    def _handle_credentials(self, form: dict[str, str] | None) -> None:
        if form is None:
            self._send_not_found()
            return
        email, password = form.get("email", "").strip(), form.get("password", "")
        if not email or not password:
            self._send(200, render_credentials_form(BLANK_CREDENTIALS_MESSAGE, email))
            return
        running_attempt = self.page.attempt
        if running_attempt is not None and running_attempt.is_running:
            if running_attempt.is_waiting_for_mfa_code:
                self._send(200, render_mfa_form(self._page_path))
            else:
                self._send(200, render_credentials_form(LOGIN_RUNNING_MESSAGE, email))
            return
        attempt = LoginAttempt()
        self.page.attempt = attempt
        attempt.start(email, password)
        self._send_outcome(attempt.next_outcome(), email)

    def _handle_mfa_code(self, form: dict[str, str] | None) -> None:
        if form is None:
            self._send_not_found()
            return
        attempt = self.page.attempt
        code = form.get("code", "").strip()
        if attempt is None:
            self._send(200, render_credentials_form(ENDED_ATTEMPT_MESSAGE))
        elif not code:
            self._send(200, render_mfa_form(self._page_path, BLANK_MFA_CODE_MESSAGE))
        elif not attempt.submit_mfa_code(code):
            self._send(200, render_credentials_form(ENDED_ATTEMPT_MESSAGE))
        else:
            self._send_outcome(attempt.next_outcome(), "")

    def _send_outcome(self, outcome: LoginOutcome, email: str) -> None:
        if outcome is LoginOutcome.LOGGED_IN:
            self.page.close()
            self._send(200, render_logged_in())
        elif outcome is LoginOutcome.MFA_NEEDED:
            self._send(200, render_mfa_form(self._page_path))
        else:
            self._send(200, render_credentials_form(FAILURE_MESSAGES[outcome], email))

    def _send_not_found(self) -> None:
        self._send(404, b"Not found", content_type="text/plain; charset=utf-8")

    def _send(self, status: int, body: bytes, content_type: str = "text/html; charset=utf-8") -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        for name, value in PAGE_SECURITY_HEADERS.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)
