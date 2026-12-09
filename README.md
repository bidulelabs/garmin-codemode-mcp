# garmin-codemode-mcp

An MCP server for Garmin Connect in code mode. Instead of one tool per endpoint, the model
gets three tools and writes a short Python script against the
[garminconnect](https://github.com/cyberjunky/python-garminconnect) library. The script runs
in a sandbox, and only what it returns reaches the model's context.

A question like "my weekly running volume over 12 weeks" or "the cardiac drift of my last long
run" becomes one script: it fetches the activities, reads 1,600 heart rate points, computes the
answer, and returns a few numbers instead of megabytes of JSON.

Not affiliated with or endorsed by Garmin.

## How it works

| Tool | What it does |
|---|---|
| `search` | Finds garminconnect methods for a few keywords. One line each: name, parameters, return type, summary. |
| `describe` | Full documentation of named methods, with the recorded shape of their result (keys and types, no values). |
| `execute` | Runs a Python script in a [Monty](https://github.com/pydantic/monty) sandbox. Each method is an async function of the same name. |

```python
import statistics

runs = await get_activities_by_date("2026-10-01", "2026-12-08", "running")
longest = max(runs, key=lambda run: run["duration"])
rows = parse_activity_detail_metrics(await get_activity_details(longest["activityId"]))
heart_rates = [row["directHeartRate"] for row in rows if row.get("directHeartRate")]
return {"date": longest["startTimeLocal"][:10], "avg_hr": round(statistics.mean(heart_rates))}
```

The three tool definitions weigh about 3,400 characters, whatever the number of Garmin methods
(303 readable today).

## Setup

You need [uv](https://docs.astral.sh/uv/).

Log in once. This asks for your Garmin email, password and MFA code if your account has one,
and saves tokens in `~/.garminconnect` (the same place as garminconnect and garmin_mcp, so an
existing login works as is):

```bash
uvx --from git+https://github.com/bidulelabs/garmin-codemode-mcp garmin-codemode-mcp-login
```

Claude Code:

```bash
claude mcp add garmin -- uvx --from git+https://github.com/bidulelabs/garmin-codemode-mcp garmin-codemode-mcp
```

Claude Desktop (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "garmin": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/bidulelabs/garmin-codemode-mcp", "garmin-codemode-mcp"]
    }
  }
}
```

| Variable | Effect |
|---|---|
| `GARMINTOKENS` | Token directory, or the token JSON itself. Default: `~/.garminconnect`. |
| `GARMIN_CODEMODE_ALLOW_WRITES=1` | Also expose write methods (edit or delete activities, upload workouts). Off by default. |

The server never logs in with a password: when the tokens are missing or expired, `execute`
asks you to run `garmin-codemode-mcp-login` again. To switch to another Garmin account, delete the
token directory before logging in.

## Read-only by default

Behind `execute`, your client no longer sees which Garmin method a script calls, so the
per-tool confirmation it shows for write tools is gone. The server therefore exposes only read
methods unless `GARMIN_CODEMODE_ALLOW_WRITES=1`, and then marks `execute` as destructive so
clients ask before each run.

A method counts as a read when its name starts with `get_`, `count_`, `search_`,
`calculate_`, `lookup_` or `has_`, and when its source code, followed through the garminconnect
methods and functions it calls, sends no POST, PUT, PATCH or DELETE request. Every other method counts as a write,
including methods a new garminconnect version adds. Raw requests (`connectapi`,
`query_garmin_graphql`), file downloads and session methods are never exposed.

To review the classification yourself:

```bash
uv run python -m garmin_codemode_mcp.catalog
```

Garmin data contains text written by people (activity names, notes, shared courses). A script
can return that text to the model, so a prompt injection is possible. Read-only, the harm is
limited to what the model then writes in the chat. With writes allowed, it could reach your
account: keep writes off if your account receives text from others.

## Limits per `execute`

| Limit | Value |
|---|---|
| Garmin calls | 100, one at a time, at least 0.25 s apart (also inside `asyncio.gather`) |
| Duration | 120 s in all, Garmin calls included; 60 s of script computing |
| Output | 20,000 characters |
| Sandbox memory | 256 MB |
| `parse_activity_detail_metrics` | 2,000,000 values per call |

After a Garmin rate limit, every later Garmin call of the script fails and `execute` returns
the rate limit error, even if the script caught it. For the next 60 s, other `execute` runs
get the same error without calling Garmin. When `execute` ends (timeout included), its
Garmin calls still waiting are refused; a call already sent may still complete. The sandbox has no
file system, network or environment variables.

## Result shapes

`describe` shows the shape of each read method's result, recorded once on a real account and
shipped in `src/garmin_codemode_mcp/shapes.json`. Shapes hold keys and types only: dates and
ids used as keys become `<key>`, and tests check that no value is left. Methods that could not
be recorded (no sample id, endpoint not available for the account) say so. Shapes longer than
4,000 characters are cut in `describe`.

After a garminconnect upgrade, record them again on your own account, then read the diff
before committing it:

```bash
uv run python -m garmin_codemode_mcp.shapes
```

The recording makes about 300 read calls, 0.6 s apart. If Garmin rate-limits it, run it again:
it keeps the shapes already recorded for the same garminconnect version.

## Development

```bash
uv sync
uv run pytest
uv run ruff check . && uv run ruff format --check . && uv run ty check
```

## License

MIT. Dependencies: garminconnect, mcp and pydantic-monty, all MIT.
