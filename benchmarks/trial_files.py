import json
from dataclasses import dataclass
from pathlib import Path

CLAUDE_PROJECTS_DIR = Path.home() / ".claude" / "projects"
SEARCH_AND_DESCRIBE_TOOLS = {"search", "describe"}


@dataclass(frozen=True)
class Trial:
    question: str
    arm: str
    repetition: int
    cost_usd: float
    turns: int
    new_tokens_read: int
    tool_calls: int
    execute_calls: int
    search_and_describe_calls: int
    answer: str

    @property
    def exploratory_executes(self) -> int:
        return max(self.execute_calls - 1, 0)


def tool_names_called(session_id: str, projects_dir: Path = CLAUDE_PROJECTS_DIR) -> list[str]:
    (transcript,) = projects_dir.glob(f"*/{session_id}.jsonl")
    names_by_tool_use_id: dict[str, str] = {}
    for line in transcript.read_text().splitlines():
        content = json.loads(line).get("message", {}).get("content")
        if not isinstance(content, list):
            continue
        for block in content:
            if block.get("type") == "tool_use":
                names_by_tool_use_id[block["id"]] = block["name"].rsplit("__", 1)[-1]
    return list(names_by_tool_use_id.values())


def read_trial(result_file: Path, projects_dir: Path = CLAUDE_PROJECTS_DIR) -> Trial:
    question, arm, repetition = result_file.stem.rsplit("_", 2)
    result = json.loads(result_file.read_text() or "{}")
    if result.get("is_error", True) or "result" not in result:
        raise ValueError(f"{result_file.name} ended in error: {result.get('subtype', 'no result from claude')}")
    tool_names = tool_names_called(result["session_id"], projects_dir)
    usage = result["usage"]
    return Trial(
        question=question,
        arm=arm,
        repetition=int(repetition),
        cost_usd=result["total_cost_usd"],
        turns=result["num_turns"],
        new_tokens_read=usage["input_tokens"] + usage["cache_creation_input_tokens"],
        tool_calls=len(tool_names),
        execute_calls=tool_names.count("execute"),
        search_and_describe_calls=sum(name in SEARCH_AND_DESCRIBE_TOOLS for name in tool_names),
        answer=result["result"],
    )


def read_trials(results_dir: Path, projects_dir: Path = CLAUDE_PROJECTS_DIR) -> list[Trial]:
    return [read_trial(file, projects_dir) for file in sorted(results_dir.glob("*_*_*.json"))]
