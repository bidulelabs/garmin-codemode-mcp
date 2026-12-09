<!-- mcp-name: io.github.bidulelabs/garmin-codemode -->

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/bidulelabs/garmin-codemode-mcp/main/docs/assets/banner-dark.svg">
    <img alt="garmin-codemode-mcp: talk to your Garmin data, get answers, not data dumps" src="https://raw.githubusercontent.com/bidulelabs/garmin-codemode-mcp/main/docs/assets/banner-light.svg" width="100%">
  </picture>
</p>

<p align="center">
  <a href="#get-started-in-3-steps"><b>Get started</b></a> ·
  <a href="#what-you-can-ask">What you can ask</a> ·
  <a href="#your-data-stays-yours">Privacy</a> ·
  <a href="#benchmarks">Benchmarks</a> ·
  <a href="#how-it-works">How it works</a>
</p>

<p align="center">
  <a href="https://pypi.org/project/garmin-codemode-mcp/"><img alt="PyPI" src="https://img.shields.io/pypi/v/garmin-codemode-mcp"></a>
  <a href="https://pypi.org/project/garmin-codemode-mcp/"><img alt="Python" src="https://img.shields.io/pypi/pyversions/garmin-codemode-mcp"></a>
  <a href="https://github.com/bidulelabs/garmin-codemode-mcp/blob/main/LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue"></a>
  <img alt="Read-only by default" src="https://img.shields.io/badge/Garmin_account-read--only_by_default-2ea44f">
</p>

**garmin-codemode-mcp** connects your Garmin Connect account to AI assistants like Claude.
Ask a question about your training in plain words. The assistant writes a tiny program that
runs on your computer, crunches your Garmin data, and reads back only the answer.

Free, open source, and it cannot change anything in your Garmin account unless you switch
that on. Not affiliated with Garmin.

<p align="center">
  <img alt="Illustrative conversation: a question about weekly running volume, answered with a short sentence and a bar chart" src="https://raw.githubusercontent.com/bidulelabs/garmin-codemode-mcp/main/docs/assets/example.svg" width="760">
</p>

## What you can ask

- 🏃 **Training:** "How much did I run each week since September?" · "Compare my interval sessions of the last two weeks."
- 😴 **Sleep and recovery:** "How did my HRV and sleep evolve over the last 28 nights?" · "Is my resting heart rate creeping up?"
- ❤️ **Heart rate:** "What was the cardiac drift on my longest run this month?"
- ⛰️ **Races and climbs:** "How did my pace change on the climbs of my last trail race?"
- ⌚ **Everything else Garmin Connect knows:** steps, stress, VO2 max, training status, personal records, gear, and more. 303 kinds of data in all.

## Why it is different

❌ **Most Garmin connectors** give the assistant one tool per screen of the Garmin app, often
more than 100. A question about one long run pours thousands of raw heart rate points into
the conversation: slower, more expensive, and easy for the assistant to lose track of.

✅ **With garmin-codemode-mcp** the assistant writes a few lines of code that run next to your
data. It reads the result, not the raw data.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/bidulelabs/garmin-codemode-mcp/main/docs/assets/stats-dark.svg">
    <img alt="23 to 71 % cheaper per question, 4 to 11 times less data read by the assistant, 50 times lighter to load when a chat starts" src="https://raw.githubusercontent.com/bidulelabs/garmin-codemode-mcp/main/docs/assets/stats-light.svg" width="760">
  </picture>
</p>

