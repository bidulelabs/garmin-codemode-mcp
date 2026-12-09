import argparse
import re
from collections import defaultdict
from pathlib import Path
from statistics import mean

from benchmarks.questions import SHARED_QUESTIONS
from benchmarks.run_trials import DEFAULT_RESULTS_DIR
from benchmarks.trial_files import Trial, read_trials

PROTOTYPE_AVERAGE_COST_USD = 0.146
MAX_EXPLORATORY_EXECUTES = 1
MIN_SHARED_VALUES = 0.9
RELATIVE_TOLERANCE = 0.005
ABSOLUTE_TOLERANCE = 0.06

THOUSANDS_SEPARATOR = re.compile(r"(?<=\d)[ \u00a0\u202f](?=\d{3}(?!\d))")
PARENTHESIS = re.compile(r"\([^)]*\)")
VALUE_IN_CELL = re.compile(r"(\d+)\s*h\s*(\d{2})?|(\d+)[:'\u2032](\d{2})|(\d+(?:[.,]\d+)?)")


def values_in_cell(cell: str) -> list[float]:
    values = []
    for hours, minutes, pace_minutes, pace_seconds, plain_number in VALUE_IN_CELL.findall(
        THOUSANDS_SEPARATOR.sub("", PARENTHESIS.sub("", cell))
    ):
        if hours:
            values.append(int(hours) + int(minutes or 0) / 60)
        elif pace_minutes:
            values.append(int(pace_minutes) + int(pace_seconds) / 60)
        else:
            values.append(float(plain_number.replace(",", ".")))
    return values


def answer_values(answer: str) -> list[float]:
    values = []
    for line in answer.splitlines():
        if line.startswith("|"):
            cells = line.strip().strip("|").split("|")[1:]
            values += [value for cell in cells for value in values_in_cell(cell)]
        elif line.startswith(("- ", "* ")):
            values += values_in_cell(line)
    return values


def values_close(first: float, second: float) -> bool:
    return abs(first - second) <= max(ABSOLUTE_TOLERANCE, RELATIVE_TOLERANCE * max(abs(first), abs(second)))


def share_found_in(values: list[float], reference_values: list[float]) -> float:
    found = sum(any(values_close(value, reference) for reference in reference_values) for value in values)
    return found / len(values) if values else 0.0


def answers_agree(answer: str, reference_answer: str) -> bool:
    values, reference_values = answer_values(answer), answer_values(reference_answer)
    shared = min(share_found_in(values, reference_values), share_found_in(reference_values, values))
    return shared >= MIN_SHARED_VALUES


def trials_by_question_and_arm(trials: list[Trial]) -> dict[tuple[str, str], list[Trial]]:
    grouped = defaultdict(list)
    for trial in trials:
        grouped[trial.question, trial.arm].append(trial)
    return grouped


def agrees_with_another_upstream_run(trial: Trial, upstream_trials: list[Trial]) -> bool:
    return any(answers_agree(trial.answer, upstream.answer) for upstream in upstream_trials if upstream is not trial)


def table_line(question: str, arm: str, trials: list[Trial], upstream_trials: list[Trial]) -> str:
    agreeing = sum(agrees_with_another_upstream_run(trial, upstream_trials) for trial in trials)
    return (
        f"| {question} | {arm} | {len(trials)} | {mean(t.cost_usd for t in trials):.3f} "
        f"| {mean(t.turns for t in trials):.1f} | {mean(t.new_tokens_read for t in trials):.0f} "
        f"| {mean(t.execute_calls for t in trials):.1f} | {mean(t.exploratory_executes for t in trials):.1f} "
        f"| {mean(t.search_and_describe_calls for t in trials):.1f} | {agreeing}/{len(trials)} |"
    )


def criteria_lines(grouped: dict[tuple[str, str], list[Trial]]) -> list[str]:
    our_costs = [t.cost_usd for question in SHARED_QUESTIONS for t in grouped.get((question, "ours"), [])]
    our_average_cost = mean(our_costs)
    quick_questions = [
        question
        for question in SHARED_QUESTIONS
        if grouped.get((question, "ours"))
        and all(t.exploratory_executes <= MAX_EXPLORATORY_EXECUTES for t in grouped[question, "ours"])
    ]
    return [
        f"Our average cost {our_average_cost:.3f} vs prototype {PROTOTYPE_AVERAGE_COST_USD}: "
        f"{'ok' if our_average_cost < PROTOTYPE_AVERAGE_COST_USD else 'MISSED'}",
        f"At most {MAX_EXPLORATORY_EXECUTES} exploratory execute in every repetition: {quick_questions} "
        f"({'ok' if len(quick_questions) >= 2 else 'MISSED'})",
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare trial results between the upstream and our server.")
    parser.add_argument("--results-dir", type=Path, default=DEFAULT_RESULTS_DIR)
    grouped = trials_by_question_and_arm(read_trials(parser.parse_args().results_dir))
    print(
        "| Question | Arm | Runs | Cost $ | Turns | New tokens read | execute | Exploratory execute "
        "| search + describe | Agrees with an upstream run |"
    )
    print("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for (question, arm), trials in sorted(grouped.items()):
        print(table_line(question, arm, trials, grouped[question, "upstream"]))
    print()
    print("\n".join(criteria_lines(grouped)))


if __name__ == "__main__":
    main()
