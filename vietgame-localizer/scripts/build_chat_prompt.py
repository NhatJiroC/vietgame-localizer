"""Build the two portable chat prompts from maintained references (Python stdlib)."""
import argparse
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
FULL = (
    "references/core-rules.md",
    "references/chat-workflow.md",
    "references/context-and-state.md",
    "references/language-review.md",
    "references/learning-from-edits.md",
    "references/technical-checks.md",
    "assets/chat-state.md",
)
SHORT = ("references/core-rules.md", "assets/chat-state.md")
OUTPUTS = {"assets/chat-instructions.txt": FULL, "assets/chat-instructions-short.txt": SHORT}
VERSIONED = ("SKILL.md", "references/core-rules.md", "references/chat-workflow.md", "assets/chat-state.md")
LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
VERSION = re.compile(r"\bv[0-9]+(?:\.[0-9]+)*\b")


def read(relative, root=ROOT):
    return (root / relative).read_text(encoding="utf-8-sig")


def version(root=ROOT):
    """One version everywhere, so a chat never mixes two sets of rules."""
    found = {}
    for relative in VERSIONED:
        title = next((line for line in read(relative, root).splitlines() if line.startswith("# ")), "")
        match = VERSION.search(title)
        found[relative] = match.group() if match else None
    if None in found.values() or len(set(found.values())) != 1:
        raise ValueError(f"Titles must carry the same version: {found}")
    return found["SKILL.md"]


def build(parts=FULL, root=ROOT):
    # Local files are embedded below; keep web URLs intact.
    sections = [LINK.sub(lambda m: m[0] if "://" in m[2] else m[1], read(relative, root)).strip() for relative in parts]
    return (
        f"HƯỚNG DẪN DỊCH GAME TRONG CHAT — {version(root)}{'' if parts == FULL else ' (bản ngắn)'}\n"
        "Bản tự chứa, sinh từ tài liệu nguồn của skill; không sửa tay file này.\n"
        "Áp dụng các mục dưới đây mỗi lượt, kể cả khi tôi chỉ nói 'tiếp'.\n"
        "Mẫu STATE ở cuối là mẫu đầu ra để điền, không phải trạng thái dự án có sẵn.\n\n"
        "Các script được nhắc là tùy chọn khi có sẵn; bản TXT này không kèm script.\n\n"
        + "\n\n---\n\n".join(sections) + "\n"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if an export is missing or stale.")
    args = parser.parse_args()
    stale = []
    for relative, parts in OUTPUTS.items():
        output, expected = ROOT / relative, build(parts)
        if not args.check:
            output.write_bytes(expected.encode("utf-8"))
            print(output)
        # Text mode ignores CRLF that git may add on Windows checkouts.
        elif not output.is_file() or output.read_text(encoding="utf-8") != expected:
            stale.append(relative)
    if stale:
        print(f"Missing or stale: {', '.join(stale)}; run scripts/build_chat_prompt.py", file=sys.stderr)
        return 1
    if args.check:
        print("Portable prompts match maintained sources.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
