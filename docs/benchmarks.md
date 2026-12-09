# Benchmarks

Two measures against [Taxuspt/garmin_mcp](https://github.com/Taxuspt/garmin_mcp) (159 tools,
pinned at commit 8358db9), one Garmin account, December 2026.

## Without a model

`uv run python -m benchmarks.token_bench` runs the same three questions through the upstream
tools and through `search`, `describe` and `execute` with a script written by hand, and counts
the tokens the model would read: tool definitions used, arguments, results, script. Tokens are
characters / 4.

| Question | Upstream | Here | Ratio |
|---|---:|---:|---:|
| Running volume, 12 weeks | 6,638 | 1,652 | 4.0x |
| HRV and sleep, 28 nights | 6,278 | 896 | 7.0x |
| Work laps of every run, 14 days | 21,506 | 1,988 | 10.8x |

Definitions loaded up front: 42,185 tokens upstream, 1,172 here.

## With a model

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
