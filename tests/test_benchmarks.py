import json
from pathlib import Path

import pytest

from benchmarks.arms import ALLOWED_TOOLS, allowed_tool_option, mcp_config
from benchmarks.compare_trials import (
    agrees_with_another_upstream_run,
    answer_values,
    answers_agree,
    criteria_lines,
    values_in_cell,
)
from benchmarks.questions import QUESTIONS
from benchmarks.run_trials import BLOCKED_TOOLS, claude_command
from benchmarks.trial_files import Trial, read_trial, read_trials

SESSION_ID = "11111111-2222-3333-4444-555555555555"


def tool_use(tool_use_id: str, name: str) -> dict:
    return {"message": {"content": [{"type": "tool_use", "id": tool_use_id, "name": name, "input": {}}]}}


def write_trial_files(
    tmp_path: Path, tool_names: list[str], file_name: str = "volume_ours_2.json", is_error: bool = False
) -> tuple[Path, Path]:
    results_dir, projects_dir = tmp_path / "results", tmp_path / "projects"
    (projects_dir / "some-project").mkdir(parents=True)
    results_dir.mkdir(exist_ok=True)
    lines = [json.dumps({"message": {"content": "a question"}})]
    for number, name in enumerate(tool_names):
        lines += [json.dumps(tool_use(f"id{number}", name))] * 2
    (projects_dir / "some-project" / f"{SESSION_ID}.jsonl").write_text("\n".join(lines))
    (results_dir / file_name).write_text(
        json.dumps(
            {
                "is_error": is_error,
                "session_id": SESSION_ID,
                "total_cost_usd": 0.12,
                "num_turns": 5,
                "usage": {"input_tokens": 18, "cache_creation_input_tokens": 20_000},
                "result": "| Semaine | Km |\n|---|---|\n| 14 sept | 31,9 |",
            }
        )
    )
    return results_dir, projects_dir


def make_trial(
    question: str = "volume", arm: str = "ours", cost_usd: float = 0.1, execute_calls: int = 2, answer: str = ""
) -> Trial:
    return Trial(
        question=question,
        arm=arm,
        repetition=1,
        cost_usd=cost_usd,
        turns=4,
        new_tokens_read=1000,
        tool_calls=execute_calls,
        execute_calls=execute_calls,
        search_and_describe_calls=0,
        answer=answer,
    )


def test_read_trial_counts_each_tool_use_once_and_splits_execute_from_lookups(tmp_path):
    results_dir, projects_dir = write_trial_files(
        tmp_path, ["mcp__garmin__search", "mcp__garmin__describe", "mcp__garmin__execute", "mcp__garmin__execute"]
    )

    trial = read_trial(results_dir / "volume_ours_2.json", projects_dir)

    assert (trial.question, trial.arm, trial.repetition) == ("volume", "ours", 2)
    assert (trial.cost_usd, trial.turns, trial.new_tokens_read) == (0.12, 5, 20_018)
    assert (trial.tool_calls, trial.execute_calls, trial.search_and_describe_calls) == (4, 2, 2)
    assert trial.exploratory_executes == 1
    assert "31,9" in trial.answer


def test_read_trial_of_upstream_has_no_execute(tmp_path):
    results_dir, projects_dir = write_trial_files(
        tmp_path, ["mcp__garmin__get_activities_by_date"], "volume_upstream_1.json"
    )

    trial = read_trial(results_dir / "volume_upstream_1.json", projects_dir)

    assert (trial.tool_calls, trial.execute_calls, trial.exploratory_executes) == (1, 0, 0)


def test_read_trial_refuses_a_run_that_ended_in_error(tmp_path):
    results_dir, projects_dir = write_trial_files(tmp_path, [], is_error=True)

    with pytest.raises(ValueError, match="ended in error"):
        read_trial(results_dir / "volume_ours_2.json", projects_dir)


def test_read_trial_refuses_an_empty_result_file_and_a_run_without_result(tmp_path):
    results_dir, projects_dir = write_trial_files(tmp_path, [])
    (results_dir / "volume_ours_3.json").write_text("")
    (results_dir / "volume_ours_4.json").write_text(json.dumps({"is_error": False, "subtype": "error_max_turns"}))

    for file_name in ("volume_ours_3.json", "volume_ours_4.json"):
        with pytest.raises(ValueError, match="ended in error"):
            read_trial(results_dir / file_name, projects_dir)


def test_read_trials_reads_every_result_file_and_ignores_the_mcp_config(tmp_path):
    results_dir, projects_dir = write_trial_files(tmp_path, ["mcp__garmin__execute"])
    (results_dir / "mcp-ours.json").write_text("{}")

    assert [trial.arm for trial in read_trials(results_dir, projects_dir)] == ["ours"]


