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
  <a href="#use-it-from-claudeai-or-your-phone">Phone</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#documentation">Documentation</a>
</p>

<p align="center">
  <a href="https://pypi.org/project/garmin-codemode-mcp/"><img alt="PyPI" src="https://img.shields.io/pypi/v/garmin-codemode-mcp"></a>
  <a href="https://pypi.org/project/garmin-codemode-mcp/"><img alt="Python" src="https://img.shields.io/pypi/pyversions/garmin-codemode-mcp"></a>
  <a href="https://github.com/bidulelabs/garmin-codemode-mcp/blob/main/LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue"></a>
  <img alt="Asks before each run" src="https://img.shields.io/badge/Garmin_account-asks_before_each_run-2ea44f">
  <a href="https://glama.ai/mcp/servers/bidulelabs/garmin-codemode-mcp"><img alt="garmin-codemode-mcp MCP server on Glama" src="https://glama.ai/mcp/servers/bidulelabs/garmin-codemode-mcp/badges/score.svg"></a>
</p>

**garmin-codemode-mcp** connects your Garmin Connect account to AI assistants like Claude.
Ask a question about your training in plain words. The assistant writes a tiny program that
runs on your computer, crunches your Garmin data, and reads back only the answer.

It can also create your workouts, put them in your calendar and send them to your watch, and
your assistant asks before each run. Free, open source, not affiliated with Garmin.

<p align="center">
  <img alt="Illustrative conversation: a question about weekly running volume, answered with a short sentence and a bar chart" src="https://raw.githubusercontent.com/bidulelabs/garmin-codemode-mcp/main/docs/assets/example.svg" width="760">
</p>

## What you can ask

- 🏃 **Training:** "How much did I run each week since September?" · "Compare my interval sessions of the last two weeks."
- 😴 **Sleep and recovery:** "How did my HRV and sleep evolve over the last 28 nights?" · "Is my resting heart rate creeping up?"
- ❤️ **Heart rate:** "What was the cardiac drift on my longest run this month?"
- 🗓️ **Workouts:** "Create a 5 x 3 min at threshold pace for Tuesday and send it to my watch."
- 🗺️ **Courses:** "Save the GPX of my next trail race as a course in my Garmin account."
- ⛰️ **Races and climbs:** "How did my pace change on the climbs of my last trail race?"
- ⌚ **Everything else Garmin Connect knows:** steps, stress, VO2 max, training status, personal records, gear, and more. 309 kinds of data in all.

## Why it is different

❌ **Most Garmin connectors** give the assistant one tool per screen of the Garmin app, often
more than 100. A question about one long run pours thousands of raw heart rate points into
the conversation: slower, more expensive, and easy for the assistant to lose track of.

✅ **With garmin-codemode-mcp** the assistant writes a few lines of code that run next to your
data. It reads the result, not the raw data.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/bidulelabs/garmin-codemode-mcp/main/docs/assets/stats-dark.svg">
    <img alt="23 to 71 % cheaper per question, 4 to 11 times less data read by the assistant, 36 times lighter to load when a chat starts" src="https://raw.githubusercontent.com/bidulelabs/garmin-codemode-mcp/main/docs/assets/stats-light.svg" width="760">
  </picture>
</p>

