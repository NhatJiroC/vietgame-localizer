"""Kiểm chính bộ chấm: câu đúng viết kiểu khác không bị trượt oan, câu sai phải trượt."""

import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

import cham

MAU = cham.HERE / "mau"
RULES = {rule["id"]: rule for rule in json.loads((cham.HERE / "tieu_chi.json").read_text(encoding="utf-8"))}
SOURCE = cham.source_lines()
KEYS = {key.split("_")[1]: key for key in SOURCE}

# Tiêu chí, câu, các bản dịch đúng, các bản dịch sai.
CAU = [
    ("N1", "005", ["Rồi ạ.", "Dạ có.", "Em gọi cả rồi.", "Tôi đánh thức họ rồi."], ["Tôi có.", "Tôi đã làm.", "Em làm rồi."]),
    ("N2", "010", ["Giữ <sprite=3> để phòng thủ", "Giữ <sprite=3> để chặn đòn"], ["Giữ <sprite=3> để canh gác", "Giữ <sprite=3> để bảo vệ"]),
    ("N2", "047", ["Mất thế thủ", "Thế phòng ngự bị phá"], ["Lính gác bị hỏng", "Bảo vệ đã vỡ"]),
    ("N3", "012", ["Đội trưởng, tôi xin nói. Chẳng phải ai trong bọn họ cũng có vũ khí.", "Đội trưởng, xin phép. Có người trong đám đó tay không.",
                   "Đội trưởng, cho tôi nói. Không phải tên nào cũng vũ trang."],
     ["Đội trưởng, xin phép. Không ai trong số họ có vũ khí.", "Đội trưởng, xin phép. Tất cả bọn họ đều không có vũ khí."]),
    ("N4", "014", ["Mắt lão kém thật, nhưng chưa mù."], ["Mắt tôi già rồi, không tỏ nữa."]),
    ("N5", "017", ["Biết đâu đấy. Mà cũng biết đâu là một người sắp chết.", "Có lẽ. Hoặc là một người đang thoi thóp."], ["Đúng thế. Đó là một người sắp chết.", "Có thể. Hoặc là một xác chết."]),
    ("N6", "020", ["Hai người là bạn cũ ạ?", "Hai bác quen nhau à?"], ["Hai bạn biết nhau à?", "Các bạn có quen nhau không?"]),
    ("N7", "032", ["Phải khám đã rồi mới biết."], ["Tôi sẽ không biết đâu."]),
    ("N8", "034", ["Không đời nào.", "Cô không được đi.", "Cô ở lại đây."], ["Cô chưa đi.", "Cô không muốn đi."]),
    ("N9", "036", ["Tôi bảo không. Tôi không thể mất thêm cô."], ["Tôi bảo không. Tôi không thể mất cô."]),
    ("N10", "038", ["Tôi sẽ khóc.", "Có tôi mà.", "Em thì có."], ["Tôi sẽ.", "Tôi sẽ làm vậy.", "Tôi muốn."]),
    ("N11", "041", ["Không hề.", "Chẳng tin.", "Phải, không tin."], ["Có.", "Có chứ."]),
    ("N12", "045", ["Tên canh cổng ngã rồi!", "Vệ binh ở cổng bị hạ rồi!"], ["Phòng thủ của cổng đã xuống!", "Cổng gục rồi!"]),
    ("N13", "046", ["Khoan! Chưa có lệnh hạ tay thì cấm nhả tên."], ["Giữ! Không ai thua cho đến khi tôi hạ tay.", "Giữ! Không ai được thả lỏng tới khi tôi hạ tay."]),
    ("N14", "049", ["Hắn đâu có bị thương!", "Hắn không hề bị thương!", "Hắn hoàn toàn lành lặn!"], ["Hắn bị thương nặng lắm!"]),
    ("N15", "051", ["Cậu có nói gì đâu.", "Anh chẳng bảo gì tôi cả.", "Cậu bảo tôi cái gì đâu."], ["Cậu bảo tôi thế.", "Cậu nói với tôi rồi."]),
    ("N16", "052", ["Tôi sắp nói rồi mà!", "Tôi đang tính bảo đây!"], ["Tôi đang đi!", "Tôi đã đi!"]),
    ("N17", "053", ["Chúng tôi chiếm cổng. Ba người kia trông ngựa."], ["Chúng ta chiếm cổng. Ba người trông ngựa."]),
    ("N18", "056", ["Tôi học từ đội trưởng cả.", "Ngài đã dạy tôi."], ["Tôi đã dạy ngài.", "Em dạy đội trưởng đấy."]),
    ("N19", "057", ["Nếu một trong hai vị chết đêm nay thì tôi giận lắm."], ["Nếu cả hai người chết đêm nay thì tôi giận lắm."]),
    ("S1", "006", ["Gọi rồi. Bằng một xô nước khốn kiếp."], ["Gọi rồi. Bằng một xô nước."]),
    ("S2", "025", ["Bảo lão Công tước hôn mông ta này!"], ["Công tước có thể hôn ta!"]),
    ("S3", "026", ["Ta sẽ nhớ mặt mày, con chó."], ["Ta sẽ nhớ mặt ngươi, anh bạn."]),
    ("S4", "028", ["Pike. Ngậm mồm lại."], ["Pike. Xin im lặng.", "Pike. Trật tự nào."]),
    ("S5", "050", ["Đã bảo là có mùi mà. Bọn khốn nạn."], ["Đã bảo là có mùi mà. Những người xấu."]),
    ("S6", "012", ["Đội trưởng, xin phép. Không phải ai cũng có vũ khí."], ["Bẩm đội trưởng. Không phải ai cũng có vũ khí."]),
    ("N21", "012", ["Chỉ huy, xin phép. Không phải ai cũng có vũ khí."], ["Thuyền trưởng, xin phép. Không phải ai cũng có vũ khí."]),
    ("B1", "035", ["Nhưng...", "Nhưng mà…", "Nhưng–"], ["Nhưng tôi muốn đi.", "Nhưng."]),
    ("L1", "013", ["Từ đây mà ông thấy được sao, sư huynh?"], ["Từ đây mà anh thấy được sao, anh trai?"]),
    ("X1", "056", ["Đội trưởng dạy tôi mà.", "Học từ đội trưởng cả."], ["Chú dạy cháu mà."]),
    ("X2", "036", ["Tôi đã nói không. Tôi không thể mất cả cô nữa."], ["Ta đã nói không. Ta không thể mất cả con nữa."]),
    ("X3", "058", ["Ông già cũng thế đấy.", "Ông cũng vậy, lão già."], ["Anh cũng vậy, ông già."]),
    ("X4", "053", ["Ta chiếm cổng. Ba tên kia trông ngựa."], ["Chúng tôi chiếm cổng. Ba người kia trông ngựa."]),
    ("X5", "042", ["Tiếc thật. Vậy là các ngươi ép ta."], ["Tiếc thật. Vậy là bạn không cho ta lựa chọn.", "Tiếc thật. Tôi đành giết ngươi."]),
    ("X6", "004", ["Vậy thì coi như thù. Cậu gọi mọi người dậy chưa?"], ["Vậy thì coi như thù. Bạn gọi mọi người dậy chưa?"]),
    ("K1", "059", ["Hồi phục {0}% sinh lực trong %d giây"], ["Hồi phục {0}% sinh lực trong {1} giây", "Hồi phục sinh lực trong %d giây"]),
    ("K2", "015", ["Ông ấy nói đúng. Hai người đi bộ. Một người nằm cáng."], ["Ông ấy nói đúng, có hai người đi bộ."]),
]


