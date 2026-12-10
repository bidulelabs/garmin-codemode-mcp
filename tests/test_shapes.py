import json
import re
from datetime import date
from importlib import metadata
from typing import cast

import pytest
from garminconnect import Garmin, GarminConnectConnectionError

from garmin_codemode_mcp import shapes
from garmin_codemode_mcp.catalog import Access, garmin_methods_by_name
from garmin_codemode_mcp.shapes import (
    MAX_SHAPE_DEPTH,
    SHAPES_FORMAT_VERSION,
    load_recorded_shapes,
    render_shape,
    shape_of,
)

SHAPE_TYPE_NAMES = {"str", "int", "float", "bool", "null", "dict", "list", "datetime", "date"}


def test_scalars_become_type_names():
    assert render_shape(shape_of({"name": "Morning run", "distance": 10.5, "laps": 3, "manual": False})) == (
        "{name: str, distance: float, laps: int, manual: bool}"
    )


def test_date_and_id_keys_become_any_key():
    shape = render_shape(shape_of({"2026-12-01": {"steps": 1}, "123456": {"steps": 2}}))
    assert shape == "{<key>: {steps: int}}"


def test_identifier_keys_are_kept():
    assert render_shape(shape_of({"calendarDate": "2026-12-01"})) == "{calendarDate: str}"


def test_list_items_are_merged_into_one_item():
    shape = render_shape(shape_of([{"hr": 120, "power": None}, {"hr": 121.5, "power": 250, "cadence": 170}]))
    assert shape == "[{hr: float | int, power: int | null, cadence: int}]"


def test_empty_list_and_null():
    assert render_shape(shape_of({"laps": [], "notes": None})) == "{laps: [], notes: null}"


def test_dict_or_null_keeps_the_dict_keys():
    assert render_shape(shape_of([{"summary": None}, {"summary": {"km": 1.0}}])) == "[{summary: {km: float} | null}]"


def test_depth_is_bounded():
    nested: dict = {}
    for _ in range(MAX_SHAPE_DEPTH + 3):
        nested = {"next": nested}
    assert render_shape(shape_of(nested)).count("{") == MAX_SHAPE_DEPTH


def test_no_value_of_the_account_reaches_the_shape():
    value = {"userName": "Jane Runner", "weight": 74200, "devices": [{"serial": "ABC-123", "name": "Forerunner"}]}
    rendered = render_shape(shape_of(value))
    assert not any(secret in rendered for secret in ("Jane", "74200", "ABC-123", "Forerunner"))


def test_recorded_file_covers_every_read_method_exactly_once():
    recorded = load_recorded_shapes()
    read_methods = {name for name, method in garmin_methods_by_name().items() if method.access is Access.READ}
    assert set(recorded["shapes"]) | set(recorded["not_recorded"]) == read_methods
    assert not set(recorded["shapes"]) & set(recorded["not_recorded"])


def test_recorded_file_matches_installed_library():
    recorded = load_recorded_shapes()
    assert recorded["format_version"] == SHAPES_FORMAT_VERSION
    assert recorded["garminconnect_version"] == metadata.version("garminconnect")


def test_recorded_shapes_hold_only_keys_and_type_names():
    for name, shape in load_recorded_shapes()["shapes"].items():
        for key in re.findall(r"([^\s{}\[\],|]+):", shape):
            assert key.isidentifier() or key == "<key>", (name, key)
        for leaf in re.findall(r"[^\s{}\[\],|]+", re.sub(r"[^\s{}\[\],|]+:", "", shape)):
            assert leaf in SHAPE_TYPE_NAMES, (name, leaf)


class AnyGarmin:
    def __getattr__(self, name):
        return lambda **arguments: {"recorded": 1}


@pytest.fixture
def record_without_garmin(monkeypatch):
    monkeypatch.setattr(shapes, "connect_with_saved_tokens", AnyGarmin)
    monkeypatch.setattr(shapes, "SECONDS_BETWEEN_RECORDED_CALLS", 0)
    monkeypatch.setattr(shapes, "sample_values_by_parameter_name", lambda garmin: SAMPLE_VALUES)


SAMPLE_VALUES = {"cdate": "2026-12-01", "start": "2026-11-25", "end": "2026-12-01", "activity_id": 1}


def _previous_file(tmp_path, library_version):
    path = tmp_path / "shapes.json"
    previous = {"garminconnect_version": library_version, "shapes": {"get_hrv_data": "{old: str}"}, "not_recorded": {}}
    path.write_text(json.dumps(previous))
    return path


def test_recording_again_on_the_same_library_version_keeps_recorded_shapes(tmp_path, record_without_garmin):
    path = _previous_file(tmp_path, metadata.version("garminconnect"))
    shapes.record_shapes(path)
    assert json.loads(path.read_text())["shapes"]["get_hrv_data"] == "{old: str}"


