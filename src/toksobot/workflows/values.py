r"""Safe workflow value lookup and recursive JSON-aware condition evaluation.

An empty path resolves to the root value. Otherwise, unescaped dots separate
segments, ``\.`` addresses a literal dot, and ``\\`` addresses a literal
backslash. Empty segments and unsupported or dangling escapes are syntax errors.
"""

from collections.abc import Mapping, Sequence
from typing import Any

from toksobot.workflows.models import Condition


class MissingValue(LookupError):
    """Raised when a dotted path cannot be resolved."""


class PathSyntaxError(ValueError):
    """Raised when a dotted path does not follow the supported grammar."""


def validate_path(path: str) -> tuple[str, ...]:
    """Validate a nonempty path and return its decoded segments."""
    if not isinstance(path, str):
        raise TypeError("path must be a string")
    segments: list[str] = []
    segment: list[str] = []
    escaped = False
    for character in path:
        if escaped:
            if character not in {".", "\\"}:
                raise PathSyntaxError(f"unsupported path escape: \\{character}")
            segment.append(character)
            escaped = False
        elif character == "\\":
            escaped = True
        elif character == ".":
            if not segment:
                raise PathSyntaxError("path contains an empty segment")
            segments.append("".join(segment))
            segment = []
        else:
            segment.append(character)

    if escaped:
        raise PathSyntaxError("path ends with a dangling escape")
    if not segment:
        raise PathSyntaxError("path contains an empty segment")
    segments.append("".join(segment))
    return tuple(segments)


def resolve_value(data: Any, path: str) -> Any:
    """Resolve escaped mapping keys and non-negative sequence indexes safely."""
    if not path:
        return data

    current = data
    for part in validate_path(path):
        if isinstance(current, Mapping) and part in current:
            current = current[part]
            continue
        if (
            isinstance(current, Sequence)
            and not isinstance(current, (str, bytes, bytearray))
            and part.isascii()
            and part.isdecimal()
        ):
            try:
                current = current[int(part)]
            except (IndexError, ValueError) as error:
                raise MissingValue(path) from error
            continue
        raise MissingValue(path)
    return current


def json_equal(left: Any, right: Any) -> bool:
    """Compare recursively frozen JSON values without conflating booleans and numbers."""
    if isinstance(left, Mapping) and isinstance(right, Mapping):
        return set(left) == set(right) and all(
            json_equal(left[key], right[key]) for key in left
        )
    if _is_json_sequence(left) and _is_json_sequence(right):
        return len(left) == len(right) and all(
            json_equal(left_item, right_item)
            for left_item, right_item in zip(left, right, strict=True)
        )
    if isinstance(left, bool) or isinstance(right, bool):
        return type(left) is type(right) and left == right
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        return left == right
    if type(left) is not type(right):
        return False
    return bool(left == right)


def _is_json_sequence(value: Any) -> bool:
    return isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray))


def evaluate_condition(data: Any, condition: Condition) -> bool:
    """Evaluate one of the four validated condition operators."""
    try:
        value = resolve_value(data, condition.path)
    except MissingValue:
        return condition.operator == "not_exists"

    if condition.operator == "exists":
        return True
    if condition.operator == "not_exists":
        return False
    if condition.operator == "equals":
        return json_equal(value, condition.expected)
    return not json_equal(value, condition.expected)
