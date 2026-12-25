#!/usr/bin/env python3
"""List translated lines that deserve a second look. Read-only.

Python 3.10+, stdlib only. Every signal is a question for the translator, not an
error: compare with the source and change a line only when it is really wrong.
Run check_patch.py first; this script does not check keys, tags or placeholders.
Exit 0: finished (with or without signals), 2: invalid input.
"""

import argparse
from collections import Counter, defaultdict
import json
import math
import re
from statistics import median
import sys
import unicodedata

from check_patch import read_records
from ledger import (BREAK, CJK, CLASH, address_terms, has_term, name_key, nfc, plain_marks, read_state,
                    source_pattern, speakers, spoken)


SIGNALS = {
    "shifted": "có thể lệch dòng",
    "address": "xưng hô",
    "term": "thuật ngữ",
    "omitted": "có thể bỏ sót câu",
    "leftover": "còn sót chữ nguồn",
    "question": "dấu hỏi khác nguồn",
    "number": "con số khác nguồn",
    "cut_off": "câu bỏ lửng khác nguồn",
    "softened": "lời chửi có thể bị làm nhẹ",
    "length": "dài ngắn bất thường",
    "repeat": "câu nguồn giống nhau, dịch khác nhau",
    "unlisted": "xưng hô chưa có trong sổ của người nói",
    "decomposed": "dấu tiếng Việt ở dạng tách rời",
}
# Things that are not prose: links, file names, identifiers, icons, "???", variables, tags, escapes.
TOKEN = re.compile(r"https?://\S+|www\.\S+|[\w.+-]+@[\w.-]+|[\w./\\-]+\.(?:png|jpe?g|ogg|wav|mp3|cfg|ini|txt|json|html?|exe|dll)\b"
                   r"|\b[A-Za-z0-9]+(?:_[A-Za-z0-9]+)+\b|\?{3,}|:[a-z][a-z0-9]*(?:-[a-z0-9]+)*:|\{[^{}]*\}|<[^<>]*>|\[[^\[\]]*\]|\$\{[^{}]*\}|\$[\w.$|]*\w\|?"
                   r"|%[-+#0 ]?[\d.$]*[A-Za-z]|&#?\w+;|\\(?:[nrtabfv0]|u[0-9A-Fa-f]{4}|x[0-9A-Fa-f]{2})")
MARKUP = re.compile(r"</?[A-Za-z][^<>]*>|</>|\[/?[A-Za-z#][^\[\]]*\]|\[\]")
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
# Digits may legitimately become words and the other way round.
NUMBER_WORD = re.compile(r"\b(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\w+teen|twenty|thirty|forty|fifty|"
                         r"sixty|seventy|eighty|ninety|hundred|thousand|million|first|second|third|fourth|fifth|\w+th|once|twice|"
                         r"half|double|single|dozen|pair)s?\b", re.IGNORECASE)
VIETNAMESE_DIGIT = dict(zip(("0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10"), (
    ("không",), ("một", "nhất"), ("hai", "đôi", "nhì"), ("ba",), ("bốn", "tư"), ("năm",), ("sáu",), ("bảy",), ("tám",), ("chín",),
    ("mười", "chục"))))
# Lower-case parts of names: "Otto von Bismarck" is not leftover English.
NAME_PARTS = set("von van der den ter las los del della dos das ibn bin bint".split())
# Chinese and Japanese write no spaces, so characters are counted instead of words.
DENSE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")
BIG_NUMBER = re.compile(r"\d\s*[十百千万萬亿億]")
OTHER_SCRIPT = re.compile(r"[\u0400-\u04ff\u0e00-\u0e7f\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]+")
# A line break inside a sentence is layout; before a capital or a sign it starts a new one.
SENTENCE_END = re.compile(r"[.!?…]+(?=[\"”’')\]]*(?:\s|$))|\n\s*(?=[^\s\wà-ỹ]|[A-ZĐÀ-Ỹ0-9_])")
ABBREVIATION = re.compile(r"\b(?:Mr|Mrs|Ms|Dr|St|Prof|Sgt|Lt|Capt|Gen|Jr|Sr|vs|etc|misc|approx|e\.g|i\.e|No)\.", re.IGNORECASE)
CLOSERS = " \t\r\n\"'”’»)]}*_~」』】》〉"
STRONG = re.compile(r"\b(?:(?:mother)?fuck\w*|(?:bull)?shit\w*|bitch\w*|bastards?|assholes?|(?:god)?damn(?:ed|it)?|cunts?|"
                    r"dickheads?|piss off|whores?)\b", re.IGNORECASE)
