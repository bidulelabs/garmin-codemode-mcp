from pathlib import Path

import pytest

from garmin_codemode_mcp.course_uploads import DELETE_COURSE_NOTE

GPX_TEXT = '<?xml version="1.0"?><gpx version="1.1"><trk><trkseg><trkpt lat="46.2" lon="6.1"/></trkseg></trk></gpx>'


def file_exists(path: str) -> bool:
    return Path(path).exists()


def import_course_script(*arguments: object) -> str:
    return f"return await import_course({', '.join(repr(argument) for argument in arguments)})"


async def test_gpx_text_is_saved_as_a_course_with_the_fields_garmin_requires(make_client, fake_garmin):
    async with make_client(allow_writes=True) as client:
        result = await client.call_tool("execute", {"code": import_course_script(GPX_TEXT, "running")})
    assert not result.is_error
    assert result.structured_content["result"] == {
        "courseId": 7,
        "courseName": "Name from the GPX",
        "distanceMeter": 1234.5,
        "elevationGainMeter": 58.4,
    }
    [(imported_path, imported_text)] = fake_garmin.imported_gpx_files
    assert imported_path.endswith(".gpx")
    assert imported_text == GPX_TEXT
    [created] = fake_garmin.created_courses
    assert created["courseName"] == "Name from the GPX"
    assert created["activityTypePk"] == 1
    assert created["rulePK"] == 2
    assert created["sourceTypeId"] == 3
    assert created["coordinateSystem"] == "WGS84"
    assert created["distanceMeter"] == 1234.5
    assert created["startPoint"] == created["geoPoints"][0]
    assert [name for name, _ in fake_garmin.calls] == ["import_course", "create_course"]


async def test_course_is_reported_saved_even_when_garmin_leaves_out_the_elevation(make_client, fake_garmin):
    fake_garmin.fields_missing_from_saved_course = ["elevationGainMeter"]
    async with make_client(allow_writes=True) as client:
        result = await client.call_tool("execute", {"code": import_course_script(GPX_TEXT, "running")})
    assert not result.is_error
    assert result.structured_content["result"] == {
        "courseId": 7,
        "courseName": "Name from the GPX",
        "distanceMeter": 1234.5,
        "elevationGainMeter": None,
    }


@pytest.mark.parametrize("text_start", ["\n  ", "\ufeff"])
async def test_gpx_text_with_leading_whitespace_or_byte_order_mark_is_not_taken_for_a_path(
    make_client, fake_garmin, text_start
):
    gpx_text = text_start + GPX_TEXT
    async with make_client(allow_writes=True) as client:
        result = await client.call_tool("execute", {"code": import_course_script(gpx_text, "running")})
    assert not result.is_error
    [(imported_path, imported_text)] = fake_garmin.imported_gpx_files
    assert imported_path.endswith(".gpx")
    assert imported_text == gpx_text


async def test_gpx_text_does_not_stay_on_disk(make_client, fake_garmin):
    async with make_client(allow_writes=True) as client:
        await client.call_tool("execute", {"code": import_course_script(GPX_TEXT, "running")})
    [(imported_path, _)] = fake_garmin.imported_gpx_files
    assert not file_exists(imported_path)


async def test_gpx_path_is_given_to_garmin_as_it_is(make_client, fake_garmin, tmp_path):
    gpx_file = tmp_path / "race.gpx"
    gpx_file.write_text(GPX_TEXT, encoding="utf-8")
    async with make_client(allow_writes=True) as client:
        result = await client.call_tool("execute", {"code": import_course_script(str(gpx_file), "running")})
    assert not result.is_error
    assert fake_garmin.imported_gpx_files == [(str(gpx_file), GPX_TEXT)]
    assert len(fake_garmin.created_courses) == 1


@pytest.mark.parametrize(
    ("activity_type", "activity_type_id"),
    [("running", 1), ("trail_running", 6), ("hiking", 3), ("road_biking", 10), ("mountain_biking", 5)],
)
async def test_activity_type_is_given_to_the_saved_course_as_the_id_garmin_uses(
    make_client, fake_garmin, activity_type, activity_type_id
):
    async with make_client(allow_writes=True) as client:
        await client.call_tool("execute", {"code": import_course_script(GPX_TEXT, activity_type)})
    assert fake_garmin.created_courses[0]["activityTypePk"] == activity_type_id


async def test_course_name_replaces_the_name_in_the_gpx(make_client, fake_garmin):
    code = f"return await import_course({GPX_TEXT!r}, 'trail_running', course_name='UTMB 2026')"
    async with make_client(allow_writes=True) as client:
        await client.call_tool("execute", {"code": code})
    assert fake_garmin.created_courses[0]["courseName"] == "UTMB 2026"


@pytest.mark.parametrize(
    ("arguments", "expected_error_text"),
    [
        ((GPX_TEXT, "swimming"), "activity_type must be one of"),
        ((GPX_TEXT, "walking"), "activity_type must be one of"),
        ((GPX_TEXT,), "activity_type"),
        ((None, "running"), "gpx must be GPX text or a file path"),
        (({"gpx": GPX_TEXT}, "running"), "gpx must be GPX text or a file path"),
    ],
)
async def test_invalid_arguments_fail_before_reaching_garmin(make_client, fake_garmin, arguments, expected_error_text):
    async with make_client(allow_writes=True) as client:
        result = await client.call_tool("execute", {"code": import_course_script(*arguments)})
    assert result.is_error
    assert expected_error_text in result.content[0].text
    assert fake_garmin.calls == []


@pytest.mark.parametrize(
    ("imported_course_changes", "expected_error_text"),
    [({"geoPoints": []}, "no track points"), ({"courseName": None}, "pass course_name")],
)
async def test_gpx_with_no_track_points_or_no_name_is_not_saved(
    make_client, fake_garmin, imported_course_changes, expected_error_text
):
    fake_garmin.imported_course_changes = imported_course_changes
    async with make_client(allow_writes=True) as client:
        result = await client.call_tool("execute", {"code": import_course_script(GPX_TEXT, "running")})
    assert result.is_error
    assert expected_error_text in result.content[0].text
    assert fake_garmin.created_courses == []


async def test_gpx_without_a_name_is_saved_under_the_given_course_name(make_client, fake_garmin):
    fake_garmin.imported_course_changes = {"courseName": None}
    code = f"return await import_course({GPX_TEXT!r}, 'running', course_name='Sunday loop')"
    async with make_client(allow_writes=True) as client:
        result = await client.call_tool("execute", {"code": code})
    assert not result.is_error
    assert fake_garmin.created_courses[0]["courseName"] == "Sunday loop"


async def test_describe_shows_import_course_taking_gpx_with_an_example(make_client):
    async with make_client(allow_writes=True) as client:
        described = (await client.call_tool("describe", {"names": ["import_course"]})).structured_content
    [method] = described["methods"]
    assert method["signature"].startswith("(gpx: str, activity_type: str, course_name")
    assert "trail_running" in method["docstring"]
    assert 'await import_course("' in method["docstring"]


async def test_describe_warns_that_a_new_course_cannot_be_deleted_at_once(make_client):
    async with make_client(allow_writes=True) as client:
        described = (await client.call_tool("describe", {"names": ["delete_course"]})).structured_content
    [method] = described["methods"]
    assert DELETE_COURSE_NOTE in method["docstring"]


async def test_import_course_stays_hidden_with_writes_off(make_client):
    async with make_client() as client:
        described = (await client.call_tool("describe", {"names": ["import_course"]})).structured_content
    assert described == {"methods": [], "unknown": ["import_course"]}