Measured against the most popular Garmin connector, on the same questions. See the
[benchmarks](#benchmarks).

- 🆓 **Free and open source.** MIT license. No account to create besides your Garmin one.
- 🔒 **Read-only by default.** It cannot edit, delete or upload anything in your Garmin account.
- 🏠 **Your login stays on your computer.** There is no server of ours in between.
- 🧮 **Real math, not guesses.** Averages, trends and drift are computed by code, not estimated by the model.
- 🤝 **Works with your assistant.** Claude Code, Claude Desktop, Cursor, VS Code and Codex.

## Get started in 3 steps

**1. Install uv**, a small free tool that runs Python apps. One line in a terminal:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

On Windows: `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`

**2. Log in to Garmin once.** It asks for your Garmin email, password and code if your account
has one, and keeps the login on your computer:

```bash
uvx --from garmin-codemode-mcp garmin-codemode-mcp-login
```

**3. Add it to your assistant.**

<p>
  <a href="https://cursor.com/en/install-mcp?name=garmin&config=eyJjb21tYW5kIjoidXZ4IiwiYXJncyI6WyJnYXJtaW4tY29kZW1vZGUtbWNwIl19"><img alt="Add to Cursor" src="https://img.shields.io/badge/Add_to-Cursor-1C1917?style=for-the-badge&logo=cursor&logoColor=white"></a>
  <a href="https://insiders.vscode.dev/redirect?url=vscode%3Amcp%2Finstall%3F%257B%2522name%2522%253A%2522garmin%2522%252C%2522command%2522%253A%2522uvx%2522%252C%2522args%2522%253A%255B%2522garmin-codemode-mcp%2522%255D%257D"><img alt="Install in VS Code" src="https://img.shields.io/badge/Install_in-VS_Code-0098FF?style=for-the-badge&logo=visualstudiocode&logoColor=white"></a>
  <a href="https://github.com/bidulelabs/garmin-codemode-mcp/releases/latest"><img alt="Download for Claude Desktop" src="https://img.shields.io/badge/Download_for-Claude_Desktop-D97757?style=for-the-badge&logo=claude&logoColor=white"></a>
</p>

Claude Code, in a terminal:

```bash
claude mcp add garmin -- uvx garmin-codemode-mcp
```

Then ask: *"How much did I run last week?"*

<details>
<summary><b>Other assistants and manual setup</b></summary>

Claude Desktop: download the `.mcpb` file of the [latest release](https://github.com/bidulelabs/garmin-codemode-mcp/releases/latest) and open it,
or add this to `claude_desktop_config.json`:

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

Claude Code can also install it as a plugin, which only adds the server:

```
/plugin install garmin-codemode --marketplace bidulelabs/garmin-codemode-mcp
```

Codex:

```bash
codex mcp add garmin -- uvx garmin-codemode-mcp
```

To run the latest commit instead of the last release, replace `garmin-codemode-mcp` by
`--from git+https://github.com/bidulelabs/garmin-codemode-mcp garmin-codemode-mcp` in the
commands above (not in the buttons).

</details>

## Your data stays yours

- 🔑 Your Garmin login is saved in a folder on your computer (`~/.garminconnect`). It is never sent to the assistant.
- 👀 The assistant only sees what its small program returns: the answer to your question. That answer goes to your AI provider like any message you type.
- 🛡️ Read-only unless you turn writing on yourself. Even then, it is marked so that your assistant asks before each run.
- ⚠️ Activity names and notes are text. If someone else wrote them (a shared course, for example), they could try to trick the assistant. Read-only keeps the harm small.

<details>
<summary><b>Questions</b></summary>

**Do I need to know how to code?** No. You ask in plain words, and the assistant writes the code.
You only use a terminal once, to install uv and log in.

**Does it cost anything?** No. It is free and open source. Your AI assistant may have its own
price, and this server keeps each question light.

**Which watches?** Any Garmin device that syncs to Garmin Connect. The server reads Garmin
Connect, not the watch.

**How do I switch to another Garmin account?** Delete the `~/.garminconnect` folder, then log in again.

</details>

---

# For developers

## How it works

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

The three tool definitions weigh about 3,400 characters, whatever the number of Garmin methods
(303 readable today).

## Configuration

| Variable | Effect |
|---|---|
| `GARMINTOKENS` | Token directory, or the token JSON itself. Default: `~/.garminconnect`. |
| `GARMIN_CODEMODE_ALLOW_WRITES=1` | Also expose write methods (edit or delete activities, upload workouts). Off by default. |

The server never logs in with a password: when the tokens are missing or expired, `execute`
asks you to run `garmin-codemode-mcp-login` again. The token directory is the same as
garminconnect and garmin_mcp, so an existing login works as is.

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
