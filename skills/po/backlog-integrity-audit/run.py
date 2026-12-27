"""Deterministic skill: Backlog structural integrity, Fibonacci, BDD, and cycle detection (0 tokens)."""

from __future__ import annotations

from typing import Any

FIBONACCI = {1, 2, 3, 5, 8, 13, 21}


def _find_cycles(graph: dict[str, list[str]]) -> list[list[str]]:
    visited: set[str] = set()
    stack: set[str] = set()
    cycles: list[list[str]] = []

    def dfs(node: str, path: list[str]) -> None:
        visited.add(node)
        stack.add(node)
        for dep in graph.get(node, []):
            if dep not in graph:
                continue
            if dep in stack:
                idx = path.index(dep) if dep in path else 0
                cycles.append(path[idx:] + [dep])
            elif dep not in visited:
                dfs(dep, path + [dep])
        stack.remove(node)

    for n in graph:
        if n not in visited:
            dfs(n, [n])
    return cycles


def execute(payload: dict[str, Any], context: dict[str, Any] | None = None) -> dict[str, Any]:
    epics = payload.get("epics") or []
    stories = payload.get("user_stories") or []
    epic_ids = {e.get("id") for e in epics}
    story_ids = {s.get("id") for s in stories}

    errors: list[str] = []
    warnings: list[str] = []
    graph: dict[str, list[str]] = {}

    for s in stories:
        sid = str(s.get("id", "?"))
        if s.get("epic_id") not in epic_ids:
            errors.append(f"{sid}: referencia épico inexistente '{s.get('epic_id')}'.")
        acs = s.get("acceptance_criteria") or []
        if not acs:
            errors.append(f"{sid}: sem critérios de aceite.")
        pts = s.get("story_points", 0)
        if pts not in FIBONACCI:
            warnings.append(f"{sid}: story_points={pts} fora da escala Fibonacci padrão.")
        elif pts >= 13:
            warnings.append(f"{sid}: story muito grande ({pts} pts) — considere quebrar em stories menores.")

        deps = [str(d) for d in (s.get("dependencies") or [])]
        graph[sid] = deps
        for d in deps:
            if d not in story_ids:
                warnings.append(f"{sid}: depende de ID externo/desconhecido '{d}'.")

    for cyc in _find_cycles(graph):
        errors.append(f"Dependência circular detectada no backlog: {' -> '.join(cyc)}")

    total_points = sum(int(s.get("story_points", 0)) for s in stories)
    score = max(0, 100 - len(errors) * 20 - len(warnings) * 5)
    return {
        "passed": len(errors) == 0,
        "score": score,
        "errors": errors,
        "warnings": warnings,
        "metrics": {
            "epics_count": len(epics),
            "stories_count": len(stories),
            "total_points": total_points,
        },
    }
