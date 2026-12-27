"""Builders for structured lesson content.

A lesson is a list of blocks; the web app renders each type. Keep blocks
plain data (JSON-serialisable) so they can be stored and exported to any LMS.

Text supports a tiny inline syntax: **bold** and `code`.
"""

from __future__ import annotations

from typing import Any

Block = dict[str, Any]


def h(text: str) -> Block:
    """Section heading inside a lesson."""
    return {"type": "heading", "text": text}


def p(*paragraphs: str) -> list[Block]:
    return [{"type": "paragraph", "text": t.strip()} for t in paragraphs]


def bullets(*items: str, title: str | None = None) -> Block:
    return {"type": "list", "title": title, "items": list(items)}


def steps(*items: str, title: str | None = None) -> Block:
    return {"type": "steps", "title": title, "items": list(items)}


def callout(tone: str, title: str, text: str) -> Block:
    """tone: key | tip | warning | pro | example."""
    return {"type": "callout", "tone": tone, "title": title, "text": text.strip()}


def diagram(name: str, caption: str, alt: str, **props: Any) -> Block:
    """An original SVG diagram drawn by the app (see the diagram registry)."""
    return {
        "type": "diagram",
        "name": name,
        "caption": caption,
        "alt": alt,
        "props": props,
    }


def chart(preset: str, caption: str, alt: str, **props: Any) -> Block:
    """An illustrative candlestick chart with annotations. Always labelled as an
    illustration, never as real market data."""
    return {
        "type": "chart",
        "preset": preset,
        "caption": caption,
        "alt": alt,
        "props": props,
    }


def photo(
    slot: str,
    brief: str,
    *,
    src: str | None = None,
    alt: str = "",
    caption: str = "",
    credit: str = "",
) -> Block:
    """A real photo. The owner can upload one for the slot (licensed); a
    bundled ``src`` is shown until then. Hidden when neither exists."""
    b: Block = {"type": "photo", "slot": slot, "brief": brief}
    if src:
        b.update({"src": src, "alt": alt, "caption": caption, "credit": credit})
    return b


def table(
    headers: list[str], rows: list[list[str]], caption: str | None = None
) -> Block:
    return {"type": "table", "headers": headers, "rows": rows, "caption": caption}


def example(title: str, given: list[str], steps_: list[str], result: str) -> Block:
    """A worked example: what we know, each step, and the answer."""
    return {
        "type": "example",
        "title": title,
        "given": given,
        "steps": steps_,
        "result": result,
    }


def exercise(prompt: str, answer: str, hint: str | None = None) -> Block:
    """Practice question with a hidden worked answer the learner can reveal."""
    return {"type": "exercise", "prompt": prompt, "answer": answer, "hint": hint}


def terms(*pairs: tuple[str, str]) -> Block:
    return {"type": "terms", "items": [{"term": t, "definition": d} for t, d in pairs]}


def mistakes(*items: tuple[str, str]) -> Block:
    """(mistake, what to do instead)."""
    return {"type": "mistakes", "items": [{"mistake": m, "fix": f} for m, f in items]}


def takeaways(*items: str) -> Block:
    return {"type": "takeaways", "items": list(items)}


def sources(*items: tuple[str, str]) -> Block:
    """(title, url) for further reading."""
    return {"type": "sources", "items": [{"title": t, "url": u} for t, u in items]}


def q(question: str, options: list[str], answer: int, explain: str) -> dict[str, Any]:
    """One quiz question. ``answer`` is the index of the correct option."""
    return {"q": question, "options": options, "answer": answer, "explain": explain}


def lesson(
    key: str,
    title: str,
    minutes: int,
    objectives: list[str],
    blocks: list[Block | list[Block]],
    quiz: list[dict[str, Any]],
) -> dict[str, Any]:
    flat: list[Block] = []
    for b in blocks:
        if isinstance(b, list):
            flat.extend(b)
        else:
            flat.append(b)
    return {
        "key": key,
        "title": title,
        "duration_min": minutes,
        "objectives": objectives,
        "blocks": flat,
        "quiz": quiz,
    }
