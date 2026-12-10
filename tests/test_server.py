import asyncio
import json
import logging
from importlib import metadata
from itertools import pairwise
from typing import Any, cast

import pytest
from conftest import FAKE_LOGIN_URL, run_script
from garminconnect.client.transport import _EmptyJSONResp
from mcp import Client

from garmin_codemode_mcp import server as server_module
from garmin_codemode_mcp.login import INLINE_TOKENS_MESSAGE
from garmin_codemode_mcp.server import (
    ALLOW_WRITES_ENV_VAR,
    SERVER_INSTRUCTIONS,
    build_server,
    exposed_methods,
    result_shape,
    writes_allowed,
)

MAX_TOOLS_LIST_CHARS = 6_000


async def test_tool_list_is_exactly_search_describe_execute(make_client):
    async with make_client() as client:
        tools = (await client.list_tools()).tools
    assert [tool.name for tool in tools] == ["search", "describe", "execute"]
    assert all(tool.title and tool.output_schema["type"] == "object" for tool in tools)


async def test_read_mode_annotations(make_client):
    async with make_client() as client:
        annotations = {tool.name: tool.annotations for tool in (await client.list_tools()).tools}
    assert all(a.read_only_hint and a.idempotent_hint and not a.destructive_hint for a in annotations.values())
    assert annotations["execute"].open_world_hint
    assert not annotations["search"].open_world_hint


async def test_write_mode_marks_execute_destructive(make_client):
    async with make_client(allow_writes=True) as client:
        execute = next(tool for tool in (await client.list_tools()).tools if tool.name == "execute")
    assert execute.annotations.destructive_hint
    assert not execute.annotations.read_only_hint
    assert not execute.annotations.idempotent_hint


async def test_tool_list_stays_small(make_client):
    async with make_client() as client:
        tools = (await client.list_tools()).tools
    assert len(json.dumps([tool.model_dump(mode="json", exclude_none=True) for tool in tools])) < MAX_TOOLS_LIST_CHARS


async def test_every_tool_parameter_has_a_description(make_client):
    async with make_client() as client:
        tools = (await client.list_tools()).tools
    parameters = {
        (tool.name, name): schema for tool in tools for name, schema in tool.input_schema["properties"].items()
    }
    assert set(parameters) == {("search", "query"), ("describe", "names"), ("execute", "code")}
    assert all(schema.get("description", "").strip() for schema in parameters.values())


async def test_instructions_are_short_and_sent(make_client):
    async with make_client() as client:
        assert client.instructions == SERVER_INSTRUCTIONS
        assert client.server_info.version == metadata.version("garmin-codemode-mcp")
    assert len(SERVER_INSTRUCTIONS) < 512


@pytest.mark.parametrize(("value", "expected"), [("1", True), ("0", False), ("", True)])
def test_writes_turned_off_only_with_0(monkeypatch, value, expected):
    monkeypatch.setenv(ALLOW_WRITES_ENV_VAR, value)
    assert writes_allowed() is expected


def test_writes_allowed_without_variable(monkeypatch):
    monkeypatch.delenv(ALLOW_WRITES_ENV_VAR, raising=False)
    assert writes_allowed()


async def test_search_ranks_name_matches_first(make_client):
    async with make_client() as client:
        lines = (await client.call_tool("search", {"query": "hrv"})).structured_content["methods"]
    assert lines[0].startswith("get_hrv_data(cdate: str)")


async def test_search_hides_write_methods_in_read_mode(make_client):
    async with make_client() as client:
        lines = (await client.call_tool("search", {"query": "delete activity"})).structured_content["methods"]
    assert lines
    assert not any(line.startswith("delete_") for line in lines)


async def test_search_shows_write_methods_when_allowed(make_client):
    async with make_client(allow_writes=True) as client:
        lines = (await client.call_tool("search", {"query": "delete activity"})).structured_content["methods"]
    assert any(line.startswith("delete_activity(") for line in lines)


async def test_search_never_lists_blocked_methods(make_client):
    async with make_client(allow_writes=True) as client:
        lines = (await client.call_tool("search", {"query": "download connectapi login"})).structured_content["methods"]
    assert not any(line.split("(")[0] in {"download_activity", "connectapi", "login"} for line in lines)


