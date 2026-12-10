import sys
from contextlib import asynccontextmanager

import httpx2
import pytest
import uvicorn
from conftest import run_script
from mcp import Client
from mcp.client.streamable_http import streamable_http_client
from mcp.server import MCPServer

from garmin_codemode_mcp import http_mode
from garmin_codemode_mcp.http_mode import (
    HTTP_TOKEN_ENV_VAR,
    MIN_HTTP_TOKEN_CHARS,
    StaticTokenVerifier,
    read_http_token,
)
from garmin_codemode_mcp.login import LOGIN_COMMAND
from garmin_codemode_mcp.server import build_server, main

HTTP_TOKEN = "a1" * 20
HTTP_PORT = 8765
MCP_URL = f"http://127.0.0.1:{HTTP_PORT}/mcp"
PING = {"jsonrpc": "2.0", "id": 1, "method": "ping"}
INITIALIZE = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "0"}},
}
JSON_HEADERS = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}


@pytest.fixture
def saved_login(tmp_path, monkeypatch):
    (tmp_path / "garmin_tokens.json").write_text("{}")
    monkeypatch.setenv("GARMINTOKENS", str(tmp_path))


@pytest.fixture
def http_token(monkeypatch):
    monkeypatch.setenv(HTTP_TOKEN_ENV_VAR, HTTP_TOKEN)


@pytest.fixture
def uvicorn_configs(monkeypatch):
    configs = []

    async def record_config(self, sockets=None):
        configs.append(self.config)

    monkeypatch.setattr(uvicorn.Server, "serve", record_config)
    return configs


@pytest.fixture
def http_app(monkeypatch, saved_login, http_token, uvicorn_configs):
    start_main(monkeypatch, "--http-port", str(HTTP_PORT))
    return uvicorn_configs[0].app


def start_main(monkeypatch, *arguments):
    monkeypatch.setattr(sys, "argv", ["garmin-codemode-mcp", *arguments])
    main()


@asynccontextmanager
async def http_client_of(app, headers):
    async with (
        app.router.lifespan_context(app),
        httpx2.AsyncClient(transport=httpx2.ASGITransport(app=app), headers=headers) as client,
    ):
        yield client


def bearer_header(token):
    return {"Authorization": f"Bearer {token}"}


def test_without_the_flag_the_server_stays_on_stdio_and_needs_no_token(monkeypatch, uvicorn_configs):
    transports = []
    monkeypatch.setattr(MCPServer, "run", lambda self, transport="stdio", **options: transports.append(transport))
    monkeypatch.delenv(HTTP_TOKEN_ENV_VAR, raising=False)
    start_main(monkeypatch)
    assert transports == ["stdio"]
    assert uvicorn_configs == []


def test_stdio_ignores_arguments_it_does_not_know(monkeypatch):
    transports = []
    monkeypatch.setattr(MCPServer, "run", lambda self, transport="stdio", **options: transports.append(transport))
    start_main(monkeypatch, "--launched-by-some-client")
    assert transports == ["stdio"]


def test_the_flag_serves_streamable_http_on_the_loopback_address_only(http_app, uvicorn_configs):
    assert len(uvicorn_configs) == 1
    assert uvicorn_configs[0].host == "127.0.0.1"
    assert uvicorn_configs[0].port == HTTP_PORT


@pytest.mark.usefixtures("saved_login")
def test_http_mode_refuses_to_start_without_a_token(monkeypatch, uvicorn_configs):
    monkeypatch.delenv(HTTP_TOKEN_ENV_VAR, raising=False)
    with pytest.raises(SystemExit, match=HTTP_TOKEN_ENV_VAR):
        start_main(monkeypatch, "--http-port", str(HTTP_PORT))
    assert uvicorn_configs == []


@pytest.mark.usefixtures("saved_login")
@pytest.mark.parametrize("short_token", ["", "secret", "x" * (MIN_HTTP_TOKEN_CHARS - 1)])
def test_http_mode_refuses_a_short_token(monkeypatch, uvicorn_configs, short_token):
    monkeypatch.setenv(HTTP_TOKEN_ENV_VAR, short_token)
    with pytest.raises(SystemExit, match=HTTP_TOKEN_ENV_VAR):
        start_main(monkeypatch, "--http-port", str(HTTP_PORT))
    assert uvicorn_configs == []


def test_token_of_the_minimum_length_is_accepted(monkeypatch):
    monkeypatch.setenv(HTTP_TOKEN_ENV_VAR, "x" * MIN_HTTP_TOKEN_CHARS)
    assert read_http_token() == "x" * MIN_HTTP_TOKEN_CHARS