@pytest.mark.parametrize(
    ("cell", "expected"),
    [
        ("1 089", [1089]),
        ("31,9", [31.9]),
        ("4 h 06", [4.1]),
        ("14h", [14]),
        ("3:30", [3.5]),
        ("5\u203212", [5.2]),
        ("14 sept", [14]),
        ("5/7 (28 nov et 2 déc absentes)", [5, 7]),
        ("162", [162]),
    ],
)
def test_values_in_cell(cell, expected):
    assert values_in_cell(cell) == pytest.approx(expected)


def test_answer_values_skip_the_label_column_the_header_and_the_separator():
    answer = "Intro\n| Semaine | Km | D+ |\n|---|---|---|\n| 14 sept | 31,9 | 1 089 |\n| 21 sept | 79,8 | 4 173 |"

    assert answer_values(answer) == [31.9, 1089, 79.8, 4173]


def test_answer_values_read_every_number_of_a_list_item():
    assert answer_values("Nuits :\n- 14 nov : 55 ms\n* 2 déc : 58 ms\nFin 3 ms") == [14, 55, 2, 58]


def test_answers_agree_when_labels_formats_and_roundings_differ():
    ours = "| Semaine | Km | Durée | Sommeil |\n|---|---|---|---|\n| 14 sept. | 31,9 | 4 h 04 | 8,0 |"
    upstream = "| 14 sept - 20 sept | 31.9 | 4h04 | 8,05 |"

    assert answers_agree(ours, upstream)


def test_answers_agree_despite_a_few_extra_values_on_one_side():
    values = " | ".join(str(number * 10) for number in range(1, 21))
    ours = f"| Label | {values} |"
    upstream = f"| Label | {values} | 7 | 9 |"

    assert answers_agree(ours, upstream)


def test_answers_disagree_on_a_different_value():
    assert not answers_agree("| 14 sept | 31,9 | 1 089 |", "| 14 sept | 32,9 | 1 089 |")


def test_answers_disagree_on_a_missing_row():
    assert not answers_agree("| a | 10 | 20 |", "| a | 10 | 20 |\n| b | 30 | 40 |")


def test_answers_disagree_when_one_has_no_table():
    assert not answers_agree("Pas de données", "| a | 10 |")
    assert not answers_agree("Pas de données", "Pas de données")


def test_criteria_lines_pass_when_cheaper_than_the_prototype_and_quick():
    grouped = {(question, "ours"): [make_trial(question, cost_usd=0.1, execute_calls=2)] for question in QUESTIONS}

    cost_line, exploration_line = criteria_lines(grouped)
    assert cost_line.endswith(": ok")
    assert exploration_line.endswith("(ok)")


def test_criteria_lines_do_not_count_a_question_without_runs_as_quick():
    grouped = {("volume", "ours"): [make_trial("volume", execute_calls=1)]}

    assert criteria_lines(grouped)[1].endswith("(MISSED)")


def test_criteria_lines_flag_a_higher_cost_and_slow_questions():
    grouped = {(question, "ours"): [make_trial(question, cost_usd=0.2, execute_calls=4)] for question in QUESTIONS}

    cost_line, exploration_line = criteria_lines(grouped)
    assert cost_line.endswith(": MISSED")
    assert exploration_line.endswith("(MISSED)")


def test_claude_command_allows_only_the_arm_tools_and_blocks_shell_and_web(tmp_path):
    command = claude_command("ours", "volume", tmp_path / "mcp-ours.json")

    assert command[command.index("--allowedTools") + 1] == (
        "mcp__garmin__search,mcp__garmin__describe,mcp__garmin__execute"
    )
    assert command[command.index("--disallowedTools") + 1] == BLOCKED_TOOLS
    assert "--strict-mcp-config" in command
    assert command[command.index("-p") + 1] == QUESTIONS["volume"]


def test_upstream_allowed_tools_are_all_reads():
    read_prefixes = ("get_", "count_", "search_", "validate_")

    assert all(tool.startswith(read_prefixes) for tool in ALLOWED_TOOLS["upstream"])
    assert allowed_tool_option("upstream").count("mcp__garmin__") == len(ALLOWED_TOOLS["upstream"])


def test_each_arm_starts_one_server_named_garmin():
    assert [list(mcp_config(arm)["mcpServers"]) for arm in ("upstream", "ours")] == [["garmin"], ["garmin"]]


def test_every_question_forbids_writing_to_garmin():
    assert all(question.endswith("N'écris rien dans Garmin.") for question in QUESTIONS.values())


def test_a_trial_agrees_when_any_other_upstream_run_has_the_same_values():
    ours = make_trial(answer="| a | 10 | 20 |")
    upstream_runs = [
        make_trial(arm="upstream", answer="| a | 99 | 20 |"),
        make_trial(arm="upstream", answer="| a | 10 | 20 |"),
    ]

    assert agrees_with_another_upstream_run(ours, upstream_runs)
    assert not agrees_with_another_upstream_run(ours, upstream_runs[:1])


def test_an_upstream_run_is_not_compared_with_itself():
    upstream_run = make_trial(arm="upstream", answer="| a | 10 | 20 |")

    assert not agrees_with_another_upstream_run(upstream_run, [upstream_run])
