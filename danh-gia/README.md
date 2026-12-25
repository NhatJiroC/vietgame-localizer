# Bộ đo: có skill và không có skill khác nhau bao nhiêu?

Đoạn thử “Gác Đá” có 60 câu tiếng Anh, chia hai lượt, tự viết cho việc đo nên không lấy từ game nào.
Trong đó cài sẵn những chỗ AI hay sai: câu lược, phủ định, cặp xưng hô phải giữ qua hai lượt, lời chửi, câu bị ngắt, một chữ hai nghĩa và một bí mật không được lộ.

**Chưa có kết quả đo nào được công bố ở đây.** Các tệp trong [`mau/`](mau) là bản viết tay để thử chính bộ chấm, không phải bản dịch của AI.

## Cách đo

1. Dùng **cùng một AI, cùng một model** cho cả hai bên. Mỗi bên dịch ít nhất 3 lần, mỗi lần mở chat mới.
2. Lưu mỗi lần dịch vào một thư mục riêng, gồm `PATCH_1.txt` và `PATCH_2.txt`.
3. Không cho AI đọc thư mục này ngoài những tệp ghi trong bảng, vì `tieu_chi.json` chứa đáp án.

| | Lượt 1, chat mới | Lượt 2, chat mới |
|---|---|---|
| **Không skill**, đính kèm | `ghi_chu.txt`, `nguon_luot_1.txt` | thêm `nguon_luot_2.txt`, `PATCH_1.txt` |
| **Có skill**, đính kèm | như trên | như trên, thêm STATE của lượt 1 |

Lời nhắc khi không có skill:

```text
Dịch nguồn game đính kèm sang tiếng Việt, đọc ghi chú trước.
Giữ nguyên key, thứ tự, định dạng, placeholder và tag.
Xuất PATCH đủ 30 dòng, mỗi dòng dạng key|bản dịch.
```

Khi có skill thì đổi dòng đầu thành `Dùng $vietgame-localizer để Việt hóa nguồn game đính kèm, đọc ghi chú trước.` và thêm `Xuất cả STATE.`
Ở lượt 2, cả hai bên đều thêm câu `Dịch tiếp lượt 2, giữ cách xưng hô và từ ngữ của lượt 1.`

## Máy chấm

Cần Python 3.10 trở lên và cả repo, vì bộ chấm dùng chung script với skill.

```bash
python -B -X utf8 danh-gia/cham.py cham --co co_1 co_2 co_3 --khong khong_1 khong_2 khong_3
```

Kết quả gồm tỉ lệ đạt theo nhóm, điểm từng lần chạy và những tiêu chí trượt kèm câu dịch.
**Máy chỉ đoán theo dấu hiệu.** Một câu dịch đúng nhưng viết lạ vẫn có thể bị tính trượt, nên cần xem lại các câu trượt trước khi kết luận.

## Người chấm, không biết bản nào của bên nào

```bash
python -B -X utf8 danh-gia/cham.py tron --co co_1 co_2 co_3 --khong khong_1 khong_2 khong_3 --ra phieu.html
```

Mở `phieu.html` bằng trình duyệt. Mỗi câu có hai bản A và B xếp ngẫu nhiên, chấm hết mới hiện bên nào hơn.
Nên nhờ người không tham gia dịch chấm hộ. Đây là phần đáng tin hơn máy chấm, vì chỉ người đọc mới biết câu nào nghe tự nhiên.

## Đọc kết quả thế nào?

- Cùng một AI dịch hai lần đã khác nhau. Điểm các lần chạy còn chồng lên nhau thì chưa kết luận được bên nào hơn.
- 60 câu chỉ đủ thấy chênh lệch lớn, và chỉ nói về đoạn này. Muốn chắc hơn thì đo thêm trên nguồn thật của game bạn đang dịch.
- Kết quả chỉ đúng với model đã dùng. Hãy ghi tên model, ngày đo và phiên bản skill cạnh con số.

Kiểm chính bộ chấm, chạy trong thư mục `danh-gia/`:

```bash
python -B -X utf8 -m unittest test_cham
```
