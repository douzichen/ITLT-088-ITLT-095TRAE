from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path


VAULT_ROOT = Path(r"E:\Obsidian\高新、研发费用加计扣除仓")
TRACKER_PATH = VAULT_ROOT / ".meta" / "processed-files.json"
PROJECT_ROOT_HINTS = {"2026赢科"}


def load_tracker() -> dict[str, list[Path]]:
    payload = json.loads(TRACKER_PATH.read_text(encoding="utf-8"))
    by_name: dict[str, list[Path]] = defaultdict(list)
    for item in payload.get("files", []):
        raw_path = item.get("path")
        if not raw_path:
            continue
        path = Path(str(raw_path))
        if path.exists():
            by_name[path.name].append(path)
    return by_name


def extract_source_path(text: str) -> str | None:
    match = re.search(r"(?m)^source_path:\s*(.+?)\s*$", text)
    return match.group(1).strip() if match else None


def note_company_hint(text: str) -> str:
    match = re.search(r"(?m)^company:\s*(.+?)\s*$", text)
    return match.group(1).strip() if match else ""


def iter_markdown_files() -> list[Path]:
    return sorted(VAULT_ROOT.rglob("*.md"))


def windows_file_uri(path: Path) -> str:
    return f"file:///{str(path).replace('\\', '/')}"


def display_path(path: Path) -> str:
    parts = path.parts
    try:
        vault_index = parts.index(VAULT_ROOT.name)
    except ValueError:
        return str(path)
    tail = parts[vault_index + 1 :]
    if not tail:
        return str(path)
    if tail[0] in PROJECT_ROOT_HINTS:
        return str(Path(*tail[1:])).replace("/", "\\")
    return str(Path(*tail)).replace("/", "\\")


def choose_candidate(
    old_source: Path,
    note_path: Path,
    note_text: str,
    tracker_by_name: dict[str, list[Path]],
) -> tuple[Path | None, list[Path]]:
    candidates = list(tracker_by_name.get(old_source.name, []))
    company_hint = note_company_hint(note_text)

    if company_hint:
        company_candidates = [c for c in candidates if company_hint in str(c)]
        if company_candidates:
            candidates = company_candidates

    if "每日追加文件" in str(old_source):
        daily_candidates = [c for c in candidates if "每日追加文件" in str(c)]
        if daily_candidates:
            candidates = daily_candidates

    if "共享知识层" not in str(old_source) and "共享类" not in str(old_source):
        shared_candidates = [
            c
            for c in candidates
            if "共享知识层" in str(c) or "共享类" in str(c)
        ]
        if shared_candidates:
            candidates = shared_candidates

    if "90 来源材料索引" in str(note_path) or "91 内容页" in str(note_path):
        same_ext_candidates = [c for c in candidates if c.suffix == old_source.suffix]
        if same_ext_candidates:
            candidates = same_ext_candidates

    unique_candidates = sorted(set(candidates))
    if len(unique_candidates) == 1:
        return unique_candidates[0], unique_candidates
    return None, unique_candidates


def update_note_text(text: str, new_source: Path) -> str:
    new_source_str = str(new_source)
    new_display = display_path(new_source)
    new_uri = windows_file_uri(new_source)

    updated = re.sub(
        r"(?m)^source_path:\s*.+$",
        lambda _: f"source_path: {new_source_str}",
        text,
        count=1,
    )
    updated = re.sub(
        r"(?m)^- 原始文件路径：`.*`$",
        lambda _: f"- 原始文件路径：`{new_display}`",
        updated,
    )
    updated = re.sub(
        r"(?m)^- 原始文件：`.*`$",
        lambda _: f"- 原始文件：`{new_display}`",
        updated,
    )
    updated = re.sub(
        r"(?m)^- 打开原文件：.*$",
        lambda _: f"- 打开原文件：[打开原项目文件]({new_uri})",
        updated,
    )
    updated = updated.replace("打开仓内原文件", "打开原项目文件")
    return updated


def sync_note_from_source_path(text: str) -> str:
    raw_source = extract_source_path(text)
    if not raw_source:
        return text
    source_path = Path(raw_source)
    return update_note_text(text, source_path)


def repair(apply: bool) -> int:
    tracker_by_name = load_tracker()
    repaired = 0
    unresolved: list[tuple[Path, Path, list[Path]]] = []

    for note_path in iter_markdown_files():
        text = note_path.read_text(encoding="utf-8")
        raw_source = extract_source_path(text)
        if not raw_source:
            continue
        old_source = Path(raw_source)
        if old_source.exists():
            continue

        candidate, considered = choose_candidate(
            old_source=old_source,
            note_path=note_path,
            note_text=text,
            tracker_by_name=tracker_by_name,
        )
        if candidate is None:
            unresolved.append((note_path, old_source, considered))
            continue

        if apply:
            updated = update_note_text(text, candidate)
            if updated != text:
                note_path.write_text(updated, encoding="utf-8")
        repaired += 1
        print(f"REPAIR\t{note_path}\t{old_source}\t=>\t{candidate}")

    if unresolved:
        print("UNRESOLVED")
        for note_path, old_source, considered in unresolved:
            print(f"- NOTE: {note_path}")
            print(f"  OLD : {old_source}")
            if considered:
                for candidate in considered:
                    print(f"  CAND: {candidate}")
            else:
                print("  CAND: <none>")
        return 1

    mode = "APPLY" if apply else "DRY-RUN"
    print(f"{mode}_COUNT={repaired}")
    return 0


def sync_all_links(apply: bool) -> int:
    updated_count = 0
    for note_path in iter_markdown_files():
        text = note_path.read_text(encoding="utf-8")
        if not extract_source_path(text):
            continue
        updated = sync_note_from_source_path(text)
        if updated != text:
            if apply:
                note_path.write_text(updated, encoding="utf-8")
            updated_count += 1
            print(f"SYNC\t{note_path}")
    mode = "APPLY" if apply else "DRY-RUN"
    print(f"SYNC_{mode}_COUNT={updated_count}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="write changes in place")
    parser.add_argument(
        "--sync-all-links",
        action="store_true",
        help="rewrite display path and file link from source_path for all notes",
    )
    args = parser.parse_args()
    if args.sync_all_links:
        return sync_all_links(apply=args.apply)
    return repair(apply=args.apply)


if __name__ == "__main__":
    raise SystemExit(main())
