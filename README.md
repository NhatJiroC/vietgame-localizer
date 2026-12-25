<div align="center">

# VietGame Localizer

**Skill Việt hóa game bằng AI: theo dõi ai nói với ai, giữ xưng hô và dịch tiếp được qua nhiều lượt chat.**

*Vietnamese game localization skill for AI agents: context-aware forms of address, scoped terminology and resumable translation through PATCH + STATE.*

[![Phiên bản 9.3](https://img.shields.io/badge/phi%C3%AAn_b%E1%BA%A3n-9.3-4f7f8c)](vietgame-localizer/SKILL.md)
[![Giấy phép MIT](https://img.shields.io/badge/gi%E1%BA%A5y_ph%C3%A9p-MIT-b5853f)](LICENSE)

<img src="hinh/dau-trang.gif" width="720" alt="Câu gốc I will protect you giữ nguyên. Nói với em gái: Anh sẽ bảo vệ em. Nói với nhà vua: Thần sẽ bảo vệ bệ hạ. Nói với sư phụ: Con sẽ bảo vệ sư phụ. Nói với bạn thân: Tớ sẽ bảo vệ cậu.">

*Câu gốc không đổi. Người nghe đổi thì tiếng Việt phải đổi theo.*

<a href="#cài-đặt"><picture><source media="(prefers-color-scheme: dark)" srcset="hinh/nut-cai-dat-toi.png"><img src="hinh/nut-cai-dat-sang.png" width="100" alt="Cài đặt"></picture></a>
<a href="#bắt-đầu-dịch"><picture><source media="(prefers-color-scheme: dark)" srcset="hinh/nut-bat-dau-toi.png"><img src="hinh/nut-bat-dau-sang.png" width="140" alt="Bắt đầu dịch"></picture></a>
<a href="#kiểm-bản-dịch"><picture><source media="(prefers-color-scheme: dark)" srcset="hinh/nut-kiem-toi.png"><img src="hinh/nut-kiem-sang.png" width="152" alt="Kiểm bản dịch"></picture></a>
<a href="vi-du"><picture><source media="(prefers-color-scheme: dark)" srcset="hinh/nut-vi-du-toi.png"><img src="hinh/nut-vi-du-sang.png" width="116" alt="Xem ví dụ"></picture></a>

</div>

## Skill giúp gì?

AI hay dịch từng câu như thể chúng không liên quan tới nhau. Skill dặn nó nhớ ai đang nói với ai, từ câu trước sang câu sau.

<p align="center">
<picture><source media="(prefers-color-scheme: dark)" srcset="hinh/truoc-toi.png"><img src="hinh/truoc-sang.png" width="328" alt="Dịch rời từng câu: học trò nói Con về rồi, sư phụ. Lính gác chen vào. Học trò nói tiếp: Tôi không bỏ ông đâu."></picture>
<picture><source media="(prefers-color-scheme: dark)" srcset="hinh/sau-toi.png"><img src="hinh/sau-sang.png" width="328" alt="Nhớ ai đang nói với ai: học trò nói Con về rồi, sư phụ. Lính gác chen vào. Học trò nói tiếp: Con không bỏ sư phụ đâu."></picture>
<br>
<sub>Ví dụ minh họa, câu gốc cuối là “I'm not leaving you.”</sub>
</p>

Sáu việc skill dặn AI làm ở mỗi lượt:

<p align="center">
<picture><source media="(prefers-color-scheme: dark)" srcset="hinh/the-xung-ho-toi.png"><img src="hinh/the-xung-ho-sang.png" width="328" alt="Xưng hô: nhớ ai gọi ai thế nào, kể cả khi có người chen ngang."></picture>
<picture><source media="(prefers-color-scheme: dark)" srcset="hinh/the-mo-ho-toi.png"><img src="hinh/the-mo-ho-sang.png" width="328" alt="Câu mơ hồ: tra câu trước để biết ai làm. Chưa rõ thì không đoán."></picture>
<picture><source media="(prefers-color-scheme: dark)" srcset="hinh/the-bi-mat-toi.png"><img src="hinh/the-bi-mat-sang.png" width="328" alt="Tình tiết ẩn: biết trước bí mật để dịch đúng, nhưng không lộ sớm."></picture>
<picture><source media="(prefers-color-scheme: dark)" srcset="hinh/the-thuat-ngu-toi.png"><img src="hinh/the-thuat-ngu-sang.png" width="328" alt="Thuật ngữ: charge là xung phong, nạp hay phí, tùy theo cảnh."></picture>
<picture><source media="(prefers-color-scheme: dark)" srcset="hinh/the-ban-sua-toi.png"><img src="hinh/the-ban-sua-sang.png" width="328" alt="Câu bạn đã sửa: học từ câu bạn chốt, chỉ dùng lại khi đúng hoàn cảnh."></picture>
<picture><source media="(prefers-color-scheme: dark)" srcset="hinh/the-ma-toi.png"><img src="hinh/the-ma-sang.png" width="328" alt="Mã trong câu: giữ nguyên key, {player}, tag và ký hiệu xuống dòng."></picture>
</p>

## Dịch theo lượt, lưu như lưu game

<p align="center">
<picture><source media="(prefers-color-scheme: dark)" srcset="hinh/luot-dich-toi.png"><img src="hinh/luot-dich.png" width="720" alt="Lượt 1 dịch key 1 đến 1.000, giao PATCH và STATE r1. Lượt 2 dịch key 1.001 đến 2.000, giao PATCH và STATE r2. Lượt 3 chỉ cần gõ tiếp, AI nạp STATE r2 rồi dịch tiếp."></picture>
</p>

- **PATCH** là bản dịch của lượt đó, đúng định dạng nguồn.
- **STATE** là bản lưu: đã dịch tới đâu, ai gọi ai thế nào, câu nào còn cần làm rõ.
- Sửa lại câu đã giao thì AI ghi riêng vào **CORRECTION**, không âm thầm đổi bản cũ.
- Lượt dài được chia thành **nhóm 20–40 câu** và đếm key sau mỗi nhóm, để cuối lượt không sót hay lệch dòng.

Xem [ví dụ hai lượt dịch](vi-du): 24 câu nguồn, hai PATCH và hai STATE.

## Cài đặt

### Cách 1: Codex

Dán yêu cầu này vào Codex:

```text
Dùng $skill-installer cài skill từ repository
https://github.com/NhatJiroC/vietgame-localizer
với đường dẫn skill là vietgame-localizer.
```

<details>
<summary>Cài bằng tay</summary>

<br>

1. Bấm **Code → Download ZIP** rồi giải nén.
2. Chép cả thư mục `vietgame-localizer` nằm bên trong vào thư mục skill:

| Hệ điều hành | Thư mục skill |
|---|---|
| Windows | `%USERPROFILE%\.agents\skills\` |
| macOS, Linux | `~/.agents/skills/` |

Cài đúng thì sẽ có tệp `skills/vietgame-localizer/SKILL.md`. Chưa thấy skill thì khởi động lại Codex.
Xem thêm [tài liệu của OpenAI về skill](https://learn.chatgpt.com/docs/build-skills).

</details>

**Cập nhật bản mới:** xóa thư mục skill cũ rồi cài lại, vì bộ cài của Codex không ghi đè. Cài theo Cách 1 thì skill nằm ở `.codex/skills/vietgame-localizer` trong thư mục người dùng.

### Cách 2: Khung chat bất kỳ

Không cần cài gì, chỉ cần AI đọc được tệp đính kèm:

1. Tải [bản TXT ngắn](vietgame-localizer/assets/chat-instructions-short.txt) rồi đính kèm vào chat. Cảnh khó, nhiều nhân vật thì dùng [bản TXT đầy đủ](vietgame-localizer/assets/chat-instructions.txt).
2. Gửi kèm tệp nguồn và lời nhắc ở phần dưới, đổi dòng đầu thành `Làm theo hướng dẫn đính kèm để Việt hóa nguồn tôi gửi.`
3. Giữ lại PATCH và STATE để dịch tiếp.

Kết quả tùy vào khả năng đọc tệp và làm theo hướng dẫn của AI bạn dùng.

## Bắt đầu dịch

Đính kèm tệp nguồn có key, rồi gửi (thay phần trong ngoặc vuông):

```text
Dùng $vietgame-localizer để Việt hóa nguồn tôi gửi.
Game: [tên game và build nếu biết].
Mỗi lượt dịch 1.000 key, hoặc phần còn lại nếu ít hơn.
Giữ key, định dạng, placeholder và tag của nguồn.
Xuất PATCH và STATE để tiếp tục lượt sau.
Quy ước xưng hô/thuật ngữ đã chốt: [nếu có].
```

- **Dịch tiếp:** trong cùng chat, chỉ cần gõ `tiếp`.
- **Sang chat mới:** mang theo hướng dẫn, tệp nguồn, STATE mới nhất và các tệp mà STATE nhắc tới.
- **Số key mỗi lượt:** 1.000 chỉ là ví dụ, bạn chọn bao nhiêu cũng được.

## Kiểm bản dịch

<p align="center">
<picture><source media="(prefers-color-scheme: dark)" srcset="hinh/soat-cau-toi.gif"><img src="hinh/soat-cau-sang.gif" width="720" alt="Đèn lồng soi từng câu dịch. Theo sát ta: ổn. Ta sẽ giúp bạn: lệch xưng hô. Hắn an toàn rồi: sót một câu. Gây 3 sát thương trong khi nguồn ghi 6: sai con số."></picture>
</p>

Ba script Python đi kèm, không sửa tệp nguồn hay bản dịch của bạn:

- **Trước khi dịch**, `prepare_turn.py` cắt đúng phần nguồn của lượt, gom sẵn xưng hô, thuật ngữ và câu giống đã dịch.
- **Dịch xong**, `check_patch.py` báo lỗi kỹ thuật: thiếu key, sai thứ tự, mất placeholder, hỏng tag.
- **Khi soát lại**, `flag_lines.py` nêu câu đáng ngờ như trong hình: lệch xưng hô, sót câu, lệch dòng, sai số.

Câu đáng ngờ là câu hỏi chứ không phải lỗi, nên cần đối chiếu nguồn trước khi sửa. Thử trên 25.483 câu dịch thật của năm game mã mở, script nêu khoảng 0,8% số câu, trong đó có cả câu bị bỏ sót và sai con số thật. Cách đo nằm ở [trang đánh giá](vietgame-localizer/references/evaluation.md).

AI chạy được lệnh, như Codex, được hướng dẫn tự dùng ba script này. Bạn cũng tự chạy được, cần Python 3.10 trở lên; cách dùng nằm ở [trang hướng dẫn](vietgame-localizer/references/scripts.md).

<details>
<summary><b>Xem lệnh và kết quả mẫu</b></summary>

<br>

### Lỗi kỹ thuật

Ví dụ với nguồn dạng `ID|text`:

```text
npc_014_01|I did. For <b>you</b>, {player}.
npc_014_02|Not her. You.
```

Bản dịch lỡ đổi `{player}` thành `{Player}` và thiếu một dòng:

```text
npc_014_01|Ta đã nhờ rồi. Vì <b>con</b> đấy, {Player}.
```

Chạy trong thư mục `vietgame-localizer/`:

```bash
python -B -X utf8 scripts/check_patch.py --source NGUON.txt --patch PATCH.txt --format idpipe --tokens brace,printf,tags,escapes
```

Script chỉ ra đúng hai lỗi:

```json
"issues": [
  { "code": "missing_keys",   "kind": "mismatch", "keys": ["npc_014_02"] },
  { "code": "token_mismatch", "kind": "mismatch", "key": "npc_014_01", "family": "brace" }
]
```

`NGUON.txt` là đúng phần nguồn của lượt đó, không phải cả game. Script hỗ trợ `idpipe` và `jsonl`.

### Câu đáng ngờ

Thử làm hỏng hai câu trong [ví dụ](vi-du) rồi chạy cùng STATE của nó:

```bash
python -B -X utf8 scripts/flag_lines.py --source NGUON.txt --patch PATCH.txt --format idpipe --state STATE.md --speaker "_([a-z]+)$"
```

```text
[xưng hô] 1
  ch1_013_mira: có “ông” thuộc cột Không dùng (Mira → Orsen: con–thầy)
      nguồn  I'm not leaving you.
      Việt   Con không bỏ ông đâu.

[có thể bỏ sót câu] 1
  ch1_015_orsen: nguồn 2 câu, bản Việt 1 câu
      nguồn  We heard you. We did not agree.
      Việt   Chúng tôi nghe rồi.
```

</details>

## Giới hạn

- Skill là bộ hướng dẫn và công cụ hỗ trợ, chạy trên AI bạn đang dùng. Nó không tự lấy text ra khỏi game hay cài bản dịch vào game.
- Script chỉ thấy lỗi có dấu hiệu rõ, không biết câu dịch đúng nghĩa hay hợp cảnh chưa. Bản dịch vẫn cần người đọc lại và thử trong game.
- Chưa có số đo độc lập cho biết skill giúp bản dịch tốt hơn bao nhiêu. Bạn có thể tự đo bằng [bộ đo đi kèm](danh-gia), cùng một AI, có và không có skill.

## Tìm hiểu thêm

**Cách skill dịch**

- [Luật lõi](vietgame-localizer/references/core-rules.md): một trang, 12 điều AI phải nhớ ở mỗi lượt
- [Quy trình dịch](vietgame-localizer/references/chat-workflow.md): từ khôi phục STATE tới giao bản dịch
- [Phân xử nghĩa và câu Việt](vietgame-localizer/references/language-review.md): xưng hô, câu mơ hồ, giọng nhân vật
- [Ngữ cảnh và trạng thái](vietgame-localizer/references/context-and-state.md): nối lượt, nguồn thay đổi, sổ lớn
- [Học từ bản sửa](vietgame-localizer/references/learning-from-edits.md): dùng lại câu bạn đã chốt

**Kiểm và đo**

- [Script](vietgame-localizer/references/scripts.md): cách chạy và đọc kết quả
- [Kiểm kỹ thuật](vietgame-localizer/references/technical-checks.md): placeholder, tag, escape, ICU
- [Đánh giá](vietgame-localizer/references/evaluation.md): số đo của script, cách kiểm khi sửa skill
- [Bộ đo](danh-gia): so cùng một AI khi có và không có skill
- [Căn cứ thiết kế](vietgame-localizer/references/research.md): nghiên cứu và dự án mã mở đã tham khảo

<details>
<summary>Dành cho người muốn sửa skill</summary>

<br>

```text
vietgame-localizer/
├── SKILL.md       điểm vào
├── agents/        cấu hình hiển thị
├── assets/        hai bản TXT, mẫu STATE, lời nhắc tiếp lượt
├── references/    luật lõi và tài liệu quy trình
├── scripts/       chuẩn bị lượt, kiểm bản dịch, sinh bản TXT
└── tests/         kiểm thử cho script
```

Chạy trong `vietgame-localizer/` trước khi gửi thay đổi:

```bash
python -B -X utf8 scripts/build_chat_prompt.py --check
python -B -X utf8 -m unittest discover -s tests -p "test_*.py"
```

Sửa tài liệu nguồn thì chạy lại `scripts/build_chat_prompt.py` để sinh hai bản TXT mới, đừng sửa tay bản TXT.
Tên cũ của skill là `game-viethoa-patch-translator`.

</details>

## Góp ý

Gặp câu dịch sai? [Mở Issue](https://github.com/NhatJiroC/vietgame-localizer/issues) kèm câu nguồn, ngữ cảnh, bản dịch, cách sửa bạn đề xuất và phiên bản skill, AI đang dùng.
Thấy hữu ích thì cho repo một Star và chia sẻ cho người đang Việt hóa game nhé.

Phát hành theo [giấy phép MIT](LICENSE).
