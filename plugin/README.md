# Garmin Connect (code mode)

This plugin gives Claude access to your Garmin Connect data through three tools: `search`, `describe` and `execute`. Instead of one tool per Garmin endpoint, Claude writes a short Python script that runs in a sandbox, and only the answer of that script reaches the conversation. Questions such as your weekly running volume over twelve weeks, or the cardiac drift of your last long run, take one script instead of megabytes of JSON.

Not affiliated with or endorsed by Garmin.

## What it runs

The plugin starts one local server with `uvx`, which downloads a fixed release of the `garmin-codemode-mcp` package from PyPI (the version is written in the plugin's `.mcp.json`) and runs it on your computer. You need [uv](https://docs.astral.sh/uv/) installed. The server source is at https://github.com/bidulelabs/garmin-codemode-mcp.

## What it sends and where it stores data

The server only talks to Garmin Connect, with your own account, through the open source garminconnect library. It sends nothing to Bidule Labs or to any other service. The scripts Claude writes run in a sandbox that has no file system, no network and no environment variables. Your Garmin login tokens are saved on your computer in `~/.garminconnect`, and the server never asks for your password.

## Install

In a Claude Code session:

```
/plugin install garmin-codemode --marketplace bidulelabs/garmin-codemode-mcp
```

## Set up

Log in once in a terminal. It asks for your Garmin email, password and MFA code if your account has one:

```bash
uvx --from garmin-codemode-mcp garmin-codemode-mcp-login
```

Then restart Claude. When the tokens are missing or expired, the `execute` tool tells you to run this command again.

## Read only by default

Only methods that read data are exposed. Setting `GARMIN_CODEMODE_ALLOW_WRITES=1` in the environment of the server also exposes methods that edit or delete activities and upload workouts, and then Claude asks before each run.