ROUGH = re.compile(r"(?<!\w)(?:mẹ kiếp|chết tiệt|chết giẫm|khốn|chó|đéo|đếch|địt|đụ|đm|đù|vcl|cứt|cút|đĩ|điếm|láo|ngu|đần|thằng|con mụ|"
                   r"mụ|lũ|quân|đồ|tên|gã|tổ sư|tiên sư|cha nó|bố khỉ|quỷ tha|trời đánh|súc sinh|cặn bã|rác rưởi|hèn|nguyền rủa|"
                   r"mất dạy|bỏ mẹ|khỉ gió|khỉ thật|thối tha|đê tiện|mày|tao)(?!\w)", re.IGNORECASE)
NEW_TONE = re.compile(r"(?<!q)(?:o[àáảãạèéẻẽẹ]|u[ỳýỷỹỵ])(?!\w)", re.IGNORECASE)
OLD_TONE = re.compile(r"(?<!q)(?:[òóỏõọ][ae]|[ùúủũụ]y)(?!\w)", re.IGNORECASE)


def bare(text):
    return TOKEN.sub(" ", plain_marks(text))


def speech(text):
    """Text without markup, so "<i>bạn</i> ta" reads as "bạn ta"."""
    return MARKUP.sub("", BREAK.sub(" ", nfc(text)))


def words(text):
    return re.findall(r"[^\W\d_]+(?:['’\-][^\W\d_]+)*", text)


def word_count(text):
    text = bare(text)
    return len(words(DENSE.sub(" ", text))) + (len(DENSE.findall(text)) + 1) // 2


def ending(text):
    text = plain_marks(text)
    text = re.sub(r"(?<=\w)-(?=[\[{%$])", " ", text)  # "pre-[era]" is a compound, not a cut-off line.
    return re.search(r"[.…!?—–\-]*$", TOKEN.sub("", text).rstrip(CLOSERS)).group()


def asks(text):
    """True or False by the closing mark; None for a Japanese か without one, which may go either way."""
    if "?" in ending(text):
        return True
    return None if re.search(r"[ぁ-ん一-龥]か[.…!\s」』]*$", plain_marks(text)) else False


def sentences(text):
    text = ABBREVIATION.sub(" ", bare(text.replace("\\n", "\n")))
    return sum(1 for part in SENTENCE_END.split(text) if re.search(r"\w", part))


def prose(word):
    return len(word) > 2 and word.islower() and word not in NAME_PARTS


def leftover(source, target):
    """Runs of three or more source words kept in the translation, names excluded."""
    other = OTHER_SCRIPT.search(target)
    if other:
        return other.group()
    left, right = words(bare(source)), words(bare(target))
    if [word.casefold() for word in left] == [word.casefold() for word in right]:
        lower = [word for word in left if prose(word)]
        return " ".join(right) if len({word.casefold() for word in left}) > 1 and lower else ""
    known = {tuple(word.casefold() for word in left[i:i + 3]) for i in range(len(left) - 2)}
    for i in range(len(right) - 2):
        run = right[i:i + 3]
        title = run[0].istitle() and run[2].istitle() and run[1] in ("and", "of", "the", "in", "for")  # "Gods and Kings"
        if tuple(word.casefold() for word in run) in known and any(prose(word) for word in run) and not title:
            return " ".join(run)
    return ""


def numbers(text):
    return Counter(re.sub(r"[.,]", "", number) for number in NUMBER.findall(bare(text)))


def usual_ratio(source, patch):
    """How long this translation usually is, compared with its source."""
    sizes = [(len(bare(source[key]).strip()), len(bare(patch[key]).strip())) for key in patch if key in source]
    ratios = [after / before for before, after in sizes if before >= 5 and after]
    if len(ratios) >= 20:
        return median(ratios)
    text = "".join(source[key] for key in patch if key in source)
    return 3.0 if DENSE.search(text) else 1.9 if CJK.search(text) else 1.05