async def test_describe_returns_docstring_and_shape(make_client):
    async with make_client() as client:
        described = (await client.call_tool("describe", {"names": ["get_activities_by_date"]})).structured_content
    method = described["methods"][0]
    assert method["name"] == "get_activities_by_date"
    assert "startdate" in method["signature"]
    assert method["result_shape"].startswith("[{")
    assert described["unknown"] == []


async def test_hidden_write_method_answers_like_a_missing_one(make_client):
    async with make_client() as client:
        hidden = (await client.call_tool("describe", {"names": ["delete_activity"]})).structured_content
        missing = (await client.call_tool("describe", {"names": ["no_such_method"]})).structured_content
    assert hidden == {"methods": [], "unknown": ["delete_activity"]}
    assert missing == {"methods": [], "unknown": ["no_such_method"]}


async def test_describe_write_method_when_allowed_says_shape_not_recorded(make_client):
    async with make_client(allow_writes=True) as client:
        described = (await client.call_tool("describe", {"names": ["delete_activity"]})).structured_content
    assert described["methods"][0]["result_shape"].startswith("not recorded")


async def test_execute_returns_the_script_value(make_client):
    async with make_client() as client:
        result = await run_script(client, 'h = await get_hrv_data(cdate="2026-12-01")\nreturn h["hrvSummary"]')
    assert not result.is_error
    assert result.structured_content == {"result": {"calendarDate": "2026-12-01", "lastNightAvg": 67}}
    assert json.loads(result.content[0].text) == result.structured_content


async def test_execute_returns_printed_output(make_client):
    async with make_client() as client:
        result = await run_script(client, 'print("checked")\n1')
    assert result.structured_content == {"result": 1, "printed": "checked\n"}


async def test_garmin_error_reaches_the_script_with_its_message(make_client):
    async with make_client() as client:
        result = await run_script(client, "await get_activity(5)")
    assert result.is_error
    assert "Activity 5 not found" in result.content[0].text


async def test_script_can_catch_a_garmin_error(make_client):
    async with make_client() as client:
        code = "try:\n    await get_activity(5)\nexcept Exception as error:\n    caught = str(error)\nreturn caught"
        result = await run_script(client, code)
    assert result.structured_content == {"result": "Activity 5 not found"}


async def test_rate_limit_stops_the_script_even_when_caught(make_client, fake_garmin):
    code = (
        "for call in [get_sleep_data, get_hrv_data]:\n"
        "    try:\n"
        '        await call("2026-12-01")\n'
        "    except Exception:\n"
        "        pass\n"
        "return 1"
    )
    async with make_client() as client:
        result = await run_script(client, code)
    assert result.is_error
    assert "rate limit" in result.content[0].text
    assert [name for name, _ in fake_garmin.calls] == ["get_sleep_data"]


async def test_expired_login_opens_the_login_page_without_giving_its_url_or_the_error(
    make_client, opened_login_pages, caplog
):
    caplog.set_level(logging.DEBUG)
    async with make_client() as client:
        result = await run_script(client, "await get_user_profile()")
    assert result.is_error
    assert opened_login_pages == [FAKE_LOGIN_URL]
    assert FAKE_LOGIN_URL not in result.content[0].text
    assert "login page opened in the user's browser" in result.content[0].text
    assert "Never ask for the password in the chat" in result.content[0].text
    assert "garmin-codemode-mcp-login" in result.content[0].text
    assert "secret-refresh-token" not in result.content[0].text
    assert "secret-refresh-token" not in caplog.text


async def test_expired_login_with_inline_tokens_opens_no_login_page(make_client, opened_login_pages, monkeypatch):
    monkeypatch.setenv("GARMINTOKENS", '{"di_token": "x"}')
    async with make_client() as client:
        result = await run_script(client, "await get_user_profile()")
    assert result.is_error
    assert INLINE_TOKENS_MESSAGE in result.content[0].text
    assert opened_login_pages == []