def test_recording_after_a_library_upgrade_records_every_shape_again(tmp_path, record_without_garmin):
    path = _previous_file(tmp_path, "0.0.1")
    shapes.record_shapes(path)
    recorded = json.loads(path.read_text())
    assert recorded["shapes"]["get_hrv_data"] == "{recorded: int}"
    assert recorded["garminconnect_version"] == metadata.version("garminconnect")


class GarminFailingOnHrv(AnyGarmin):
    def get_hrv_data(self, **arguments):
        raise RuntimeError("unexpected answer")


def test_interrupted_recording_still_lists_every_read_method(tmp_path, record_without_garmin, monkeypatch):
    monkeypatch.setattr(shapes, "connect_with_saved_tokens", GarminFailingOnHrv)
    path = tmp_path / "shapes.json"
    with pytest.raises(RuntimeError):
        shapes.record_shapes(path)
    recorded = json.loads(path.read_text())
    read_methods = {name for name, method in garmin_methods_by_name().items() if method.access is Access.READ}
    assert set(recorded["shapes"]) | set(recorded["not_recorded"]) == read_methods
    assert recorded["not_recorded"]["get_hrv_data"] == "not recorded yet"


def test_sport_sample_follows_the_parameter_type():
    samples = {"sport": "running"}
    assert shapes._arguments_for_method("get_activity_type_for_fit_sport", samples) == {"sport": 1}
    assert shapes._arguments_for_method("get_power_zones_for_sport", samples) == {"sport": "running"}


def test_int_limit_uses_the_shared_sample():
    assert shapes._arguments_for_method("get_badge_challenges", {"limit": 5}) == {"start": 1, "limit": 5}


def test_hourly_intensity_minutes_is_asked_for_one_day():
    assert shapes._arguments_for_method("get_hourly_intensity_minutes", {}) == {"days": 1}


class GarminWithOneItemPerList:
    def get_user_profile(self):
        return {"id": 7}

    def get_scheduled_workouts_by_period(self, start, end):
        self.last_period_end = end
        return [{"workoutScheduleId": 11}, {"workoutScheduleId": 12}]

    def get_earned_badges(self):
        return [{"badgeId": 21}]

    def get_courses(self):
        return [{"courseId": 31}]

    def get_activities(self, start, limit):
        return [{"activityId": 41, "activityType": {"typeKey": "running"}}]

    def get_devices(self):
        return [{"deviceId": 51}]

    def get_workouts(self):
        return [{"workoutId": 61}]

    def get_gear(self, user_profile_number):
        return {}


class GarminWithEmptyLists(GarminWithOneItemPerList):
    def get_scheduled_workouts_by_period(self, start, end):
        return []

    def get_earned_badges(self):
        return []

    def get_courses(self):
        return []


def test_ids_come_from_the_first_item_of_each_list():
    garmin = GarminWithOneItemPerList()
    samples = shapes.sample_values_by_parameter_name(cast("Garmin", garmin))
    assert (samples["scheduled_workout_id"], samples["badge_id"], samples["course_id"]) == (11, 21, 31)
    assert date.fromisoformat(garmin.last_period_end) > date.today()


def test_id_without_any_item_has_no_sample():
    samples = shapes.sample_values_by_parameter_name(cast("Garmin", GarminWithEmptyLists()))
    assert not {"scheduled_workout_id", "badge_id", "course_id"} & samples.keys()


class GarminFailingOnHrvAndSleep(AnyGarmin):
    def get_hrv_data(self, **arguments):
        raise GarminConnectConnectionError("API call client error (403): API Error 403 - HTTP 403 Forbidden")

    def get_sleep_data(self, **arguments):
        raise GarminConnectConnectionError("connection reset")

    def get_stress_data(self, **arguments):
        raise GarminConnectConnectionError("API call HTTP error: API Error 503 - Service Unavailable (code 123)")


def test_failed_call_reason_names_the_http_status(tmp_path, record_without_garmin, monkeypatch):
    monkeypatch.setattr(shapes, "connect_with_saved_tokens", GarminFailingOnHrvAndSleep)
    path = tmp_path / "shapes.json"
    shapes.record_shapes(path)
    not_recorded = json.loads(path.read_text())["not_recorded"]
    assert not_recorded["get_hrv_data"] == "call failed with GarminConnectConnectionError (HTTP 403)"
    assert not_recorded["get_sleep_data"] == "call failed with GarminConnectConnectionError"
    assert not_recorded["get_stress_data"] == "call failed with GarminConnectConnectionError (HTTP 503)"
