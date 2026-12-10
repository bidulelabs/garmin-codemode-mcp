import ast
import builtins
from datetime import UTC, date, datetime, timedelta, timezone
from typing import Any, cast

import pytest
from garminconnect import GarminConnectConnectionError
from mcp import Client

from garmin_codemode_mcp import server as server_module
from garmin_codemode_mcp.catalog import Access, garmin_methods_by_name
from garmin_codemode_mcp.server import build_server
from write_audit import round_trips as round_trips_module
from write_audit import run_audit as run_audit_module
from write_audit.round_trips import (
    AUDITED_METHODS,
    LEFTOVERS_SCRIPT,
    ROUND_TRIPS,
    SKIPPED_METHOD_NAMES,
    methods_covered,
    round_trip_script,
)
from write_audit.run_audit import audit, run_round_trip, run_script

GARMIN_ERROR_MESSAGE = "HTTP 400: Bad Request"
REAL_NAP_START = "2026-12-10T05:00:00.0"


class FakeAccount:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def today(self) -> date:
        return date(2026, 12, 10)

    def get_dogs(self):
        return []

    def get_lifestyle_behaviors(self, day):
        return []

    def get_activities_by_date(self, start, end):
        return []

    def get_calendar_week(self, day):
        return {"calendarItems": []}


class FakeGearAccount(FakeAccount):
    def __init__(self) -> None:
        super().__init__()
        self.gear: dict[str, dict[str, Any]] = {}

    def create_gear(self, gear_type, brand, model, name, first_use_date, notes):
        self.gear["gear-1"] = {"uuid": "gear-1", "name": name, "notes": "", "status": "ACTIVE"}
        return self.gear["gear-1"]

    def get_gear_details(self, uuid):
        return self.gear[uuid]

    def update_gear(self, uuid, name, notes):
        self.gear[uuid] |= {"name": name, "notes": notes}

    def set_gear_status(self, uuid, status):
        self.gear[uuid]["status"] = status

    def get_gear_list(self, start, limit, statuses):
        return [gear for gear in self.gear.values() if gear["status"] in statuses]

    def delete_gear(self, uuid):
        self.gear.pop(uuid)


class GearAccountRefusingUpdates(FakeGearAccount):
    def update_gear(self, uuid, name, notes):
        raise GarminConnectConnectionError(GARMIN_ERROR_MESSAGE)


class GearAccountRefusingDeletes(FakeGearAccount):
    def delete_gear(self, uuid):
        raise GarminConnectConnectionError(GARMIN_ERROR_MESSAGE)


class GearAccountShowingUpdatesLate(FakeGearAccount):
    def __init__(self) -> None:
        super().__init__()
        self.stale_reads_left = 2

    def get_gear_details(self, uuid):
        if self.stale_reads_left and self.gear[uuid]["name"].endswith("renamed"):
            self.stale_reads_left -= 1
            return {"name": "old name", "notes": ""}
        return self.gear[uuid]


class GearAccountWithoutNotesInDetails(FakeGearAccount):
    def get_gear_details(self, uuid):
        return {"name": self.gear[uuid]["name"]}


class GearAccountListingOnlyRetiredGear(FakeGearAccount):
    def get_gear_list(self, start, limit, statuses):
        return super().get_gear_list(start, limit, statuses) if statuses == ["RETIRED"] else []


class AccountWithASleepNote(FakeAccount):
    def get_sleep_data(self, cdate):
        return {"dailySleepDTO": {"sleepTimeSeconds": 25000, "userNote": "my own note"}}

    def set_sleep_note(self, cdate, note):
        self.calls.append("set_sleep_note")

    def delete_sleep_note(self, cdate):
        self.calls.append("delete_sleep_note")


class AccountWithoutSleep(AccountWithASleepNote):
    def get_sleep_data(self, cdate):
        return {"dailySleepDTO": {}}


class AccountWithRealWeighIns(FakeAccount):
    def get_daily_weigh_ins(self, cdate):
        return {"dateWeightList": [{"samplePk": 1}]}

    def add_weigh_in(self, *arguments):
        self.calls.append("add_weigh_in")

    def delete_weigh_ins(self, *arguments):
        self.calls.append("delete_weigh_ins")


class AccountWhereTheNewActivityIsNotATestOne(FakeAccount):
    def create_gear(self, *arguments, **keywords):
        return {"uuid": "gear-1"}

    def create_dog(self, *arguments, **keywords):
        return {"id": 3}

    def create_manual_activity(self, *arguments):
        return {"activityId": 7}

    def set_activity_name(self, activity_id, title):
        self.calls.append("set_activity_name")

    def get_activity(self, activity_id):
        return {"activityName": "Morning run"}

    def delete_activity(self, activity_id):
        self.calls.append("delete_activity")

    def delete_gear(self, uuid):
        self.calls.append("delete_gear")

    def delete_dog(self, dog_id):
        self.calls.append("delete_dog")


