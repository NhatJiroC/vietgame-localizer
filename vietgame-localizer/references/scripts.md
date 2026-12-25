# Script tùy chọn khi có Python

Ba script dưới đây chỉ dùng thư viện có sẵn của Python 3.10 trở lên và không sửa
nguồn, PATCH hay STATE. Chúng lo phần máy làm chắc hơn người: đếm key, tra sổ,
tìm câu bỏ sót. Chúng không hiểu truyện và không chứng nhận bản dịch hay.

Một lượt đầy đủ, chạy từ thư mục skill:

```text
1. prepare_turn.py   cắt đúng key của lượt, gom ngữ cảnh cần đọc
2. dịch theo nhóm    ghi PATCH, cập nhật sổ trong STATE
3. check_patch.py    lỗi kỹ thuật: sửa tới khi sạch
4. flag_lines.py     câu đáng ngờ: xem từng câu, sai mới sửa
```

Không có Python thì vẫn làm đủ các bước bằng tay và nói rõ phần chưa kiểm được.

## 1. Chuẩn bị lượt: `prepare_turn.py`

```text
python -B -X utf8 scripts/prepare_turn.py --source NGUON.txt --format idpipe --done PATCH_1.txt PATCH_2.txt --state STATE_r2.md --count 1000 --out luot_3
```

Lượt đầu bỏ `--done` và `--state`. Script tạo thư mục mới gồm hai tệp:

- `nguon_luot.txt`: đúng các key chưa giao theo thứ tự nguồn, giữ nguyên dòng gốc.
  Key ghi ở dòng “Key chưa chốt” của STATE được để lại, không đưa vào lượt.
- `ngu_canh.md`: danh sách nhóm nhỏ, đoạn nối đã dịch, xưng hô và thuật ngữ có
  mặt trong lượt, câu giống đã dịch, câu 1–2 chữ dễ sai nghĩa, vài câu kế tiếp.

Đọc `ngu_canh.md` trước khi dịch. Câu giống đã dịch chỉ là gợi ý: dùng lại khi
cùng nghĩa, cùng người nghe và cùng chỗ hiện.

Key có tên người nói thì thêm `--speaker` với một biểu thức có một nhóm bắt, ví
dụ `--speaker "_([a-z]+)$"` cho key `ch1_013_mira`. Khi đó script liệt kê ai có
thoại và ai chưa có trong sổ.

## 2. Kiểm lỗi kỹ thuật: `check_patch.py`

Kiểm **nguồn đúng phạm vi được giao**: key, thứ tự, placeholder, tag, escape.

```text
python -B -X utf8 scripts/check_patch.py --source luot_3/nguon_luot.txt --patch PATCH_3.txt --state STATE_r3.md --format idpipe --tokens brace,printf,tags,escapes
```

`--source` là tệp `nguon_luot` do `prepare_turn.py` cắt, hoặc tập key dự kiến đã
lấy từ nguồn gốc trước khi xem key của patch. Không dựng nguồn kiểm bằng cách
chỉ lấy những key patch đang có, vì như vậy không phát hiện được phần bỏ sót.
Giữ nguồn gốc và mapping của bản trích.

`--state` trỏ tới STATE mới: key ở dòng “Key chưa chốt” được ghi nhận là để lại,
không tính là thiếu; key vừa để lại vừa giao thì báo lỗi. Không có key nào để
lại thì bỏ tùy chọn này. Không âm thầm loại key khỏi nguồn.

Hai dạng đầu vào hỗ trợ:

- `idpipe`: một record `key| text` mỗi dòng, tách dấu `|` đầu tiên; bỏ tối đa
  một dấu cách separator ngay sau nó. Phần text còn lại giữ nguyên. Dùng
  JSONL nếu key chứa `|` hoặc text cần newline thật.
- `jsonl`: mỗi dòng là object có đúng hai trường `key` và `text` kiểu string. Key
  ghép nhiều thành phần phải tạo không mất identity; không chỉ lấy đuôi key bị
  trùng.

Không truyền `--tokens` thì chỉ kiểm cấu trúc record/key; không nhận token đã
qua kiểm. Chỉ bật các nhóm đúng cú pháp dự án. `--literal` có thể lặp để bảo
vệ marker cụ thể; `--hard-newlines` kiểm số, kiểu và thứ tự newline thật khi đó
là ràng buộc; `--allow-reorder` chỉ dùng khi đích cho phép đảo thứ tự record.

Kết quả JSON ghi loại kiểm, số record, hash của bytes thật và các lỗi. Exit 0
là không thấy lỗi trong phạm vi check đã bật; exit 1 là mismatch; exit 2 là
đầu vào/cú pháp không hỗ trợ. Brace helper chỉ nhận placeholder đơn, không
nhận ICU/nesting/doubled brace là đã kiểm. Tag helper chỉ hỗ trợ một tập cú
pháp cơ bản; dùng parser engine khi cần. Bản chuyển thành JSONL không chứng
minh file native đã round-trip hoặc chạy đúng trong game.

