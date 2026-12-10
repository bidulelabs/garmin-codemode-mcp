import ast
import inspect
import textwrap
from dataclasses import dataclass
from enum import StrEnum
from functools import cache
from types import FunctionType

from garminconnect import Garmin


class Access(StrEnum):
    READ = "read"
    WRITE = "write"
    BLOCKED = "blocked"


READ_VERBS = frozenset({"get", "count", "search", "calculate", "lookup", "has", "parse", "now", "today"})
READ_METHODS_USING_POST = frozenset({"search_training_plans", "get_dog_stats", "calculate_nutrition_goals"})
DOWNLOAD_VERBS = frozenset({"download"})
RAW_OR_SESSION_METHODS = frozenset(
    {
        "connectapi",
        "connectwebproxy",
        "download",
        "query_garmin_graphql",
        "login",
        "logout",
        "resume_login",
    }
)
ALWAYS_FAILING_UPLOADS = frozenset({"upload_walking_workout", "upload_hiking_workout"})
WRITE_HTTP_METHODS = frozenset({"post", "put", "patch", "delete"})
REQUEST_FUNCTIONS = frozenset({"request", "_api_call", "_run_request"})
GARMINCONNECT_MODULE_PREFIX = "garminconnect"
CLIENT_READ_FUNCTIONS = frozenset({"connectapi"})


@dataclass(frozen=True)
class GarminMethod:
    name: str
    signature: str
    summary: str
    docstring: str
    access: Access


@cache
def _garmin_functions() -> dict[str, FunctionType]:
    return dict(inspect.getmembers(Garmin, inspect.isfunction))


@cache
def _nodes_in(function: FunctionType) -> list[ast.AST]:
    return list(ast.walk(ast.parse(textwrap.dedent(inspect.getsource(function)))))


def _is_client_attribute(attribute: ast.Attribute) -> bool:
    owner = attribute.value
    return isinstance(owner, ast.Attribute) and owner.attr == "client" and isinstance(owner.value, ast.Name)


def _is_write_reference(attribute: ast.Attribute) -> bool:
    if _is_client_attribute(attribute) and attribute.attr not in CLIENT_READ_FUNCTIONS:
        return True
    return attribute.attr in WRITE_HTTP_METHODS


def _is_write_request(call: ast.Call) -> bool:
    if not isinstance(call.func, ast.Attribute) or call.func.attr not in REQUEST_FUNCTIONS:
        return False
    first_argument = call.args[0] if call.args else None
    return not (isinstance(first_argument, ast.Constant) and first_argument.value == "GET")


def _garminconnect_function_called(call: ast.Call, caller: FunctionType) -> FunctionType | None:
    target = call.func
    if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name) and target.value.id == "self":
        called = _garmin_functions().get(target.attr)
    elif isinstance(target, ast.Name):
        called = inspect.unwrap(caller).__globals__.get(target.id)
    else:
        return None
    is_garminconnect_function = isinstance(called, FunctionType) and called.__module__.startswith(
        GARMINCONNECT_MODULE_PREFIX
    )
    return called if is_garminconnect_function else None


def sends_write_request(name: str) -> bool:
    pending, seen = [_garmin_functions()[name]], set()
    while pending:
        function = pending.pop()
        if function in seen:
            continue
        seen.add(function)
        for node in _nodes_in(function):
            if isinstance(node, ast.Attribute) and _is_write_reference(node):
                return True
            if not isinstance(node, ast.Call):
                continue
            if _is_write_request(node):
                return True
            called = _garminconnect_function_called(node, function)
            if called is not None:
                pending.append(called)
    return False


def access_of(name: str) -> Access:
    verb = name.split("_", 1)[0]
    if name in RAW_OR_SESSION_METHODS or name in ALWAYS_FAILING_UPLOADS or verb in DOWNLOAD_VERBS:
        return Access.BLOCKED
    if name in READ_METHODS_USING_POST or (verb in READ_VERBS and not sends_write_request(name)):
        return Access.READ
    return Access.WRITE


def _signature_without_self(function: FunctionType) -> str:
    signature = inspect.signature(function)
    parameters = [p for p in signature.parameters.values() if p.name != "self"]
    return str(signature.replace(parameters=parameters))


@cache
def garmin_methods_by_name() -> dict[str, GarminMethod]:
    methods = {}
    for name, function in _garmin_functions().items():
        if name.startswith("_"):
            continue
        docstring = inspect.cleandoc(function.__doc__ or "")
        methods[name] = GarminMethod(
            name=name,
            signature=_signature_without_self(function),
            summary=docstring.split("\n", 1)[0],
            docstring=docstring,
            access=access_of(name),
        )
    return methods


def print_methods_by_access() -> None:
    for access in Access:
        names = sorted(name for name, method in garmin_methods_by_name().items() if method.access is access)
        print(f"{access} ({len(names)}): {', '.join(names)}\n")


if __name__ == "__main__":
    print_methods_by_access()
