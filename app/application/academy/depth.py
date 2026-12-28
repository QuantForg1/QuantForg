"""Deepen a course: insert extra teaching blocks into existing lessons.

Extra blocks go just before a lesson's "mistakes" (or "takeaways") block so
the summary stays last. Lesson keys and ids never change, so learner progress
is kept; bump the course version so the seed rewrites the lesson content.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from app.application.academy.blocks import Block


def _flat(items: list[Block | list[Block]]) -> list[Block]:
    out: list[Block] = []
    for b in items:
        out.extend(b if isinstance(b, list) else [b])
    return out


def deepen(
    course: dict[str, Any],
    extra: dict[str, list[Block | list[Block]]],
    *,
    version: int,
) -> dict[str, Any]:
    c = deepcopy(course)
    c["version"] = version
    known = {lesson["key"] for m in c["modules"] for lesson in m["lessons"]}
    unknown = set(extra) - known
    if unknown:
        raise KeyError(f"unknown lesson keys: {sorted(unknown)}")
    for m in c["modules"]:
        for lesson in m["lessons"]:
            add = _flat(extra.get(lesson["key"], []))
            if not add:
                continue
            blocks = lesson["blocks"]
            idx = next(
                (
                    i
                    for i, b in enumerate(blocks)
                    if b["type"] in ("mistakes", "takeaways")
                ),
                len(blocks),
            )
            lesson["blocks"] = blocks[:idx] + add + blocks[idx:]
    return c
