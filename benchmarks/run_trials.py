import argparse
import json
import subprocess
from pathlib import Path

from benchmarks.arms import SERVER_COMMANDS, allowed_tool_option, mcp_config
from benchmarks.questions import QUESTIONS

MODEL = "claude-sonnet-5-5"
MAX_TURNS = 30
BLOCKED_TOOLS = "Bash,Write,Edit,NotebookEdit,WebFetch,WebSearch"
DEFAULT_RESULTS_DIR = Path(__file__).parent / "results"


def claude_command(arm: str, question: str, mcp_config_file: Path) -> list[str]:
    return [
        "claude",
        "-p",
        QUESTIONS[question],
        "--model",
        MODEL,
        "--mcp-config",
        str(mcp_config_file),
        "--strict-mcp-config",
        "--permission-mode",
        "default",
        "--allowedTools",
        allowed_tool_option(arm),
        "--disallowedTools",
        BLOCKED_TOOLS,
        "--max-turns",
        str(MAX_TURNS),
        "--output-format",
        "json",
    ]


def run_trial(arm: str, question: str, repetition: int, results_dir: Path) -> Path:
    mcp_config_file = results_dir / f"mcp-{arm}.json"
    mcp_config_file.write_text(json.dumps(mcp_config(arm)))
    result_file = results_dir / f"{question}_{arm}_{repetition}.json"
    with result_file.open("w") as output:
        subprocess.run(claude_command(arm, question, mcp_config_file), stdin=subprocess.DEVNULL, stdout=output)
    return result_file


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask Claude the benchmark questions through each Garmin server.")
    parser.add_argument("--questions", nargs="+", choices=QUESTIONS, default=list(QUESTIONS))
    parser.add_argument("--arms", nargs="+", choices=SERVER_COMMANDS, default=list(SERVER_COMMANDS))
    parser.add_argument("--repetitions", type=int, default=3)
    parser.add_argument("--first-repetition", type=int, default=1)
    parser.add_argument("--results-dir", type=Path, default=DEFAULT_RESULTS_DIR)
    arguments = parser.parse_args()
    arguments.results_dir.mkdir(parents=True, exist_ok=True)
    for repetition in range(arguments.first_repetition, arguments.first_repetition + arguments.repetitions):
        for question in arguments.questions:
            for arm in arguments.arms:
                print(run_trial(arm, question, repetition, arguments.results_dir), flush=True)


if __name__ == "__main__":
    main()