@pytest.mark.usefixtures("http_token")
def test_http_mode_refuses_to_start_without_a_saved_login(monkeypatch, tmp_path, uvicorn_configs):
    monkeypatch.setenv("GARMINTOKENS", str(tmp_path))
    with pytest.raises(SystemExit, match=LOGIN_COMMAND):
        start_main(monkeypatch, "--http-port", str(HTTP_PORT))
    assert uvicorn_configs == []


@pytest.mark.usefixtures("http_token")
def test_http_mode_starts_when_the_tokens_are_inline(monkeypatch, uvicorn_configs):
    monkeypatch.setenv("GARMINTOKENS", '{"di_token": "x"}')
    start_main(monkeypatch, "--http-port", str(HTTP_PORT))
    assert len(uvicorn_configs) == 1


async def test_missing_or_wrong_token_gets_the_same_401_and_nothing_else(http_app):
    wrong_headers = [
        {},
        bearer_header("wrong"),
        bearer_header(""),
        bearer_header(HTTP_TOKEN[:-1]),
        bearer_header(HTTP_TOKEN + "x"),
        {"Authorization": f"Basic {HTTP_TOKEN}"},
        {"Authorization": HTTP_TOKEN},
    ]
    async with http_client_of(http_app, {}) as client:
        responses = [await client.post(MCP_URL, json=PING, headers=headers | JSON_HEADERS) for headers in wrong_headers]
    assert {response.status_code for response in responses} == {401}
    assert len({response.text for response in responses}) == 1
    assert HTTP_TOKEN not in responses[0].text


async def test_right_token_reaches_the_tools(http_app):
    async with (
        http_client_of(http_app, bearer_header(HTTP_TOKEN)) as client,
        Client(streamable_http_client(MCP_URL, http_client=client)) as mcp_client,
    ):
        tools = (await mcp_client.list_tools()).tools
        search_result = await mcp_client.call_tool("search", {"query": "sleep"})
        execute_result = await run_script(mcp_client, "return 6 * 7")
    assert [tool.name for tool in tools] == ["search", "describe", "execute"]
    assert any("sleep" in method for method in search_result.structured_content["methods"])
    assert execute_result.structured_content == {"result": 42}


async def test_each_request_stands_alone_and_is_answered_in_plain_json(http_app):
    async with http_client_of(http_app, bearer_header(HTTP_TOKEN)) as client:
        response = await client.post(MCP_URL, json=INITIALIZE, headers=JSON_HEADERS)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    assert "mcp-session-id" not in response.headers


@pytest.mark.parametrize(
    ("foreign_header", "refusal_status"),
    [({"Host": "quiet-lake-1234.trycloudflare.com"}, 421), ({"Origin": "https://evil.example"}, 403)],
)
async def test_right_token_does_not_open_the_server_to_a_foreign_host_or_origin(
    http_app, foreign_header, refusal_status
):
    headers = bearer_header(HTTP_TOKEN) | JSON_HEADERS | foreign_header
    async with http_client_of(http_app, {}) as client:
        response = await client.post(MCP_URL, json=PING, headers=headers)
    assert response.status_code == refusal_status


async def test_token_is_compared_in_constant_time(monkeypatch):
    compared = []
    compare_digest = http_mode.secrets.compare_digest

    def record_compare(first, second):
        compared.append((first, second))
        return compare_digest(first, second)

    monkeypatch.setattr(http_mode.secrets, "compare_digest", record_compare)
    verifier = StaticTokenVerifier(HTTP_TOKEN)
    assert await verifier.verify_token(HTTP_TOKEN) is not None
    assert await verifier.verify_token("wrong") is None
    assert compared == [(HTTP_TOKEN.encode(), HTTP_TOKEN.encode()), (b"wrong", HTTP_TOKEN.encode())]


async def test_expired_login_over_http_opens_no_login_page_and_names_the_login_command(
    fake_garmin, fake_login_page, opened_login_pages
):
    server = build_server(connect=lambda: fake_garmin, open_login_page=fake_login_page, http_token=HTTP_TOKEN)
    async with Client(server) as client:
        execute_result = await run_script(client, "await get_user_profile()")
    assert execute_result.is_error
    assert opened_login_pages == []
    assert LOGIN_COMMAND in execute_result.content[0].text
    assert "opened" not in execute_result.content[0].text
    assert "Never ask for the password in the chat" in execute_result.content[0].text


async def test_execute_description_promises_a_login_page_only_when_it_can_open(fake_garmin):
    async def execute_tool_description(**build_options):
        async with Client(build_server(connect=lambda: fake_garmin, **build_options)) as client:
            return next(tool for tool in (await client.list_tools()).tools if tool.name == "execute").description

    assert "login page" in await execute_tool_description()
    assert "login page" not in await execute_tool_description(http_token=HTTP_TOKEN)