class AccountReturningARealHabit(FakeAccount):
    def create_lifestyle_behaviors(self, behaviors):
        return [{"behaviourId": 5}]

    def get_lifestyle_behaviors(self, day):
        return [{"behaviourId": 5, "name": "Stretching"}]

    def delete_lifestyle_behaviors(self, behavior_ids):
        self.calls.append("delete_lifestyle_behaviors")


class AccountWithNaps(FakeAccount):
    def __init__(self, reads_hidden: int = 0) -> None:
        super().__init__()
        self.stamps = [REAL_NAP_START]
        self.reads_hidden = reads_hidden
        self.reads = 0

    def now(self) -> datetime:
        return datetime(2026, 12, 10, 14, 30, 7, tzinfo=timezone(timedelta(hours=1)))

    def get_naps(self, day):
        self.reads += 1
        shown = [REAL_NAP_START] if self.reads <= self.reads_hidden else self.stamps
        return [{"napStartTimestampGMT": stamp} for stamp in shown]

    def add_nap(self, start, end):
        self.stamps.append(start.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S") + ".0")

    def set_nap_window(self, day, current_start, start, end):
        self.delete_nap(day, current_start)
        self.add_nap(start, end)

    def delete_nap(self, day, start):
        self.stamps = [stamp for stamp in self.stamps if not stamp.startswith(start)]


class AccountIgnoringTheFirstHydrationRemoval(FakeAccount):
    def __init__(self) -> None:
        super().__init__()
        self.total_ml = 500
        self.ignores_next_removal = True

    def get_hydration_data(self, cdate):
        return {"valueInML": self.total_ml}

    def add_hydration_data(self, value_in_ml, timestamp, cdate):
        if value_in_ml < 0 and self.ignores_next_removal:
            self.ignores_next_removal = False
            return
        self.total_ml += value_in_ml


class AccountWithARealBloodPressureReading(FakeAccount):
    def __init__(self) -> None:
        super().__init__()
        self.readings = [{"version": 1, "notes": "my own reading"}]

    def get_blood_pressure(self, start, end):
        return {"measurementSummaries": [{"measurements": [dict(reading) for reading in self.readings]}]}

    def set_blood_pressure(self, systolic, diastolic, pulse, timestamp, notes):
        self.readings.append({"version": 2, "notes": notes})

    def update_blood_pressure(self, reading, notes):
        self.readings = [{**r, "notes": notes} if r["version"] == reading["version"] else r for r in self.readings]

    def delete_blood_pressure(self, version, cdate):
        self.readings = [reading for reading in self.readings if str(reading["version"]) != version]


class AccountStoppingAtToday(FakeAccount):
    def today(self) -> date:
        raise GarminConnectConnectionError("stop here")


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(server_module, "SECONDS_BETWEEN_GARMIN_CALLS", 0)
    monkeypatch.setattr(run_audit_module, "RATE_LIMIT_COOLDOWN_SECONDS", 0)
    prelude_without_pauses = round_trips_module.PRELUDE.replace("asyncio.sleep(2)", "asyncio.sleep(0)")
    assert prelude_without_pauses != round_trips_module.PRELUDE
    monkeypatch.setattr(round_trips_module, "PRELUDE", prelude_without_pauses)


def server_for(account: Any, allow_writes: bool = True):
    return build_server(connect=lambda: account, allow_writes=allow_writes)


async def run_body(account: Any, body: str) -> dict[str, Any]:
    async with Client(server_for(account)) as client:
        return await run_round_trip(client, body)


async def run_trip(account: Any, name: str) -> dict[str, Any]:
    return await run_body(account, ROUND_TRIPS[name])


def test_the_audited_and_skipped_methods_are_exactly_the_write_methods():
    write_methods = {name for name, method in garmin_methods_by_name().items() if method.access is Access.WRITE}
    assert sorted(write_methods - set(AUDITED_METHODS) - set(SKIPPED_METHOD_NAMES)) == []
    assert sorted((set(AUDITED_METHODS) | set(SKIPPED_METHOD_NAMES)) - write_methods) == []


def test_no_method_is_both_audited_and_skipped():
    assert sorted(set(AUDITED_METHODS) & set(SKIPPED_METHOD_NAMES)) == []
    assert len(SKIPPED_METHOD_NAMES) == len(set(SKIPPED_METHOD_NAMES))


def test_methods_covered_reads_the_steps_of_a_round_trip():
    assert methods_covered(ROUND_TRIPS["gear"]) == ["create_gear", "update_gear", "set_gear_status", "delete_gear"]


def test_every_method_a_script_calls_is_one_the_server_exposes():
    exposed = {name for name, method in garmin_methods_by_name().items() if method.access is not Access.BLOCKED}
    unknown_calls = set()
    for script in [*map(round_trip_script, ROUND_TRIPS.values()), LEFTOVERS_SCRIPT]:
        tree = ast.parse(script)
        defined = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store)}
        defined |= {node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)}
        defined |= {arg.arg for node in ast.walk(tree) if isinstance(node, ast.arguments) for arg in node.args}
        called = {
            node.func.id for node in ast.walk(tree) if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
        }
        unknown_calls |= called - defined - set(dir(builtins)) - exposed
    assert unknown_calls == set()


