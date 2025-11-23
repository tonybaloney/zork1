#!/usr/bin/env python3
"""Generate a Graphviz DOT graph of Zork I rooms using ROOM definitions."""

from __future__ import annotations

import re
from pathlib import Path

ZIL_DIR = Path(__file__).resolve().parents[1]
OUT_DIR = ZIL_DIR / "graphs"
OUT_DIR.mkdir(exist_ok=True)


def load_zil_files() -> dict[Path, str]:
    files: dict[Path, str] = {}
    for path in ZIL_DIR.glob("*.zil"):
        try:
            files[path] = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
    return files


def collect_directions(file_texts: dict[Path, str]) -> set[str]:
    directions: set[str] = set()
    pattern = re.compile(r"<DIRECTIONS\s+([^>]+)>", re.IGNORECASE)
    for text in file_texts.values():
        for match in pattern.finditer(text):
            for token in re.findall(r"[A-Z-]+", match.group(1)):
                directions.add(token.upper())
    return directions


def extract_room_blocks(text: str) -> list[str]:
    blocks: list[str] = []
    idx = 0
    while True:
        start = text.find("<ROOM", idx)
        if start == -1:
            break
        depth = 0
        end = start
        while end < len(text):
            char = text[end]
            if char == '<':
                depth += 1
            elif char == '>':
                depth -= 1
                if depth == 0:
                    end += 1
                    break
            end += 1
        blocks.append(text[start:end])
        idx = end
    return blocks


def parse_room(block: str) -> tuple[str, str] | None:
    match = re.match(r"<ROOM\s+([A-Z0-9-]+)(.*)>", block, re.DOTALL)
    if not match:
        return None
    name = match.group(1)
    body = match.group(2)
    return name, body


def extract_room_edges(body: str, directions: set[str]) -> list[tuple[str, str]]:
    edges: list[tuple[str, str]] = []
    pattern = re.compile(r"\(([A-Z-]+)\s+TO\s+([A-Z0-9-]+)")
    for match in pattern.finditer(body):
        direction = match.group(1).upper()
        target = match.group(2)
        if direction in directions:
            edges.append((direction, target))
    return edges


def build_room_graph(
    file_texts: dict[Path, str],
) -> tuple[set[str], list[tuple[str, str, str]]]:
    directions = collect_directions(file_texts)
    rooms: dict[str, str] = {}
    edges: list[tuple[str, str, str]] = []
    for text in file_texts.values():
        for block in extract_room_blocks(text):
            parsed = parse_room(block)
            if not parsed:
                continue
            room_name, body = parsed
            rooms[room_name] = body
    for room_name, body in rooms.items():
        for direction, target in extract_room_edges(body, directions):
            edges.append((room_name, target, direction))
    filtered_edges = [edge for edge in edges if edge[1] in rooms]
    return set(rooms.keys()), filtered_edges


def write_dot(rooms: set[str], edges: list[tuple[str, str, str]]) -> Path:
    dot_path = OUT_DIR / "zork1.dot"
    with dot_path.open("w", encoding="utf-8") as out:
        out.write("digraph zork1 {\n")
        out.write("  rankdir=LR;\n")
        for room in sorted(rooms):
            out.write(f'  "{room}" [shape=box];\n')
        for src, dst, label in edges:
            out.write(f'  "{src}" -> "{dst}" [label="{label}"];\n')
        out.write("}\n")
    return dot_path


def main() -> None:
    file_texts = load_zil_files()
    if not file_texts:
        raise SystemExit("No .zil files found")
    rooms, edges = build_room_graph(file_texts)
    dot_path = write_dot(rooms, edges)
    print(f"Wrote {dot_path}")


if __name__ == "__main__":
    main()
