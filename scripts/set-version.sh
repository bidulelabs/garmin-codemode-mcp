#!/usr/bin/env bash
set -euo pipefail

version="${1:?usage: scripts/set-version.sh X.Y.Z}"
cd "$(dirname "$0")/.."

edit_json() {
  jq "$2" "$1" > "$1.tmp"
  mv "$1.tmp" "$1"
}

sed -i.bak -E "s/^version = \".*\"/version = \"$version\"/" pyproject.toml
rm pyproject.toml.bak
uv lock --quiet
edit_json server.json ".version = \"$version\" | .packages[0].version = \"$version\""
edit_json plugin/.claude-plugin/plugin.json ".version = \"$version\""
edit_json plugin/.mcp.json ".mcpServers.garmin.args = [\"garmin-codemode-mcp==$version\"]"
edit_json gemini-extension.json ".version = \"$version\" | .mcpServers.garmin.args = [\"garmin-codemode-mcp==$version\"]"
edit_json mcpb/manifest.json ".version = \"$version\" | .server.mcp_config.args = [\"garmin-codemode-mcp==$version\"]"