async def test_next_execute_logs_in_again_after_an_expired_login(fake_garmin, fake_login_page):
    connections = []

    def connect():
        connections.append(fake_garmin)
        return fake_garmin

    async with Client(build_server(connect=connect, open_login_page=fake_login_page)) as client:
        await run_script(client, "await get_user_profile()")
        result = await run_script(client, 'await get_hrv_data("2026-12-01")\n1')
    assert not result.is_error
    assert len(connections) == 2


def test_read_method_missing_from_the_recorded_shapes_is_hidden_until_writes_are_on():
    shapes_without_hrv = {"shapes": {"get_stats": {}}, "not_recorded": {"get_activity": "no sample"}}
    assert set(exposed_methods(False, shapes_without_hrv)) == {"get_stats", "get_activity"}
    assert "get_hrv_data" in exposed_methods(True, shapes_without_hrv)


async def test_write_method_is_unknown_in_read_mode(make_client, fake_garmin):
    async with make_client() as client:
        result = await run_script(client, "await delete_activity(7)")
    assert "NameError" in result.content[0].text
    assert fake_garmin.deleted_activity_ids == []


async def test_write_method_runs_when_allowed(make_client, fake_garmin):
    async with make_client(allow_writes=True) as client:
        result = await run_script(client, "await delete_activity(7)")
    assert not result.is_error
    assert fake_garmin.deleted_activity_ids == [7]


class GarminReturningNoContentResponses:
    def delete_activity(self, activity_id):
        return _EmptyJSONResp()

    def delete_weigh_in(self, weight_pk, cdate):
        return _EmptyJSONResp()

    def set_gear_default(self, activityType, gearUUID):
        return _EmptyJSONResp()


@pytest.mark.parametrize(
    "call",
    ["delete_activity(7)", 'delete_weigh_in(9, "2026-12-09")', 'set_gear_default("RUNNING", "gear-1")'],
)
async def test_no_content_response_reaches_the_script_as_none(call):
    server = build_server(connect=lambda: cast(Any, GarminReturningNoContentResponses()), allow_writes=True)
    async with Client(server) as client:
        result = await run_script(client, f"return await {call}")
    assert result.structured_content == {"result": None}


async def test_blocked_method_is_unknown_even_when_writes_allowed(make_client):
    async with make_client(allow_writes=True) as client:
        result = await run_script(client, 'await connectapi("/userprofile-service/socialProfile")')
    assert "NameError" in result.content[0].text


async def test_parse_activity_detail_metrics_is_available(make_client):
    code = (
        "rows = parse_activity_detail_metrics(await get_activity_details(1))\n"
        "return [row['directHeartRate'] for row in rows]"
    )
    async with make_client() as client:
        result = await run_script(client, code)
    assert result.structured_content == {"result": [120.0, 130.0]}


async def test_calls_started_together_run_one_after_another(make_client, fake_garmin, monkeypatch):
    monkeypatch.setattr(server_module, "SECONDS_BETWEEN_GARMIN_CALLS", 0.05)
    code = 'import asyncio\nawait asyncio.gather(*[get_hrv_data("2026-12-01") for _ in range(6)])\n1'
    async with make_client() as client:
        result = await run_script(client, code)
    assert not result.is_error
    times = [at for _, at in fake_garmin.calls]
    assert len(times) == 6
    assert min(later - earlier for earlier, later in pairwise(times)) >= 0.045


async def test_call_cap_refuses_extra_calls(make_client, fake_garmin, monkeypatch):
    monkeypatch.setattr(server_module, "MAX_GARMIN_CALLS_PER_EXECUTE", 3)
    async with make_client() as client:
        result = await run_script(client, 'for _ in range(4):\n    await get_hrv_data("2026-12-01")')
    assert "more than 3 Garmin calls" in result.content[0].text
    assert len(fake_garmin.calls) == 3


async def test_call_cap_allows_calls_up_to_the_cap(make_client, monkeypatch):
    monkeypatch.setattr(server_module, "MAX_GARMIN_CALLS_PER_EXECUTE", 3)
    async with make_client() as client:
        result = await run_script(client, 'for _ in range(3):\n    await get_hrv_data("2026-12-01")\n1')
    assert not result.is_error


