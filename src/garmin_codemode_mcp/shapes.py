import inspect
import json
import re
import sys
import time
from datetime import date, timedelta
from functools import reduce
from importlib import metadata, resources
from pathlib import Path
from typing import Any, cast

from garminconnect import (
    Garmin,
    GarminConnectAuthenticationError,
    GarminConnectConnectionError,
    GarminConnectTooManyRequestsError,
)

from garmin_codemode_mcp.catalog import Access, garmin_methods_by_name
from garmin_codemode_mcp.login import connect_with_saved_tokens

SHAPES_FORMAT_VERSION = 1
MAX_SHAPE_DEPTH = 8
ANY_KEY = "<key>"
SECONDS_BETWEEN_RECORDED_CALLS = 0.6
RUN_ACTIVITY_TYPE_KEYS = ("running", "trail_running")
INTEGER_SAMPLE_BY_NAME = {"start": 1, "sport": 1}
EXTRA_ARGUMENTS_BY_METHOD = {"get_hourly_intensity_minutes": {"days": 1}}
SCHEDULED_WORKOUTS_DAYS_AHEAD = 60


class OneOf(tuple):
    pass


type Shape = str | dict[str, Shape] | list[Shape] | OneOf


def shape_of(value: Any, depth: int = 0) -> Shape:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, int):
        return "int"
    if isinstance(value, float):
        return "float"
    if isinstance(value, str):
        return "str"
    if depth >= MAX_SHAPE_DEPTH:
        return "list" if isinstance(value, list) else "dict"
    if isinstance(value, list):
        return [reduce(merge_shapes, (shape_of(item, depth + 1) for item in value))] if value else []
    if isinstance(value, dict):
        shape: dict[str, Shape] = {}
        for key, item in value.items():
            name = key if isinstance(key, str) and key.isidentifier() else ANY_KEY
            item_shape = shape_of(item, depth + 1)
            shape[name] = merge_shapes(shape[name], item_shape) if name in shape else item_shape
        return shape
    return type(value).__name__


def _alternatives(shape: Shape) -> list[Shape]:
    return list(shape) if isinstance(shape, OneOf) else [shape]


def _merge_dicts(first: dict[str, Shape], second: dict[str, Shape]) -> dict[str, Shape]:
    merged = dict(first)
    for key, shape in second.items():
        merged[key] = merge_shapes(merged[key], shape) if key in merged else shape
    return merged


def merge_shapes(first: Shape, second: Shape) -> Shape:
    alternatives = _alternatives(first) + _alternatives(second)
    dicts = [shape for shape in alternatives if isinstance(shape, dict)]
    lists = [shape[0] for shape in alternatives if isinstance(shape, list) and shape]
    has_list = any(isinstance(shape, list) for shape in alternatives)
    scalars = sorted(
        {shape for shape in alternatives if isinstance(shape, str)},
        key=lambda name: (name == "null", name),
    )
    merged: list[Shape] = []
    if dicts:
        merged.append(reduce(_merge_dicts, dicts))
    if has_list:
        merged.append([reduce(merge_shapes, lists)] if lists else [])
    merged.extend(scalars)
    return merged[0] if len(merged) == 1 else OneOf(merged)


def render_shape(shape: Shape) -> str:
    if isinstance(shape, OneOf):
        return " | ".join(render_shape(alternative) for alternative in shape)
    if isinstance(shape, dict):
        return "{" + ", ".join(f"{key}: {render_shape(item)}" for key, item in shape.items()) + "}"
    if isinstance(shape, list):
        return f"[{render_shape(shape[0])}]" if shape else "[]"
    return shape


def load_recorded_shapes() -> dict[str, Any]:
    return json.loads(resources.files("garmin_codemode_mcp").joinpath("shapes.json").read_text())


def _latest_run_activity_id(garmin: Garmin) -> int | None:
    activities = cast("list[dict[str, Any]]", garmin.get_activities(0, 20))
    runs = [a for a in activities if a["activityType"]["typeKey"] in RUN_ACTIVITY_TYPE_KEYS]
    candidates = runs or activities
    return candidates[0]["activityId"] if candidates else None


def _key_of_first_item(items: Any, key: str) -> Any:
    return items[0].get(key) if items else None


