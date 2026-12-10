import re
import textwrap

PRELUDE = """
import asyncio
import datetime
TEST_NAME = "TEST garmin-codemode"
TIME_ZONE = "Europe/Paris"
NOT_READ_BACK = " (not read back: a log only shows for tracked behaviors)"
verdict_by_method = {}
undo_by_object = {}
left_behind = []
today_date = await today()
today_iso = today_date.isoformat()
yesterday_iso = (today_date - datetime.timedelta(days=1)).isoformat()
in_7_days = (today_date + datetime.timedelta(days=7)).isoformat()
in_9_days = (today_date + datetime.timedelta(days=9)).isoformat()
async def call_and_record(method, call, note=""):
    try:
        value = await call
    except Exception as error:
        verdict_by_method[method] = "fails: " + str(error)
        raise
    verdict_by_method[method] = "works" + note
    return value
async def write_then_read_back(method, call, read_back, change_shows):
    value = await call_and_record(method, call)
    try:
        for _ in range(4):
            if change_shows(await read_back()):
                return value
            await asyncio.sleep(2)
        problem = "a read back does not show the change"
    except Exception as error:
        problem = "the read back raised " + str(error)
    verdict_by_method[method] = "fails: returned, but " + problem
    raise ValueError(method + " returned, but " + problem)
def skip_round_trip(methods, reason):
    for method in methods:
        verdict_by_method[method] = "skipped: " + reason
    raise ValueError(reason)
async def delete_then_read_back(method, delete, read_back, is_listed):
    if not is_listed(await read_back()):
        skip_round_trip([method], "the read back does not list the object before the delete, so it cannot show the delete")
    await write_then_read_back(method, delete(), read_back, lambda listing: not is_listed(listing))
create_test_gear = lambda: create_gear("SHOES", "TEST", "TEST", TEST_NAME + " gear", "2020-01-01", notes="TEST note")
def register_undo(kind, ident, undo):
    undo_by_object[kind + " " + str(ident)] = undo
def drop_undo(kind, ident):
    undo_by_object.pop(kind + " " + str(ident))
async def refuse_unless_test_activity(method, activity_id):
    if "activity " + str(activity_id) not in undo_by_object or not ((await get_activity(activity_id))["activityName"] or "").startswith(TEST_NAME):
        skip_round_trip([method], "refused to delete an activity that is not a TEST one")
async def delete_test_activity(method, activity_id):
    await refuse_unless_test_activity(method, activity_id)
    await delete_then_read_back(method, lambda: delete_activity(activity_id), lambda: get_activities_by_date(today_iso, today_iso), lambda listing: activity_id in [activity["activityId"] for activity in listing])
async def delete_test_activity_in_cleanup(activity_id):
    await refuse_unless_test_activity("cleanup", activity_id)
    await delete_activity(activity_id)
"""

CLEANUP = """
for object_name, undo in list(undo_by_object.items()):
    try:
        await undo()
    except Exception as error:
        left_behind.append(object_name + " (" + str(error) + ")")
return {"verdict_by_method": verdict_by_method, "left_behind": left_behind}
"""

