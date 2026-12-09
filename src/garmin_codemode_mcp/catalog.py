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


READ_VERBS = frozenset({"get", "count", "search", "calculate", "lookup", "has"})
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
WRITE_HTTP_METHODS = frozenset({"post", "put", "patch", "delete"})
REQUEST_FUNCTIONS = frozenset({"request", "_api_call", "_run_request"})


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
def _calls_in(name: str) -> list[ast.Call]:
    source = textwrap.dedent(inspect.getsource(_garmin_functions()[name]))
    return [node for node in ast.walk(ast.parse(source)) if isinstance(node, ast.Call)]


def _is_write_request(call: ast.Call) -> bool:
    if not isinstance(call.func, ast.Attribute):
        return False
    if call.func.attr in WRITE_HTTP_METHODS:
        return True
    if call.func.attr not in REQUEST_FUNCTIONS:
        return False
    first_argument = call.args[0] if call.args else None
    return not (isinstance(first_argument, ast.Constant) and first_argument.value == "GET")


def _name_of_self_method_called(call: ast.Call, functions: dict[str, FunctionType]) -> str | None:
    target = call.func
    if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name) and target.value.id == "self":
        return target.attr if target.attr in functions else None
    return None


def sends_write_request(name: str) -> bool:
    functions = _garmin_functions()
    pending, seen = [name], set()
    while pending:
        current = pending.pop()
        if current in seen:
            continue
        seen.add(current)
        for call in _calls_in(current):
            if _is_write_request(call):
                return True
            called = _name_of_self_method_called(call, functions)
            if called is not None:
                pending.append(called)
    return False


def access_of(name: str) -> Access:
    verb = name.split("_", 1)[0]
    if name in RAW_OR_SESSION_METHODS or verb in DOWNLOAD_VERBS:
        return Access.BLOCKED
    if verb in READ_VERBS and not sends_write_request(name):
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
