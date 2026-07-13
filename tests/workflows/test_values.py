from types import MappingProxyType

import pytest

from toksobot.workflows.models import Condition
from toksobot.workflows.values import MissingValue, evaluate_condition, resolve_value


def test_resolve_value_reads_nested_mapping_and_sequence_indexes() -> None:
    data = MappingProxyType({"products": (MappingProxyType({"id": "p-1"}),)})

    assert resolve_value(data, "products.0.id") == "p-1"


def test_resolve_value_distinguishes_present_none_from_missing() -> None:
    assert resolve_value({"value": None}, "value") is None
    with pytest.raises(MissingValue, match="value"):
        resolve_value({}, "value")


@pytest.mark.parametrize("path", ["items.-1", "items.2", "items.one"])
def test_invalid_sequence_indexes_are_missing(path: str) -> None:
    with pytest.raises(MissingValue, match=path):
        resolve_value({"items": ("first",)}, path)


def test_empty_path_returns_the_root_value() -> None:
    data = {"value": 1}

    assert resolve_value(data, "") is data


def test_exists_and_not_exists_use_presence_not_value() -> None:
    data = {"present": None}

    assert evaluate_condition(data, Condition("present", "exists")) is True
    assert evaluate_condition(data, Condition("present", "not_exists")) is False
    assert evaluate_condition(data, Condition("missing", "exists")) is False
    assert evaluate_condition(data, Condition("missing", "not_exists")) is True


def test_equality_inequality_and_missing_values_are_deterministic() -> None:
    data = {"result": {"ok": True}}

    assert evaluate_condition(data, Condition("result.ok", "equals", True)) is True
    assert evaluate_condition(data, Condition("result.ok", "not_equals", False)) is True
    assert evaluate_condition(data, Condition("result.missing", "equals", None)) is False
    assert evaluate_condition(data, Condition("result.missing", "not_equals", None)) is False


def test_boolean_and_integer_values_are_not_equal() -> None:
    assert evaluate_condition({"value": True}, Condition("value", "equals", 1)) is False
    assert evaluate_condition({"value": True}, Condition("value", "not_equals", 1)) is True