ROUND_TRIPS = {
    "gear": """
gear_uuid = (await call_and_record("create_gear", create_test_gear()))["uuid"]
register_undo("gear", gear_uuid, lambda: delete_gear(gear_uuid))
await write_then_read_back("update_gear", update_gear(gear_uuid, name=TEST_NAME + " renamed", notes="TEST note edited"), lambda: get_gear_details(gear_uuid), lambda details: details["name"] == TEST_NAME + " renamed" and details["notes"] == "TEST note edited")
await write_then_read_back("set_gear_status", set_gear_status(gear_uuid, "RETIRED"), lambda: get_gear_list(0, 100, ["RETIRED"]), lambda listing: gear_uuid in [gear["uuid"] for gear in listing])
await delete_then_read_back("delete_gear", lambda: delete_gear(gear_uuid), lambda: get_gear_list(0, 100, ["ACTIVE", "RETIRED"]), lambda listing: gear_uuid in [gear["uuid"] for gear in listing])
drop_undo("gear", gear_uuid)
""",
    "dog": """
dog_id = (await call_and_record("create_dog", create_dog(TEST_NAME + " dog", gender="female")))["id"]
register_undo("dog", dog_id, lambda: delete_dog(dog_id))
await write_then_read_back("update_dog", update_dog(dog_id, name=TEST_NAME + " renamed"), lambda: get_dog(dog_id), lambda dog: dog["name"] == TEST_NAME + " renamed")
await write_then_read_back("set_dog_status", set_dog_status(dog_id, "retired"), lambda: get_dog(dog_id), lambda dog: dog["status"] == "retired")
await write_then_read_back("set_dog_status", set_dog_status(dog_id, "active"), lambda: get_dog(dog_id), lambda dog: dog["status"] == "active")
await delete_then_read_back("delete_dog", lambda: delete_dog(dog_id), lambda: get_dogs(), lambda listing: dog_id in [dog["id"] for dog in listing])
drop_undo("dog", dog_id)
""",
    "activity": """
gear_uuid = (await create_test_gear())["uuid"]
register_undo("gear", gear_uuid, lambda: delete_gear(gear_uuid))
dog_id = (await create_dog(TEST_NAME + " dog", gender="female"))["id"]
register_undo("dog", dog_id, lambda: delete_dog(dog_id))
activity_id = (await call_and_record("create_manual_activity", create_manual_activity(today_iso + "T10:00:00.000", TIME_ZONE, "walking", 1.0, 10, TEST_NAME + " activity")))["activityId"]
register_undo("activity", activity_id, lambda: delete_test_activity_in_cleanup(activity_id))
read_activity = lambda: get_activity(activity_id)
await write_then_read_back("set_activity_name", set_activity_name(activity_id, TEST_NAME + " renamed"), read_activity, lambda activity: activity["activityName"] == TEST_NAME + " renamed")
await write_then_read_back("set_activity_description", set_activity_description(activity_id, "TEST description"), read_activity, lambda activity: activity["description"] == "TEST description")
await write_then_read_back("set_activity_favorite", set_activity_favorite(activity_id, True), read_activity, lambda activity: activity["metadataDTO"]["favorite"] is True)
await write_then_read_back("set_activity_type", set_activity_type(activity_id, 2, "cycling", 17), read_activity, lambda activity: activity["activityTypeDTO"]["typeKey"] == "cycling")
await write_then_read_back("update_activity", update_activity(activity_id, {"activityName": TEST_NAME + " updated"}), read_activity, lambda activity: activity["activityName"] == TEST_NAME + " updated")
read_activity_gear = lambda: get_activity_gear(activity_id)
await write_then_read_back("add_gear_to_activity", add_gear_to_activity(gear_uuid, activity_id), read_activity_gear, lambda gears: gear_uuid.replace("-", "") in [gear["uuid"].replace("-", "") for gear in gears])
await write_then_read_back("remove_gear_from_activity", remove_gear_from_activity(gear_uuid, activity_id), read_activity_gear, lambda gears: gear_uuid.replace("-", "") not in [gear["uuid"].replace("-", "") for gear in gears])
await write_then_read_back("set_activity_dogs", set_activity_dogs(activity_id, [dog_id]), read_activity, lambda activity: activity["metadataDTO"]["hasDog"] is True)
manual_activity_from_json = {"activityTypeDTO": {"typeKey": "walking"}, "accessControlRuleDTO": {"typeId": 2, "typeKey": "private"}, "timeZoneUnitDTO": {"unitKey": TIME_ZONE}, "activityName": TEST_NAME + " from json", "metadataDTO": {"autoCalcCalories": True}, "summaryDTO": {"startTimeLocal": today_iso + "T11:00:00.000", "distance": 1000, "duration": 600}}
second_activity_id = (await call_and_record("create_manual_activity_from_json", create_manual_activity_from_json(manual_activity_from_json)))["activityId"]
register_undo("activity", second_activity_id, lambda: delete_test_activity_in_cleanup(second_activity_id))
await delete_test_activity("delete_activity", second_activity_id)
drop_undo("activity", second_activity_id)
await delete_test_activity("delete_activity", activity_id)
drop_undo("activity", activity_id)
""",
    "calendar_note": """
def shows_note(week, date, title):
    return len([item for item in week["calendarItems"] if item["id"] == note_id and item["date"] == date and item["title"] == title]) == 1
note_id = (await call_and_record("create_calendar_note", create_calendar_note(in_7_days, TEST_NAME + " note", "TEST content")))["id"]
register_undo("calendar note", note_id, lambda: delete_calendar_note(note_id))
await write_then_read_back("update_calendar_note", update_calendar_note(note_id, in_7_days, TEST_NAME + " renamed", "TEST content"), lambda: get_calendar_week(in_7_days), lambda week: shows_note(week, in_7_days, TEST_NAME + " renamed"))
await write_then_read_back("move_calendar_item", move_calendar_item("note", note_id, in_9_days), lambda: get_calendar_week(in_9_days), lambda week: shows_note(week, in_9_days, TEST_NAME + " renamed"))
await delete_then_read_back("delete_calendar_note", lambda: delete_calendar_note(note_id), lambda: get_calendar_week(in_9_days), lambda week: shows_note(week, in_9_days, TEST_NAME + " renamed"))
drop_undo("calendar note", note_id)
""",
    "calendar_event": """
event_id = (await call_and_record("create_calendar_event", create_calendar_event({"eventName": TEST_NAME + " event", "date": in_7_days, "eventType": "running"})))["id"]
register_undo("calendar event", event_id, lambda: delete_calendar_event(event_id))
await write_then_read_back("update_calendar_event", update_calendar_event(event_id, {"eventName": TEST_NAME + " renamed", "date": in_7_days, "eventType": "running"}), lambda: get_calendar_event(event_id), lambda event: event["eventName"] == TEST_NAME + " renamed")
await delete_then_read_back("delete_calendar_event", lambda: delete_calendar_event(event_id), lambda: get_calendar_events(in_7_days, in_7_days), lambda listing: event_id in [event["id"] for event in listing])
drop_undo("calendar event", event_id)
""",
    "weigh_in": """
read_weigh_ins = lambda: get_daily_weigh_ins(yesterday_iso)
if (await read_weigh_ins())["dateWeightList"]:
    skip_round_trip(round_trip_methods, "yesterday already has weigh-ins")
register_undo("weigh-ins of", yesterday_iso, lambda: delete_weigh_ins(yesterday_iso, True))
await write_then_read_back("add_weigh_in", add_weigh_in(61.0, "kg", yesterday_iso + "T12:00:00"), read_weigh_ins, lambda day: len(day["dateWeightList"]) == 1)
await write_then_read_back("add_weigh_in_with_timestamps", add_weigh_in_with_timestamps(62.0, "kg", yesterday_iso + "T12:05:00", yesterday_iso + "T11:05:00"), read_weigh_ins, lambda day: len(day["dateWeightList"]) == 2)
await write_then_read_back("add_body_composition", add_body_composition(yesterday_iso + "T12:10:00", 63.0, percent_fat=20.0), read_weigh_ins, lambda day: len(day["dateWeightList"]) == 3)
first_sample_id = (await read_weigh_ins())["dateWeightList"][0]["samplePk"]
await write_then_read_back("delete_weigh_in", delete_weigh_in(first_sample_id, yesterday_iso), read_weigh_ins, lambda day: len(day["dateWeightList"]) == 2)
await write_then_read_back("delete_weigh_ins", delete_weigh_ins(yesterday_iso, True), read_weigh_ins, lambda day: day["dateWeightList"] == [])
drop_undo("weigh-ins of", yesterday_iso)
""",
    "blood_pressure": """
async def read_test_readings():
    summaries = (await get_blood_pressure(yesterday_iso, yesterday_iso))["measurementSummaries"]
    return [reading for summary in summaries for reading in summary["measurements"] if TEST_NAME in (reading["notes"] or "")]
async def delete_test_readings():
    for reading in await read_test_readings():
        await delete_blood_pressure(str(reading["version"]), yesterday_iso)
register_undo("blood pressure readings of", yesterday_iso, delete_test_readings)
await write_then_read_back("set_blood_pressure", set_blood_pressure(120, 80, 60, yesterday_iso + "T12:00:00", TEST_NAME + " reading"), read_test_readings, lambda readings: len(readings) == 1)
await write_then_read_back("update_blood_pressure", update_blood_pressure((await read_test_readings())[0], notes=TEST_NAME + " edited"), read_test_readings, lambda readings: len(readings) == 1 and readings[0]["notes"] == TEST_NAME + " edited")
await write_then_read_back("delete_blood_pressure", delete_blood_pressure(str((await read_test_readings())[0]["version"]), yesterday_iso), read_test_readings, lambda readings: readings == [])
drop_undo("blood pressure readings of", yesterday_iso)
""",
    "hydration": """
read_hydration = lambda: get_hydration_data(yesterday_iso)
before_ml = (await read_hydration())["valueInML"]
async def restore_hydration():
    current_ml = (await read_hydration())["valueInML"]
    if current_ml != before_ml:
        await add_hydration_data(before_ml - current_ml, yesterday_iso + "T12:00:00.000", yesterday_iso)
register_undo("hydration of", yesterday_iso, restore_hydration)
await write_then_read_back("add_hydration_data", add_hydration_data(100, yesterday_iso + "T12:00:00.000", yesterday_iso), read_hydration, lambda hydration: hydration["valueInML"] == before_ml + 100)
await write_then_read_back("add_hydration_data", add_hydration_data(-100, yesterday_iso + "T12:00:00.000", yesterday_iso), read_hydration, lambda hydration: hydration["valueInML"] == before_ml)
drop_undo("hydration of", yesterday_iso)
""",
    "nap": """
def gmt_stamp(moment):
    return moment.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
async def read_nap_stamps():
    return [nap["napStartTimestampGMT"][:19] for nap in await get_naps(today_iso)]
now_seconds = (await now()).replace(microsecond=0)
added_start = now_seconds - datetime.timedelta(minutes=60)
moved_start = now_seconds - datetime.timedelta(minutes=55)
async def delete_our_naps():
    for stamp in await read_nap_stamps():
        if stamp in [gmt_stamp(added_start), gmt_stamp(moved_start)]:
            await delete_nap(today_iso, stamp)
register_undo("nap", today_iso, delete_our_naps)
await write_then_read_back("add_nap", add_nap(added_start, now_seconds - datetime.timedelta(minutes=30)), read_nap_stamps, lambda stamps: gmt_stamp(added_start) in stamps)
await write_then_read_back("set_nap_window", set_nap_window(today_iso, gmt_stamp(added_start), moved_start, now_seconds - datetime.timedelta(minutes=35)), read_nap_stamps, lambda stamps: gmt_stamp(moved_start) in stamps and gmt_stamp(added_start) not in stamps)
await delete_then_read_back("delete_nap", lambda: delete_nap(today_iso, gmt_stamp(moved_start)), read_nap_stamps, lambda stamps: gmt_stamp(moved_start) in stamps)
drop_undo("nap", today_iso)
""",
    "sleep_note": """
async def read_sleep_day():
    return (await get_sleep_data(yesterday_iso))["dailySleepDTO"]
async def read_note():
    return (await read_sleep_day()).get("userNote")
sleep_day = await read_sleep_day()
if not sleep_day.get("sleepTimeSeconds"):
    skip_round_trip(round_trip_methods, "yesterday has no sleep, and a note needs one")
if sleep_day.get("userNote") is not None:
    skip_round_trip(round_trip_methods, "yesterday already has a sleep note, left alone")
register_undo("sleep note of", yesterday_iso, lambda: delete_sleep_note(yesterday_iso))
await write_then_read_back("set_sleep_note", set_sleep_note(yesterday_iso, TEST_NAME + " note"), read_note, lambda note: note == TEST_NAME + " note")
await write_then_read_back("delete_sleep_note", delete_sleep_note(yesterday_iso), read_note, lambda note: note is None)
drop_undo("sleep note of", yesterday_iso)
""",
    "lifestyle": """
read_habits = lambda: get_lifestyle_behaviors(today_iso)
created = await call_and_record("create_lifestyle_behaviors", create_lifestyle_behaviors([{"name": TEST_NAME + " habit", "measurement_type": "NONE", "sleep_related": False}]))
habit_id = created[0]["behaviourId"]
if [habit["behaviourId"] for habit in await read_habits() if habit["name"] == TEST_NAME + " habit"] != [habit_id]:
    raise ValueError("the habit just created is not the only one named TEST, left alone")
register_undo("lifestyle behavior", habit_id, lambda: delete_lifestyle_behaviors([habit_id]))
await write_then_read_back("update_lifestyle_behavior", update_lifestyle_behavior(habit_id, name=TEST_NAME + " renamed"), read_habits, lambda habits: len([habit for habit in habits if habit["behaviourId"] == habit_id and habit["name"] == TEST_NAME + " renamed"]) == 1)
await call_and_record("log_lifestyle_behavior", log_lifestyle_behavior(habit_id, yesterday_iso, True), NOT_READ_BACK)
await call_and_record("clear_lifestyle_behavior_log", clear_lifestyle_behavior_log(habit_id, yesterday_iso), NOT_READ_BACK)
await delete_then_read_back("delete_lifestyle_behaviors", lambda: delete_lifestyle_behaviors([habit_id]), read_habits, lambda habits: habit_id in [habit["behaviourId"] for habit in habits])
drop_undo("lifestyle behavior", habit_id)
""",
    "jetlag_trip": """
start = (today_date + datetime.timedelta(days=200)).isoformat()
end = (today_date + datetime.timedelta(days=203)).isoformat()
flight = {"originLocation": TEST_NAME, "originTimezone": "+01:00", "originTimestamp": start + "T10:00:00.00", "destinationLocation": TEST_NAME, "destinationTimezone": "-05:00", "destinationTimestamp": start + "T14:00:00.00"}
new_trip = await call_and_record("add_jetlag_trip", add_jetlag_trip(start, end, [flight]))
trip_id = new_trip["tripId"]
register_undo("jet lag trip", trip_id, lambda: delete_jetlag_trip(trip_id))
moved_flight = dict(new_trip["flights"][0])
moved_flight["originLocation"] = TEST_NAME + " moved"
await write_then_read_back("update_jetlag_trip", update_jetlag_trip(trip_id, start, end, [moved_flight]), lambda: get_jetlag_trips(), lambda trips: len([trip for trip in trips if trip["tripId"] == trip_id and trip["flights"][0]["originLocation"] == TEST_NAME + " moved"]) == 1)
await delete_then_read_back("delete_jetlag_trip", lambda: delete_jetlag_trip(trip_id), lambda: get_jetlag_trips(), lambda trips: trip_id in [trip["tripId"] for trip in trips])
drop_undo("jet lag trip", trip_id)
""",
}