def sample_values_by_parameter_name(garmin: Garmin) -> dict[str, Any]:
    yesterday = date.today() - timedelta(days=1)
    week_start = yesterday - timedelta(days=6)
    user_profile_number = str(garmin.get_user_profile()["id"])
    scheduled_workouts = garmin.get_scheduled_workouts_by_period(
        yesterday.isoformat(), (yesterday + timedelta(days=SCHEDULED_WORKOUTS_DAYS_AHEAD)).isoformat()
    )
    samples = {
        "cdate": yesterday.isoformat(),
        "fordate": yesterday.isoformat(),
        "start": week_start.isoformat(),
        "end": yesterday.isoformat(),
        "startdate": week_start.isoformat(),
        "enddate": yesterday.isoformat(),
        "year": yesterday.year,
        "month": yesterday.month,
        "limit": 5,
        "query": "apple",
        "text": "2 eggs and toast",
        "keywords": "pegasus",
        "barcode": "3017620422003",
        "age": 30,
        "gender": "MALE",
        "feature_type": "UPLOAD",
        "exercise_type": "BENCH_PRESS",
        "sport": "running",
        "scheduled_workout_id": _key_of_first_item(scheduled_workouts, "workoutScheduleId"),
        "badge_id": _key_of_first_item(garmin.get_earned_badges(), "badgeId"),
        "course_id": _key_of_first_item(garmin.get_courses(), "courseId"),
        "userProfileNumber": user_profile_number,
        "activity_id": _latest_run_activity_id(garmin),
        "device_id": _key_of_first_item(garmin.get_devices(), "deviceId"),
        "workout_id": _key_of_first_item(garmin.get_workouts(), "workoutId"),
    }
    gear_uuid = _key_of_first_item(garmin.get_gear(user_profile_number), "uuid")
    samples |= {"gearUUID": gear_uuid, "gear_uuid": gear_uuid}
    return {name: value for name, value in samples.items() if value is not None}


def _arguments_for_method(name: str, samples: dict[str, Any]) -> dict[str, Any]:
    parameters = list(inspect.signature(getattr(Garmin, name)).parameters.values())[1:]
    required = [
        p
        for p in parameters
        if p.default is inspect.Parameter.empty and p.kind not in (p.VAR_POSITIONAL, p.VAR_KEYWORD)
    ]
    arguments = {
        p.name: INTEGER_SAMPLE_BY_NAME.get(p.name, samples.get(p.name)) if p.annotation is int else samples.get(p.name)
        for p in required
    }
    return arguments | EXTRA_ARGUMENTS_BY_METHOD.get(name, {})


def _failure_reason(error: Exception) -> str:
    http_status = re.search(r"API Error (\d{3})", str(error))
    return f"call failed with {type(error).__name__}" + (f" (HTTP {http_status[1]})" if http_status else "")


def _write_shapes_file(path: Path, shapes: dict[str, str], not_recorded: dict[str, str]) -> None:
    shapes_file_content = {
        "format_version": SHAPES_FORMAT_VERSION,
        "garminconnect_version": metadata.version("garminconnect"),
        "shapes": dict(sorted(shapes.items())),
        "not_recorded": dict(sorted(not_recorded.items())),
    }
    path.write_text(json.dumps(shapes_file_content, indent=1, ensure_ascii=False) + "\n")


def record_shapes(path: Path) -> None:
    previous = json.loads(path.read_text()) if path.exists() else None
    same_library_version = previous is not None and previous["garminconnect_version"] == metadata.version(
        "garminconnect"
    )
    shapes: dict[str, str] = previous["shapes"] if same_library_version else {}
    not_recorded: dict[str, str] = {}
    garmin = connect_with_saved_tokens()
    samples = sample_values_by_parameter_name(garmin)
    read_methods = sorted(name for name, method in garmin_methods_by_name().items() if method.access is Access.READ)
    shapes = {name: shape for name, shape in shapes.items() if name in read_methods}
    try:
        for name in read_methods:
            if name in shapes:
                continue
            arguments = _arguments_for_method(name, samples)
            parameters_without_sample = [parameter for parameter, value in arguments.items() if value is None]
            if parameters_without_sample:
                not_recorded[name] = f"no sample value for {', '.join(parameters_without_sample)}"
                continue
            try:
                shapes[name] = render_shape(shape_of(getattr(garmin, name)(**arguments)))
            except GarminConnectTooManyRequestsError:
                sys.exit(f"Garmin rate limit reached at {name}: run again later to resume.")
            except (GarminConnectConnectionError, GarminConnectAuthenticationError, ValueError) as error:
                not_recorded[name] = _failure_reason(error)
            print(name, "recorded" if name in shapes else not_recorded[name], file=sys.stderr)
            time.sleep(SECONDS_BETWEEN_RECORDED_CALLS)
    finally:
        not_reached = {name: "not recorded yet" for name in read_methods if name not in shapes | not_recorded}
        _write_shapes_file(path, shapes, not_recorded | not_reached)


def main() -> None:
    record_shapes(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("shapes.json"))


if __name__ == "__main__":
    main()