Measured against the most popular Garmin connector, on the same questions. See the
[benchmarks](https://github.com/bidulelabs/garmin-codemode-mcp/blob/main/docs/benchmarks.md).

- 🆓 **Free and open source.** MIT license. No account to create besides your Garmin one.
- 🏋️ **Writes your workouts.** It can create workouts, put them in your Garmin calendar and send them to your watch. Your assistant asks before each run, and one setting makes it read-only.
- 🏠 **Your login stays on your computer.** There is no server of ours in between.
- 🧮 **Real math, not guesses.** Averages, trends and drift are computed by code, not estimated by the model.
- 🤝 **Works with your assistant.** Claude Code, Claude Desktop, Cursor, VS Code, Codex and Gemini CLI.

## Get started in 3 steps

**1. Install uv**, a small free tool that runs Python apps. One line in a terminal:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

On Windows: `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`

**2. Add it to your assistant.**

<p>
  <a href="https://cursor.com/en/install-mcp?name=garmin&config=eyJjb21tYW5kIjoidXZ4IiwiYXJncyI6WyJnYXJtaW4tY29kZW1vZGUtbWNwIl19"><img alt="Add to Cursor" src="https://img.shields.io/badge/Add_to-Cursor-1C1917?style=for-the-badge&logo=cursor&logoColor=white"></a>
  <a href="https://insiders.vscode.dev/redirect?url=vscode%3Amcp%2Finstall%3F%257B%2522name%2522%253A%2522garmin%2522%252C%2522command%2522%253A%2522uvx%2522%252C%2522args%2522%253A%255B%2522garmin-codemode-mcp%2522%255D%257D"><img alt="Install in VS Code" src="https://img.shields.io/badge/Install_in-VS_Code-0098FF?style=for-the-badge&logo=visualstudiocode&logoColor=white"></a>
  <a href="https://github.com/bidulelabs/garmin-codemode-mcp/releases/latest"><img alt="Download for Claude Desktop" src="https://img.shields.io/badge/Download_for-Claude_Desktop-D97757?style=for-the-badge&logo=claude&logoColor=white"></a>
</p>

Claude Code, in a terminal:

```bash
claude mcp add garmin -- uvx garmin-codemode-mcp
```

**3. Ask your first question**, for example *"How much did I run last week?"*

The first time, a Garmin login page opens in your browser. Type your Garmin email, password and
code there, never in the chat, then tell the assistant you are logged in. That's it: the login is
kept on your computer for the next questions.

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

Gemini CLI, as an extension (run it in a folder you trust, or Gemini CLI does not start the server):

```bash
gemini extensions install https://github.com/bidulelabs/garmin-codemode-mcp
```

Prefer a terminal to the login page? Log in once with
`uvx --from garmin-codemode-mcp garmin-codemode-mcp-login`.

To run the latest commit instead of the last release, replace `garmin-codemode-mcp` by
`--from git+https://github.com/bidulelabs/garmin-codemode-mcp garmin-codemode-mcp` in the
commands above (not in the buttons).

</details>

## Your data stays yours

- 🔑 You type your Garmin password in a page served by your own computer, and it goes to Garmin only. The login is then kept in a folder on your computer (`~/.garminconnect`). The assistant never sees either.
- 👀 The assistant only sees what its small program returns: the answer to your question. That answer goes to your AI provider like any message you type.
- 🛡️ It can change your Garmin account (workouts, calendar, activities), so it is marked so that your assistant asks before each run. Set `GARMIN_CODEMODE_ALLOW_WRITES=0` to make it read-only.
- ⚠️ Activity names and notes are text. If someone else wrote them (a shared course, for example), they could try to trick the assistant. Read-only keeps the harm small: turn writes off if your account receives text from others.

<details>
<summary><b>Questions</b></summary>

**Do I need to know how to code?** No. You ask in plain words, and the assistant writes the code.
You only use a terminal once, to install uv.

**Does it cost anything?** No. It is free and open source. Your AI assistant may have its own
price, and this server keeps each question light.

**Which watches?** Any Garmin device that syncs to Garmin Connect. The server reads Garmin
Connect, not the watch.

**How do I switch to another Garmin account?** Delete the `~/.garminconnect` folder, then ask a Garmin question: the login page opens again.

</details>

## Use it from claude.ai or your phone

claude.ai and the Claude mobile app only reach servers on the internet. The server can run on your own
computer and be reached through a free Cloudflare tunnel, with a secret token as the only way in.
Your computer has to stay on, awake and online while you use it.

> **Anyone who has the tunnel address and the token can act on your Garmin account:** read your data,
> and change it unless writes are off ([Safety](https://github.com/bidulelabs/garmin-codemode-mcp/blob/main/docs/safety.md)).
> Keep both private, never paste them in a chat, and stop the tunnel when you do not need it. The
> tunnel ends HTTPS at Cloudflare, so Cloudflare sees the traffic too.

**1. Log in once**, in a terminal. The server does not start over HTTP without a saved login, and the
login page is never served through the tunnel:

```bash
uvx --from garmin-codemode-mcp garmin-codemode-mcp-login
```

**2. Make a token and start the server.** It listens on `127.0.0.1` only. The second line copies the
token for step 4 (it needs macOS: elsewhere, print the token with `echo "$GARMIN_CODEMODE_HTTP_TOKEN"`).
The server below is read-only: remove `GARMIN_CODEMODE_ALLOW_WRITES=0` if you also want workouts and edits
from there.

```bash
export GARMIN_CODEMODE_HTTP_TOKEN=$(openssl rand -hex 32)
printf %s "$GARMIN_CODEMODE_HTTP_TOKEN" | pbcopy
GARMIN_CODEMODE_ALLOW_WRITES=0 uvx garmin-codemode-mcp --http-port 8765
```

**3. In a second terminal, start the tunnel.** `--http-host-header` makes the server accept the
tunnel's requests. On macOS, `brew install cloudflared` installs it; other systems have a download on
Cloudflare's site.

```bash
cloudflared tunnel --url http://127.0.0.1:8765 --http-host-header 127.0.0.1:8765
```

It prints an address like `https://quiet-lake-1234.trycloudflare.com`.

**4. Add the connector in claude.ai:** Customize > Connectors > Add > Add custom connector.
URL: the address followed by `/mcp`, with no slash after it. Sign-in method: API key, with the token.
Send as: `Authorization: Bearer`. Then clear the clipboard with `pbcopy </dev/null`.

Claude reaches the server from Anthropic's cloud, so the connector also works in the mobile app
signed in to the same account. The tunnel address changes every time the tunnel starts: edit the
connector's URL then. To change the token, restart the server with a new one and edit the connector.
A script that runs longer than about 100 seconds is cut by the tunnel, but it may still finish on your
computer: check Garmin before asking again. If claude.ai cannot connect, read the server's terminal:
`Invalid Host header` means the tunnel command lacks `--http-host-header`.

## How it works

1. You ask a question in plain words.
2. Your assistant looks up which Garmin data it needs and writes a few lines of Python.
3. The code runs in a sealed sandbox on your computer that can only call Garmin, and only its
   result goes back to the assistant.

## Documentation

- [How it works](https://github.com/bidulelabs/garmin-codemode-mcp/blob/main/docs/how-it-works.md): the three tools, the sandbox, its limits and the settings.
- [Safety](https://github.com/bidulelabs/garmin-codemode-mcp/blob/main/docs/safety.md): what counts as a write, turning writes off, prompt injection.
- [Benchmarks](https://github.com/bidulelabs/garmin-codemode-mcp/blob/main/docs/benchmarks.md): the method and every number.
- [Contributing](https://github.com/bidulelabs/garmin-codemode-mcp/blob/main/CONTRIBUTING.md): run the tests, record the result shapes again.

## License

MIT. Built on [python-garminconnect](https://github.com/cyberjunky/python-garminconnect),
[Monty](https://github.com/pydantic/monty) and the [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk),
all MIT. Not affiliated with Garmin.