Escape scanner đọc mọi dấu backslash, hỗ trợ các escape đơn thông dụng
(`\\`, `\n`, `\r`, `\t`, `\a`, `\b`, `\f`, `\v`, `\0`, quote, slash),
`\u` bốn hex và `\x` hai hex; escape lạ hoặc cụt báo unsupported. Printf
dang dở như `%1$`, `%*`, `%.` cũng báo unsupported. Phần trăm văn bản đứng
liền sau giá trị như `50%`, `{0}% sát thương`, `10%-20%` được đếm như ký tự
literal; đây là quy ước helper, không parser đầy đủ mọi dialect. Tag helper
nhận `</>` kiểu Unreal là đóng tag gần nhất, và cho `<sprite>`, `<quad>`,
`<space>`, `<pos>`, `<page>` kiểu Unity đứng một mình. Các phép đếm không xác
định token còn gắn đúng người/vai nghĩa; người dịch vẫn phải đối chiếu nội dung
và cú pháp engine.

Nếu helper báo lỗi, đọc và sửa nguyên nhân rồi kiểm bản cuối. Nếu định dạng
không được hỗ trợ, dùng parser sẵn có phù hợp hoặc báo chưa kiểm loại đó;
không tắt check lỗi rồi gọi toàn bộ file “PASS”.

## 3. Dò câu đáng ngờ: `flag_lines.py`

```text
python -B -X utf8 scripts/flag_lines.py --source luot_3/nguon_luot.txt --patch PATCH_3.txt --format idpipe --state STATE_r3.md
```

| Nhóm | Script nêu khi |
|---|---|
| Lệch dòng | Từ ba key liền nhau, bản Việt hợp với câu nguồn bên cạnh hơn câu của chính nó |
| Xưng hô | Một câu có hai cách tự xưng, tự xưng và gọi lệch cặp, hoặc trái sổ |
| Thuật ngữ | Nguồn có từ trong sổ mà bản Việt không dùng bản đã ghi |
| Bỏ sót, dài ngắn | Bản Việt ít câu hơn nguồn, hoặc dài ngắn khác hẳn các câu còn lại của lượt |
| Còn chữ nguồn | Còn cụm ba chữ của nguồn hoặc chữ của ngôn ngữ khác |
| Dấu hỏi, con số, câu bỏ lửng | Khác nguồn |
| Lời chửi | Nguồn chửi mà bản Việt không còn từ thô nào |
| Câu lặp | Cùng câu nguồn nhưng dịch khác nhau; thêm `--previous` để so với patch cũ |
| Dấu tách rời | Chữ có dấu không ở dạng dựng sẵn, dễ lỗi phông trong game |

**Mỗi dòng là câu hỏi, không phải lỗi.** Đối chiếu nguồn, sai mới sửa. Riêng
“lệch dòng” phải xem trước tiên: AI gộp hai câu làm một thì mọi key phía sau có
thể nhận nhầm bản dịch của key kế bên, trong khi key, thứ tự và placeholder vẫn
đúng. Đọc cả đoạn được nêu cùng vài key trước và sau đoạn đó.

Không sửa hàng loạt cho hết cảnh báo: người dịch giỏi vẫn đổi cặp xưng hô khi
quay sang người khác, gộp hai câu ngắn thành một, hoặc dịch một câu lặp theo hai
cảnh khác nhau. Một thuật ngữ khớp rất ít thì xem lại chính sổ trước khi sửa bản
dịch.

Sổ được đọc từ hai bảng “Sổ xưng hô” và “Sổ thuật ngữ” trong STATE, theo tên cột
“Chiều”, “Tự xưng”, “Gọi”, “Không dùng”, “Nguồn”, “Bản Việt”.

- `--speaker` cho biết người nói từ key, như ở trên. Khi chưa biết người nghe,
  chỗ khác sổ chỉ được xếp vào nhóm nhắc nhẹ “chưa có trong sổ”.
- `--map` cho biết cả người nghe. Đó là tệp nháp, mỗi dòng `key|X1` theo ID cặp
  trong sổ, hoặc `key|Mira>Orsen`. Nên ghi tệp này trước khi dịch ở cảnh từ ba
  người trở lên hoặc đổi người nghe liên tục; không cần cho UI và lời kể.
- `--json` xuất đủ mọi câu; `--limit` đổi số câu hiện cho mỗi nhóm.

Nguồn có thể là tiếng Anh, Trung, Nhật hoặc Hàn. Nhóm “lời chửi” chỉ biết từ
tiếng Anh. Số đo trên bản dịch thật ở [Đánh giá](evaluation.md).
