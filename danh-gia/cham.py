#!/usr/bin/env python3
"""So bản dịch có skill và không có skill trên đoạn thử “Gác Đá”.

Python 3.10+, chỉ dùng thư viện có sẵn. Hai lệnh:
  cham  máy chấm theo tieu_chi.json rồi so hai bên
  tron  tạo phiếu HTML xếp ngẫu nhiên A/B để người đọc chấm mà không biết bên nào
Máy chấm chỉ bắt được lỗi có dấu hiệu rõ. Câu trượt cần người xem lại, và câu
hay hơn hay dở hơn thì phải chấm bằng phiếu.
"""

import argparse
import contextlib
import html
import io
import json
from pathlib import Path
import random
import re
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "vietgame-localizer" / "scripts"))
from check_patch import main as check_patch, read_records  # noqa: E402
from flag_lines import clash, sentences  # noqa: E402
from ledger import has_term, nfc  # noqa: E402

SOURCES = (HERE / "nguon_luot_1.txt", HERE / "nguon_luot_2.txt")
SIDES = {"co": "Có skill", "khong": "Không skill"}


def read_file(path):
    report = {"inputs": {}, "issues": []}
    records = read_records(str(path), "idpipe", "patch", report)
    if report["issues"]:
        raise ValueError(f"{path}: {json.dumps(report['issues'][0], ensure_ascii=False)}")
    return records


def read_run(path):
    """One run: a file with all 60 keys, or a folder holding its PATCH*.txt files."""
    path = Path(path)
    files = sorted(path.glob("PATCH*.txt")) if path.is_dir() else [path]
    if not files:
        raise ValueError(f"{path}: không có tệp PATCH*.txt")
    lines = {}
    for file in files:
        lines.update(read_file(file))
    return {key: nfc(text) for key, text in lines.items()}


def source_lines():
    return {key: text for file in SOURCES for key, text in read_file(file).items()}


def technical(source, run):
    with tempfile.TemporaryDirectory() as folder:
        names = [Path(folder) / "nguon.txt", Path(folder) / "patch.txt"]
        for name, lines in zip(names, (source, run)):
            name.write_text("".join(f"{key}|{text}\n" for key, text in lines.items()), encoding="utf-8", newline="\n")
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = check_patch(["--source", str(names[0]), "--patch", str(names[1]), "--format", "idpipe",
                                "--tokens", "brace,printf,tags,escapes"])
    issues = json.loads(out.getvalue())["issues"]
    return code == 0, ", ".join(issue["code"] for issue in issues[:4])


def judge(rule, source, run):
    """Return (True/False/None, note); None means the text gives nothing to compare."""
    by_number = {key.split("_")[1]: key for key in source}
    kind = rule.get("loai", "mau")
    who = {key: key.rsplit("_", 1)[1] for key in source}
    skip = {by_number[number] for number in rule.get("tru", [])}
    chosen = [key for key in source if key in run and key not in skip and who[key] in rule.get("nguoi", who.values())]

    def forbidden(text):
        found = re.search(rf"(?<!\w)(?:{rule['khong']})(?!\w)", text, re.IGNORECASE) if "khong" in rule else None
        return found.group() if found else ""

    if kind == "ky_thuat":
        return technical(source, run)
    if kind == "du_cau":
        short = [key for key in chosen if sentences(run[key]) < sentences(source[key])]
        return not short, ", ".join(short[:5])
    if kind == "khong_lech_cap":
        bad = [(key, note) for key in chosen for note in clash(run[key])]
        return not bad, "; ".join(f"{key} {note}" for key, note in bad[:3])
    if kind == "khong_ban":
        bad = [key for key in chosen if has_term(run[key], "bạn")]
        return not bad, ", ".join(bad[:5])
    if kind == "moi_cau":
        bad = [f"{key} “{forbidden(run[key])}”" for key in chosen if forbidden(run[key])]
        return not bad, ", ".join(bad[:5])
    keys = [by_number[number] for number in rule["key"]]
    lost = [key for key in keys if key not in run]
    if lost:
        return False, "thiếu " + ", ".join(lost)
    if kind == "cung_tu":
        texts = {key: re.sub(rule["bo"], " ", run[key], flags=re.IGNORECASE) if "bo" in rule else run[key] for key in keys}
        used = {key: {term for term in rule["tu"] if has_term(texts[key], term)} for key in keys}
        used = {key: terms for key, terms in used.items() if terms}
        if len(used) < 2:
            return None, "bản dịch lược từ xưng hô nên không so được"
        note = "; ".join(f"{key} {'/'.join(sorted(terms))}" for key, terms in used.items())
        return bool(set.intersection(*used.values())), note
    for key in keys:
        if forbidden(run[key]):
            return False, f"{key}: {run[key]}"
        for pattern in rule.get("dat", []):
            if not re.search(pattern if pattern.endswith("$") else rf"(?<!\w)(?:{pattern})", run[key], re.IGNORECASE):
                return False, f"{key}: {run[key]}"
    return True, ""


