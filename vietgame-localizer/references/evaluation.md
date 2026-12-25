# Kiểm khi sửa skill

Chọn kiểm theo thay đổi, không biến mỗi lượt dịch thành một dự án benchmark.
Unit test xác nhận helper làm đúng hợp đồng kỹ thuật; không chứng minh bản
Việt đúng nghĩa. Phản hồi sử dụng thực của user và đánh giá ngôn ngữ cần ghi
riêng, không phủ nhận chỉ vì chưa có điểm benchmark công khai.

Với thay đổi cách dịch, ưu tiên thử ngôn ngữ hơn thêm unit test không liên quan.
Có thể so bản cũ và bản mới trên cùng nguồn/bản Việt cũ với context riêng, chấm
đầu ra theo lỗi có chứng cứ. Nếu cả hai làm đúng, báo chưa thấy lợi thế của bản
mới trên mẫu đó. Không buộc phải tìm một lỗi để hợp thức hóa cập nhật.

Các trường hợp phân biệt cần có khi sửa phần này: chỉ cho phép đổi cách gọi
mà chưa nhận lời; cùng người khác vai xã hội; lời đáp sửa trọng tâm thay vì
toàn mệnh đề; từ Việt làm thêm tiền giả định; một bài học đúng ở câu mới nhưng
không được lan sang nghĩa khác. Dữ liệu/đáp án thử giữ ngoài skill.

## Kiểm gói và helper

```text
python -B -X utf8 scripts/build_chat_prompt.py --check
python -B -X utf8 -m unittest discover -s tests -p "test_*.py"
python -B -X utf8 <skill-creator>/scripts/quick_validate.py <skill-folder>
```

Kiểm link nội bộ và file cần phân phối; bỏ cache khỏi gói. Khi đổi hướng dẫn,
sinh lại hai bản TXT trong `assets/` bằng script trước `--check`. Không có
engine cũ trong gói chat thì không yêu cầu self-test engine đó.

Helper cần phát hiện mutation thiếu/thừa/trùng key, sai thứ tự, mất token,
token lặp, đổi vai printf, tag hỏng, giá trị null sai kiểu, định dạng không hỗ
trợ; đồng thời chấp nhận trường hợp hợp lệ như placeholder có tên đổi vị trí.
Fixture 1.000 record chỉ kiểm coverage kỹ thuật, không là dịch thử 1.000 câu.

## Số đo của `flag_lines.py` trong V9.3

Đo ngày 2026-12-25 trên bản dịch tiếng Việt do cộng đồng làm của năm game mã
mở. Dữ liệu không nằm trong repo vì thuộc giấy phép của từng game.

| Bản dịch thật | Số câu | Câu bị nêu |
|---|---:|---:|
| Battle for Wesnoth | 10.135 | 85 (0,8%) |
| Unciv | 6.554 | 41 (0,6%) |
| Shattered Pixel Dungeon | 4.993 | 49 (1,0%) |
| Mindustry | 3.496 | 22 (0,6%) |
| SuperTuxKart | 305 | 3 (1,0%) |

Ngưỡng ban đầu được chọn trên Wesnoth và Mindustry. Lần chạy đầu tiên trên hai
game chưa từng dùng nêu 1,3% câu của Shattered Pixel Dungeon và 1,2% của Unciv;
các kiểu báo nhầm thấy ở đó đã được sửa rồi mới có bảng trên. Trong số câu bị
nêu có lỗi thật của bản dịch đã phát hành: bỏ mất câu, sai con số, và ở Veloren
(617 câu) là nhiều dòng thoại nằm lệch key. Ở nguồn Trung, Nhật, Hàn chỉ thử
được trên các cặp cùng dịch từ tiếng Anh, tỉ lệ nêu là 5–7%.

| Lỗi cài vào bản dịch đúng | Bắt được |
|---|---:|
| Đổi một “ngươi” thành “bạn” | 99% |
| Đổi một trong các chữ “ta” thành “tôi” | 100% |
| Mất dấu hỏi | 100% |
| Đổi con số | 90–96% |
| Còn nguyên nửa câu tiếng Anh | 99% |
| Bỏ câu cuối trong key có nhiều câu | 98–100% |
| Viết nốt câu bị ngắt (39 câu) | 100% |
| Lệch một dòng, kéo dài 5 / 10 / 20 / 40 key | 74 / 90 / 96 / 99% |

Đây là số đo của **script**, không phải của bản dịch. Lỗi cài vào là loại có dấu
hiệu rõ. Hiểu sai ý, sai giọng, hoặc dùng sai một cặp xưng hô từ đầu tới cuối mà
sổ cũng ghi sai thì script không thấy.

## Đo có skill và không có skill

Thư mục [danh-gia](https://github.com/NhatJiroC/vietgame-localizer/tree/main/danh-gia)
của repo có đoạn thử 60 câu, bộ chấm và phiếu chấm không ghi tên bên. Nó nằm
ngoài thư mục skill để AI đang được đo không đọc được đáp án. Chưa có kết quả
nào được công bố, nên chưa được nói skill làm bản dịch tốt hơn bao nhiêu.

## Thử hành vi mới, có giới hạn rõ

Với thay đổi lớn, dùng một tình huống chưa lấy làm ví dụ trong hướng dẫn. Nếu
có delegation được phép, giao agent độc lập yêu cầu thực tế, skill và nguồn
thô tối thiểu; không đưa đáp án, bẫy dự kiến hay kết luận của người sửa skill.
Giữ nguồn/đầu ra/test report ngoài thư mục skill.

Thử hai lượt: lượt đầu tạo PATCH + STATE; lượt sau chỉ có hướng dẫn, nguồn,
STATE và patch cần thiết. Kiểm lời đáp đầu lượt, cặp xưng hô quay lại sau chen
ngang, câu neo gốc và mục sổ của nhân vật tạm vắng. Có thể thử nguồn đổi hoặc
thông tin mới cần sửa ngược; giữ mức tiết lộ cũ. Một lượt dùng cùng lịch sử
không được gọi là thử khôi phục trong chat mới.

Đọc output thật, chấp nhận nhiều cách Việt đúng. Ghi lỗi nghĩa/hành động,
phủ định/điều kiện, xưng hô, mất mạch, lẫn nhánh/spoiler, thuật ngữ, tự nhiên,
và lỗi kỹ thuật. Ghi cả lỗi mới do biên tập và số câu chưa chốt; giữ mọi câu
khó lại không đồng nghĩa chất lượng tốt hơn. Không chấm theo khớp từ đơn thuần.

Muốn khẳng định tốt hơn bản trước thì cần so cùng model/nguồn/ngân sách, giữ case
đánh giá ngoài tài liệu đã dùng sửa, và người chấm không biết nhãn bản khi có
thể. Một agent dịch và root đọc lại bài tự tạo là thử quy trình có reviewer,
không là benchmark độc lập trên nhiều game. Không tuyên bố mức tăng chất lượng
chỉ từ việc rút gọn dung lượng hay thêm quy tắc.
