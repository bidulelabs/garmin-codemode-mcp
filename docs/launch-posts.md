# Launch posts (drafts)

Numbers come from the Benchmarks section of the README (December 2026, one account, Sonnet 5.5, 3 runs per question). Do not reuse the prototype numbers (19 to 58 percent lower cost): those were early trials. Per question, the cost is 23 to 71 % lower than Taxuspt/garmin_mcp: 43 % on weekly volume, 23 % on HRV and sleep, 47 % on work laps, 71 % on cardiac drift. Without a model, 4.0 to 10.8 times fewer tokens are read on the first three questions. A cost difference under about 15 % is noise with 3 runs.

Claims that are true today (version 0.2.0) and can be used as they are: three tools (`search`, `describe`, `execute`); the three tool definitions weigh about 4,700 characters (about 1,200 tokens, against 42,185 for Taxuspt/garmin_mcp: 36 times lighter to load) whatever the number of Garmin methods (303 readable today); a script runs in a Monty sandbox with no file system, no network and no environment variables, and only seven write methods read a file whose path the script names, each of its own file type (activity files, images, photos, GPX courses); it writes too (create, schedule and send workouts to the watch), with `execute` marked destructive so the client asks before each run, and `GARMIN_CODEMODE_ALLOW_WRITES=0` makes it read-only; at most 100 Garmin calls, 120 seconds in total (60 seconds of script computing) and 20,000 characters of output per `execute`; after a Garmin rate limit, other executes are refused for 60 seconds; the Garmin login happens in a page the server opens on 127.0.0.1, and its address never reaches the model; in read-only mode, a read method is exposed only once its result shape has been recorded and reviewed; on PyPI, on the official MCP Registry, and as a `.mcpb` bundle for Claude Desktop; Glama tool quality score A, 4.7 out of 5; MIT license; not affiliated with Garmin.

Do not claim yet: the awesome-mcp-servers listing (PR open, not merged), any user count or star count.

Positioning: lead with what an athlete does with it, follow training and monitor health. Training: weekly volume, interval sessions compared, pace on the climbs of a race, cardiac drift of a long run, training load and status. Health: sleep, HRV, resting heart rate, stress, VO2 max over weeks. Then, right after, the savings code mode brings: 23 to 71 % cheaper per question, 4 to 11 times less data read by the assistant, 36 times lighter to load when a chat starts. Every post carries both messages: what you can ask, and how much less it costs. On r/mcp and HN the technique comes first, the use second. Creating or scheduling workouts needs writes, off by default: mention it as an option, never as the main use.

Rules to respect on every venue: say the project is free and open source, say it is not affiliated with Garmin, never ask anyone for votes, answer every comment.

## Order

One venue per day, so each one gets answers in its first hours:

1. python-garminconnect Discussions: the friendliest audience, and its feedback catches mistakes before the bigger venues.
2. r/mcp.
3. r/ClaudeAI.
4. Show HN, on a weekday morning US Eastern time (afternoon in France). Stay available for the first three hours.
5. r/Garmin, only once the moderators said yes.

## Show HN (outline, write the real text yourself)

Hacker News asks for posts and comments written by hand, not generated or reworded by a model. This is a skeleton of what to say, to rewrite in your own words.

Title (pick one, no hype, no uppercase):

- Show HN: Ask an AI about your Garmin training and health data, it writes the analysis script
- Show HN: Garmin Connect MCP server in code mode, 23 to 71 % cheaper per question
- Show HN: An MCP server where the model writes a script instead of calling 100+ tools

Link: `https://github.com/bidulelabs/garmin-codemode-mcp`

First comment, in this order:

1. What it is: a way to ask an AI assistant about your own training and health data in Garmin Connect (weekly volume, intervals, cardiac drift, sleep, HRV, resting heart rate). Technically, an MCP server with three tools. The model finds methods of the garminconnect library, reads their documentation, then writes one Python script that runs in a sandbox. Only the script's answer comes back.
2. Why: a question like "cardiac drift of my last long run" needs thousands of heart rate points (6,000 per-second points on the run of the benchmark). With one tool per endpoint, the raw data goes through the model's context. Here the script reads the points and returns two numbers.
3. What is measured: 4 questions on Sonnet 5.5, 23 to 71 % lower cost per question than the per-endpoint server, same answer on 3 of them (the fourth picks the same run but measures the drift differently: per-second points against 1 km laps). Method and numbers: https://github.com/bidulelabs/garmin-codemode-mcp/blob/main/docs/benchmarks.md
4. What it does not do: the client cannot show which Garmin method a script calls, so `execute` is marked destructive and every run asks first (`GARMIN_CODEMODE_ALLOW_WRITES=0` makes it read-only). It needs uv; the Garmin login happens once, in a page the server opens in your browser on 127.0.0.1. Text written by other people in Garmin data (activity names, notes) can reach the model, so a prompt injection is possible.
5. Install: `uvx garmin-codemode-mcp`. Credits: python-garminconnect and Monty.
6. Ask: tell me which questions about your own data it gets wrong.

## r/ClaudeAI

The feed needs more than 50 karma on the posting account; below that, the post goes to the pinned Megathread. The sub asks every showcase to say how and why the project was built. No referral links.

Title: I built a free MCP server so Claude can follow my training, sleep and HRV from Garmin Connect, for 23 to 71 % less per question

Body:

I train for trail races in the Alps and use Claude as a coach on my Garmin data, so I wanted it to read my training, sleep and HRV without drowning in raw JSON.

What I ask it:
- "How much did I run each week since September?" and "Compare my interval sessions of the last two weeks."
- "What was the cardiac drift on my longest run this month?"
- "How did my HRV and sleep evolve over the last 28 nights?" and "Is my resting heart rate creeping up?"

Most Garmin MCP servers expose one tool per endpoint, so a question about a long run pulls thousands of heart rate points into the conversation. Here Claude writes a short script that reads them next to your data and only the answer comes back: 4 to 11 times less data read, and 36 times lighter to load when a chat starts.

This server gives Claude three tools: `search` (find methods of the garminconnect library), `describe` (parameters and the recorded shape of the result), and `execute` (run a short Python script in a sandbox). The script fetches, computes and returns only the answer.

Example: "cardiac drift of my last long run" becomes one script that reads the heart rate points and returns two numbers.

On 4 questions with Sonnet 5.5 it cost 23 to 71 % less per question than Taxuspt/garmin_mcp, with the same answer on 3 of them (the fourth picks the same run but measures the drift differently: per-second points against 1 km laps). Method and numbers: https://github.com/bidulelabs/garmin-codemode-mcp/blob/main/docs/benchmarks.md

Free, MIT, asks before each run, not affiliated with Garmin. The README has install steps for Claude Code, Claude Desktop, Cursor, VS Code and Codex. Install is `uvx garmin-codemode-mcp`, or the `.mcpb` file of the latest release for Claude Desktop. The first time, the server opens a Garmin login page in your browser: you type your password there, never in the chat.

Repo: https://github.com/bidulelabs/garmin-codemode-mcp

**Why and how I built it**

The existing Garmin MCP servers worked, but a question about one long run filled the context with thousands of raw heart rate points.

I built it with Claude Code:
- **Prototype first:** a code-mode wrapper around an existing Garmin MCP server. It was already cheaper, but the model kept running exploratory scripts to discover what each method returns.
- **The fix:** I recorded the shape of every result once (keys and types, no values) and ship it with the package, so `describe` tells the model the exact keys before it writes the script. One script per question in most runs.
- **Measured, not guessed:** a benchmark runs `claude -p` on 4 questions, 3 times each, against the most popular Garmin server, and compares cost and answers. That's where the 23 to 71 % comes from.
- **Security pass:** I had Claude Code run a security test on the login page and the sandbox with several sub-agents, and shipped the fixes in 0.1.1.
- **Tool descriptions:** I scored them with Glama's open-source rubric, run locally with Claude, and iterated from 4.1 to 4.7 out of 5.

Biggest lesson: giving the model the shape of the data up front saved more tokens than any prompt tweak.

## r/mcp

Flair: Showcase. Mention that you wrote it.

Title: Garmin Connect MCP in code mode: 3 tools, the model writes the script, only the answer reaches the context

Body:

