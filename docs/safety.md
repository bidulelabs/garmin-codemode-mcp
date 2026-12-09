# Safety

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