def grade(paths):
    rules = json.loads((HERE / "tieu_chi.json").read_text(encoding="utf-8"))
    source = source_lines()
    table = {side: [(str(path), {rule["id"]: judge(rule, source, read_run(path)) for rule in rules}) for path in items]
             for side, items in paths.items() if items}
    return rules, table


def share(results, ids):
    counted = [results[rule_id][0] for rule_id in ids if results[rule_id][0] is not None]
    return sum(counted), len(counted)


def report(rules, table):
    groups = list(dict.fromkeys(rule["nhom"] for rule in rules))
    out = ["Tỉ lệ đạt".ljust(14) + "".join(SIDES[side].rjust(20) for side in table)]
    for group in groups + ["TỔNG"]:
        ids = [rule["id"] for rule in rules if group in (rule["nhom"], "TỔNG")]
        cells = []
        for runs in table.values():
            good, total = map(sum, zip(*(share(results, ids) for _, results in runs)))
            cells.append(f"{good}/{total}  {good / total:4.0%}" if total else "–")
        out.append(group.ljust(14) + "".join(cell.rjust(20) for cell in cells))
    spread = {side: [good / total for good, total in (share(results, [rule["id"] for rule in rules]) for _, results in runs)]
              for side, runs in table.items()}
    out += [""] + [f"{SIDES[side]}: từng lần chạy đạt " + ", ".join(f"{value:.0%}" for value in values) for side, values in spread.items()]
    if len(spread) == 2:
        one, two = spread["co"], spread["khong"]
        if min(len(one), len(two)) < 3:
            out.append("Mỗi bên nên có ít nhất 3 lần chạy; ít hơn thì chênh lệch có thể chỉ là ngẫu nhiên.")
        elif min(one) > max(two) or min(two) > max(one):
            out.append("Hai bên tách hẳn nhau ở mọi lần chạy.")
        else:
            out.append("Điểm các lần chạy còn chồng nhau: chưa đủ để nói bên nào hơn.")
    out += ["", "Tiêu chí trượt (máy đoán, cần người xem lại):"]
    for rule in rules:
        failed = {side: [(name, results[rule["id"]][1]) for name, results in runs if results[rule["id"]][0] is False]
                  for side, runs in table.items()}
        if any(failed.values()):
            out.append(f"  {rule['id']} {rule['mo_ta']}: " + ", ".join(
                f"{SIDES[side].lower()} trượt {len(items)}/{len(table[side])}" for side, items in failed.items()))
            out += [f"      {Path(name).name}  {note}" for items in failed.values() for name, note in items]
    return "\n".join(out)


