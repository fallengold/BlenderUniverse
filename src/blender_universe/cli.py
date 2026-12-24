from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from blender_universe import __version__
from blender_universe.batch import BatchRunner, read_task_manifest
from blender_universe.contracts.benchmarks import load_benchmark, validate_benchmark_tasks
from blender_universe.contracts.models import load_runtime_config
from blender_universe.contracts.tasks import load_task
from blender_universe.visualizer import run_visualizer
from blender_universe.workflows.rollout import RolloutController, TaskResult


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="blender-universe")
    parser.add_argument("--version", action="version", version=__version__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    run = subparsers.add_parser("run", help="Run one or more agent tasks")
    run.add_argument("--config", type=Path, required=True)
    run.add_argument("--overlay", type=Path, action="append", default=[],
                     help="Overlay config merged onto --config before validation (repeatable)")
    run.add_argument("--run-root", type=Path,
                     help="Override runtime.run_root (the per-invocation run directory)")
    run.add_argument("--jobs", type=int, default=1)
    run.add_argument("--tasks-file", type=Path)
    run.add_argument("--resume-batch", action="store_true")
    run.add_argument("tasks", type=Path, nargs="*")

    evaluate = subparsers.add_parser(
        "evaluate", help="Evaluate saved deliveries without a Producer"
    )
    evaluate.add_argument("--config", type=Path, required=True)
    evaluate.add_argument("--inputs", type=Path, required=True, help="JSONL task/submission paths")
    evaluate.add_argument("--output-dir", type=Path, required=True)
    evaluate.add_argument("--jobs", type=int, default=1)

    validate_task = subparsers.add_parser("validate-task", help="Validate one Task")
    validate_task.add_argument("task", type=Path)

    validate_benchmark = subparsers.add_parser(
        "validate-benchmark", help="Validate a Benchmark and all active Tasks"
    )
    validate_benchmark.add_argument("benchmark", type=Path)

    validate_config = subparsers.add_parser("validate-config", help="Validate one Runtime Config")
    validate_config.add_argument("config", type=Path)
    validate_config.add_argument("--overlay", type=Path, action="append", default=[],
                             help="Overlay config merged onto the base (repeatable)")

    visualize = subparsers.add_parser("visualize", help="Inspect workflow trajectories live")
    visualize.add_argument("--run-root", type=Path, required=True)
    visualize.add_argument("--host", default="127.0.0.1")
    visualize.add_argument("--port", type=int, default=9121)
    return parser


def _result_document(result: TaskResult) -> dict[str, object]:
    return {
        "task_id": result.task_id,
        "workspace": str(result.workspace) if result.workspace is not None else None,
        "status": result.status,
        "disposition": result.disposition,
        "error": result.error,
        "archive": result.archive,
    }


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    evaluation_incomplete = False
    try:
        if args.command == "evaluate":
            from blender_universe.evaluators import (
                build_evaluator,
                call_evaluator_hook,
                evaluate_manifest,
            )

            runtime = load_runtime_config(args.config)
            benchmark = load_benchmark(runtime.benchmark)
            evaluator = build_evaluator(runtime, benchmark, Path(__file__).resolve().parent)
            if evaluator is None:
                raise ValueError("Execution config requires evaluation.evaluator")
            call_evaluator_hook(evaluator, "preflight")
            summary = evaluate_manifest(evaluator, args.inputs, args.output_dir, args.jobs)
            print(json.dumps(summary, ensure_ascii=False, sort_keys=True))
            return 0 if summary["complete"] else 1
        if args.command == "validate-task":
            task = load_task(args.task)
            print(json.dumps({"valid": True, "task_id": task.id}, sort_keys=True))
            return 0
        if args.command == "validate-benchmark":
            benchmark, tasks = validate_benchmark_tasks(args.benchmark)
            if benchmark.rubrics is not None:
                from blender_universe.evaluators.agent.rubric import (
                    load_artifact_rubric,
                    try_load_rubric_spec,
                )

                rubric = load_artifact_rubric(benchmark.artifact_rubric_path)
                for task in tasks:
                    spec = try_load_rubric_spec(task)
                    if spec is not None:
                        rubric.dimension_ids(spec)
            print(
                json.dumps(
                    {"valid": True, "benchmark_id": benchmark.id, "tasks": len(tasks)},
                    sort_keys=True,
                )
            )
            return 0
        if args.command == "validate-config":
            from blender_universe.evaluators import build_evaluator, call_evaluator_hook

            runtime = load_runtime_config(args.config, args.overlay)
            benchmark = load_benchmark(runtime.benchmark)
            evaluator = build_evaluator(runtime, benchmark, Path(__file__).resolve().parent)
            call_evaluator_hook(evaluator, "validate_config")
            print(json.dumps({"valid": True, "config": str(args.config.resolve())}, sort_keys=True))
            return 0
        if args.command == "visualize":
            if args.host not in {"127.0.0.1", "localhost", "::1"}:
                raise ValueError("visualizer host must be loopback: 127.0.0.1, localhost, or ::1")
            if not 1 <= args.port <= 65535:
                raise ValueError("visualizer port must be between 1 and 65535")
            if not args.run_root.is_dir():
                raise ValueError(f"run root is not a directory: {args.run_root}")
            run_visualizer(run_root=args.run_root, host=args.host, port=args.port)
            return 0

        runtime = load_runtime_config(args.config, args.overlay)
        if args.run_root is not None:
            runtime.runtime.run_root = args.run_root.resolve()
        if runtime.runtime.run_root is None:
            raise ValueError(
                "run requires a run root: pass --run-root or set runtime.run_root in the config"
            )
        task_paths = list(args.tasks)
        if args.tasks_file is not None:
            task_paths.extend(read_task_manifest(args.tasks_file))
        if not task_paths:
            raise ValueError("run requires task paths or --tasks-file")
        if args.jobs < 1:
            raise ValueError("run --jobs must be at least 1")
        tasks = [(path, load_task(path)) for path in task_paths]
        package_root = Path(__file__).resolve().parent
        controller = RolloutController(runtime, package_root)
        completed = 0

        def report_batch_progress(result: TaskResult) -> None:
            nonlocal completed
            completed += 1
            print(
                json.dumps(_result_document(result), ensure_ascii=False, sort_keys=True),
                flush=True,
            )
            print(
                f"[batch {completed}/{len(tasks)}] {result.status} {result.task_id}",
                file=sys.stderr,
                flush=True,
            )

        batch = BatchRunner(
            controller,
            jobs=args.jobs,
            progress=report_batch_progress,
        )
        print(
            f"[batch] tasks={len(tasks)} jobs={args.jobs} resume={str(args.resume_batch).lower()}",
            file=sys.stderr,
            flush=True,
        )
        results = batch.run(tasks, resume=args.resume_batch)
        if runtime.evaluation is not None and runtime.evaluation.evaluator is not None:
            from blender_universe.contracts.files import atomic_write_json
            from blender_universe.evaluators import EvaluationResult, build_evaluator

            evaluator = build_evaluator(runtime, controller.benchmark, package_root)
            assert evaluator is not None
            evaluations = []
            for result in results:
                if result.workspace is None:
                    continue
                path = result.workspace / "evaluation/artifact/result.json"
                if path.is_file():
                    evaluations.append(
                        EvaluationResult(**json.loads(path.read_text(encoding="utf-8")))
                    )
            summary = evaluator.summarize([task.id for _, task in tasks], evaluations)
            atomic_write_json(runtime.runtime.run_root / "evaluation-summary.json", summary)
            evaluation_incomplete = not summary["complete"]
    except Exception as error:
        print(
            json.dumps(
                {
                    "status": "preflight_failed",
                    "error": f"{type(error).__name__}: {error}",
                },
                ensure_ascii=False,
                sort_keys=True,
            ),
            file=sys.stderr,
        )
        return 2

    failures = sum(result.technical_failure for result in results)
    archive_failures = sum(
        result.archive is not None and result.archive.get("status") == "failed"
        for result in results
    )
    skipped = sum(result.status == "skipped" for result in results)
    skipped_complete = sum(
        result.status == "skipped" and result.disposition == "latest_run_complete"
        for result in results
    )
    unresolved = sum(
        result.status == "skipped" and result.disposition == "latest_run_running"
        for result in results
    )
    print(
        f"[batch] finished={len(results) - failures - skipped} "
        f"failed={failures} skipped={skipped} total={len(results)}",
        file=sys.stderr,
        flush=True,
    )
    print(
        json.dumps(
            {
                "status": (
                    "completed_with_failures"
                    if failures
                    else "completed_with_archive_failures"
                    if archive_failures
                    else "incomplete"
                    if unresolved or evaluation_incomplete
                    else "complete"
                ),
                "tasks": len(results),
                "technical_failures": failures,
                "archive_failures": archive_failures,
                "skipped": skipped,
                "skipped_complete": skipped_complete,
                "unresolved_running": unresolved,
            },
            sort_keys=True,
        )
    )
    return 1 if failures or archive_failures or unresolved or evaluation_incomplete else 0


if __name__ == "__main__":
    raise SystemExit(main())
