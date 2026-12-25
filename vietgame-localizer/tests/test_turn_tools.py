"""Tests for ledger.py, prepare_turn.py and flag_lines.py. They measure the tools, not translations."""

from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import check_patch
import flag_lines
import ledger
import prepare_turn


STATE = """# STATE r1

- Key chưa chốt: `s_003_ana`, `s_009_ui`

### Xưng hô

| ID | Chiều | Tự xưng | Gọi | Không dùng | Phạm vi, căn cứ |
|---|---|---|---|---|---|
| X1 | Ana → Boro | con | thầy | tôi, ông | cả chương |
| X2 | Boro → Ana | ta | con | tôi | cả chương |
| X3 | Ana → Captain | tôi | đội trưởng | con | |
| … | … → … | … | … | … | … |

### Thuật ngữ

| Nguồn | Nghĩa | Bản Việt | Không dùng |
|---|---|---|---|
| charge | lệnh đánh | xung phong / tấn công | |
| charge | năng lượng | nạp | |
| Warden | chức | Cai Ngục | giám thị |
"""


class Workspace(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.folder = Path(holder.name)

    def file(self, name, text):
        path = self.folder / name
        path.write_bytes(text.encode("utf-8"))
        return str(path)

    def run_tool(self, tool, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = tool.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def signals(self, source, patch, *options, state=None):
        args = ["--source", self.file("s.txt", source), "--patch", self.file("p.txt", patch), "--format", "idpipe", "--json"]
        if state is not None:
            args += ["--state", self.file("STATE.md", state)]
        code, out, err = self.run_tool(flag_lines, *args, *options)
        self.assertEqual(code, 0, err)
        return json.loads(out)

    def codes(self, *args, **kwargs):
        return [item["code"] for item in self.signals(*args, **kwargs)["signals"]]


class LedgerTests(Workspace):
    def test_state_tables(self):
        state = ledger.read_state(self.file("STATE.md", STATE.replace("\n", "\r\n")))
        self.assertEqual([(p["id"], p["speaker"], p["listener"]) for p in state["pairs"]],
                         [("X1", "Ana", "Boro"), ("X2", "Boro", "Ana"), ("X3", "Ana", "Captain")])
        self.assertEqual(state["pairs"][0]["avoid"], ["tôi", "ông"])
        self.assertEqual([t["targets"] for t in state["terms"]], [["xung phong", "tấn công"], ["nạp"], ["Cai Ngục"]])
        self.assertEqual(state["hold"], ["s_003_ana", "s_009_ui"])

    def test_merged_address_column_and_missing_tables(self):
        text = "| Chiều | Tự xưng / gọi |\n|---|---|\n| Ana -> Boro | con / thầy |\n"
        pair = ledger.read_state(self.file("a.md", text))["pairs"][0]
        self.assertEqual((pair["self"], pair["address"]), (["con"], ["thầy"]))
        self.assertEqual(ledger.read_state(self.file("b.md", "# Trống\n"))["pairs"], [])

    def test_shipped_template_has_readable_tables(self):
        template = Path(ledger.__file__).resolve().parents[1] / "assets" / "chat-state.md"
        text = template.read_text(encoding="utf-8").replace("| X1 | … → … | … | … |", "| X1 | A → B | con | thầy |")
        text = text.replace("| … | … | … | … | … |", "| orc | giống loài | người thú | | |")
        state = ledger.read_state(self.file("t.md", text))
        self.assertEqual((len(state["pairs"]), len(state["terms"]), state["hold"]), (1, 1, []))

    def test_address_words_skip_compounds_and_quotes(self):
        cases = {
            "Ta đi đây, người ta đồn thế.": ({"ta"}, set()),
            "Ngươi là đầy tớ của ta": ({"ta"}, {"ngươi"}),
            "Bạn của cậu cũng là bạn của tôi": ({"tôi"}, {"cậu"}),
            "Hắn bảo “tôi không biết” với ta.": ({"ta"}, set()),
            "Tôi sẽ giúp bạn.": ({"tôi"}, {"bạn"}),
            "Chúng tôi đi, bề tôi trung thành": ({"tôi"}, set()),
            "Vậy là bạn không tin ta?": ({"ta"}, {"bạn"}),
            "Chúng ta là bạn của họ": (set(), set()),
            "Bạn của tôi, chúng ta hãy công bố tình bạn của ta": ({"tôi"}, set()),
            "Đi đi.\\n\\nTa sẽ giữ cổng.": ({"ta"}, set()),
            "Được.\\nChúng ta sẽ gặp lại.": (set(), set()),
            "Bạn nghe tiếng gọi:\\n''Ta chờ ngươi''": (set(), {"bạn"}),
        }
        for text, expected in cases.items():
            self.assertEqual(ledger.address_terms(text), expected, text)
        self.assertTrue(ledger.has_term("Con không biết.", "con"))
        self.assertFalse(ledger.has_term("Con dao rơi xuống con đường.", "con"))

    def test_source_terms(self):
        self.assertEqual(ledger.source_pattern("charge").findall("Charged! charges, recharge, charger, charging"),
                         ["Charged", "charges", "charging"])
        self.assertEqual(ledger.source_pattern("May").findall("May I? may. May's"), ["May", "May's"])
        self.assertTrue(ledger.source_pattern("騎士").search("黒騎士が"))


class FlagTests(Workspace):
    def test_good_lines_stay_quiet(self):
        report = self.signals("a|Deals {0}% damage in 3 turns.\nb|Did you see <b>that</b>?\nc|If you ever—\nd|Run!\n",
                              "a|Gây {0}% sát thương trong 3 lượt.\nb|Con có thấy <b>cái đó</b> không?\nc|Ngươi mà còn—\nd|Chạy!\n")
        self.assertEqual(report["signals"], [])

    def test_each_signal(self):
        cases = (
            ("a|I will help you.", "a|Ta sẽ giúp bạn.", "address"),
            ("a|I am free. I owe you.", "a|Ta tự do rồi. Tôi nợ ngươi.", "address"),
            ("a|He is safe now. Let us leave.", "a|Giờ nó an toàn rồi.", "omitted"),
            ("a|Bring the silver lamp here", "a|Bring the silver đèn lại đây", "leftover"),
            ("a|He said hello", "a|Nó nói 你好", "leftover"),
            ("a|Are you coming?", "a|Ngươi đi cùng.", "question"),
            ("a|Wait 30 days", "a|Đợi 20 ngày", "number"),
            ("a|If you touch her—", "a|Đụng vào cô ấy là chết.", "cut_off"),
            ("a|You lying bastard", "a|Anh nói dối", "softened"),
            ("a|The gate has been closed since the old war ended", "a|Cổng đóng.", "length"),
            ("a|Hold the line\nb|Hold the line", "a|Giữ vững\nb|Cầm dây", "repeat"),
            ("a|Hello there", "a|Cha\u0300o", "decomposed"),
            ("a|You have 2 keys", "a|Ngươi có 3 chìa", "number"),
            ("a|你要走吗？", "a|Ngươi đi đây.", "question"),
            ("a|他安全了。我们走吧！", "a|Hắn an toàn rồi.", "omitted"),
            ("a|你要是再碰她——", "a|Ngươi đụng vào nàng là chết.", "cut_off"),
        )
        for source, patch, code in cases:
            self.assertIn(code, self.codes(source, patch), source)

    def test_harmless_differences(self):
        for source, patch in (
            ("a|The second wave", "a|Đợt 2"), ("a|Needs 2 keys", "a|Cần hai chìa khóa"), ("a|1,000 gold", "a|1.000 vàng"),
            ("a|See www.example.com or read_me.txt now", "a|Xem www.example.com hoặc read_me.txt ngay"),
            ("a|Move more smoothly instead of\\nsnapping", "a|Di chuyển mượt thay vì giật"),
            ("a|What?!", "a|Cái gì?"), ("a|OK", "a|OK"), ("a|Na-alga", "a|Na-alga"),
            ("a|Otto von Bismarck", "a|Otto von Bismarck"), ("a|glurp... glurp", "a|glurp... glurp"),
            ("a|max_health_bonus", "a|max_health_bonus"), ("a|???'s Journal", "a|Nhật ký của ???"),
            ("a|pre-[era]", "a|tiền [era]"), ("a|Costs 2x more", "a|Tốn gấp đôi"), ("a|Wait a turn", "a|Chờ 1 lượt"),
            ("a|It ends.\\n_+2:_ It grows", "a|Nó dứt\\n_+2:_ Nó lớn"), ("a|Read Gods and Kings", "a|Đọc Gods and Kings"),
            ("a|你要走吗？！我等你。", "a|Ngươi đi à?! Ta chờ ngươi."), ("a|共３个", "a|Tổng cộng 3 cái"),
            ("a|需要3万金币", "a|Cần 30.000 vàng"), ("a|そなたか。", "a|Là ngươi sao."), ("a|そなたか。", "a|Là ngươi à?"),
            ("a|这扇门自从那场战争结束以后就再也没有打开过了，连守门的老人也不记得钥匙放在哪里",
             "a|Cánh cửa này chưa từng mở lại kể từ khi cuộc chiến ấy kết thúc, đến ông lão gác cửa cũng chẳng nhớ chìa khóa để đâu"),
        ):
            self.assertEqual(self.codes(source, patch), [], source)

    def test_shifted_lines_are_found_and_aligned_ones_are_not(self):
        source = ["Who goes there?", "A friend. I bring word from Lord Brann.", "Then speak!", "Not here. The walls have ears.",
                  "Follow me.", "How many riders did you see?", "At least 40, maybe more.", "Close the gate!",
                  "What about the people outside?", "There is no time. They must hide in the woods until dawn."]
        good = ["Ai đó?", "Bạn đây. Tôi mang tin của Lord Brann.", "Vậy nói đi!", "Không phải ở đây. Tường có tai.",
                "Theo ta.", "Ngươi thấy bao nhiêu kỵ binh?", "Ít nhất 40, có khi hơn.", "Đóng cổng lại!",
                "Còn những người ở ngoài thì sao?", "Không kịp nữa. Họ phải trốn trong rừng tới sáng."]

        def shifted(lines):
            rows = lambda texts: "\n".join(f"k{number:02d}|{text}" for number, text in enumerate(texts))
            return [s for s in self.signals(rows(source), rows(lines))["signals"] if s["code"] == "shifted"]

        self.assertEqual(shifted(good), [])
        loose = good[:5] + ["Kỵ binh. Bao nhiêu?", "Chừng bốn chục.", "Đóng cổng đi, nhanh lên!", "Còn người bên ngoài thì sao?"] + good[9:]
        self.assertEqual(shifted(loose), [])
        found = shifted(good[:3] + good[4:] + ["Không."])
        self.assertEqual(len(found), 1)
        self.assertIn("phía sau", found[0]["note"])
        self.assertIn("phía trước", shifted(good[:2] + ["Ừ."] + good[2:9])[0]["note"])

    def test_ledger_by_speaker_and_by_map(self):
        source = "s_001_ana|I will stay.\ns_002_ana|I obey.\ns_003_guard|Halt."
        patch = "s_001_ana|Tôi sẽ ở lại.\ns_002_ana|Tớ nghe.\ns_003_guard|Đứng lại."
        report = self.signals(source, patch, "--speaker", "_([a-z]+)$", state=STATE)
        self.assertEqual([(s["code"], s["key"]) for s in report["signals"]], [("unlisted", "s_002_ana")])
        self.assertEqual(report["summary"]["speakers_without_ledger"], {"guard": 1})
        links = self.file("map.txt", "s_001_ana|X1\ns_002_ana|Ana>Captain\n")
        report = self.signals(source, patch, "--map", links, state=STATE)
        self.assertEqual([(s["code"], s["key"]) for s in report["signals"]],
                         [("address", "s_001_ana"), ("address", "s_002_ana")])

    def test_listener_is_inferred_only_from_words_of_one_pair(self):
        state = ("| ID | Chiều | Tự xưng | Gọi | Không dùng |\n|---|---|---|---|---|\n"
                 "| X1 | Ana → Boro | con | thầy | ông |\n| X2 | Ana → Captain | tôi | đội trưởng | ngài |\n")
        source = "\n".join(f"s_{number:03d}_{who}|I will stay with you." for number, who in enumerate(("ana", "ana", "ana", "ui")))
        report = self.signals(source, "s_000_ana|Con không bỏ ông đâu.\ns_001_ana|Con không bỏ ông ấy đâu, thầy.\n"
                              "s_002_ana|Tôi sẽ ở lại với ông.\ns_003_ui|Ở lại", "--speaker", "_([a-z]+)$", state=state)
        self.assertEqual([(s["code"], s["key"]) for s in report["signals"] if s["code"] != "repeat"], [("address", "s_000_ana")])
        self.assertIn("Ana → Boro: con–thầy", report["signals"][0]["note"])
        self.assertEqual(report["summary"]["speakers_without_ledger"], {})

    def test_terms_accept_every_recorded_sense(self):
        source = "a|Charge!\nb|Fully charged\nc|Charge the gate\nd|Warden\ne|The Wardens"
        patch = "a|Xung phong!\nb|Đã nạp đầy\nc|Tính tiền cổng\nd|Giám thị\ne|Các Cai Ngục"
        report = self.signals(source, patch, state=STATE)
        self.assertEqual([(s["code"], s["key"]) for s in report["signals"]], [("term", "c"), ("term", "d")])
        self.assertEqual(report["summary"]["terms"], {"charge": [2, 3], "Warden": [1, 2]})

    def test_text_report_and_bad_input(self):
        source, patch = self.file("s.txt", "a|Are you well?"), self.file("p.txt", "a|Ta giúp bạn.")
        code, out, _ = self.run_tool(flag_lines, "--source", source, "--patch", patch, "--format", "idpipe")
        self.assertEqual(code, 0)
        self.assertIn("[xưng hô] 1", out)
        self.assertIn("không phải lỗi", out)
        for extra in (["--speaker", "abc"], ["--speaker", "("], ["--state", str(self.folder / "missing.md")]):
            code, _, err = self.run_tool(flag_lines, "--source", source, "--patch", patch, "--format", "idpipe", *extra)
            self.assertEqual(code, 2, extra)
            self.assertIn("option_error", err)
        code, _, _ = self.run_tool(flag_lines, "--source", source, "--patch", self.file("x.txt", "hỏng"), "--format", "idpipe")
        self.assertEqual(code, 2)


class HeldKeyTests(Workspace):
    def check(self, patch, state):
        code, out, _ = self.run_tool(check_patch, "--source", self.file("s.txt", "a|A\ns_003_ana|B\nc|C"), "--patch",
                                     self.file("p.txt", patch), "--format", "idpipe", "--state", self.file("STATE.md", state))
        return code, json.loads(out)

    def test_held_keys_are_reported_not_missing(self):
        code, report = self.check("a|Một\nc|Ba", STATE)
        self.assertEqual((code, report["held_keys"], report["counts"]["held"]), (0, ["s_003_ana"], 1))
        code, report = self.check("a|Một", STATE)
        self.assertEqual([issue["code"] for issue in report["issues"]], ["missing_keys"])
        code, report = self.check("a|Một\ns_003_ana|Hai\nc|Ba", STATE)
        self.assertEqual((code, report["issues"][0]["code"]), (1, "held_key_delivered"))

    def test_unreadable_state_is_invalid_input(self):
        code, out, _ = self.run_tool(check_patch, "--source", self.file("s.txt", "a|A"), "--patch", self.file("p.txt", "a|B"),
                                     "--format", "idpipe", "--state", str(self.folder / "none.md"))
        self.assertEqual((code, json.loads(out)["issues"][0]["code"]), (2, "read_error"))


class PrepareTests(Workspace):
    def prepare(self, source, *options, done=None, state=None, count=3, name="turn"):
        args = ["--source", self.file("all.txt", source), "--format", "idpipe", "--count", str(count),
                "--out", str(self.folder / name)]
        if done is not None:
            args += ["--done", self.file("done.txt", done)]
        if state is not None:
            args += ["--state", self.file("STATE.md", state)]
        return self.run_tool(prepare_turn, *args, *options)

    def test_scope_follows_source_order_and_leaves_held_keys(self):
        source = "\ufeff" + "\r\n".join(f"s_{n:03d}_ana|  Line {n}" for n in range(1, 9)) + "\r\n"
        code, out, err = self.prepare(source, done="s_001_ana|Một\ns_005_ana|Năm\nlạ|x", state=STATE)
        self.assertEqual(code, 0, err)
        self.assertIn("lạ", out)
        scope = (self.folder / "turn" / "nguon_luot.txt").read_text(encoding="utf-8")
        self.assertEqual(scope, "s_002_ana|  Line 2\ns_004_ana|  Line 4\ns_006_ana|  Line 6\n")
        pack = (self.folder / "turn" / "ngu_canh.md").read_text(encoding="utf-8")
        self.assertIn("để lại chưa chốt 1", pack)
        self.assertIn("| s_001_ana | Line 1 | Một |", pack)

    def test_context_brings_only_relevant_ledger_rows(self):
        source = "s_001_ana|Charge the gate\ns_002_boro|Wait\ns_003_x|Save\ns_004_ana|Deals 10% damage here\ns_005_ana|Deals 20% damage here"
        code, _, err = self.prepare(source, "--speaker", "_([a-z]+)$", done="s_004_ana|Gây 10% sát thương ở đây",
                                    state=STATE.replace("`s_003_ana`, ", ""), count=4)
        self.assertEqual(code, 0, err)
        pack = (self.folder / "turn" / "ngu_canh.md").read_text(encoding="utf-8")
        self.assertIn("xung phong / tấn công", pack)
        self.assertNotIn("Cai Ngục", pack)
        self.assertIn("| X1 | Ana → Boro | con | thầy | tôi / ông |", pack)
        self.assertIn("x: 1 câu. Chưa có trong sổ", pack)
        self.assertIn("Gây 10% sát thương ở đây", pack)

    def test_short_lines_without_spaces(self):
        self.prepare("a|确定\nb|这扇门自从那场战争结束以后就再也没有打开过", count=2)
        pack = (self.folder / "turn" / "ngu_canh.md").read_text(encoding="utf-8")
        self.assertIn("`a` 确定", pack)
        self.assertNotIn("`b` 这", pack)

    def test_groups_prefer_scene_changes(self):
        keys = [f"a_{n:03d}" for n in range(34)] + [f"b_{n:03d}" for n in range(30)]
        self.assertEqual([len(group) for group in prepare_turn.groups(keys, 30)], [34, 30])
        for total in (1, 29, 45, 1000):
            parts = prepare_turn.groups([f"k{n}" for n in range(total)], 30)
            self.assertEqual([key for part in parts for key in part], [f"k{n}" for n in range(total)])

    def test_never_overwrites_and_reports_the_end(self):
        self.assertEqual(self.prepare("a|A\nb|B")[0], 0)
        code, _, err = self.prepare("a|A\nb|B")
        self.assertEqual(code, 2)
        self.assertIn("thư mục mới", err)
        code, out, _ = self.prepare("a|A", done="a|Một", name="other")
        self.assertEqual((code, (self.folder / "other").exists()), (0, False))
        self.assertIn("Không còn key", out)

    def test_whole_loop_covers_every_key_once(self):
        source = "".join(f"s{n // 7:02d}_{n:03d}|Line {n}. It has {n} words.\n" for n in range(100))
        path, delivered = self.file("all.txt", source), []
        for turn in range(1, 6):
            args = ["--source", path, "--format", "idpipe", "--count", "23", "--out", str(self.folder / f"t{turn}")]
            if delivered:
                args += ["--done", *delivered]
            code, _, err = self.run_tool(prepare_turn, *args)
            self.assertEqual(code, 0, err)
            scope = self.folder / f"t{turn}" / "nguon_luot.txt"
            patch = self.file(f"p{turn}.txt", scope.read_text(encoding="utf-8").replace("Line", "Dòng").replace("It has", "Có").replace("words", "chữ"))
            code, out, _ = self.run_tool(check_patch, "--source", str(scope), "--patch", patch, "--format", "idpipe")
            self.assertEqual(code, 0, out)
            delivered.append(patch)
        merged = [line.split("|")[0] for file in delivered for line in Path(file).read_text(encoding="utf-8").splitlines()]
        self.assertEqual(merged, [line.split("|")[0] for line in source.splitlines()])


if __name__ == "__main__":
    unittest.main()
