import asyncio
import json
import sys
from collections import Counter
from typing import Any

from mcp import Client

from benchmarks.token_bench import text_of
from garmin_codemode_mcp.server import RATE_LIMIT_COOLDOWN_SECONDS, build_server
from write_audit.round_trips import (
    LEFTOVERS_SCRIPT,
    ROUND_TRIPS,
    SKIPPED_METHODS_BY_REASON,
    methods_covered,
    round_trip_script,
)


async def run_script(client: Client, script: str) -> Any:
    return json.loads(text_of(await client.call_tool("execute", {"code": script})))["result"]


async def run_round_trip(client: Client, body: str) -> dict[str, Any]:
    try:
        return await run_script(client, round_trip_script(body))
    except RuntimeError as error:
        return {
            "verdict_by_method": {"stopped_by": str(error)},
            "left_behind": ["unknown: the script stopped before its cleanup"],
        }


def verdict_of(round_trip_report: dict[str, Any], method: str) -> str:
    verdict_by_method = round_trip_report["verdict_by_method"]
    if method in verdict_by_method:
        return verdict_by_method[method]
    return f"not run: {verdict_by_method['stopped_by']}"


def verdict_word(verdict: str) -> str:
    return verdict.split(":")[0].split(" (")[0]


async def find_leftovers(client: Client) -> list[str]:
    try:
        return await run_script(client, LEFTOVERS_SCRIPT)
    except RuntimeError as error:
        return [f"the search failed: {error}"]


async def audit(names: list[str]) -> int:
    verdicts: list[tuple[str, str]] = []
    async with Client(build_server(allow_writes=True)) as client:
        for name in names:
            round_trip_report = await run_round_trip(client, ROUND_TRIPS[name])
            round_trip_verdicts = [
                (method, verdict_of(round_trip_report, method)) for method in methods_covered(ROUND_TRIPS[name])
            ]
            for method, verdict in round_trip_verdicts:
                print(f"{method}: {verdict}", flush=True)
            verdicts += round_trip_verdicts
            if round_trip_report["left_behind"]:
                print(f"LEFT BEHIND by {name}, delete by hand: {round_trip_report['left_behind']}")
                await asyncio.sleep(RATE_LIMIT_COOLDOWN_SECONDS)
                print(f"A search for TEST objects finds: {await find_leftovers(client)}")
                return 1
        leftovers = await find_leftovers(client)
    for reason, methods in SKIPPED_METHODS_BY_REASON.items():
        verdicts += [(method, f"skipped: {reason}") for method in methods]
        print("\n".join(f"{method}: skipped: {reason}" for method in methods))
    counts = Counter(verdict_word(verdict) for _, verdict in verdicts)
    print(f"\n{dict(counts)}")
    print(f"TEST gear, dogs, habits, activities and calendar notes still on the account: {leftovers or 'none'}")
    return 1 if counts["fails"] or leftovers else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(audit(sys.argv[1:] or list(ROUND_TRIPS))))
