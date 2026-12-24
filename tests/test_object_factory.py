from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest

from blender_universe.utils.object_factory import (
    CLASS_KEY,
    FUNCTION_KEY,
    ObjectFactory,
    ObjectFactoryError,
)


@dataclass
class Child:
    value: int


@dataclass
class Parent:
    name: str
    child: Child
    transform: Any
    values: list[Any]


def double(value: int) -> int:
    return value * 2


NOT_CALLABLE = "value"


def test_factory_recursively_constructs_classes_functions_and_lists() -> None:
    factory = ObjectFactory(allowed_module_prefixes=(__name__,))

    result = factory.make_object_from_config(
        {
            CLASS_KEY: f"{__name__}.Parent",
            "name": "example",
            "child": {CLASS_KEY: f"{__name__}.Child", "value": 7},
            "transform": {FUNCTION_KEY: f"{__name__}.double"},
            "values": [1, {CLASS_KEY: f"{__name__}.Child", "value": 2}],
        }
    )

    assert result == Parent(
        name="example",
        child=Child(value=7),
        transform=double,
        values=[1, Child(value=2)],
    )
    assert result.transform(3) == 6


def test_factory_restricts_module_prefixes() -> None:
    factory = ObjectFactory(allowed_module_prefixes=("example_pkg",))

    with pytest.raises(ObjectFactoryError, match="outside the allowed prefixes"):
        factory.make_object(f"{__name__}.Child", {"value": 1})


@pytest.mark.parametrize("object_path", ["", "Child", ".test_object_factory.Child"])
def test_factory_requires_absolute_dotted_paths(object_path: str) -> None:
    with pytest.raises(ObjectFactoryError, match="Object path"):
        ObjectFactory().import_and_get(object_path)


def test_factory_reports_import_and_attribute_errors() -> None:
    with pytest.raises(ObjectFactoryError, match="Failed to import module"):
        ObjectFactory().import_and_get("missing_factory_module.Child")
    with pytest.raises(ObjectFactoryError, match="has no attribute"):
        ObjectFactory().import_and_get(f"{__name__}.Missing")


def test_factory_rejects_invalid_markers_and_targets() -> None:
    factory = ObjectFactory(allowed_module_prefixes=(__name__,))

    with pytest.raises(ObjectFactoryError, match="cannot contain both"):
        factory.make_object_from_config(
            {CLASS_KEY: f"{__name__}.Child", FUNCTION_KEY: f"{__name__}.double"}
        )
    with pytest.raises(ObjectFactoryError, match="cannot contain constructor arguments"):
        factory.make_object_from_config({FUNCTION_KEY: f"{__name__}.double", "value": 1})
    with pytest.raises(ObjectFactoryError, match="non-class callable"):
        factory.make_object_from_config({FUNCTION_KEY: f"{__name__}.Child"})
    with pytest.raises(ObjectFactoryError, match="non-class callable"):
        factory.make_object_from_config({FUNCTION_KEY: f"{__name__}.NOT_CALLABLE"})
    with pytest.raises(ObjectFactoryError, match="does not resolve to a class"):
        factory.make_object(f"{__name__}.double")


def test_factory_wraps_constructor_errors_with_the_class_path() -> None:
    factory = ObjectFactory(allowed_module_prefixes=(__name__,))

    with pytest.raises(ObjectFactoryError, match="Failed to construct") as captured:
        factory.make_object(f"{__name__}.Child", {"missing": 1})

    assert f"{__name__}.Child" in str(captured.value)
    assert isinstance(captured.value.__cause__, TypeError)
