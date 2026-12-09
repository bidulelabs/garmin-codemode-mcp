# Security

## Reporting a vulnerability

Please report it privately through
[GitHub's private vulnerability reporting](https://github.com/bidulelabs/garmin-codemode-mcp/security/advisories/new),
not in a public issue. You should get an answer within a week.

Useful to report:

- a script passed to `execute` that reads files, environment variables or the Garmin tokens, reaches the
  network, or runs outside the sandbox;
- a Garmin write (edit, delete, upload) that goes through while `GARMIN_CODEMODE_ALLOW_WRITES` is not set;
- the Garmin tokens, password or MFA code showing up in a tool result, an error message, the logs or the
  login page;
- a way for another website or another local user to use the login page on `127.0.0.1`.

Prompt injection through text stored in Garmin Connect (activity names, notes, shared courses) is a known
limit, described in [docs/safety.md](docs/safety.md). A way to turn it into one of the cases above is in scope.

## Supported versions

Only the latest release on PyPI gets fixes.
