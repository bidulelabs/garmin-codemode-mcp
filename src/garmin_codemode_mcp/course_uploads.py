import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from typing import Any

from garmin_codemode_mcp.catalog import GarminMethod

ACTIVITY_TYPE_ID_BY_KEY = {
    "running": 1,
    "trail_running": 6,
    "track_running": 8,
    "hiking": 3,
    "walking": 9,
    "cycling": 2,
    "road_biking": 10,
    "mountain_biking": 5,
    "gravel_cycling": 143,
}
PRIVATE_COURSE_RULE_ID = 2
USER_COURSE_SOURCE_TYPE_ID = 3
COORDINATE_SYSTEM = "WGS84"

IMPORT_COURSE_SIGNATURE = "(gpx: str, activity_type: str, course_name: str | None = None) -> dict[str, Any]"
IMPORT_COURSE_FIRST_LINE = "Save a course in the user's Garmin Connect from a GPX file."
IMPORT_COURSE_DOCSTRING = (
    f"{IMPORT_COURSE_FIRST_LINE}\n\n"
    "gpx is the GPX text, or the path of a .gpx file on the machine running the server: a path costs far "
    "fewer tokens than pasting the text. Waypoints (<wpt>) become course points; Garmin adds the elevation. "
    f"activity_type, required, is one of {', '.join(ACTIVITY_TYPE_ID_BY_KEY)}. "
    "course_name replaces the name found in the GPX. "
    "Returns courseId, courseName, distanceMeter and elevationGainMeter of the saved course. The course is "
    "private and is not sent to a watch. To rename it, pass get_course's result with a new courseName to "
    "update_course.\n\n"
    'Example:\nawait import_course("/Users/me/Downloads/utmb.gpx", "trail_running", course_name="UTMB 2026")'
)
DELETE_COURSE_NOTE = (
    "Right after the course was created, Garmin answers 429 'not yet ready': retry a few seconds later."
)


@contextmanager
def gpx_file_path(gpx: str) -> Iterator[str]:
    if not isinstance(gpx, str):
        raise ValueError(f"gpx must be GPX text or a file path, not {type(gpx).__name__}")
    if not gpx.lstrip("\ufeff \t\r\n").startswith("<"):
        yield gpx
        return
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "course.gpx"
        path.write_text(gpx, encoding="utf-8")
        yield str(path)


def activity_type_id_of(activity_type: str) -> int:
    if activity_type not in ACTIVITY_TYPE_ID_BY_KEY:
        raise ValueError(f"activity_type must be one of {', '.join(ACTIVITY_TYPE_ID_BY_KEY)}, not {activity_type!r}")
    return ACTIVITY_TYPE_ID_BY_KEY[activity_type]


SAVED_COURSE_OPTIONAL_FIELDS = ("courseName", "distanceMeter", "elevationGainMeter")


def saved_course_summary(saved_course: dict[str, Any]) -> dict[str, Any]:
    return {"courseId": saved_course["courseId"]} | {
        field: saved_course.get(field) for field in SAVED_COURSE_OPTIONAL_FIELDS
    }


def course_with_required_fields(
    imported_course: dict[str, Any], activity_type_id: int, course_name: str | None
) -> dict[str, Any]:
    geo_points = imported_course["geoPoints"]
    if not geo_points:
        raise ValueError("the GPX has no track points")
    name = course_name or imported_course["courseName"]
    if not name:
        raise ValueError("the GPX has no name: pass course_name")
    return imported_course | {
        "courseName": name,
        "activityTypePk": activity_type_id,
        "rulePK": PRIVATE_COURSE_RULE_ID,
        "sourceTypeId": USER_COURSE_SOURCE_TYPE_ID,
        "coordinateSystem": COORDINATE_SYSTEM,
        "distanceMeter": geo_points[-1]["distance"],
        "startPoint": geo_points[0],
    }


def with_course_descriptions(methods: dict[str, GarminMethod]) -> dict[str, GarminMethod]:
    described = {}
    if "import_course" in methods:
        described["import_course"] = replace(
            methods["import_course"],
            signature=IMPORT_COURSE_SIGNATURE,
            summary=IMPORT_COURSE_FIRST_LINE,
            docstring=IMPORT_COURSE_DOCSTRING,
        )
    if "delete_course" in methods:
        delete_course = methods["delete_course"]
        described["delete_course"] = replace(
            delete_course, docstring=f"{delete_course.docstring}\n\n{DELETE_COURSE_NOTE}"
        )
    return methods | described