def test_every_verdict_is_filed_under_the_method_it_calls():
    mismatches = []
    for name, body in ROUND_TRIPS.items():
        for node in ast.walk(ast.parse(body)):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)):
                continue
            if node.func.id not in ("call_and_record", "write_then_read_back", "delete_then_read_back"):
                continue
            label = cast(ast.Constant, node.args[0]).value
            called = node.args[1].body if isinstance(node.args[1], ast.Lambda) else node.args[1]
            callee = cast(ast.Name, cast(ast.Call, called).func).id.replace("create_test_gear", "create_gear")
            if label != callee:
                mismatches.append((name, label, callee))
    assert mismatches == []


async def test_every_script_stops_cleanly_when_garmin_stops_it(monkeypatch):
    async with Client(server_for(AccountStoppingAtToday())) as client:
        reports = [await run_round_trip(client, body) for body in ROUND_TRIPS.values()]
        with pytest.raises(RuntimeError, match="stop here"):
            await run_script(client, LEFTOVERS_SCRIPT)
    assert all("stop here" in report["verdict_by_method"]["stopped_by"] for report in reports)
    assert all(report["left_behind"] == ["unknown: the script stopped before its cleanup"] for report in reports)


async def test_gear_round_trip_works_and_leaves_nothing():
    account = FakeGearAccount()
    report = await run_trip(account, "gear")
    assert report["verdict_by_method"] == {method: "works" for method in methods_covered(ROUND_TRIPS["gear"])}
    assert report["left_behind"] == []
    assert account.gear == {}


async def test_failing_method_shows_garmins_error_and_the_gear_is_still_deleted():
    account = GearAccountRefusingUpdates()
    report = await run_trip(account, "gear")
    assert report["verdict_by_method"] == {
        "create_gear": "works",
        "update_gear": f"fails: {GARMIN_ERROR_MESSAGE}",
        "stopped_by": GARMIN_ERROR_MESSAGE,
    }
    assert report["left_behind"] == []
    assert account.gear == {}


async def test_gear_that_cannot_be_deleted_is_reported_as_left_behind():
    account = GearAccountRefusingDeletes()
    report = await run_trip(account, "gear")
    assert report["verdict_by_method"]["delete_gear"] == f"fails: {GARMIN_ERROR_MESSAGE}"
    assert report["left_behind"] == [f"gear gear-1 ({GARMIN_ERROR_MESSAGE})"]


async def test_a_read_back_that_shows_the_change_late_still_works():
    account = GearAccountShowingUpdatesLate()
    report = await run_trip(account, "gear")
    assert report["verdict_by_method"]["update_gear"] == "works"
    assert account.stale_reads_left == 0


async def test_a_read_back_that_raises_is_a_failure_not_a_success():
    account = GearAccountWithoutNotesInDetails()
    report = await run_trip(account, "gear")
    assert report["verdict_by_method"]["update_gear"] == "fails: returned, but the read back raised 'notes'"
    assert report["left_behind"] == []
    assert account.gear == {}


async def test_a_delete_is_not_judged_by_a_list_that_never_showed_the_object():
    account = GearAccountListingOnlyRetiredGear()
    report = await run_trip(account, "gear")
    assert report["verdict_by_method"]["delete_gear"].startswith("skipped: the read back does not list the object")
    assert report["left_behind"] == []
    assert account.gear == {}


async def test_existing_sleep_note_is_left_alone():
    account = AccountWithASleepNote()
    report = await run_trip(account, "sleep_note")
    assert {report["verdict_by_method"][method] for method in methods_covered(ROUND_TRIPS["sleep_note"])} == {
        "skipped: yesterday already has a sleep note, left alone"
    }
    assert account.calls == []
    assert report["left_behind"] == []


async def test_no_sleep_note_is_written_on_a_day_without_sleep():
    account = AccountWithoutSleep()
    report = await run_trip(account, "sleep_note")
    assert report["verdict_by_method"]["set_sleep_note"] == "skipped: yesterday has no sleep, and a note needs one"
    assert account.calls == []


async def test_weigh_ins_that_are_already_there_are_left_alone():
    account = AccountWithRealWeighIns()
    report = await run_trip(account, "weigh_in")
    assert {report["verdict_by_method"][method] for method in methods_covered(ROUND_TRIPS["weigh_in"])} == {
        "skipped: yesterday already has weigh-ins"
    }
    assert account.calls == []
    assert report["left_behind"] == []


