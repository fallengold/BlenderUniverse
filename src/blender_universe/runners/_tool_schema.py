"""Project runtime tool schemas onto the canonical JSON Schema vocabulary.

The downstream consumer (agent-data-tools, ``schemas.function_schema`` ->
``definitions.schema``) validates tool definitions against a strict white list:
every level carries ``additionalProperties: false``. Runtimes annotate some of
their own tool schemas with non-standard keys — Codex uses ``encrypted: true``
on ``collaboration.*`` ``message`` params, OpenClaw uses ``truncated`` /
``reason`` / ``limitDepth`` on the ``edit`` tool's ``edits`` items — and those
annotations are runner-internal, not part of the tool's public contract.

``sanitize_schema`` keeps every standard keyword (recursing through schema-
valued keywords) and drops the rest, so the declared tool stays schema-valid
while the model-visible contract is otherwise unchanged.
"""

from __future__ import annotations

from typing import Any

# Keywords accepted by the downstream validator's ``definitions.schema``.
JSON_SCHEMA_KEYS = frozenset(
    {
        "$schema", "$ref", "$defs", "definitions", "type", "description", "title",
        "enum", "items", "properties", "propertyNames", "patternProperties", "required",
        "additionalProperties", "dependencies", "dependentSchemas", "format", "pattern",
        "minLength", "maxLength", "minimum", "maximum", "exclusiveMinimum",
        "exclusiveMaximum", "multipleOf", "minItems", "maxItems", "uniqueItems",
        "contains", "minProperties", "maxProperties", "default", "examples", "const",
        "not", "if", "then", "else", "anyOf", "oneOf", "allOf",
    }
)
# Keywords whose value is a name->schema map (the names are arbitrary, not keywords).
JSON_SCHEMA_MAP_KEYS = frozenset(
    {"properties", "patternProperties", "$defs", "definitions", "dependentSchemas"}
)
# Keywords whose value is a single subschema.
JSON_SCHEMA_SINGLE_KEYS = frozenset(
    {"items", "contains", "not", "if", "then", "else", "propertyNames", "additionalProperties"}
)
# Keywords whose value is a list of subschemas.
JSON_SCHEMA_ARRAY_KEYS = frozenset({"anyOf", "oneOf", "allOf"})


def sanitize_schema(node: Any) -> Any:
    """Project a parameter schema onto the accepted JSON Schema vocabulary."""
    if isinstance(node, dict):
        clean: dict[str, Any] = {}
        for key, value in node.items():
            if key not in JSON_SCHEMA_KEYS:
                continue
            if key in JSON_SCHEMA_MAP_KEYS and isinstance(value, dict):
                clean[key] = {name: sanitize_schema(sub) for name, sub in value.items()}
            elif key in JSON_SCHEMA_ARRAY_KEYS and isinstance(value, list):
                clean[key] = [sanitize_schema(sub) for sub in value]
            elif key == "items" and isinstance(value, list):
                clean[key] = [sanitize_schema(sub) for sub in value]
            elif key in JSON_SCHEMA_SINGLE_KEYS or key == "items":
                clean[key] = sanitize_schema(value) if isinstance(value, dict) else value
            else:
                clean[key] = value
        return clean
    if isinstance(node, list):
        return [sanitize_schema(item) for item in node]
    return node
