import asyncio
import json
from datetime import date, timedelta
from string import Template

from mcp import Client, StdioServerParameters
from mcp.types import CallToolResult

from benchmarks.arms import SERVER_COMMANDS
from garmin_codemode_mcp.server import build_server

CHARS_PER_TOKEN = 4

VOLUME_SCRIPT = Template("""
from datetime import date, timedelta

weeks = {}
for activity in await get_activities_by_date("$start", "$end"):
    if activity["activityType"]["typeKey"] not in ("running", "trail_running"):
        continue
    day = date.fromisoformat(activity["startTimeLocal"][:10])
    monday = (day - timedelta(days=day.weekday())).isoformat()
    week = weeks.setdefault(monday, {"runs": 0, "km": 0, "d_plus_m": 0, "hours": 0})
    week["runs"] += 1
    week["km"] += activity["distance"] / 1000
    week["d_plus_m"] += activity["elevationGain"] or 0
    week["hours"] += activity["duration"] / 3600
return {monday: {key: round(value, 1) for key, value in week.items()} for monday, week in sorted(weeks.items())}
""")

RECOVERY_SCRIPT = Template("""
from datetime import date, timedelta
import statistics

weeks = {}
low_hrv_nights = []
for night in await get_sleep_daily("$start", "$end"):
    values = night["values"]
    day = date.fromisoformat(night["calendarDate"])
    monday = (day - timedelta(days=day.weekday())).isoformat()
    weeks.setdefault(monday, []).append(values)
    if values["avgOvernightHrv"] and values["avgOvernightHrv"] < 60:
        low_hrv_nights.append([night["calendarDate"], values["avgOvernightHrv"]])
rows = {}
for monday, nights in sorted(weeks.items()):
    rows[monday] = {
        "nights": len(nights),
        "hrv_ms": round(statistics.mean(n["avgOvernightHrv"] for n in nights if n["avgOvernightHrv"]), 1),
        "sleep_hours": round(statistics.mean(n["totalSleepTimeInSeconds"] for n in nights) / 3600, 1),
        "sleep_score": round(statistics.mean(n["sleepScore"] for n in nights if n["sleepScore"]), 1),
    }
return {"weeks": rows, "low_hrv_nights": low_hrv_nights}
""")

LAPS_SCRIPT = Template("""
sessions = []
for run in await get_activities_by_date("$start", "$end"):
    if run["activityType"]["typeKey"] not in ("running", "trail_running"):
        continue
    splits = await get_activity_splits(str(run["activityId"]))
    work_laps = [lap for lap in splits["lapDTOs"] if lap["intensityType"] == "ACTIVE"]
    if len(work_laps) < 2:
        continue
    sessions.append({
        "date": run["startTimeLocal"][:10],
        "name": run["activityName"],
        "work_laps": [
            [round(lap["duration"]), round(1000 / lap["averageSpeed"]), lap["averageHR"]] for lap in work_laps
        ],
    })
return {"work_lap_columns": ["seconds", "pace_s_per_km", "avg_hr"], "sessions": sessions}
""")


def last_complete_weeks(count: int) -> tuple[str, str]:
    this_monday = date.today() - timedelta(days=date.today().weekday())
    return (this_monday - timedelta(weeks=count)).isoformat(), (this_monday - timedelta(days=1)).isoformat()


def last_days(count: int) -> tuple[str, str]:
    return (date.today() - timedelta(days=count)).isoformat(), (date.today() - timedelta(days=1)).isoformat()


def text_of(result: CallToolResult) -> str:
    text = "".join(block.text for block in result.content if block.type == "text")
    if result.is_error:
        raise RuntimeError(text)
    return text


async def tool_definitions(client: Client) -> dict[str, str]:
    return {tool.name: tool.model_dump_json(exclude_none=True) for tool in (await client.list_tools()).tools}


def tokens(text: str) -> int:
    return round(len(text) / CHARS_PER_TOKEN)


async def upstream_tokens(upstream: Client, definitions: dict[str, str], calls: list[tuple[str, dict]]) -> int:
    texts = [definitions[name] for name in dict.fromkeys(name for name, _ in calls)]
    for name, arguments in calls:
        texts += [json.dumps(arguments), text_of(await upstream.call_tool(name, arguments))]
    return tokens("".join(texts))


async def upstream_laps_calls(upstream: Client, start: str, end: str) -> list[tuple[str, dict]]:
    listing_arguments = {"start_date": start, "end_date": end}
    listing = json.loads(text_of(await upstream.call_tool("get_activities_by_date", listing_arguments)))
    runs = [activity for activity in listing["activities"] if activity["type"] in ("running", "trail_running")]
    return [("get_activities_by_date", listing_arguments)] + [
        ("get_activity_splits", {"activity_id": run["id"]}) for run in runs
    ]


async def our_tokens(ours: Client, search_query: str, method_names: list[str], script: str) -> int:
    search_text = text_of(await ours.call_tool("search", {"query": search_query}))
    describe_text = text_of(await ours.call_tool("describe", {"names": method_names}))
    execute_text = text_of(await ours.call_tool("execute", {"code": script}))
    return tokens(search_text + describe_text + script + execute_text)


async def main() -> None:
    volume_start, volume_end = last_complete_weeks(12)
    recovery_start, recovery_end = last_days(28)
    laps_start, laps_end = last_days(14)
    command, *args = SERVER_COMMANDS["upstream"]
    async with Client(StdioServerParameters(command=command, args=args)) as upstream, Client(build_server()) as ours:
        upstream_definitions = await tool_definitions(upstream)
        print(
            f"Tool definitions: upstream {tokens(''.join(upstream_definitions.values()))} tokens, "
            f"ours {tokens(''.join((await tool_definitions(ours)).values()))}"
        )
        scenarios = [
            (
                "Running volume, 12 weeks",
                [("get_activities_by_date", {"start_date": volume_start, "end_date": volume_end})],
                (
                    "activities by date",
                    ["get_activities_by_date"],
                    VOLUME_SCRIPT.substitute(start=volume_start, end=volume_end),
                ),
            ),
            (
                "HRV and sleep, 28 nights",
                [
                    ("get_hrv_trend", {"start_date": recovery_start, "end_date": recovery_end}),
                    ("get_sleep_summary_range", {"start_date": recovery_start, "end_date": recovery_end}),
                ],
                (
                    "sleep daily",
                    ["get_sleep_daily"],
                    RECOVERY_SCRIPT.substitute(start=recovery_start, end=recovery_end),
                ),
            ),
            (
                "Work laps, 14 days",
                await upstream_laps_calls(upstream, laps_start, laps_end),
                (
                    "activity splits",
                    ["get_activities_by_date", "get_activity_splits"],
                    LAPS_SCRIPT.substitute(start=laps_start, end=laps_end),
                ),
            ),
        ]
        print(f"{'Question':28} {'Upstream':>9} {'Ours':>6} {'Ratio':>6}")
        for title, upstream_calls, our_arguments in scenarios:
            upstream_total = await upstream_tokens(upstream, upstream_definitions, upstream_calls)
            our_total = await our_tokens(ours, *our_arguments)
            print(f"{title:28} {upstream_total:>9} {our_total:>6} {upstream_total / our_total:>5.1f}x")


if __name__ == "__main__":
    asyncio.run(main())