async def test_activity_that_is_not_a_test_one_is_never_deleted():
    account = AccountWhereTheNewActivityIsNotATestOne()
    report = await run_trip(account, "activity")
    assert report["verdict_by_method"]["set_activity_name"].startswith("fails: returned, but a read back")
    assert report["left_behind"] == ["activity 7 (refused to delete an activity that is not a TEST one)"]
    assert "delete_activity" not in account.calls
    assert sorted(account.calls) == ["delete_dog", "delete_gear", "set_activity_name"]


async def test_activity_the_round_trip_did_not_create_is_never_deleted():
    account = AccountWhereTheNewActivityIsNotATestOne()
    account.get_activity = lambda activity_id: {"activityName": "TEST garmin-codemode but not created here"}  # type: ignore[method-assign]
    report = await run_body(account, 'await delete_test_activity("delete_activity", 99)')
    assert (
        report["verdict_by_method"]["delete_activity"]
        == "skipped: refused to delete an activity that is not a TEST one"
    )
    assert account.calls == []


async def test_habit_that_is_not_the_one_just_created_is_left_alone():
    account = AccountReturningARealHabit()
    report = await run_trip(account, "lifestyle")
    assert (
        report["verdict_by_method"]["stopped_by"] == "the habit just created is not the only one named TEST, left alone"
    )
    assert account.calls == []
    assert report["left_behind"] == []


async def test_nap_round_trip_works_and_keeps_a_real_nap():
    account = AccountWithNaps()
    report = await run_trip(account, "nap")
    assert report["verdict_by_method"] == {method: "works" for method in methods_covered(ROUND_TRIPS["nap"])}
    assert account.stamps == [REAL_NAP_START]


async def test_nap_that_shows_up_too_late_is_still_deleted():
    account = AccountWithNaps(reads_hidden=4)
    report = await run_trip(account, "nap")
    assert report["verdict_by_method"]["add_nap"] == "fails: returned, but a read back does not show the change"
    assert report["left_behind"] == []
    assert account.stamps == [REAL_NAP_START]


async def test_hydration_goes_back_to_what_it_was_when_a_removal_is_ignored():
    account = AccountIgnoringTheFirstHydrationRemoval()
    report = await run_trip(account, "hydration")
    assert (
        report["verdict_by_method"]["add_hydration_data"] == "fails: returned, but a read back does not show the change"
    )
    assert account.total_ml == 500


async def test_blood_pressure_round_trip_keeps_a_real_reading():
    account = AccountWithARealBloodPressureReading()
    report = await run_trip(account, "blood_pressure")
    assert report["verdict_by_method"] == {method: "works" for method in methods_covered(ROUND_TRIPS["blood_pressure"])}
    assert account.readings == [{"version": 1, "notes": "my own reading"}]


async def test_audit_prints_one_line_per_method_and_exits_zero(monkeypatch, capsys):
    account = FakeGearAccount()
    monkeypatch.setattr(
        run_audit_module,
        "build_server",
        lambda allow_writes: server_for(account, allow_writes),
    )
    assert await audit(["gear"]) == 0
    output = capsys.readouterr().out
    assert "create_gear: works\n" in output
    assert "update_gear: works\n" in output
    assert "upload_activity: skipped: needs an activity file" in output
    assert f"{{'works': 4, 'skipped': {len(SKIPPED_METHOD_NAMES)}}}" in output
    assert "still on the account: none" in output


async def test_audit_exits_one_and_names_the_methods_that_did_not_run(monkeypatch, capsys):
    account = GearAccountRefusingUpdates()
    monkeypatch.setattr(
        run_audit_module,
        "build_server",
        lambda allow_writes: server_for(account, allow_writes),
    )
    assert await audit(["gear"]) == 1
    output = capsys.readouterr().out
    assert f"update_gear: fails: {GARMIN_ERROR_MESSAGE}\n" in output
    assert f"delete_gear: not run: {GARMIN_ERROR_MESSAGE}\n" in output
    assert "'fails': 1, 'not run': 2" in output


async def test_audit_stops_and_searches_for_leftovers_when_a_cleanup_fails(monkeypatch, capsys):
    account = GearAccountRefusingDeletes()
    monkeypatch.setattr(
        run_audit_module,
        "build_server",
        lambda allow_writes: server_for(account, allow_writes),
    )
    assert await audit(["gear", "dog"]) == 1
    output = capsys.readouterr().out
    assert f"LEFT BEHIND by gear, delete by hand: ['gear gear-1 ({GARMIN_ERROR_MESSAGE})']" in output
    assert "A search for TEST objects finds: ['gear gear-1']" in output
    assert "create_dog" not in output
