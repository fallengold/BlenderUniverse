# Canonical Trajectory Format

Each role writes a single JSON file under `trajectories/<role>.json` containing an ordered array of **Trajectory Segments**. Downstream dataset exporters may flatten those elements into JSONL (one Segment per line) without changing field names.

## Segment Structure

```json
{
  "messages": [
    {"role": "system", "content": "..."},
    {"role": "user", "content": "..."},
    {
      "role": "assistant",
      "content": "...",
      "reasoning_content": "...",
      "tool_calls": [
        {
          "id": "call_1",
          "type": "function",
          "function": {"name": "terminal", "arguments": {"command": "..."}}
        }
      ]
    },
    {
      "role": "tool",
      "tool_call_id": "call_1",
      "name": "terminal",
      "content": "..."
    }
  ],
  "tools": [
    {
      "type": "function",
      "function": {"name": "terminal", "description": "...", "parameters": {}}
    }
  ],
  "images": ["trajectory-media/img_0001.png"],
  "metadata": {
    "task_id": "edit-D01",
    "role": "producer",
    "provider": "hermes",
    "model": "...",
    "session_id": "...",
    "segment_ordinal": 0,
    "compaction": null,
    "usage": {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0}
  }
}
```

### Field Rules

- `messages`: exact model-visible sequence for that context window. Tool call `arguments` are parsed JSON objects (not raw stringified blobs) whenever supported by the runner protocol.
- `reasoning_content` / `reasoning_signature`: recorded verbatim when returned by the provider and omitted when absent — never fabricated.
- `tools`: exact function schemas visible to the model during that segment.
- `images`: workspace-relative paths under `trajectory-media/` pointing to images actually sent to the model.
- `metadata`: captures task/role/provider/model/session identity, segment ordinal, compaction metadata, critique round (if any), and provider token usage.

## Context Segmentation and `loss_mask`

- A session begins with Segment `0`.
- Every successful context compaction or equivalent transformation (Hermes compression tip, Codex `compacted` event, OpenClaw `compaction` node) starts a new Segment preserving the exact context seen by the model. Ordinary resume does **not** split segments.
- Inherited assistant turns carried into a new post-compaction segment carry `"loss_mask": true` so downstream SFT trainers supervise only newly generated tokens while preserving full context fidelity.
- Every segment is retained in source order; original run directories are never mutated during export.

## Raw Traces vs Canonical Trajectories

- Runner-native state (Hermes `state.db`, Codex JSONL rollouts, Claude Code transcripts, OpenClaw event logs) lives under `orchestration/` for resume and debugging.
- `trajectories/<role>.json` is the single cross-runner canonical contract. Unmappable runner-internal facts remain in `orchestration/`.

## Run Archives

When `runtime.archive_root` is set, the controller writes `<archive_root>/<task_id>/<run_id>.tar` after terminal cleanup, containing the run workspace, agent homes, outputs, audit logs, and canonical trajectories. Task-created `.venv`, `venv`, `uv`, and `pip` caches are excluded and recorded in `orchestration/archive.json`. Live run directories remain intact on disk.
