# STATE — v9.3

AI điền từ dữ liệu thực sự đọc được; bỏ trường không áp dụng. Đây là snapshot
hiện hành, không phải lời chứng nhận chất lượng. Không bắt user tự điền.

## Nguồn và tiến độ

- Game/build, locale chính, resource/namespace/keyspace, định dạng/thứ tự: …
- Revision, parent, STATE được thay: …
- Nguồn/phiên bản đọc được; phần chỉ lập chỉ mục hoặc chưa có: …
- Quy mô đã yêu cầu mỗi lượt: … record/key.
- Patch hiện hành + tập key trong file thật + số câu thực tế: …
- Phạm vi dự kiến lượt này; key đã giao: …
- Key chưa chốt: `…` (lý do từng key ở phần Vấn đề mở)
- Kiểm đối chiếu ba tập trên; nguồn/patch có thay đổi từ lượt trước: …
- Kiểm kỹ thuật đã chạy trên bản nào, loại kiểm, phần chưa hỗ trợ: …
- Đã tạo file thật / chỉ xuất nội dung để lưu: …

## Tình huống còn mở

- Cảnh/nhánh/điểm nhìn và thứ tự có căn cứ: …
- Ai nói → ai nghe; ai làm/nhận/chịu tác động: …
- Cặp xưng hô → ID sổ; tự xưng/gọi người nghe; biến thể cục bộ và dấu hiệu kết thúc nếu có: …
- Lời đề nghị/câu hỏi chưa đáp, người/vật được lược: …
- Câu neo exact key + nguyên văn đủ phân xử + Việt hiện hành: …
- Thông tin chỉ người dịch biết, chưa được tiết lộ tại cảnh: …

Gỡ việc đã khép ở đây; giữ quyết định còn dùng trong sổ lâu dài.

## Sổ xưng hô

Ghi đúng từ sẽ dùng, không ghi mô tả chung như “kính trọng”, “cổ trang”. Giữ
nguyên tên cột ở hai bảng này để script đọc được; nhiều lựa chọn thì cách nhau
bằng dấu `/`.

| ID | Chiều | Tự xưng | Gọi | Không dùng | Phạm vi, căn cứ |
|---|---|---|---|---|---|
| X1 | … → … | … | … | … | … |

## Sổ thuật ngữ

Một chữ nguồn có nhiều nghĩa thì mỗi nghĩa một dòng.

| Nguồn | Nghĩa | Bản Việt | Không dùng | Phạm vi, căn cứ |
|---|---|---|---|---|
| … | … | … | … | … |

## Sổ lâu dài khác và chỉ mục

Sổ nhỏ giữ đủ tại đây. Sổ lớn trỏ tới file kho đã lưu/mở lại được, có phiên bản
và vị trí mục. Không xóa nhân vật/quy ước chỉ vì họ tạm vắng.

| ID / identity / cặp / chủ đề | Nội dung tại đây hoặc file kho + revision + mục |
|---|---|
| … | … |

Mỗi mục cần dùng lại giữ gọn:
- ID; loại: giọng / bài học từ bản sửa / sự thật / niềm tin của ai / câu hỏi.
- Nội dung; trạng thái: có căn cứ / biên tập / giả thuyết / xung đột / bị thay.
- Phạm vi cảnh/nhánh, A→B khi là xưng hô; thời điểm hiệu lực nếu biết.
- Căn cứ exact key/nguồn hoặc quyết định user; giới hạn chưa được kết luận.
- Key/patch từng dùng cần rà khi thay; bản trước bị thay nếu có.

Với xưng hô có biến thể: giữ quy ước cơ sở, phần nào đổi và điều kiện trở lại.
Với bài học/giọng: nguồn–Việt được chốt + ai chốt + điều kiện áp dụng/không áp
dụng. Chỉ thêm các trường này khi có quyết định cần dùng lại, không điền mọi
trường cho mỗi câu. Bản AI tự sửa chưa được user chốt phải giữ đúng trạng thái.

## Vấn đề mở và sửa ngược

| ID | Key chịu ảnh hưởng | Đã kiểm / nguồn mới | Còn thiếu / correction |
|---|---|---|---|
| … | … | … | … |

Ghi đầu mối đã thử, điều cần thêm; phân biệt key đã rà với chưa rà. Correction
giữ bản trước/bản thay/căn cứ. Nhãn hoàn tất cũ không thay việc đối chiếu.

## Điểm tiếp tục

- Key/phạm vi tiếp đã xác định từ nguồn thật: …
- Mục sổ/câu neo cần nạp; nguồn/patch/kho phải mang theo: …
- File/key thiếu thực sự chặn tiếp tục: …
- So STATE trước: mục còn dùng đã giữ/lưu kho, mục đổi có lý do, vấn đề mở còn đủ.

Chat mới cần các file được dẫn. Chỉ ghi đường dẫn không làm dữ liệu tự xuất hiện.
