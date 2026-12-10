# Safety

Behind `execute`, your client no longer sees which Garmin method a script calls, so the
per-tool confirmation it shows for write tools is gone. The server therefore marks `execute` as
destructive while write methods are exposed, which is the default, so clients ask before each run.
With `GARMIN_CODEMODE_ALLOW_WRITES=0`, only read methods are exposed and `execute` is marked
read-only.

A method counts as a read when its name starts with `get_`, `count_`, `search_`,
`calculate_`, `lookup_`, `has_` or `parse_`, or is `now` or `today`, and when its source code,
followed through the garminconnect methods and functions it calls, sends no POST, PUT, PATCH or
DELETE request. Three methods send a POST but only read, so they are listed by name:
`search_training_plans`, `get_dog_stats` and `calculate_nutrition_goals`. Every other method counts
as a write, including methods a new garminconnect version adds. Raw requests (`connectapi`,
`query_garmin_graphql`), file downloads and session methods are never exposed. In read-only mode,
a read method also needs an entry in `shapes.json`, so one that a new garminconnect version adds
stays hidden until its shape is recorded and reviewed.

To review the classification yourself:

```bash
uv run python -m garmin_codemode_mcp.catalog
```

Garmin data contains text written by people (activity names, notes, shared courses). A script
can return that text to the model, so a prompt injection is possible. Read-only, the harm is
limited to what the model then writes in the chat. With writes allowed, it could reach your
account: turn writes off if your account receives text from others, and read what a script does
before you confirm it.

With writes allowed, the methods that send a file (`upload_activity`, `upload_activity_image`, `import_course` and the like) read
a file path given by the script, so a script can send any file the server can read to your
Garmin account. One more reason to turn writes off when you do not need them.