async def test_slow_garmin_call_is_stopped_by_the_timeout(make_client, monkeypatch):
    monkeypatch.setattr(server_module, "EXECUTE_TIMEOUT_SECONDS", 0.5)
    async with make_client() as client:
        result = await run_script(client, 'await get_stats("2026-12-01")')
    assert result.is_error
    assert "longer than" in result.content[0].text


async def test_endless_loop_is_stopped_by_the_sandbox(make_client, monkeypatch):
    monkeypatch.setattr(server_module, "SANDBOX_COMPUTE_SECONDS", 0.5)
    async with make_client() as client:
        result = await run_script(client, "while True:\n    pass")
    assert result.is_error
    assert "time limit" in result.content[0].text


async def test_next_execute_after_a_rate_limit_does_not_call_garmin(make_client, fake_garmin):
    async with make_client() as client:
        await run_script(client, 'await get_sleep_data("2026-12-01")')
        result = await run_script(client, 'await get_hrv_data("2026-12-01")')
    assert "rate limit" in result.content[0].text
    assert [name for name, _ in fake_garmin.calls] == ["get_sleep_data"]


async def test_execute_after_the_cooldown_calls_garmin_again(make_client, monkeypatch):
    monkeypatch.setattr(server_module, "RATE_LIMIT_COOLDOWN_SECONDS", 0)
    async with make_client() as client:
        await run_script(client, 'await get_sleep_data("2026-12-01")')
        result = await run_script(client, 'await get_hrv_data("2026-12-01")\n1')
    assert not result.is_error


async def test_garmin_method_not_awaited_is_refused(make_client):
    async with make_client() as client:
        result = await run_script(client, '{"hrv": get_hrv_data("2026-12-01")}')
    assert result.is_error
    assert "await every Garmin method" in result.content[0].text


async def test_oversized_output_is_refused(make_client, monkeypatch):
    monkeypatch.setattr(server_module, "MAX_OUTPUT_CHARS", 100)
    async with make_client() as client:
        result = await run_script(client, 'return "x" * 200')
    assert result.is_error
    assert "over the 100 limit" in result.content[0].text


async def test_output_under_the_cap_passes(make_client, monkeypatch):
    monkeypatch.setattr(server_module, "MAX_OUTPUT_CHARS", 100)
    async with make_client() as client:
        result = await run_script(client, 'return "x" * 50')
    assert not result.is_error


@pytest.mark.parametrize(
    ("code", "refusal"),
    [
        ('open("/etc/passwd").read()', "PermissionError"),
        ('import os\nos.environ.get("HOME")', "'os.environ' is not supported"),
        ('import socket\nsocket.create_connection(("example.com", 80))', "No module named 'socket'"),
        ('import subprocess\nsubprocess.run(["ls"])', "No module named 'subprocess'"),
    ],
)
async def test_sandbox_reaches_no_file_environment_or_network(make_client, code, refusal):
    async with make_client() as client:
        result = await run_script(client, code)
    assert result.is_error
    assert refusal in result.content[0].text


async def test_syntax_error_is_reported(make_client):
    async with make_client() as client:
        result = await run_script(client, "def (")
    assert result.is_error
    assert "SyntaxError" in result.content[0].text


async def test_failed_execute_logs_the_same_fields_as_a_successful_one(make_client, caplog):
    caplog.set_level(logging.INFO, logger="garmin_codemode_mcp")
    async with make_client() as client:
        await run_script(client, 'await get_hrv_data("2026-12-01")\n1')
        await run_script(client, "await get_activity(5)")
    lines = [r.getMessage() for r in caplog.records if r.name == "garmin_codemode_mcp"]
    assert len(lines) == 2
    assert "outcome=ok" in lines[0]
    assert "outcome=MontyRuntimeError" in lines[1]
    for line in lines:
        assert "garmin_calls=1" in line
        assert "code_chars=" in line
        assert "output_chars=" in line
        assert "get_activity" not in line


