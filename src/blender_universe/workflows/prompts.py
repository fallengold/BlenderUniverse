from __future__ import annotations

import json
from typing import Any

import yaml

from blender_universe.workspace import RunWorkspace


def json_block(document: object) -> str:
    rendered = json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True)
    return f"```json\n{rendered}\n```"


def yaml_block(document: object) -> str:
    rendered = yaml.safe_dump(document, allow_unicode=True, sort_keys=False).strip()
    return f"```yaml\n{rendered}\n```"


def resources_section(workspace: RunWorkspace) -> str:
    resources = workspace.task.resources
    if not resources:
        return "# Resources\n\nNo resource files were provided."

    rendered: list[str] = []
    for resource in resources:
        role = " ".join(resource.role.split())
        path = f"input/task/{resource.path}".replace("`", "\\`")
        rendered.append(f"- **{role}**: `{path}`")
        if resource.description.strip():
            rendered.append("  " + resource.description.strip())
    return "# Resources\n\n" + "\n".join(rendered)


def workspace_section(workspace: RunWorkspace) -> str:
    return f"# Run Workspace\n\n`{workspace.root.resolve()}`"


def producer_initial_prompt(workspace: RunWorkspace) -> str:
    return "\n\n".join([
        workspace_section(workspace),
        workspace.task.instructions,
        resources_section(workspace),
        "Save the editable Blender scene to output/submission.blend and requested outputs, "
        "verify the saved files, "
        "and report their paths and any limitations.",
    ])


def producer_feedback_prompt(
    workspace: RunWorkspace, decision: dict[str, Any]
) -> str:
    return "\n\n".join([
        workspace_section(workspace),
        "Treat this Critique Decision as the next user message. Make the requested bounded repair, "
        "save the updated deliverables, inspect them, and report the actual result.",
        json_block(decision),
    ])


def critique_prompt(workspace: RunWorkspace, round_number: int) -> str:
    return "\n\n".join([
        workspace_section(workspace),
        f"Critique round: {round_number}",
        "# User task\n\n" + workspace.task.instructions,
        resources_section(workspace),
        "# Output\n\n" + json_block({"satisfied": False, "feedback": "..."}),
        (
            "Return exactly one JSON object and nothing else. Set satisfied=false with a "
            "concrete natural-language user comment when another repair is needed."
        ),
    ])