LEFTOVERS_SCRIPT = (
    PRELUDE
    + """
test_objects = []
for gear in await get_gear_list(0, 100, ["ACTIVE", "RETIRED"]):
    if gear["name"].startswith(TEST_NAME):
        test_objects.append("gear " + gear["uuid"])
for dog in await get_dogs():
    if dog["name"].startswith(TEST_NAME):
        test_objects.append("dog " + str(dog["id"]))
for habit in await get_lifestyle_behaviors(today_iso):
    if habit["name"].startswith(TEST_NAME):
        test_objects.append("lifestyle behavior " + str(habit["behaviourId"]))
for activity in await get_activities_by_date(yesterday_iso, today_iso):
    if (activity["activityName"] or "").startswith(TEST_NAME):
        test_objects.append("activity " + str(activity["activityId"]))
for week_day in (in_7_days, in_9_days):
    for item in (await get_calendar_week(week_day))["calendarItems"]:
        if (item["title"] or "").startswith(TEST_NAME):
            test_objects.append("calendar note " + str(item["id"]))
return test_objects
"""
)


def methods_covered(body: str) -> list[str]:
    calls = "call_and_record|write_then_read_back|delete_then_read_back|delete_test_activity"
    return list(dict.fromkeys(re.findall(rf'(?:{calls})\("(?!cleanup)(\w+)"', body)))