def outline(text, names):
    plain, end = bare(text.replace("\\n", "\n")), ending(text)
    return (bool(asks(text)), end[-1:], sentences(text), len(plain.strip()), names.intersection(words(plain)),
            set(numbers(text)), set(TOKEN.findall(plain_marks(text))))


def likeness(one, two, ratio):
    """How well a translation fits a source line, judged by its outline only."""
    def shared(first, second, weight):
        return weight * (2 * len(first & second) / len(first | second) - 1) if first or second else 0

    value = (1 if one[0] == two[0] else -1) if one[0] or two[0] else 0.3 if one[1] == two[1] else -0.3
    value += 0.3 if one[2] == two[2] else -0.3 * min(abs(one[2] - two[2]), 3)
    value += shared(one[4], two[4], 1.5) + shared(one[5], two[5], 1) + shared(one[6], two[6], 1.5)
    return value - 1.5 * abs(math.log((two[3] + 5) / (one[3] * ratio + 5)))


def shifts(source, patch, ratio, least=3.0, cost=0.25):
    """Runs of three or more lines whose translation fits a neighbouring source line better.

    A model that merges two lines often gives every later key the text of the
    next one; keys, order and tokens can all look right. Returns (step, keys, example).
    """
    keys = [key for key in source if patch.get(key, "").strip() and source[key].strip()]

    def titles(texts):
        return {word for text in texts for word in words(bare(text)) if word[0].isupper() and len(word) > 2}

    names = titles(source[key] for key in keys) & titles(patch[key] for key in keys)
    left, right = [outline(source[key], names) for key in keys], [outline(patch[key], names) for key in keys]
    fit = [likeness(one, two, ratio) for one, two in zip(left, right)]
    found = []
    for step in (1, -1, 2, -2):
        gain = [likeness(left[i + step], right[i], ratio) - fit[i] - cost if 0 <= i + step < len(keys) else -math.inf
                for i in range(len(keys))] + [-math.inf]
        start = total = peak = 0
        end = -1
        for i, value in enumerate(gain):
            total += value
            if total <= 0:
                if peak >= least and end - start >= 2:
                    found.append((peak, step, start, end, max(range(start, end + 1), key=gain.__getitem__)))
                start, total, peak = i + 1, 0, 0
            elif total > peak:
                peak, end = total, i
    result, taken = [], set()
    for _, step, start, end, best in sorted(found, reverse=True):
        if not taken & set(range(start, end + 1)):
            taken |= set(range(start, end + 1))
            result.append((start, step, keys[start:end + 1], keys[best]))
    return [item[1:] for item in sorted(result, key=lambda item: item[0])]


def clash(text):
    """Address terms that do not belong together in one line."""
    own, other = address_terms(speech(text))
    found = []
    if len(own) > 1:
        found.append("hai cách tự xưng trong một câu: " + ", ".join(sorted(own)))
    for term in sorted(own):
        wrong = sorted(other & CLASH.get(term, set()))
        if wrong:
            found.append(f"tự xưng “{term}” nhưng gọi “{', '.join(wrong)}”")
    if "mày" in other and own and "tao" not in own and not found:
        found.append(f"tự xưng “{', '.join(sorted(own))}” nhưng gọi “mày”")
    return found


