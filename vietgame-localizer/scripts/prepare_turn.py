#!/usr/bin/env python3
"""Cut the next translation turn out of the source and collect its context.

Python 3.10+, stdlib only. Never edits the source, patches or STATE. Writes two
new files into --out: nguon_luot.* (exactly the keys to deliver, ready for
check_patch.py --source) and ngu_canh.md (what to read before translating).
Exit 0: ready or nothing left, 2: invalid input or files already exist.
"""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys

from check_patch import read_records
from flag_lines import NUMBER, TOKEN, bare, word_count
from ledger import name_key, nfc, read_state, source_pattern, speakers


SHORT_LIMIT = 30


def template(text):
    """Same wording with other numbers or variables counts as the same template."""
    return re.sub(r"\s+", " ", NUMBER.sub("#", TOKEN.sub("#", nfc(text)))).strip().casefold()


def cell(text):
    return nfc(text).replace("\r", "").replace("\n", "⏎").replace("|", "\\|").strip()


def table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    return lines + ["| " + " | ".join(cell(value) for value in row) + " |" for row in rows]


def select(source, done, hold, count):
    """First undelivered keys in source order; held keys wait for new evidence."""
    waiting = [key for key in source if key not in done and key not in hold]
    return waiting[:count], waiting[count:]


def scene(key):
    """Part of the key before its last number: "ch1_013_mira" -> "ch1_"."""
    match = re.match(r"(.*?)\d+\D*$", key)
    return match.group(1) if match else ""


