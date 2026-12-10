# How it works

Instead of one tool per endpoint, the model gets three tools and writes a short Python script
against the [garminconnect](https://github.com/cyberjunky/python-garminconnect) library. The
script runs in a sandbox, and only what it returns reaches the model's context.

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

The `upload_*_workout` methods take a plain dict in Garmin's workout JSON format, since a script
cannot build garminconnect's workout classes. The server checks the dict against the matching
class before sending it, and `describe` shows an example workout with the step, end condition and
target ids.

`import_course` takes GPX text, or the path of a `.gpx` file on your computer, and saves it as a course
in one call: garminconnect's own method only has Garmin parse the file and returns a course Garmin has
not saved yet, so the server fills in the fields Garmin requires (activity type, distance, start point)
and creates it. Waypoints in the GPX become course points.

The three tool definitions weigh about 4,700 characters, whatever the number of Garmin methods
(309 readable today).

## Configuration

| Variable | Effect |
|---|---|
| `GARMINTOKENS` | Token directory, or the token JSON itself. Default: `~/.garminconnect`. |
| `GARMIN_CODEMODE_ALLOW_WRITES=0` | Hide write methods (create, schedule or send workouts, edit or delete activities). They are exposed by default. |
| `GARMIN_CODEMODE_HTTP_TOKEN` | Secret of at least 32 characters, required by `--http-port`. |

The token directory is the same as garminconnect and garmin_mcp, so an existing login works as is.

## Over HTTP

`garmin-codemode-mcp --http-port 8765` serves the same three tools over streamable HTTP at
`http://127.0.0.1:8765/mcp`, instead of stdio. It is meant to sit behind a tunnel, for claude.ai and the
mobile app (steps in the [README](../README.md#use-it-from-claudeai-or-your-phone)).

- It listens on `127.0.0.1` only, and the address cannot be changed.
- It does not start without `GARMIN_CODEMODE_HTTP_TOKEN` (at least 32 characters) or without a saved Garmin
  login: there is no login page over HTTP, and a login that expires makes `execute` tell the user to run
  `garmin-codemode-mcp-login` on the computer that runs the server.
- Every request needs `Authorization: Bearer <token>`. Anything else gets the same 401, with no detail.
  A request with the right token but another `Host` or an `Origin` header is refused too (421, 403):
  point the tunnel at `127.0.0.1:<port>` and set its Host header to the same value.
- Each request stands alone (no session to lose when the computer sleeps), and answers are plain JSON.
- A tunnel may cut a request after about 100 s while the script keeps running: check Garmin before retrying.

## Logging in

The server only logs in through a login page, and only when the tokens are missing or expired:
`execute` then opens a page in your browser at `http://127.0.0.1:<port>/login/<one-time key>`, served by
the server on your own computer, and tells the assistant it did, without the address. Each new attempt
opens the same page in a new tab, so a tab closed by mistake comes back. Type your
Garmin email and password there, and the MFA code if your account has one. The page sends them to
Garmin only, and the server saves the tokens. Then tell the assistant you are logged in, and it retries.

The page only answers on `127.0.0.1`, only with its random key in the address, and closes after a
successful login or after 10 minutes. A connection that sends nothing is dropped after 10 seconds.

If `GARMINTOKENS` holds the tokens themselves rather than a directory, there is no login page: replace the
tokens, or unset it. To switch to another Garmin account, delete the token directory and ask a Garmin
question again. If you prefer a terminal, or have no browser, log in once with:

```bash
uvx --from garmin-codemode-mcp garmin-codemode-mcp-login
```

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
Garmin calls still waiting are refused; a call already sent may still complete. The script itself has
no file system, network or environment variables. Seven write methods read a file whose path the script
names, on the machine running the server, and each accepts only its own file type: `upload_activity` and
`import_activity` (FIT, GPX, TCX), `import_course` (GPX), `upload_activity_image`, `upload_nutrition_image`
and `recognize_food_image` (images), `upload_dog_photo` (photos).

## Result shapes

`describe` shows the shape of each read method's result, recorded once on a real account and
shipped in `src/garmin_codemode_mcp/shapes.json`. Shapes hold keys and types only: dates and
ids used as keys become `<key>`, and tests check that no value is left. Methods that could not
be recorded (no sample id, endpoint not available for the account) say so. Shapes longer than
4,000 characters are cut in `describe`.

In read-only mode, a read method with no entry in `shapes.json` stays hidden: the methods a new
garminconnect version adds appear only once someone has recorded and reviewed them. After a
garminconnect upgrade, record them again on your own account, then read the diff before
committing it:

```bash
uv run python -m garmin_codemode_mcp.shapes
```

The recording makes about 300 read calls, 0.6 s apart. If Garmin rate-limits it, run it again:
it keeps the shapes already recorded for the same garminconnect version.

## Write audit

Write methods are checked by hand, on a real account, because no test can tell that Garmin
still accepts the request. `write_audit/` runs one round trip per family through the real
server: create an object named `TEST garmin-codemode ...`, read it back, change it, delete it and
check it is gone, or set a value and put the exact previous one back. It never touches settings,
devices, zones, consent, menstrual data, existing activities or courses, and it prints one line
per write method: `works`, `fails` with Garmin's error, `not run` when an earlier step stopped the
round trip, or `skipped` with the reason. After a garminconnect upgrade, run it on your own
account, then add the methods that fail every time to `ALWAYS_FAILING_WRITES` in `catalog.py`:

```bash
uv run python -m write_audit.run_audit
```

Pass round trip names (`gear`, `activity`, ...) to run only those. A test fails when a write
method is neither in a round trip nor in the skipped list, so a new method has to be added to
one of them. If a cleanup fails, the audit stops, lists what to delete by hand, and searches the
account for TEST gear, dogs, habits, activities and calendar notes.
