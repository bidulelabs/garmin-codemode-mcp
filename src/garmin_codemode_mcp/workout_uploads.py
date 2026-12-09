import json
from dataclasses import replace
from typing import Any

from garminconnect.workout import (
    BaseWorkout,
    ConditionType,
    CyclingWorkout,
    PaceTarget,
    RunningWorkout,
    SportType,
    StepType,
    StrengthWorkout,
    SwimmingWorkout,
    TargetType,
    WorkoutSegment,
    create_cooldown_step,
    create_recovery_step,
    create_repeat_group,
    create_targeted_interval_step,
    create_warmup_step,
    pace_to_mps,
)

from garmin_codemode_mcp.catalog import GarminMethod

WORKOUT_MODEL_BY_UPLOAD_METHOD: dict[str, type[BaseWorkout]] = {
    "upload_running_workout": RunningWorkout,
    "upload_cycling_workout": CyclingWorkout,
    "upload_swimming_workout": SwimmingWorkout,
    "upload_strength_workout": StrengthWorkout,
}

RAW_UPLOAD_FIRST_LINE = (
    "Upload a workout from a dict in Garmin's workout JSON format. "
    "The top-level sportType is required: without it Garmin answers 400."
)

RUNNING_WORKOUT_EXAMPLE = RunningWorkout(
    workoutName="5 x 3 min at 4:00-4:10/km",
    estimatedDurationInSecs=2700,
    workoutSegments=[
        WorkoutSegment(
            segmentOrder=1,
            sportType={"sportTypeId": SportType.RUNNING, "sportTypeKey": "running", "displayOrder": 1},
            workoutSteps=[
                create_warmup_step(600, 1),
                create_repeat_group(
                    5,
                    [
                        create_targeted_interval_step(
                            180,
                            3,
                            PaceTarget(lower_limit=pace_to_mps(4, 10, "km"), upper_limit=pace_to_mps(4, 0, "km")),
                        ),
                        create_recovery_step(120, 4),
                    ],
                    2,
                ),
                create_cooldown_step(600, 5),
            ],
        )
    ],
).to_dict()


def _names_and_ids(id_class: type) -> str:
    return ", ".join(f"{name}={value}" for name, value in vars(id_class).items() if name.isupper())


def _dict_upload_docstring(first_line: str) -> str:
    return (
        f"{first_line}\n\n"
        f"stepTypeId: {_names_and_ids(StepType)}. conditionTypeId: {_names_and_ids(ConditionType)}. "
        f"workoutTargetTypeId: {_names_and_ids(TargetType)}. "
        "Paces and speeds are in m/s (1000 / seconds per km), the slower pace in targetValueOne. "
        "stepOrder counts every step, repeat groups included. "
        "Returns the created workout: pass its workoutId to schedule_workout.\n\n"
        f"Example:\n{json.dumps(RUNNING_WORKOUT_EXAMPLE, separators=(',', ':'))}"
    )


def _typed_upload_first_line(model: type[BaseWorkout]) -> str:
    return f"Upload a workout from a dict in Garmin's workout JSON format, checked as a {model.__name__} first."


def with_dict_upload_descriptions(methods: dict[str, GarminMethod]) -> dict[str, GarminMethod]:
    described = {
        name: replace(
            methods[name],
            signature="(workout: dict[str, Any]) -> dict[str, Any]",
            summary=_typed_upload_first_line(model),
            docstring=_dict_upload_docstring(_typed_upload_first_line(model)),
        )
        for name, model in WORKOUT_MODEL_BY_UPLOAD_METHOD.items()
        if name in methods
    }
    if "upload_workout" in methods:
        described["upload_workout"] = replace(
            methods["upload_workout"], docstring=_dict_upload_docstring(RAW_UPLOAD_FIRST_LINE)
        )
    return methods | described


def workout_from_dict(upload_method: str, workout: dict[str, Any]) -> BaseWorkout:
    return WORKOUT_MODEL_BY_UPLOAD_METHOD[upload_method].model_validate(workout)
