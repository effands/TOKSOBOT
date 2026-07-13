"""Safe workflow value lookup and condition evaluation."""

from collections.abc import Mapping, Sequence
from typing import Any

from toksobot.workflows.models import Condition


class MissingValue(LookupError):
    """Raised when a dotted path cannot be resolved."""


def resolve_value(data: Any, path: str) -> Any:
    """Resolve mapping keys and non-negative sequence indexes without executing code."""
    if not path:
        return data

    current = data
    for part in path.split("."):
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
            except IndexError as error:
                raise MissingValue(path) from error
            continue
        raise MissingValue(path)
    return current


def _values_equal(left: Any, right: Any) -> bool:
    if isinstance(left, bool) != isinstance(right, bool):
        return False
    return bool(left == right)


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
        return _values_equal(value, condition.expected)
    return not _values_equal(value, condition.expected)