def ledger_clash(text, speaker, listener, pairs):
    """Compare a line with the pairs recorded in STATE for its speaker.

    Without a listener the line may address somebody not listed yet. Then a clash
    is a word that every pair avoids, or that is avoided by the one pair whose own
    words appear in the line ("Con không bỏ ông đâu"); the rest is "unlisted".
    """
    own_pairs = [pair for pair in pairs if name_key(pair["speaker"]) == name_key(speaker)]
    if listener:
        own_pairs = [pair for pair in own_pairs if name_key(pair["listener"]) in (name_key(listener), "*")]
    if not own_pairs:
        return [], []
    text = spoken(speech(text))
    found, unlisted = [], []
    label = ", ".join(f"{pair['speaker']} → {pair['listener']}: {'/'.join(pair['self'])}–{'/'.join(pair['address'])}"
                      for pair in own_pairs[:3])
    allowed = {term.casefold() for pair in own_pairs for term in pair["self"] + pair["address"]}
    # With several possible listeners, a word is suspect only if every pair avoids it.
    avoided = set.intersection(*({term.casefold() for term in pair["avoid"]} for pair in own_pairs)) - allowed
    for term in sorted(avoided):
        if has_term(text, term):
            found.append(f"có “{term}” thuộc cột Không dùng ({label})")
    if not found and len(own_pairs) > 1:
        terms = [{term.casefold() for term in pair["self"] + pair["address"]} for pair in own_pairs]
        likely = [pair for pair, mine in zip(own_pairs, terms)
                  if any(has_term(text, term) and sum(term in other for other in terms) == 1 for term in mine)]
        if len(likely) == 1:
            pair = likely[0]
            found += [f"có “{term}” thuộc cột Không dùng ({pair['speaker']} → {pair['listener']}: "
                      f"{'/'.join(pair['self'])}–{'/'.join(pair['address'])})" for term in pair["avoid"] if has_term(text, term)]
    own, other = address_terms(text)
    for used, field, verb in ((own, "self", "tự xưng"), (other, "address", "gọi")):
        known = {word for pair in own_pairs for term in pair[field] for word in [term.casefold()]}
        extra = sorted(term for term in used if term not in avoided and not any(has_term(word, term, True) for word in known))
        if known and extra:
            (found if listener else unlisted).append(f"{verb} “{', '.join(extra)}”, sổ ghi {label}")
    return found, unlisted


def read_map(path, state):
    """key|Speaker, key|Speaker>Listener or key|X1 (a pair ID from STATE)."""
    by_id = {pair["id"].casefold(): pair for pair in state["pairs"] if pair["id"]}
    result = {}
    with open(path, encoding="utf-8-sig") as handle:
        for number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            key, sep, who = nfc(line.strip()).partition("|")
            if not sep:
                raise ValueError(f"{path}: dòng {number} cần dạng key|người nói>người nghe")
            pair = by_id.get(who.strip().casefold())
            if pair:
                result[key.strip()] = (pair["speaker"], pair["listener"])
            else:
                sides = re.split(r"\s*(?:→|->|>)\s*", who.strip(), maxsplit=1)
                result[key.strip()] = (sides[0], sides[1] if len(sides) > 1 else "")
    return result