@pytest.mark.parametrize("code", ["return {(2026, 49): 3}", 'return float("nan")'])
async def test_value_that_is_not_json_is_refused(make_client, code):
    async with make_client() as client:
        result = await run_script(client, code)
    assert result.is_error
    assert "not JSON" in result.content[0].text


@pytest.mark.parametrize(
    ("code", "expected_outcome", "patched_constant"),
    [
        ('await get_sleep_data("2026-12-01")', "garmin_stopped", None),
        ('await get_stats("2026-12-01")', "timeout", ("EXECUTE_TIMEOUT_SECONDS", 0.5)),
        ('return "x" * 200', "output_too_large", ("MAX_OUTPUT_CHARS", 100)),
        ("return {(1, 2): 3}", "not_json", None),
        ('get_hrv_data("2026-12-01")', "not_awaited", None),
        ("def (", "MontySyntaxError", None),
    ],
)
async def test_each_failed_execute_logs_its_outcome(
    make_client, caplog, monkeypatch, code, expected_outcome, patched_constant
):
    if patched_constant:
        monkeypatch.setattr(server_module, *patched_constant)
    caplog.set_level(logging.INFO, logger="garmin_codemode_mcp")
    async with make_client() as client:
        result = await run_script(client, code)
    assert result.is_error
    [line] = [r.getMessage() for r in caplog.records if r.name == "garmin_codemode_mcp"]
    assert f"outcome={expected_outcome} " in line
    assert "code_chars=" in line
    assert "garmin_calls=" in line


async def test_search_returns_at_most_the_limit(make_client):
    async with make_client() as client:
        lines = (await client.call_tool("search", {"query": "activity"})).structured_content["methods"]
    assert len(lines) == server_module.SEARCH_RESULT_LIMIT


async def test_describe_lists_a_repeated_name_once(make_client):
    async with make_client() as client:
        described = (await client.call_tool("describe", {"names": ["get_hrv_data", "get_hrv_data"]})).structured_content
    assert [method["name"] for method in described["methods"]] == ["get_hrv_data"]


def test_long_shape_is_cut():
    recorded = {"shapes": {"get_devices": "{" + "capable: bool, " * 1000 + "}"}, "not_recorded": {}}
    shape = result_shape("get_devices", recorded)
    assert len(shape) < server_module.MAX_DESCRIBED_SHAPE_CHARS + 100
    assert shape.endswith("return the keys you need from one result)")


def test_short_shape_is_kept_whole():
    recorded = {"shapes": {"get_hrv_data": "{hrvSummary: {lastNightAvg: int}}"}, "not_recorded": {}}
    assert result_shape("get_hrv_data", recorded) == "{hrvSummary: {lastNightAvg: int}}"


def test_shape_not_recorded_gives_the_reason():
    recorded = {"shapes": {}, "not_recorded": {"get_ecg": "no sample value for ecg_id"}}
    assert result_shape("get_ecg", recorded).startswith("not recorded (no sample value for ecg_id)")


def test_method_newer_than_the_recording_says_so():
    assert result_shape("get_new_metric", {"shapes": {}, "not_recorded": {}}).startswith(
        "not recorded (not recorded for this garminconnect version)"
    )


async def test_detail_metrics_over_the_limit_are_refused(make_client, monkeypatch):
    monkeypatch.setattr(server_module, "MAX_DETAIL_METRIC_VALUES", 3)
    code = "parse_activity_detail_metrics(await get_activity_details(1))"
    async with make_client() as client:
        result = await run_script(client, code)
    assert result.is_error
    assert "4 metric values, over the 3 limit" in result.content[0].text


async def test_queued_call_is_refused_once_its_execute_has_timed_out(make_client, fake_garmin, monkeypatch):
    monkeypatch.setattr(server_module, "EXECUTE_TIMEOUT_SECONDS", 0.5)
    async with make_client(allow_writes=True) as client:
        slow_read = asyncio.create_task(run_script(client, 'await get_stats("2026-12-01")'))
        await asyncio.sleep(0.1)
        second = await run_script(client, "await delete_activity(7)")
        first = await slow_read
        await asyncio.sleep(2.5)
    assert first.is_error
    assert second.is_error
    assert fake_garmin.deleted_activity_ids == []