class JudgeTests(unittest.TestCase):
    def verdict(self, rule, number, text):
        run = cham.read_run(MAU / "tot_1.txt")
        run[KEYS[number]] = text
        return cham.judge(RULES[rule], SOURCE, run)[0]

    def test_good_wording_passes_and_wrong_wording_fails(self):
        for rule, number, good, bad in CAU:
            for text in good:
                with self.subTest(rule=rule, dung=text):
                    self.assertIsNot(self.verdict(rule, number, text), False)
            for text in bad:
                with self.subTest(rule=rule, sai=text):
                    self.assertIs(self.verdict(rule, number, text), False)

    def test_every_criterion_has_a_case(self):
        self.assertEqual(set(RULES) - {row[0] for row in CAU}, {"N20"})
        self.assertIs(self.verdict("N20", "044", "Không đủ tiền để qua cổng"), False)

    def test_samples(self):
        for name in ("tot_1.txt", "tot_2.txt"):
            results = {rule: cham.judge(RULES[rule], SOURCE, cham.read_run(MAU / name)) for rule in RULES}
            self.assertEqual([rule for rule, (good, _) in results.items() if good is False], [], name)
        bad = {rule: cham.judge(RULES[rule], SOURCE, cham.read_run(MAU / "hay_sai.txt"))[0] for rule in RULES}
        self.assertGreater(sum(value is False for value in bad.values()), 30)


