# garmin-codemode-mcp

[![PyPI](https://img.shields.io/pypi/v/garmin-codemode-mcp)](https://pypi.org/project/garmin-codemode-mcp/)
[![Python](https://img.shields.io/pypi/pyversions/garmin-codemode-mcp)](https://pypi.org/project/garmin-codemode-mcp/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](https://github.com/bidulelabs/garmin-codemode-mcp/blob/main/LICENSE)

<!-- mcp-name: io.github.bidulelabs/garmin-codemode -->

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

Add the server to your client (below) and ask a Garmin question. The first time, when no login is
saved, `execute` tells the assistant to send you to a login page: it opens in your browser at
`http://127.0.0.1:<port>/login/<one-time key>`, served by the server on your own computer. Type your Garmin
email and password there, and the MFA code if your account has one. The assistant never sees any of it:
the page sends them to Garmin only, and the server saves tokens in `~/.garminconnect` (the same place as
garminconnect and garmin_mcp, so an existing login works as is). Then tell the assistant you are logged
in, and it retries.

The page only answers on `127.0.0.1`, only with its random key in the address, and closes after a
successful login or after 10 minutes. The key reaches the assistant (it is in the message that sends you
to the page), but it is worth nothing once the page is closed.

If you prefer a terminal, or have no browser, log in once with:

```bash
uvx --from garmin-codemode-mcp garmin-codemode-mcp-login
```

Claude Code:

```bash
claude mcp add garmin -- uvx garmin-codemode-mcp
```

Claude Desktop (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "garmin": {
      "command": "uvx",
      "args": ["garmin-codemode-mcp"]
    }
  }
}
```

Claude Desktop also installs the `.mcpb` file attached to each [release](https://github.com/bidulelabs/garmin-codemode-mcp/releases): open it, then log in once as above.

Claude Code can also install it as a plugin, which only adds the server (log in once as above):

```
/plugin install garmin-codemode --marketplace bidulelabs/garmin-codemode-mcp
```

Other clients:

| Client | Install |
|---|---|
| Cursor | [One-click install](cursor://anysphere.cursor-deeplink/mcp/install?name=garmin&config=eyJjb21tYW5kIjoidXZ4IiwiYXJncyI6WyJnYXJtaW4tY29kZW1vZGUtbWNwIl19) |
| VS Code | [One-click install](vscode:mcp/install?%7B%22name%22%3A%22garmin%22%2C%22type%22%3A%22stdio%22%2C%22command%22%3A%22uvx%22%2C%22args%22%3A%5B%22garmin-codemode-mcp%22%5D%7D) |
| Codex | `codex mcp add garmin -- uvx garmin-codemode-mcp` |

To run the latest commit instead of the last release, replace `garmin-codemode-mcp` by `--from git+https://github.com/bidulelabs/garmin-codemode-mcp garmin-codemode-mcp` in the commands above (not in the one-click links).

| Variable | Effect |
|---|---|
| `GARMINTOKENS` | Token directory, or the token JSON itself. Default: `~/.garminconnect`. |
| `GARMIN_CODEMODE_ALLOW_WRITES=1` | Also expose write methods (edit or delete activities, upload workouts). Off by default. |

The server only logs in through the login page, and only when the tokens are missing or expired:
`execute` then gives the assistant the address of a new page. If `GARMINTOKENS` holds the tokens
themselves rather than a directory, there is no login page: replace the tokens, or unset it. To switch to
another Garmin account, delete the token directory and ask a Garmin question again.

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

## Benchmarks

Two measures against [Taxuspt/garmin_mcp](https://github.com/Taxuspt/garmin_mcp) (159 tools,
pinned at commit 8358db9), one Garmin account, December 2026.

### Without a model

`uv run python -m benchmarks.token_bench` runs the same three questions through the upstream
tools and through `search`, `describe` and `execute` with a script written by hand, and counts
the tokens the model would read: tool definitions used, arguments, results, script. Tokens are
characters / 4.

| Question | Upstream | Here | Ratio |
|---|---:|---:|---:|
| Running volume, 12 weeks | 6,638 | 1,652 | 4.0x |
| HRV and sleep, 28 nights | 6,278 | 896 | 7.0x |
| Work laps of every run, 14 days | 21,506 | 1,988 | 10.8x |

Definitions loaded up front: 42,185 tokens upstream, 815 here.

### With a model

`uv run python -m benchmarks.run_trials` asks Claude Code (2.1.335, `claude -p`, Sonnet 5.5) four
questions, three times each, with one server at a time (`--strict-mcp-config`), read-only tools
and no shell or web. `uv run python -m benchmarks.compare_trials` reads the result files and the
session transcripts and prints the table. Raw result files hold your Garmin data, so they stay in
the git-ignored `benchmarks/results/`.

Mean of 3 runs per cell:

| Question | Server | Cost | Turns | New tokens read | `execute` | `search` + `describe` |
|---|---|---:|---:|---:|---:|---:|
| Running volume, 12 weeks | upstream | $0.194 | 3.3 | 32,466 | | |
| | here | $0.111 | 4.0 | 19,074 | 1.0 | 1.0 |
| HRV and sleep, 28 nights | upstream | $0.169 | 4.0 | 31,997 | | |
| | here | $0.130 | 7.0 | 19,710 | 2.0 | 3.0 |
| Work laps of every run, 14 days | upstream | $0.282 | 8.7 | 54,465 | | |
| | here | $0.149 | 6.3 | 23,625 | 2.0 | 2.3 |
| Cardiac drift of the longest run, 8 weeks | upstream | $0.464 | 6.0 | 35,622 | | |
| | here | $0.133 | 5.0 | 21,269 | 2.0 | 1.0 |

"New tokens read" is the prompt-cache write: what the model read for the first time, tool
results included. Over the first three questions the average cost is $0.130 here and $0.215
upstream.

- **Same answers.** For the first three questions, every answer from this server matches the
  values (km, D+, hours, HRV, sleep, paces, heart rates) of at least one upstream run. The
  upstream runs differ among themselves on HRV and sleep: on both servers the model cut the 28 nights into weeks
  starting on 11 or 12 November, and the averages agree once the cut is the same.
- **Exploratory scripts.** Counting every `execute` but the last as exploratory, volume and work
  laps needed at most one in each run; HRV and sleep needed one, none and two.
  The drift question has no direct upstream equivalent: the upstream arm averaged the heart rate
  of 1 km laps (up to 11 calls, one run at $0.635) instead of the 6,000 per-second points. Both
  picked the same run and gave the same distance, duration and first half, with a different
  second half (+2.7 to +3.1 % here, +2.8 to +4.6 % upstream).

Limits of the measure:
- One account; three runs per cell, so a cost difference under about 15 % is
  noise.
- The model decides the week boundaries, the rounding and the table layout. Answers are compared
  by the numbers in their tables and lists, within 0.5 %, and a person should read a few.
- Costs are Claude Code's own `total_cost_usd`, including its fixed context, which is why the saving
  in cost is smaller than the saving in data.
- The upstream tool list for the trial is the 109 read tools of garmin_mcp; its numbers move with
  its version and Garmin's responses.

## Development

```bash
uv sync
uv run pytest
uv run ruff check . && uv run ruff format --check . && uv run ty check
```

## License

MIT. Dependencies: garminconnect, mcp and pydantic-monty, all MIT.