def inspect(source, patch, previous, state, who, limits):
    """Return (signals, tallies). Keys absent from the patch are check_patch's business."""
    signals = []
    terms = [(term, source_pattern(term["source"])) for term in state["terms"]]
    by_source, tally, missing = defaultdict(lambda: defaultdict(list)), defaultdict(Counter), Counter()
    seen, matched = Counter(), Counter()
    tones = {"new": [], "old": []}
    earlier = {key: text for key, text in previous.items() if key not in patch}
    for key, text in {**earlier, **patch}.items():
        if key in source and word_count(source[key]) > 1:
            by_source[nfc(source[key]).strip()][nfc(text).strip()].append(key)

    def add(code, key, note):
        signals.append({"code": code, "key": key, "note": note, "source": source[key], "target": patch[key]})

    ratio = usual_ratio(source, patch)
    for step, keys, example in shifts(source, patch, ratio):
        where = ("ngay " if abs(step) == 1 else f"{abs(step)} dòng ") + ("phía sau" if step > 0 else "phía trước")
        add("shifted", example, f"từ {keys[0]} tới {keys[-1]} ({len(keys)} câu), bản Việt hợp với câu nguồn {where} hơn")
    for key, target in patch.items():
        if key not in source or not target.strip():
            continue
        original, plain = nfc(source[key]), speech(target)
        speaker, listener = who.get(key, ("", ""))
        notes = clash(target)
        if speaker:
            strict, unlisted = ledger_clash(target, speaker, listener, state["pairs"])
            notes += strict
            for note in unlisted:
                add("unlisted", key, note)
            own, other = address_terms(plain)
            listed = {term.casefold() for pair in state["pairs"] if name_key(pair["speaker"]) == name_key(speaker)
                      for term in pair["self"] + pair["address"] if has_term(spoken(plain), term)}
            tally[speaker].update(sorted(own | other | listed))
            if state["pairs"] and name_key(speaker) not in {name_key(pair["speaker"]) for pair in state["pairs"]}:
                missing[speaker] += 1
        for note in notes:
            add("address", key, note)
        hits = defaultdict(list)
        for term, pattern in terms:
            if pattern.search(bare(original)):
                hits[term["source"].casefold()].append(term)
        for group in hits.values():
            accepted = [choice for term in group for choice in term["targets"]]
            avoided = [word for term in group for word in term["avoid"] if has_term(plain, word, True)]
            name = group[0]["source"]
            seen[name] += 1
            choices = "; ".join("/".join(term["targets"]) + (f" ({term['sense']})" if term["sense"] else "") for term in group)
            if avoided:
                add("term", key, f"“{name}” có “{avoided[0]}” thuộc cột Không dùng; sổ ghi {choices}")
            elif not any(has_term(plain, choice, True) for choice in accepted):
                add("term", key, f"“{name}” trong sổ là {choices}")
            else:
                matched[name] += 1
        rest = leftover(original, nfc(target))
        if rest:
            add("leftover", key, f"còn “{rest}”")
        first, last = ending(original), ending(target)
        if asks(original) not in (None, asks(target)):
            add("question", key, "nguồn hỏi, bản Việt không hỏi" if asks(original) else "nguồn không hỏi, bản Việt hỏi")
        if re.search(r"[—–]$|--?$", first) and not re.search(r"(?:[—–]|-|…|\.\.\.?)$", last):
            add("cut_off", key, "nguồn bị ngắt giữa chừng, bản Việt viết trọn câu")
        lost, added = numbers(original) - numbers(target), numbers(target) - numbers(original)
        if BIG_NUMBER.search(original):  # "3万" is 30.000
            lost, added = [], []
        lost = [digit for digit in lost if not any(has_term(plain, word, True) for word in VIETNAMESE_DIGIT.get(digit, (digit,)))]
        # "a turn" may become "1 lượt", so a lone extra 1 says nothing.
        added = [] if NUMBER_WORD.search(original) or CJK.search(original) else [digit for digit in added if lost or digit != "1"]
        if lost or added:
            parts = [("thiếu " + ", ".join(sorted(lost))) if lost else "", ("thừa " + ", ".join(sorted(added))) if added else ""]
            add("number", key, "; ".join(part for part in parts if part))
        if STRONG.search(original) and not ROUGH.search(nfc(target)):
            add("softened", key, f"nguồn có “{STRONG.search(original).group()}”")
        before, after = sentences(original), sentences(target)
        if after < before or after > before + 1:
            add("omitted" if after < before else "length", key, f"nguồn {before} câu, bản Việt {after} câu")
        usual = len(bare(original).strip()) * ratio
        if usual >= 40:
            size = len(bare(target).strip()) / usual
            if not limits[0] <= size <= limits[1]:
                add("length", key, f"dài bằng {size:.1f} lần mức thường thấy của bản này")
        if any(unicodedata.combining(char) for char in target) and target != nfc(target):
            add("decomposed", key, "phông game thường chỉ có chữ dựng sẵn; đổi sang Unicode NFC")
        for name, pattern in (("new", NEW_TONE), ("old", OLD_TONE)):
            if pattern.search(nfc(target)):
                tones[name].append(key)
    for original, variants in by_source.items():
        keys = [key for group in variants.values() for key in group]
        if len(variants) > 1 and any(key in patch for key in keys):
            key = next(key for key in keys if key in patch)
            note = " | ".join(f"{text} ×{len(group)} ({group[0]})" for text, group in
                              sorted(variants.items(), key=lambda item: -len(item[1]))[:4])
            add("repeat", key, note)
    summary = {
        "lines": sum(1 for key in patch if key in source),
        "speakers": {name: dict(counts.most_common()) for name, counts in sorted(tally.items()) if counts},
        "speakers_without_ledger": dict(missing.most_common()),
        "terms": {name: [matched[name], count] for name, count in seen.items()},
        "tone_marks": {"new_style": len(tones["new"]), "old_style": len(tones["old"]),
                       "minority_keys": min(tones.values(), key=len)[:5] if tones["new"] and tones["old"] else []},
    }
    return signals, summary


