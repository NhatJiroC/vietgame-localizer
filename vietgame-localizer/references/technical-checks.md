# Kiểm kỹ thuật theo định dạng

Giữ key/resource/namespace, locale/build, encoding, escape và cấu trúc của
nguồn/đích thực tế. Key không bắt buộc là số. Không tự chuẩn hóa hoa/thường,
Unicode hoặc khoảng trắng có ý nghĩa. Chuỗi `None`, `null`, `[empty]` là văn
bản bình thường trừ khi định dạng dự án khai rõ marker; JSON null thật không
tự thành chuỗi rỗng. Không dùng số record/marker của game khác làm chuẩn.

## Những gì cần đối chiếu

- Key dự kiến, thiếu/thừa/trùng, thứ tự xuất; nội dung rỗng ngoài chủ ý.
- Placeholder có tên/index: bảo toàn tên, kiểu và số lần; có thể đổi vị trí
  nếu dialect cho phép. `%s`/`%d` không đánh số phải giữ đúng thứ tự đối số.
- Tag: nội dung được bảo vệ, thuộc tính quan trọng, cặp đóng/mở và lồng nhau.
  Tag khác engine không mặc nhiên là HTML.
- Escape/control: không mất, đổi loại hoặc double-escape. Phân biệt hai ký tự
  `\n` với newline thật; phân biệt xuống dòng trình bày với điều khiển bắt buộc.
- Bản xuất cuối mở lại được theo đúng parser; JSON/CSV/PO/plural phải giữ cấu
  trúc native. Có parser đúng engine thì dùng kiểm round-trip và cú pháp.

ICU/MessageFormat có nhánh lồng, selector, offset, quoting và `#`; regex
placeholder đơn không đủ kiểm nó. Dịch mỗi message/nhánh trong ngữ cảnh,
giữ liên kết biến–vai. Không tự xóa nhánh plural vì suy đoán về tiếng Việt;
đổi cấu trúc locale chỉ khi đã xác định runtime/build và hợp đồng đích.

Có Python thì để máy đếm và so, theo [Script](scripts.md). Không có công cụ thì
kiểm trong khả năng đọc và nói rõ phạm vi. Kết quả kỹ thuật sạch không chứng
nhận bản dịch đúng nghĩa hay đúng xưng hô.
