import json

import pytest
from garminconnect.workout import RunningWorkout

from garmin_codemode_mcp.workout_uploads import RAW_UPLOAD_FIRST_LINE, RUNNING_WORKOUT_EXAMPLE


def upload_running_workout_script(workout: object) -> str:
    return f"return await upload_running_workout({workout!r})"


async def test_running_workout_given_as_a_dict_reaches_garmin_as_a_running_workout(make_client, fake_garmin):
    async with make_client(allow_writes=True) as client:
        result = await client.call_tool("execute", {"code": upload_running_workout_script(RUNNING_WORKOUT_EXAMPLE)})
    assert not result.is_error
    assert result.structured_content == {"result": {"workoutId": 42}}
    [uploaded] = fake_garmin.uploaded_workouts
    assert isinstance(uploaded, RunningWorkout)
    assert uploaded.to_dict() == RUNNING_WORKOUT_EXAMPLE


async def test_running_workout_can_be_passed_by_keyword(make_client, fake_garmin):
    code = f"return await upload_running_workout(workout={RUNNING_WORKOUT_EXAMPLE!r})"
    async with make_client(allow_writes=True) as client:
        result = await client.call_tool("execute", {"code": code})
    assert not result.is_error
    assert len(fake_garmin.uploaded_workouts) == 1


@pytest.mark.parametrize(
    ("workout", "expected_error_text"),
    [
        ({key: value for key, value in RUNNING_WORKOUT_EXAMPLE.items() if key != "workoutName"}, "workoutName"),
        ({**RUNNING_WORKOUT_EXAMPLE, "workoutSegments": [None]}, "workoutSegments"),
        ("5 x 3 min", "RunningWorkout"),
        (None, "RunningWorkout"),
    ],
)
async def test_invalid_workout_fails_before_reaching_garmin(make_client, fake_garmin, workout, expected_error_text):
    async with make_client(allow_writes=True) as client:
        result = await client.call_tool("execute", {"code": upload_running_workout_script(workout)})
    assert result.is_error
    assert expected_error_text in result.content[0].text
    assert fake_garmin.calls == []


async def test_describe_shows_workout_uploads_taking_a_dict_with_an_example(make_client):
    async with make_client(allow_writes=True) as client:
        described = (await client.call_tool("describe", {"names": ["upload_running_workout"]})).structured_content
    [method] = described["methods"]
    assert method["signature"] == "(workout: dict[str, Any]) -> dict[str, Any]"
    example = json.loads(method["docstring"].split("Example:\n", 1)[1])
    assert RunningWorkout.model_validate(example).to_dict() == example == RUNNING_WORKOUT_EXAMPLE


async def test_workout_uploads_stay_hidden_with_writes_off(make_client):
    async with make_client() as client:
        described = (await client.call_tool("describe", {"names": ["upload_running_workout"]})).structured_content
    assert described == {"methods": [], "unknown": ["upload_running_workout"]}


async def test_describe_gives_upload_workout_the_format_and_example(make_client):
    async with make_client(allow_writes=True) as client:
        described = (await client.call_tool("describe", {"names": ["upload_workout"]})).structured_content
    [method] = described["methods"]
    assert method["signature"].startswith("(workout_json: dict[str, Any] | list[Any] | str)")
    assert method["docstring"].startswith(RAW_UPLOAD_FIRST_LINE)
    assert json.loads(method["docstring"].split("Example:\n", 1)[1]) == RUNNING_WORKOUT_EXAMPLE


async def test_uploads_that_always_fail_stay_hidden_with_writes_on(make_client):
    async with make_client(allow_writes=True) as client:
        described = (
            await client.call_tool("describe", {"names": ["upload_walking_workout", "upload_hiking_workout"]})
        ).structured_content
    assert described == {"methods": [], "unknown": ["upload_walking_workout", "upload_hiking_workout"]}