def report(signals, summary, limit):
    groups = defaultdict(list)
    for item in signals:  # Several notes about one line are shown together.
        last = groups[item["code"]][-1] if groups[item["code"]] else None
        if last and last["key"] == item["key"]:
            last["note"] += "; " + item["note"]
        else:
            groups[item["code"]].append(dict(item))
    flagged = len({item["key"] for item in signals})
    out = [f"Đã xem {summary['lines']} câu, {flagged} câu nên đọc lại.",
           "Đây là câu hỏi, không phải lỗi: đối chiếu nguồn, chỉ sửa câu thật sự sai."]
    for code, title in SIGNALS.items():
        if not groups[code]:
            continue
        out += ["", f"[{title}] {len(groups[code])}"]
        for item in groups[code][:limit]:
            out += [f"  {item['key']}: {item['note']}"]
            if code != "repeat":
                out += [f"      nguồn  {item['source'].strip()}", f"      Việt   {item['target'].strip()}"]
            else:
                out += [f"      nguồn  {item['source'].strip()}"]
        if len(groups[code]) > limit:
            out.append(f"  … còn {len(groups[code]) - limit} câu, thêm --limit hoặc --json để xem hết")
    loose = {name: pair for name, pair in summary["terms"].items() if pair[0] < pair[1]}
    if loose:
        out += ["", "Thuật ngữ khớp sổ: " + ", ".join(
            f"{name} {used}/{total}" + (" (xem lại chính sổ)" if total > 3 and used * 2 < total else "")
            for name, (used, total) in loose.items())]
    if summary["speakers"]:
        out += ["", "Từ xưng hô theo người nói:"]
        out += [f"  {name}: " + ", ".join(f"{term} {count}" for term, count in counts.items())
                for name, counts in summary["speakers"].items()]
    if summary["speakers_without_ledger"]:
        out += ["", "Có thoại nhưng chưa có trong sổ xưng hô: " +
                ", ".join(f"{name} ({count} câu)" for name, count in summary["speakers_without_ledger"].items())]
    tone = summary["tone_marks"]
    if tone["minority_keys"]:
        out += ["", f"Trộn hai kiểu bỏ dấu: hoà/thuỷ {tone['new_style']} câu, hòa/thủy {tone['old_style']} câu; "
                    f"kiểu ít hơn ở {', '.join(tone['minority_keys'])}"]
    return "\n".join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, help="source file; may hold more keys than the patch")
    parser.add_argument("--patch", required=True, nargs="+", help="translated files to look at; later files win")
    parser.add_argument("--previous", nargs="+", default=[], help="older patches, used only to compare repeated lines")
    parser.add_argument("--format", required=True, choices=("idpipe", "jsonl"))
    parser.add_argument("--state", help="STATE file whose tables hold the address pairs and terms")
    parser.add_argument("--speaker", help="regex on the key; group 1 is the speaker, e.g. '_([a-z]+)$'")
    parser.add_argument("--map", help="file of key|Speaker>Listener or key|X1 lines")
    parser.add_argument("--length", type=float, nargs=2, default=(0.5, 2.0), metavar=("MIN", "MAX"),
                        help="accepted length, 1 being the usual length in this patch; short lines are skipped")
    parser.add_argument("--limit", type=int, default=20, help="lines shown per signal")
    parser.add_argument("--json", action="store_true", help="print every signal as JSON")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    problems = {"inputs": {}, "issues": []}
    source = read_records(args.source, args.format, "source", problems)
    patch, previous = {}, {}
    for box, paths in ((patch, args.patch), (previous, args.previous)):
        for path in paths:
            box.update(read_records(path, args.format, "patch", problems))
    state, who = {"pairs": [], "terms": [], "hold": []}, {}
    try:
        if args.speaker:
            who = {key: (name, "") for key, name in speakers(source, args.speaker).items()}
        if args.state:
            state = read_state(args.state)
        if args.map:
            who.update(read_map(args.map, state))
    except (OSError, UnicodeError, ValueError, re.error) as exc:
        problems["issues"].append({"code": "option_error", "detail": str(exc)})
    if problems["issues"]:
        print("Đầu vào chưa đúng, chạy check_patch.py để xem đủ:", file=sys.stderr)
        for issue in problems["issues"][:10]:
            print("  " + json.dumps(issue, ensure_ascii=False), file=sys.stderr)
        return 2
    signals, summary = inspect(source, patch, previous, state, who, args.length)
    if args.json:
        print(json.dumps({"summary": summary, "signals": signals}, ensure_ascii=False, indent=2))
    else:
        print(report(signals, summary, args.limit))
    return 0


if __name__ == "__main__":
    sys.exit(main())
