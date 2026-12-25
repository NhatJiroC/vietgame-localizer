"""Shared helpers: read the STATE tables and recognise Vietnamese address terms.

Python 3.10+, stdlib only. STATE stays the single ledger: the scripts read the
two tables whose headers contain "Chiều" (address) and "Bản Việt" (terms).
"""

from pathlib import Path
import re
import unicodedata


ARROW = re.compile(r"\s*(?:→|->|=>|➜)\s*")
BLANK = {"", "…", "...", "-", "–", "—"}
QUOTED = re.compile(r"“[^”]*”|\"[^\"]*\"|«[^»]*»|''(?:(?!'').)*''|(?<!\w)‘[^’]*’(?!\w)|(?<![\w'])'[^']*'(?![\w'])", re.DOTALL)
BREAK = re.compile(r"\\[nrt]")  # A written "\\n" would otherwise glue itself to the next word.
CJK = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]")
# Chinese and Japanese marks and digits in their ASCII form.
WIDE = {ord(wide): plain for wide, plain in zip("。．！？，、：；（）―─％　", (
    ". ", ". ", "! ", "? ", ", ", ", ", ": ", "; ", " (", ") ", "—", "—", "%", " "))}
WIDE |= {0xFF10 + digit: str(digit) for digit in range(10)}

# Words that turn an address term into something else ("đầy tớ", "người ta", "anh hùng").
BEFORE = {
    "tôi": "bề",
    "ta": "chúng người ông anh cô hắn bà lão cậu mụ gã chị y thằng nó",
    "tớ": "đầy tôi",
    "mày": "lông",
    "mi": "lông hàng",
    "bạn": "người anh ông cô bà cậu làm kết tình đám đôi nhóm thành",
    "ngài": "của",
}
AFTER = {
    "tôi": "luyện",
    "bạn": "bè đồng hữu đời cũ thân ta tôi của tao tớ già trẻ hàng gái trai học",
    "ngài": "ấy ta kia",
    "cậu": "ấy ta kia bé nhóc chàng ruột",
    "ông": "ấy ta kia đó nọ lão chủ trời nội ngoại trùm",
    "bà": "ấy ta kia đó nọ lão chủ nội ngoại con",
    "anh": "ấy ta kia đó nọ hùng em trai",
    "chị": "ấy ta kia đó nọ em gái",
    "cô": "ấy ta kia đó nọ gái bé độc đơn dâu nhi",
    "em": "ấy ta kia đó nọ bé gái trai út họ",
    "chú": "ấy ta kia đó nọ ý trọng thích rể",
    "bác": "ấy ta kia đó nọ sĩ bỏ học",
    "thầy": "ấy ta kia đó nọ giáo thuốc bói cúng lang",
}
# Key suffixes that name a screen, not a person.
NOT_SPEAKERS = {"ui", "hud", "menu", "sys", "system", "item", "tutorial"}
SELF_TERMS = ("tôi", "ta", "tao", "tớ", "trẫm", "thiếp", "tại hạ", "hạ thần")
OTHER_TERMS = ("ngươi", "mi", "mày", "ngài", "cậu", "bạn", "bệ hạ", "các hạ")
# Second-person terms that do not go with a self term inside one speech turn.
CLASH = {
    "tôi": {"ngươi", "mi", "mày"},
    "tớ": {"ngươi", "mi", "mày", "ngài", "bệ hạ", "các hạ"},
    "ta": {"bạn", "mày"},
    "tao": {"ngươi", "ngài", "cậu", "bạn", "bệ hạ", "các hạ"},
    "trẫm": {"mày", "cậu", "bạn", "ngài"},
}


def nfc(text):
    return unicodedata.normalize("NFC", text)


def plain_marks(text):
    return nfc(text).translate(WIDE)


def name_key(name):
    return re.sub(r"[\s_\-]+", " ", nfc(name)).strip().casefold()


def _alternatives(words):
    return "|".join(re.escape(word) for word in words.split())


def word_pattern(phrase, plain=False):
    """Whole-word, case-insensitive pattern; address terms skip known compounds."""
    phrase = re.sub(r"\s+", " ", nfc(phrase).strip())
    body = r"\s+".join(re.escape(part) for part in phrase.split(" "))
    before = after = ""
    if not plain:
        low = phrase.casefold()
        # Look-behind needs a fixed width, so each word gets its own assertion.
        before = "".join(rf"(?<!\b{re.escape(word)}\s)" for word in BEFORE.get(low, "").split())
        if AFTER.get(low):
            after = rf"(?!\s+(?:{_alternatives(AFTER[low])})\b)"
        if low == "bạn":  # "Ta là bạn." is a friend; "Vậy là bạn không tin ta?" is the listener.
            before += r"(?:(?<!\blà\s)|(?=bạn\s+(?:không|chẳng|chưa|đã|đang|sẽ|vừa|phải|muốn|cũng|vẫn|cần|nên)\b))"
        if low == "con":
            # "con" is mostly a classifier; accept it only where a pronoun can stand.
            after = (r"(?=\s*(?:[.,!?…:;]|$)|\s+(?:sẽ|đã|đang|vừa|mới|không|chẳng|chưa|có|là|muốn|phải|cũng|vẫn|xin|nghĩ|"
                     r"biết|thấy|hiểu|tin|nhớ|sợ|ạ|nhé|à|ơi|thì|mà|đây|và|với|bị|được|cần|nên|chỉ|đến|đi|về|ở|làm|"
                     r"mang|gọi|hỏi|nói|cảm|yêu|ghét|định|dám|hứa|lại|còn|sai|tự|nữa|theo|chứ|luôn)\b)")
    return re.compile(rf"(?<!\w){before}{body}(?!\w){after}", re.IGNORECASE)