def round_trip_script(body: str) -> str:
    return "\n".join(
        [
            PRELUDE,
            f"round_trip_methods = {methods_covered(body)!r}",
            "try:",
            textwrap.indent(body.strip(), "    "),
            "except Exception as error:",
            '    verdict_by_method["stopped_by"] = str(error)',
            "finally:",
            textwrap.indent(CLEANUP.strip(), "    "),
        ]
    )


SKIPPED_METHODS_TEXT = """
nutrition is not enabled on the account the audit ran on (403): add_favorite_food copy_food_logs create_custom_food create_custom_meal create_recipe delete_custom_food delete_custom_meal delete_food_logs delete_recipe log_custom_meal log_food move_food_logs quick_add_food remove_favorite_food set_custom_meal_favorite update_custom_food update_custom_meal update_food_log update_recipe
changes a setting or a default of the account: update_user_settings update_device_settings update_heart_rate_zones update_power_zones set_primary_activity_tracker set_primary_training_device set_daily_goal set_steps_goal set_lifestyle_auto_logging set_tracked_lifestyle_behaviors set_gear_default update_nutrition_settings update_nutrition_meals
consent and menstrual data are never written by the audit: grant_upload_consent decline_upload_consent confirm_menstrual_period_start init_menstrual_cycle_setup update_menstrual_calendar update_menstrual_daily_log update_menstrual_settings
sends something to a device: request_reload push_workout_to_device send_scheduled_workouts_to_devices
course method, not covered here: convert_activity_to_course create_course update_course delete_course import_course set_course_favorite
workout method, already run on a real account: copy_workout delete_workout reschedule_workout schedule_workout unschedule_workout update_workout upload_workout upload_cycling_workout upload_running_workout upload_strength_workout upload_swimming_workout
training plan on the real calendar: schedule_training_plan delete_training_plan
needs an activity file, an image or a real activity: upload_activity import_activity upload_activity_image delete_activity_image upload_dog_photo upload_nutrition_image delete_nutrition_image set_activity_exercise_sets recognize_food_image
cannot be undone or restored exactly: create_sleep_window set_sleep_window request_report
"""
SKIPPED_METHODS_BY_REASON = {
    reason: names.split() for reason, names in (line.split(": ") for line in SKIPPED_METHODS_TEXT.strip().splitlines())
}
AUDITED_METHODS = [method for body in ROUND_TRIPS.values() for method in methods_covered(body)]
SKIPPED_METHOD_NAMES = [method for methods in SKIPPED_METHODS_BY_REASON.values() for method in methods]
