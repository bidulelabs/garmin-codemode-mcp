import time
from pathlib import Path
from typing import Any

import pytest
from garminconnect import (
    GarminConnectAuthenticationError,
    GarminConnectNotFoundError,
    GarminConnectTooManyRequestsError,
)
from mcp import Client

from garmin_codemode_mcp.server import build_server


class FakeGarmin:
    def __init__(self) -> None:
        self.calls: list[tuple[str, float]] = []
        self.deleted_activity_ids: list[int] = []
        self.uploaded_workouts: list[Any] = []
        self.imported_gpx_files: list[tuple[str, str]] = []
        self.created_courses: list[dict[str, Any]] = []
        self.imported_course_changes: dict[str, Any] = {}
        self.fields_missing_from_saved_course: list[str] = []

    def _record(self, name: str) -> None:
        self.calls.append((name, time.monotonic()))

    def get_hrv_data(self, cdate: str) -> dict[str, Any]:
        self._record("get_hrv_data")
        return {"hrvSummary": {"calendarDate": cdate, "lastNightAvg": 67}}

    def get_activities_by_date(self, startdate: str, enddate: str | None = None, activitytype: str | None = None):
        self._record("get_activities_by_date")
        return [{"activityId": 1, "activityType": {"typeKey": activitytype or "running"}, "distance": 10000.0}]

    def get_activity(self, activity_id: int) -> dict[str, Any]:
        self._record("get_activity")
        raise GarminConnectNotFoundError(f"Activity {activity_id} not found")

    def get_sleep_data(self, cdate: str) -> dict[str, Any]:
        self._record("get_sleep_data")
        raise GarminConnectTooManyRequestsError("Too many requests")

    def get_user_profile(self) -> dict[str, Any]:
        self._record("get_user_profile")
        raise GarminConnectAuthenticationError("token rejected: secret-refresh-token")

    def get_stats(self, cdate: str) -> dict[str, Any]:
        self._record("get_stats")
        time.sleep(2)
        return {}

    def get_activity_details(self, activity_id: int) -> dict[str, Any]:
        self._record("get_activity_details")
        return {
            "metricDescriptors": [
                {"metricsIndex": 0, "key": "directHeartRate"},
                {"metricsIndex": 1, "key": "sumElapsedDuration"},
            ],
            "activityDetailMetrics": [{"metrics": [120.0, 0.0]}, {"metrics": [130.0, 60.0]}],
        }

    def delete_activity(self, activity_id: int) -> None:
        self._record("delete_activity")
        self.deleted_activity_ids.append(activity_id)

    def upload_running_workout(self, workout: Any) -> dict[str, Any]:
        self._record("upload_running_workout")
        self.uploaded_workouts.append(workout)
        return {"workoutId": 42}

    def import_course(self, file_path: str) -> dict[str, Any]:
        self._record("import_course")
        self.imported_gpx_files.append((file_path, Path(file_path).read_text(encoding="utf-8")))
        return {
            "courseId": None,
            "courseName": "Name from the GPX",
            "activityTypePk": None,
            "geoPoints": [
                {"latitude": 46.2, "longitude": 6.1, "elevation": None, "distance": 0.0},
                {"latitude": 46.3, "longitude": 6.2, "elevation": None, "distance": 1234.5},
            ],
            "coursePoints": [],
        } | self.imported_course_changes

    def create_course(self, course: dict[str, Any]) -> dict[str, Any]:
        self._record("create_course")
        self.created_courses.append(course)
        saved_course = course | {"courseId": 7, "elevationGainMeter": 58.4}
        return {key: value for key, value in saved_course.items() if key not in self.fields_missing_from_saved_course}


FAKE_LOGIN_URL = "http://127.0.0.1:1/login/fake-token"


async def run_script(client, code):
    return await client.call_tool("execute", {"code": code})


@pytest.fixture
def fake_garmin() -> FakeGarmin:
    return FakeGarmin()


@pytest.fixture
def opened_login_pages() -> list[str]:
    return []


@pytest.fixture
def fake_login_page(opened_login_pages):
    def open_login_page() -> str:
        opened_login_pages.append(FAKE_LOGIN_URL)
        return FAKE_LOGIN_URL

    return open_login_page


@pytest.fixture
def make_client(fake_garmin, fake_login_page):
    def connect(allow_writes: bool = False) -> Client:
        return Client(
            build_server(connect=lambda: fake_garmin, allow_writes=allow_writes, open_login_page=fake_login_page)
        )

    return connect