def speakers(keys, expression):
    """Speaker of each key, taken from group 1 of the expression."""
    pattern = re.compile(expression)
    if pattern.groups < 1:
        raise ValueError("--speaker cần một nhóm bắt, ví dụ '_([a-z]+)$'")
    found = ((key, pattern.search(key)) for key in keys)
    return {key: match.group(1) for key, match in found
            if match and match.group(1) and name_key(match.group(1)) not in NOT_SPEAKERS}


_CACHE = {}


def has_term(text, phrase, plain=False):
    pattern = _CACHE.get((phrase, plain))
    if pattern is None:
        pattern = _CACHE[phrase, plain] = word_pattern(phrase, plain)
    return bool(pattern.search(text))


def spoken(text):
    """Speech without quoted parts: a quotation carries its own speaker."""
    text = QUOTED.sub(" ", BREAK.sub(" ", nfc(text)))
    # Next to "chúng ta", "của ta" means "our", not a second way to say "I".
    return re.sub(r"\bcủa ta\b", " ", text) if re.search(r"\bchúng ta\b", text, re.IGNORECASE) else text


def address_terms(text):
    text = spoken(text)
    return ({term for term in SELF_TERMS if has_term(text, term)},
            {term for term in OTHER_TERMS if has_term(text, term)})


def source_pattern(term):
    """Match a glossary term in the source, allowing plain English endings."""
    term = nfc(term.strip())
    body = r"\s+".join(re.escape(part) for part in term.split())
    if CJK.search(term):
        return re.compile(body)
    if term != term.lower():  # Names such as "May" must not match "may".
        return re.compile(rf"(?<!\w){body}(?:'s|’s|s|es)?(?!\w)")
    stem = rf"|{re.escape(term[:-1])}ing" if term.endswith("e") and " " not in term else ""
    return re.compile(rf"(?<!\w)(?:{body}(?:'s|’s|s|es|d|ed|ing)?{stem})(?!\w)", re.IGNORECASE)


def _cells(line):
    return [cell.strip() for cell in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def _values(cell):
    cell = cell.replace("`", "").replace("*", "").strip()
    return [part.strip() for part in re.split(r"\s*[/;,]\s*", cell) if part.strip() not in BLANK]


def _column(header, *names):
    for index, title in enumerate(header):
        if any(title == name or title.startswith(name + ",") for name in names):
            return index
    return None


def read_state(path):
    """Return address pairs, terms and held keys written in a STATE file."""
    text = nfc(Path(path).read_bytes().decode("utf-8-sig"))
    lines = text.splitlines()
    pairs, terms, hold = [], [], []
    for line in lines:
        if re.match(r"\s*[-*]\s*Key chưa chốt\b", line, re.IGNORECASE):
            hold += [key for key in re.findall(r"`([^`]+)`", line) if key not in BLANK]
    index = 0
    while index < len(lines) - 1:
        if not (lines[index].lstrip().startswith("|") and re.match(r"\s*\|?[\s:|\-]*-[\s:|\-]*$", lines[index + 1])):
            index += 1
            continue
        header = [cell.replace("*", "").casefold() for cell in _cells(lines[index])]
        index += 2
        rows = []
        while index < len(lines) and lines[index].lstrip().startswith("|"):
            rows.append(_cells(lines[index]))
            index += 1
        way, own, call = _column(header, "chiều"), _column(header, "tự xưng"), _column(header, "gọi")
        avoid, label = _column(header, "không dùng"), _column(header, "id")
        source, target, sense = _column(header, "nguồn"), _column(header, "bản việt"), _column(header, "nghĩa")

        def cell(row, column):
            return row[column] if column is not None and column < len(row) else ""

        merged = next((i for i, title in enumerate(header) if "tự xưng" in title and "gọi" in title), None)
        if way is not None and merged is not None:  # One "Tự xưng / gọi" column: "con / thầy".
            own = call = merged
        if way is not None and own is not None and call is not None:
            for row in rows:
                sides = ARROW.split(cell(row, way).replace("`", "").replace("*", ""))
                if len(sides) != 2 or sides[0].strip() in BLANK:
                    continue
                mine, yours = _values(cell(row, own)), _values(cell(row, call))
                if own == call:
                    mine, yours = mine[:1], mine[1:]
                for listener in _values(sides[1]) or [sides[1].strip()]:
                    pairs.append({"id": cell(row, label), "speaker": sides[0].strip(), "listener": listener,
                                  "self": mine, "address": yours, "avoid": _values(cell(row, avoid))})
        elif source is not None and target is not None:
            for row in rows:
                for term in _values(cell(row, source)):
                    if _values(cell(row, target)):
                        terms.append({"source": term, "sense": cell(row, sense),
                                      "targets": _values(cell(row, target)), "avoid": _values(cell(row, avoid))})
    return {"pairs": pairs, "terms": terms, "hold": hold}