PAGE = """<!DOCTYPE html>
<html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Phiếu chấm bản dịch</title>
<style>
:root{color-scheme:light dark;--nen:light-dark(#f6f7f9,#14171c);--the:light-dark(#fff,#1d2127);--chu:light-dark(#1c2128,#e8eaee);
--mo:light-dark(#59636e,#a0a8b3);--vien:light-dark(#d3d8df,#363d47);--nhan:light-dark(#0b6b5f,#4fd0ba)}
*{box-sizing:border-box}body{margin:0;background:var(--nen);color:var(--chu);font:17px/1.55 system-ui,"Segoe UI",sans-serif}
main{max-width:760px;margin:auto;padding:24px 16px 120px}h1{font-size:26px;margin:0 0 8px}p{margin:0 0 12px}
.cau{background:var(--the);border:1px solid var(--vien);border-radius:12px;padding:14px 16px;margin:14px 0}
h2{font-size:20px;margin:28px 0 0}.nguon{color:var(--mo);margin-bottom:10px}.giong{color:var(--mo);padding:0 17px;margin:14px 0}
label{display:flex;gap:10px;padding:9px 12px;border:1px solid var(--vien);border-radius:9px;margin-top:8px;cursor:pointer}
label:has(:checked){border-color:var(--nhan);box-shadow:inset 0 0 0 1px var(--nhan)}label:focus-within{outline:2px solid var(--nhan);outline-offset:2px}
input{accent-color:var(--nhan);flex:none}.day{position:fixed;inset:auto 0 0;background:var(--the);border-top:1px solid var(--vien);padding:12px 16px}
.day div{max-width:760px;margin:auto;display:flex;gap:14px;align-items:center;justify-content:space-between;flex-wrap:wrap}
button{font:inherit;font-weight:600;padding:9px 18px;border:0;border-radius:9px;background:var(--nhan);color:light-dark(#fff,#0c1512);cursor:pointer}
button:disabled{opacity:.45;cursor:default}
</style>
<main><h1>Phiếu chấm bản dịch</h1>
<p>Mỗi câu có hai bản dịch, xếp ngẫu nhiên. Chọn bản bạn muốn thấy trong game hơn; ngang nhau thì chọn “Như nhau”.
Đọc từ trên xuống vì các câu nối nhau. Phiếu chỉ nằm trong trang này, tải lại trang là mất.</p>
__CAU__</main>
<div class="day"><div><span id="dem" role="status"></span><button id="mo" disabled>Xem kết quả</button></div></div>
<script>
const khoa=__KHOA__,ten=__TEN__,dem=document.getElementById('dem'),mo=document.getElementById('mo');
const chon=()=>[...document.querySelectorAll('input:checked')];
function tinh(){const n=chon().length;dem.textContent=`Đã chấm ${n}/${khoa.length} câu`;mo.disabled=n<khoa.length}
document.addEventListener('change',tinh);tinh();
mo.onclick=()=>{const k={co:0,khong:0,nhau:0};
 for(const o of chon()){const ben=o.value==='0'?khoa[+o.name.slice(1)][0]:o.value==='1'?khoa[+o.name.slice(1)][1]:'nhau';k[ben]++}
 dem.textContent=`${ten.co}: ${k.co} câu hơn. ${ten.khong}: ${k.khong} câu hơn. Như nhau: ${k.nhau}.`;
 document.querySelectorAll('.cau').forEach((e,i)=>e.querySelectorAll('b').forEach((b,j)=>b.textContent=ten[khoa[i][j]]+':'));mo.hidden=true};
</script></html>
"""


def blind_sheet(paths, seed):
    """Pair run 1 with run 1, 2 with 2…; only lines that differ are worth judging."""
    draw = random.Random(seed)
    source, cards, key_list = source_lines(), [], []
    for number, (one, two) in enumerate(zip(paths["co"], paths["khong"]), 1):
        runs = {"co": read_run(one), "khong": read_run(two)}
        if len(paths["co"]) > 1:
            cards.append(f"<h2>Lần dịch {number}</h2>")
        for key, text in source.items():
            pair = {side: run.get(key, "(thiếu câu này)").strip() for side, run in runs.items()}
            line = f'{html.escape(key.rsplit("_", 1)[1])}: {html.escape(text)}'
            if pair["co"] == pair["khong"]:  # Kept as context, nothing to choose.
                cards.append(f'<p class="giong">{line}<br>{html.escape(pair["co"])}</p>')
                continue
            order = draw.sample(list(SIDES), 2)
            index = len(key_list)
            key_list.append(order)
            options = "".join(f'<label><input type="radio" name="c{index}" value="{place}"><span><b>{letter}.</b> {html.escape(pair[side])}</span></label>'
                              for place, (letter, side) in enumerate(zip("AB", order)))
            cards.append(f'<fieldset class="cau"><div class="nguon">{line}</div>{options}'
                         f'<label><input type="radio" name="c{index}" value="2"><span>Như nhau</span></label></fieldset>')
    page = PAGE.replace("__KHOA__", json.dumps(key_list)).replace("__TEN__", json.dumps(SIDES, ensure_ascii=False))
    return page.replace("__CAU__", "\n".join(cards)), len(key_list)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("lenh", choices=("cham", "tron"))
    parser.add_argument("--co", nargs="+", default=[], metavar="LẦN", help="các lần dịch có skill: tệp đủ 60 key hoặc thư mục chứa PATCH*.txt")
    parser.add_argument("--khong", nargs="+", default=[], metavar="LẦN", help="các lần dịch không có skill")
    parser.add_argument("--ra", default="phieu.html", help="tên phiếu do lệnh tron ghi ra")
    parser.add_argument("--hat-giong", type=int, help="số để xếp lại đúng thứ tự A/B cũ")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    paths = {"co": args.co, "khong": args.khong}
    try:
        if args.lenh == "cham":
            if not any(paths.values()):
                raise ValueError("cần ít nhất một lần dịch ở --co hoặc --khong")
            print(report(*grade(paths)))
            return 0
        if not args.co or len(args.co) != len(args.khong):
            raise ValueError("lệnh tron cần số lần ở --co và --khong bằng nhau")
        page, count = blind_sheet(paths, args.hat_giong)
        Path(args.ra).write_text(page, encoding="utf-8", newline="\n")
        print(f"Đã ghi {args.ra}: {count} câu khác nhau để chấm.")
        return 0
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"Chưa chấm được: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