Code mode applied to Garmin Connect, for athletes who want an assistant to analyze their training and health data (volume, intervals, cardiac drift, sleep, HRV). Instead of 100+ tools (one per endpoint), the server exposes `search`, `describe` and `execute`. `execute` runs a Python script in a pydantic-monty sandbox where every garminconnect method is an async function. Tool definitions stay around 4,700 characters (about 1,200 tokens, against 42,185 for the per-endpoint server) whatever the number of methods (303 readable).

Details that may interest this sub:

- Writes are on and every run asks first; `GARMIN_CODEMODE_ALLOW_WRITES=0` hides them. A method counts as a read when its name starts with `get_`, `count_`, `search_`, `calculate_`, `lookup_` or `has_` and its source, followed through the methods it calls, sends no POST, PUT, PATCH or DELETE. Anything else counts as a write. In read-only mode a read method must also have a recorded result shape, so a method added by a new garminconnect version stays hidden until someone records and reviews it.
- Limits per `execute`: 100 Garmin calls, one at a time and 0.25 s apart, 120 s in total with at most 60 s of script computing, 20,000 characters of output, 256 MB. After a rate limit, other executes are refused for 60 s.
- `describe` shows result shapes (keys and types, no values) recorded once on a real account and shipped with the package.
- Login: when the tokens are missing, `execute` opens a page on 127.0.0.1 with a one-time key and tells the model it did, without the address. The password goes from that page to Garmin only.
- Benchmark against Taxuspt/garmin_mcp: 4.0 to 10.8 times fewer tokens read without a model, 23 to 71 % lower cost per question with Sonnet 5.5, 3 runs each: https://github.com/bidulelabs/garmin-codemode-mcp/blob/main/docs/benchmarks.md

Install: `uvx garmin-codemode-mcp`. Also on the official MCP Registry as `io.github.bidulelabs/garmin-codemode`, and on Glama (tool quality A, 4.7/5). Feedback on the read/write classification is very welcome.

https://github.com/bidulelabs/garmin-codemode-mcp

## python-garminconnect Discussions (Show and tell)

Title: garmin-codemode-mcp: an MCP server that lets the model write a script against garminconnect

Body:

Thanks for python-garminconnect, this project is built entirely on it.

garmin-codemode-mcp lets an AI assistant analyze your training and health data (weekly volume, intervals, cardiac drift, sleep, HRV, resting heart rate). It is an MCP server that exposes three tools: `search` and `describe` read the library's methods and docstrings, and `execute` runs a short Python script in a sandbox where each method is an async function. Only the script's return value goes back to the model, so questions that need a lot of data (weekly volume over twelve weeks, cardiac drift of a long run) cost a few numbers of context instead of megabytes of JSON.

Measured against a one-tool-per-endpoint server on the same questions: 23 to 71 % lower cost per question, 4 to 11 times fewer tokens read, tool definitions 36 times lighter (about 1,200 tokens against 42,185). It is MIT, writes workouts with a confirmation before each run, and reuses the token directory `~/.garminconnect`, so an existing login works as is. Install: `uvx garmin-codemode-mcp`.

https://github.com/bidulelabs/garmin-codemode-mcp

## r/Garmin (only after asking the moderators)

Lead with a runner's question and its answer, not with the architecture.

Title: I ask an AI about my training and recovery from my Garmin data, and get the answer, not a wall of JSON

Body:

[One screenshot of a real question and answer, for example weekly running volume over twelve weeks or the cardiac drift of the last long run.]

The assistant does the math on your computer and only reads the result, so answers come faster and cost 23 to 71 % less than with the most popular Garmin connector.

Questions it answers from your own Garmin Connect data:
- Training: weekly volume, interval sessions compared, pace on the climbs of your last race, cardiac drift of a long run.
- Health and recovery: sleep and HRV over the last weeks, resting heart rate trend, stress, VO2 max.
- Workouts: create an interval session, schedule it and send it to your watch.

It is a free open source connector for AI assistants that support MCP (Claude, Cursor, VS Code, Codex). It reads your Garmin Connect data with your own account, and it can write your workouts to Garmin, with a confirmation before each run. Your login tokens stay on your computer. Not affiliated with Garmin. Setup needs one command in a terminal (installing uv); the Garmin login then happens in your browser.

https://github.com/bidulelabs/garmin-codemode-mcp