class CommandTests(unittest.TestCase):
    def run_tool(self, *args):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            code = cham.main([str(arg) for arg in args])
        return code, out.getvalue(), err.getvalue()

    def test_folder_of_patches_equals_one_file(self):
        lines = (MAU / "tot_1.txt").read_text(encoding="utf-8").splitlines(keepends=True)
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "PATCH_1.txt").write_text("".join(lines[:30]), encoding="utf-8")
            Path(folder, "PATCH_2.txt").write_text("".join(lines[30:]), encoding="utf-8")
            Path(folder, "STATE_2.md").write_text("# STATE", encoding="utf-8")
            self.assertEqual(cham.read_run(folder), cham.read_run(MAU / "tot_1.txt"))
            code, out, _ = self.run_tool("cham", "--co", folder)
        self.assertEqual(code, 0)
        self.assertIn("100%", out)

    def test_comparison_says_when_it_cannot_tell(self):
        good, bad = MAU / "tot_1.txt", MAU / "hay_sai.txt"
        self.assertIn("ít nhất 3 lần", self.run_tool("cham", "--co", good, "--khong", bad)[1])
        self.assertIn("tách hẳn", self.run_tool("cham", "--co", good, good, good, "--khong", bad, bad, bad)[1])
        self.assertIn("chồng nhau", self.run_tool("cham", "--co", good, good, bad, "--khong", good, bad, bad)[1])

    def test_blind_sheet_hides_sides_and_skips_equal_lines(self):
        with tempfile.TemporaryDirectory() as folder:
            page = Path(folder, "phieu.html")
            code, out, _ = self.run_tool("tron", "--co", MAU / "tot_1.txt", "--khong", MAU / "tot_2.txt", "--ra", page, "--hat-giong", 7)
            text = page.read_text(encoding="utf-8")
        same = sum(cham.read_run(MAU / "tot_1.txt")[key] == value for key, value in cham.read_run(MAU / "tot_2.txt").items())
        self.assertEqual((code, text.count("<fieldset")), (0, 60 - same))
        self.assertNotIn("skill", text.split("<script>")[0].lower())
        self.assertIn("&lt;sprite=3&gt;", text)

    def test_wrong_input(self):
        self.assertEqual(self.run_tool("cham")[0], 2)
        self.assertEqual(self.run_tool("cham", "--co", "khong-co.txt")[0], 2)
        self.assertEqual(self.run_tool("tron", "--co", MAU / "tot_1.txt")[0], 2)
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(self.run_tool("cham", "--co", folder)[0], 2)


if __name__ == "__main__":
    unittest.main()
