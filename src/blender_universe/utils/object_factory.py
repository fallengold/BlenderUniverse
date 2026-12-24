from __future__ import annotations

import importlib
import inspect
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

CLASS_KEY = "_class_name"
FUNCTION_KEY = "_function_name"


class ObjectFactoryError(ValueError):
    """Raised when a declarative object configuration cannot be resolved."""


@dataclass(frozen=True, slots=True)
class ObjectFactory:
    """Construct trusted objects without modifying the process import path."""

    allowed_module_prefixes: tuple[str, ...] = ()

    def import_and_get(self, object_path: str) -> Any:
        if not isinstance(object_path, str) or not object_path.strip():
            raise ObjectFactoryError("Object path must be a non-empty string")
        if object_path.startswith(".") or "." not in object_path:
            raise ObjectFactoryError(
                f"Object path must be an absolute dotted path: {object_path!r}"
            )

        module_name, attribute_name = object_path.rsplit(".", 1)
        if self.allowed_module_prefixes and not any(
            module_name == prefix or module_name.startswith(f"{prefix}.")
            for prefix in self.allowed_module_prefixes
        ):
            raise ObjectFactoryError(
                f"Module {module_name!r} is outside the allowed prefixes "
                f"{self.allowed_module_prefixes!r}"
            )

        try:
            module = importlib.import_module(module_name)
        except Exception as exc:
            raise ObjectFactoryError(
                f"Failed to import module {module_name!r} for {object_path!r}: {exc}"
            ) from exc

        try:
            return getattr(module, attribute_name)
        except AttributeError as exc:
            raise ObjectFactoryError(
                f"Module {module_name!r} has no attribute {attribute_name!r}"
            ) from exc

    def make_object(self, class_path: str, args: Mapping[str, Any] | None = None) -> Any:
        cls = self.import_and_get(class_path)
        if not inspect.isclass(cls):
            raise ObjectFactoryError(f"{class_path!r} does not resolve to a class")
        if args is not None and not isinstance(args, Mapping):
            raise ObjectFactoryError("Class constructor arguments must be an object")

        try:
            return cls(**dict(args or {}))
        except Exception as exc:
            raise ObjectFactoryError(f"Failed to construct {class_path!r}: {exc}") from exc

    def make_object_from_config(self, config: Any, *, path: str = "$") -> Any:
        if isinstance(config, list):
            return [
                self.make_object_from_config(item, path=f"{path}[{index}]")
                for index, item in enumerate(config)
            ]
        if not isinstance(config, dict):
            return config

        marker_keys = {CLASS_KEY, FUNCTION_KEY}.intersection(config)
        if len(marker_keys) > 1:
            raise ObjectFactoryError(
                f"{path} cannot contain both {CLASS_KEY!r} and {FUNCTION_KEY!r}"
            )
        if FUNCTION_KEY in config:
            if set(config) != {FUNCTION_KEY}:
                raise ObjectFactoryError(
                    f"{path} function references cannot contain constructor arguments"
                )
            function = self.import_and_get(config[FUNCTION_KEY])
            if inspect.isclass(function) or not callable(function):
                raise ObjectFactoryError(
                    f"{path}.{FUNCTION_KEY} must resolve to a non-class callable"
                )
            return function
        if CLASS_KEY in config:
            class_path = config[CLASS_KEY]
            if not isinstance(class_path, str):
                raise ObjectFactoryError(f"{path}.{CLASS_KEY} must be a string")
            args = {
                key: self.make_object_from_config(value, path=f"{path}.{key}")
                for key, value in config.items()
                if key != CLASS_KEY
            }
            return self.make_object(class_path, args)
        return {
            key: self.make_object_from_config(value, path=f"{path}.{key}")
            for key, value in config.items()
        }

