#!/usr/bin/env python3
"""Task tracker CLI for UCIES implementation plan.

Usage:
    python scripts/task_tracker.py list                    # List all tasks
    python scripts/task_tracker.py list --phase P4         # List tasks for phase
    python scripts/task_tracker.py list --status BLOCKED   # List blocked tasks
    python scripts/task_tracker.py show P4-01              # Show task details
    python scripts/task_tracker.py update P4-01 --status IN_PROGRESS
    python scripts/task_tracker.py summary                 # Show progress summary
    python scripts/task_tracker.py blockers                # Show critical path blockers
    python scripts/task_tracker.py next                    # Show next actionable tasks
"""

import argparse
import json
import sys
from datetime import UTC
from pathlib import Path

TASKS_FILE = Path(__file__).parent.parent / "tasks.json"


def load_tasks() -> dict:
    with Path(TASKS_FILE).open() as f:
        return json.load(f)


def save_tasks(data: dict) -> None:
    with Path(TASKS_FILE).open("w") as f:
        json.dump(data, f, indent=2)


def list_tasks(phase: str | None = None, status: str | None = None) -> None:
    data = load_tasks()
    for phase_data in data["phases"]:
        if phase and phase_data["id"] != phase:
            continue
        print(f"\n=== {phase_data['id']}: {phase_data['name']} ===")
        print(f"Exit criterion: {phase_data['exit_criterion']}")
        for task in phase_data["tasks"]:
            if status and task["status"] != status:
                continue
            deps = f" [deps: {', '.join(task['dependencies'])}]" if task["dependencies"] else ""
            print(f"  {task['id']}: {task['title']} | {task['priority']} | {task['status']} | {task['owner']} | {task['effort_days']}d{deps}")


def show_task(task_id: str) -> None:
    data = load_tasks()
    for phase_data in data["phases"]:
        for task in phase_data["tasks"]:
            if task["id"] == task_id:
                print(json.dumps(task, indent=2))
                return
    print(f"Task {task_id} not found", file=sys.stderr)
    sys.exit(1)


def update_task(task_id: str, status: str | None = None, owner: str | None = None) -> None:
    data = load_tasks()
    for phase_data in data["phases"]:
        for task in phase_data["tasks"]:
            if task["id"] == task_id:
                if status:
                    task["status"] = status
                if owner:
                    task["owner"] = owner
                from datetime import datetime
                task["updated"] = datetime.now(UTC).isoformat()
                save_tasks(data)
                print(f"Updated {task_id}: status={task['status']}, owner={task['owner']}")
                return
    print(f"Task {task_id} not found", file=sys.stderr)
    sys.exit(1)


def compute_summary(data: dict) -> dict:
    """Compute summary from current task states."""
    total = 0
    by_status = {"NOT_STARTED": 0, "IN_PROGRESS": 0, "DONE": 0, "BLOCKED": 0}
    by_phase = {}

    for phase_data in data["phases"]:
        phase_id = phase_data["id"]
        stats = {"total": 0, "not_started": 0, "in_progress": 0, "done": 0, "blocked": 0, "pct": 0}
        for task in phase_data["tasks"]:
            total += 1
            stats["total"] += 1
            status = task["status"]
            by_status[status] = by_status.get(status, 0) + 1
            if status == "NOT_STARTED":
                stats["not_started"] += 1
            elif status == "IN_PROGRESS":
                stats["in_progress"] += 1
            elif status == "DONE":
                stats["done"] += 1
            elif status == "BLOCKED":
                stats["blocked"] += 1
        stats["pct"] = round((stats["done"] / stats["total"] * 100) if stats["total"] > 0 else 0)
        by_phase[phase_id] = stats

    overall_pct = round((by_status["DONE"] / total * 100) if total > 0 else 0)

    return {
        "total_tasks": total,
        "by_status": by_status,
        "by_phase": by_phase,
        "overall_pct": overall_pct,
    }


def show_summary() -> None:
    data = load_tasks()
    summary = compute_summary(data)
    print("\n=== UCIES Implementation Progress ===")
    print(f"Total tasks: {summary['total_tasks']}")
    print(f"Overall: {summary['overall_pct']}%")
    print("\nBy status:")
    for status, count in summary["by_status"].items():
        print(f"  {status}: {count}")
    print("\nBy phase:")
    for phase, stats in summary["by_phase"].items():
        print(f"  {phase}: {stats['done']}/{stats['total']} done ({stats['pct']}%) | {stats['blocked']} blocked")


def show_blockers() -> None:
    data = load_tasks()
    print("\n=== Critical Path Blockers ===")
    for blocker in data["critical_path_blockers"]:
        blocks = ", ".join(blocker["blocks"])
        print(f"  {blocker['id']}: {blocker['description']}")
        print(f"    Owner: {blocker['owner']} | Blocks: {blocks} | Status: {blocker['status']}")


def show_next() -> None:
    data = load_tasks()
    print("\n=== Next Actionable Tasks (no unmet dependencies, not blocked) ===")
    for phase_data in data["phases"]:
        for task in phase_data["tasks"]:
            if task["status"] != "NOT_STARTED":
                continue
            # Check if all dependencies are DONE
            deps_met = True
            for dep in task["dependencies"]:
                dep_done = False
                for pd in data["phases"]:
                    for t in pd["tasks"]:
                        if t["id"] == dep and t["status"] == "DONE":
                            dep_done = True
                            break
                if not dep_done:
                    deps_met = False
                    break
            if deps_met and task["status"] != "BLOCKED":
                deps_str = f" (after {', '.join(task['dependencies'])})" if task["dependencies"] else ""
                print(f"  {task['id']}: {task['title']} [{task['priority']}] {task['owner']} {task['effort_days']}d{deps_str}")


def main():
    parser = argparse.ArgumentParser(description="UCIES Task Tracker")
    subparsers = parser.add_subparsers(dest="command", required=True)

    list_parser = subparsers.add_parser("list", help="List tasks")
    list_parser.add_argument("--phase", help="Filter by phase (e.g., P4)")
    list_parser.add_argument("--status", help="Filter by status (e.g., BLOCKED)")

    show_parser = subparsers.add_parser("show", help="Show task details")
    show_parser.add_argument("task_id", help="Task ID (e.g., P4-01)")

    update_parser = subparsers.add_parser("update", help="Update task")
    update_parser.add_argument("task_id", help="Task ID")
    update_parser.add_argument("--status", help="New status")
    update_parser.add_argument("--owner", help="New owner")

    subparsers.add_parser("summary", help="Show progress summary")
    subparsers.add_parser("blockers", help="Show critical path blockers")
    subparsers.add_parser("next", help="Show next actionable tasks")

    args = parser.parse_args()

    if args.command == "list":
        list_tasks(args.phase, args.status)
    elif args.command == "show":
        show_task(args.task_id)
    elif args.command == "update":
        update_task(args.task_id, args.status, args.owner)
    elif args.command == "summary":
        show_summary()
    elif args.command == "blockers":
        show_blockers()
    elif args.command == "next":
        show_next()


if __name__ == "__main__":
    main()
