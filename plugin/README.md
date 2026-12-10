# Garmin Connect (code mode)

This plugin gives Claude access to your Garmin Connect data through three tools: `search`, `describe` and `execute`. Instead of one tool per Garmin endpoint, Claude writes a short Python script that runs in a sandbox, and only the answer of that script reaches the conversation. Questions such as your weekly running volume over twelve weeks, or the cardiac drift of your last long run, take one script instead of megabytes of JSON.

Not affiliated with or endorsed by Garmin.

## What it runs

The plugin starts one local server with `uvx`, which downloads a fixed release of the `garmin-codemode-mcp` package from PyPI (the version is written in the plugin's `.mcp.json`) and runs it on your computer. You need [uv](https://docs.astral.sh/uv/) installed. The server source is at https://github.com/bidulelabs/garmin-codemode-mcp.

## What it sends and where it stores data

The server only talks to Garmin Connect, with your own account, through the open source garminconnect library. It sends nothing to Bidule Labs or to any other service. The scripts Claude writes run in a sandbox that has no file system, no network and no environment variables. Seven write methods (activity files, images, photos, GPX courses) read a file whose path the script names, only of their own file type. Your Garmin login tokens are saved on your computer in `~/.garminconnect`, and the server never asks for your password.

## Install

In a Claude Code session:

```
/plugin install garmin-codemode --marketplace bidulelabs/garmin-codemode-mcp
```

## Set up

Ask a Garmin question. The first time, and whenever the login expires, a login page opens in your browser, served by the server on `127.0.0.1`. Type your Garmin email, password and MFA code there, never in the chat: they go to Garmin only. Then tell Claude you are logged in.

To log in from a terminal instead: `uvx --from garmin-codemode-mcp garmin-codemode-mcp-login`.

## Writes, and how to turn them off

Read and write methods are exposed: Claude can create workouts, schedule them and send them to your watch, and it asks before each run. Setting `GARMIN_CODEMODE_ALLOW_WRITES=0` in the environment of the server hides the write methods.
