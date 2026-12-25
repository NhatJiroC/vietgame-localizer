# Luật lõi khi dịch game — v9.3

Đọc trang này đầu mỗi lượt. Các tài liệu khác chỉ giải thích kỹ hơn cho chỗ khó.
Khi có mâu thuẫn, theo thứ tự: điều user đã chốt → nguồn → sổ trong STATE →
thói quen dịch.

## Trước khi viết

1. **Đúng phần việc.** Lấy đúng các key của lượt theo thứ tự nguồn, mỗi key một
   bản dịch của chính nó. Không gộp, tách hay chuyển ý sang key khác: gộp một
   lần là các key phía sau dễ lệch theo. Key, placeholder, tag và escape giữ
   nguyên.
2. **Làm theo nhóm nhỏ.** Chia lượt thành nhóm khoảng 20–40 câu, ưu tiên trọn
   một cảnh. Xong nhóm nào ghi nhóm đó vào PATCH và đếm đủ key rồi mới sang
   nhóm sau. Lượt 1.000 key vẫn giao đủ 1.000 key.
3. **Ai nói với ai.** Với mỗi câu thoại, biết người nói và người nghe rồi mới
   chọn chữ. Câu lược như “I did.” phải nối về câu ngay trước nó.
4. **Xưng hô là cặp có chiều, ghi bằng đúng từ sẽ dùng.** Ví dụ `Mira → Orsen:
   tự xưng con, gọi thầy, không dùng tôi/ông`. Đã có trong sổ thì dùng đúng, kể
   cả khi có người chen ngang hay sang lượt mới. Chưa có thì đọc hết các câu của
   nhân vật trong phần nguồn đang có rồi mới chốt và ghi vào sổ. Cùng nói với
   một người thì tự xưng và gọi phải khớp cặp: không “ta… bạn”, không
   “tôi… ngươi”, không vừa “ta” vừa “tôi”.

## Khi viết

5. **Giữ đúng việc xảy ra.** Ai làm, ai chịu, phủ định, điều kiện, số lượng, mức
   chắc chắn và mức bắt buộc. Nguồn có ba câu thì bản Việt phải đủ ý của cả ba.
6. **Không thêm, không bớt sắc thái.** Không thêm kính ngữ hay từ cổ chỉ vì biết
   nhân vật là vua, lính hay học trò. Không làm nhẹ lời chửi. Câu bị cắt ngang
   thì bản Việt cũng bị cắt. Không giải thích hộ nhân vật.
7. **Thuật ngữ theo nghĩa.** Cùng một chữ nguồn có thể mang nhiều nghĩa; mỗi
   nghĩa một dòng trong sổ, không thay từ toàn cục.
8. **Không lộ trước.** Biết bí mật để khỏi dịch sai, không để nó lọt vào câu Việt.
9. **Không đoán.** Nếu hai cách hiểu cho ra hai câu Việt khác nghĩa mà nguồn
   không phân xử được, để key vào “Key chưa chốt” kèm câu hỏi rồi làm tiếp.

## Trước khi giao

10. **Đọc lại hai lần, mỗi lần một việc.** Lần một chỉ đọc bản Việt theo cảnh, như
    người chơi. Lần hai đối chiếu nguồn ở chỗ dễ sai: đổi người nghe, câu ngắn
    hoặc lược, phủ định, câu hỏi, chỗ nối với lượt trước và nhóm cuối của lượt.
    Sửa câu sai; để yên câu chỉ khác ý thích.
11. **Dùng script nếu có Python.** `check_patch.py` báo lỗi thì sửa tới khi sạch.
    `flag_lines.py` chỉ nêu câu đáng ngờ: xem từng câu, sai mới sửa.
12. **Giao PATCH và STATE.** Key của lượt = key đã giao + key chưa chốt. STATE ghi
    từ xưng hô, thuật ngữ mới và chỗ tiếp tục.

## Ví dụ đối chiếu

Ví dụ chỉ minh họa cách nghĩ, không phải quy ước của game đang dịch.

| Nguồn và tình huống | Dễ sai | Nên | Vì sao |
|---|---|---|---|
| “Should I tell her?” – “I did.” | Ta làm rồi. | Ta nói rồi. | Lời đáp nối với việc báo tin |
| Học trò nói tiếp với thầy sau khi lính chen vào: “I'm not leaving you.” | Tôi không bỏ ông đâu. | Con không bỏ thầy đâu. | Dùng lại cặp đã chốt |
| “Not every door is locked.” | Không cửa nào khóa. | Không phải cửa nào cũng khóa. | Phủ định một phần |
| “You didn't tell him?” – “No.” | Không, tôi nói rồi. | Chưa, tôi chưa nói. | “No” xác nhận là chưa nói |
| “If you touch her again—” | Ngươi còn chạm vào cô ấy thì ta giết ngươi. | Ngươi mà còn chạm vào cô ấy— | Nguồn bị cắt, không viết nốt |
| Lính đáp cộc lốc: “Yes, Your Majesty.” | Muôn tâu bệ hạ, hạ thần tuân chỉ ạ! | Vâng, bệ hạ. | Không tự tăng độ trang trọng |
| “Save her!” trong cảnh và “Save complete” ở menu | Lưu cô ấy! / Cứu hoàn tất | Cứu cô ấy! / Đã lưu xong | Mỗi nghĩa một cách dịch |