def groups(keys, size):
    """Small working groups; a cut moves to a nearby scene change when there is one."""
    parts = max(1, round(len(keys) / size))
    cuts = [0]
    for index in range(1, parts):
        goal = round(index * len(keys) / parts)
        near = [cut for cut in range(max(cuts[-1] + 1, goal - size // 3), min(len(keys), goal + size // 3 + 1))
                if scene(keys[cut - 1]) != scene(keys[cut])]
        cut = min(near, key=lambda value: abs(value - goal)) if near else goal
        if cut > cuts[-1]:
            cuts.append(cut)
    return [keys[start:end] for start, end in zip(cuts, cuts[1:] + [len(keys)])]


def raw_rows(path, fmt):
    """Original lines by key, so the turn file keeps the exact source spelling."""
    rows = {}
    for line in re.split(r"\r\n|\n|\r", Path(path).read_bytes().decode("utf-8-sig")):
        if line:
            rows.setdefault(line.split("|", 1)[0] if fmt == "idpipe" else json.loads(line)["key"], line)
    return rows


def context(source, done, chosen, rest, state, who, options):
    order = list(source)
    first, last = order.index(chosen[0]), order.index(chosen[-1])
    before = [key for key in order[:first] if key in done][-options.before:] if options.before else []
    after = order[last + 1:last + 1 + options.after]
    out = [f"# Ngữ cảnh lượt này: {len(chosen)} key", "",
           f"- Từ `{chosen[0]}` tới `{chosen[-1]}`.",
           f"- Nguồn {len(source)} key: đã giao {sum(1 for key in source if key in done)}, lượt này {len(chosen)}, "
           f"còn sau lượt này {len(rest)}, để lại chưa chốt {sum(1 for key in state['hold'] if key in source and key not in done)}.",
           "- Dịch lần lượt từng nhóm, xong nhóm nào ghi nhóm đó rồi đếm key:"]
    out += [f"  - Nhóm {number}: `{group[0]}` → `{group[-1]}`, {len(group)} key"
            for number, group in enumerate(groups(chosen, options.group), 1)]
    if before:
        out += ["", "## Đoạn nối: các câu ngay trước, đã dịch", ""]
        out += table(("Key", "Nguồn", "Việt"), [(key, source[key], done[key]) for key in before])
    text = "\n".join(bare(source[key]) for key in before + chosen)
    voices = Counter(who[key] for key in chosen if key in who)
    pairs = state["pairs"]
    if voices:
        names = {name_key(name) for name in voices}
        pairs = [pair for pair in pairs if name_key(pair["speaker"]) in names]
    if pairs:
        out += ["", "## Xưng hô đã chốt, dùng lại đúng từ", ""]
        out += table(("ID", "Chiều", "Tự xưng", "Gọi", "Không dùng"),
                     [(pair["id"], f"{pair['speaker']} → {pair['listener']}", " / ".join(pair["self"]),
                       " / ".join(pair["address"]), " / ".join(pair["avoid"])) for pair in pairs])
    if voices:
        listed = {name_key(pair["speaker"]) for pair in state["pairs"]}
        out += ["", "## Người nói trong lượt", ""]
        out += [f"- {name}: {count} câu" + ("" if name_key(name) in listed else
                ". Chưa có trong sổ: đọc hết các câu của nhân vật này rồi mới chốt xưng hô.")
                for name, count in voices.most_common()]
    terms = [term for term in state["terms"] if source_pattern(term["source"]).search(text)]
    if terms:
        out += ["", "## Thuật ngữ có trong lượt", ""]
        out += table(("Nguồn", "Nghĩa", "Bản Việt", "Không dùng"),
                     [(term["source"], term["sense"], " / ".join(term["targets"]), " / ".join(term["avoid"])) for term in terms])
    same, alike = defaultdict(list), defaultdict(list)
    for key, target in done.items():
        if key in source:
            same[nfc(source[key]).strip()].append(key)
            alike[template(source[key])].append(key)
    known = []
    for key in chosen:
        olds = same.get(nfc(source[key]).strip()) or (alike.get(template(source[key])) if word_count(source[key]) > 2 else None)
        if olds:
            olds = olds[-50:]  # Enough to see the usual wording, even in very repetitive files.
            choice = Counter(done[old] for old in olds).most_common(1)[0][0]
            old = next(old for old in olds if done[old] == choice)
            known.append((key, source[key], old, choice))
    if known:
        out += ["", "## Câu giống hoặc cùng khuôn đã dịch", "",
                "Dùng lại nếu cùng nghĩa, cùng người nghe và cùng chỗ hiện; không chép máy móc.", ""]
        out += table(("Key", "Nguồn", "Key cũ", "Bản đã giao"), known[:options.repeat])
        if len(known) > options.repeat:
            out.append(f"\nCòn {len(known) - options.repeat} câu nữa, thêm `--repeat` để xem hết.")
    short = [key for key in chosen if 0 < word_count(source[key]) <= 2 and key not in who]
    if short:
        out += ["", "## Câu 1–2 chữ, dễ sai nghĩa khi thiếu màn hình", ""]
        out += [", ".join(f"`{key}` {cell(source[key])}" for key in short[:SHORT_LIMIT]) +
                (f" … và {len(short) - SHORT_LIMIT} câu nữa" if len(short) > SHORT_LIMIT else "")]
    if after:
        out += ["", "## Các câu kế tiếp, chỉ đọc để hiểu, không giao trong lượt này", ""]
        out += table(("Key", "Nguồn"), [(key, source[key]) for key in after])
    return "\n".join(out) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, help="full source file")
    parser.add_argument("--format", required=True, choices=("idpipe", "jsonl"))
    parser.add_argument("--done", nargs="+", default=[], help="patches already delivered; later files win")
    parser.add_argument("--state", help="current STATE: address pairs, terms and the line 'Key chưa chốt'")
    parser.add_argument("--count", type=int, required=True, help="keys in this turn, as the user asked")
    parser.add_argument("--out", required=True, help="folder for the two new files")
    parser.add_argument("--speaker", help="regex on the key; group 1 is the speaker, e.g. '_([a-z]+)$'")
    parser.add_argument("--group", type=int, default=30, help="size of the small working groups")
    parser.add_argument("--before", type=int, default=12, help="delivered lines shown before the turn")
    parser.add_argument("--after", type=int, default=6, help="source lines shown after the turn")
    parser.add_argument("--repeat", type=int, default=40, help="repeated lines shown")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if args.count < 1 or args.group < 1:
        parser.error("--count và --group phải lớn hơn 0")
    problems = {"inputs": {}, "issues": []}
    source = read_records(args.source, args.format, "source", problems)
    done, overlap = {}, []
    for path in args.done:
        records = read_records(path, args.format, "patch", problems)
        overlap += [key for key in records if key in done]
        done.update(records)
    state, who = {"pairs": [], "terms": [], "hold": []}, {}
    try:
        if args.state:
            state = read_state(args.state)
        if args.speaker:
            who = speakers(source, args.speaker)
    except (OSError, UnicodeError, ValueError, re.error) as exc:
        problems["issues"].append({"code": "option_error", "detail": str(exc)})
    if problems["issues"]:
        print("Đầu vào chưa đúng:", file=sys.stderr)
        for issue in problems["issues"][:10]:
            print("  " + json.dumps(issue, ensure_ascii=False), file=sys.stderr)
        return 2
    strange = [key for key in done if key not in source]
    chosen, rest = select(source, done, set(state["hold"]), args.count)
    if strange:
        print(f"Chú ý: {len(strange)} key đã giao không có trong nguồn, ví dụ {', '.join(strange[:5])}. Nguồn có thể đã đổi.")
    if overlap:
        print(f"Chú ý: {len(overlap)} key có trong nhiều patch, lấy bản ở tệp sau, ví dụ {', '.join(overlap[:5])}.")
    if not chosen:
        held = [key for key in state["hold"] if key in source and key not in done]
        print("Không còn key nào để dịch." + (f" Còn {len(held)} key chưa chốt: {', '.join(held[:10])}." if held else ""))
        return 0
    folder = Path(args.out)
    scope = folder / ("nguon_luot" + (".txt" if args.format == "idpipe" else ".jsonl"))
    pack = folder / "ngu_canh.md"
    if scope.exists() or pack.exists():
        print(f"Thư mục {folder} đã có tệp của lượt khác; chọn thư mục mới.", file=sys.stderr)
        return 2
    folder.mkdir(parents=True, exist_ok=True)
    rows = raw_rows(args.source, args.format)
    scope.write_text("\n".join(rows[key] for key in chosen) + "\n", encoding="utf-8", newline="\n")
    pack.write_text(context(source, done, chosen, rest, state, who, args), encoding="utf-8", newline="\n")
    print(f"Lượt này {len(chosen)} key, từ {chosen[0]} tới {chosen[-1]}; còn {len(rest)} key sau lượt này.")
    print(f"Đã ghi {scope} và {pack}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
