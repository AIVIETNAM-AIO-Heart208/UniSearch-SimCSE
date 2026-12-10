# Nghiệm thu trải nghiệm tra cứu và học thuật

Baseline audit và HEAD khởi đầu `f7ffa5f7a6a6fdb87e6d3b07f61055af7015c926`. Thiết lập cặp Chrome trên checkpoint ghim và hai corpus thực. Chỉ cập nhật trạng thái sau khi có bằng chứng. Checklist [Final](../UniSearch-SimCSE-Implementation-Checklist-Final.md) giữ vai trò tiêu chí của bản tra cứu gốc.

Bảng dưới ghi mốc 959 test của vòng triển khai. Xem [kiểm toán phát hành độc lập](final-independent-release-audit.md) cho lỗi phát hiện sau mốc này, kết quả xác minh mới và HTML dùng tại buổi vấn đáp.

| Mục | Mức | Đích nghiệm thu | Phụ thuộc và rủi ro | Trạng thái |
|---|---|---|---|---|
| A1 | P1 | Cùng một cặp foreground/background trong lúc đổi theme, trên form, rail, thông báo và lúc reload. Contrast mẫu ít nhất 4,5:1 với chữ thường đủ điều kiện. | Token hiện tại, dark persisted, chuyển màu Gradio. | PASS mẫu Chrome. Tối thiểu 5,51:1 ở mẫu trang đầu khi chuyển theme. |
| A2 | P1 | Cả phương pháp và nguồn trực tiếp ở desktop đủ chỗ, vẫn điều hướng và focus qua overflow ở vùng hẹp. Căn cứ lên sớm ở 1366×768 và 1280×720, giữ cỡ chữ và nội dung. | Resize và scope test, Folio Split và Gradio tabs. | PASS. Hai tab phương pháp và ba nguồn trực tiếp tại 7 kích thước desktop. Đoạn đọc sớm hơn 58 px ở cả hai kích thước ưu tiên thấp. |
| A3 | P1 | Status mô tả đoạn liên quan. H09 phân biệt căn cứ và giới hạn có thật. U02 phân biệt điểm tiêu đề với nội dung và dòng nguồn; copy/nút thư viện rõ ràng. | Bằng chứng pháp quy và invariants rank/chunk/warning/source. | PASS. H09 có chú thích gắn Khoản 3 và nguồn Phòng Đào tạo; kiểm UIT với hai dạng câu. |
| A4 | P1 | Skip vào vùng nội dung, keyboard/ARIA và focus đúng sau đổi nguồn. Live region cũ được xóa và reduced motion có kiểm. | Bảo toàn callback và focus của Gradio. | PASS ở mẫu. Chrome zoom thật 100%, 125%, 150%, 200%. Screen reader thực chưa thử. |
| B1 | P1 | Điều hướng cấp sản phẩm giữ panel tra cứu đã mount. Về dự án và Thực nghiệm đi được từ trang chủ. | Xử lý back/forward, theme, provenance số liệu. | PASS. Đối chiếu giá trị STS, D1-test và D2 trong Chrome với kết quả lưu. |
| B2 | P1 | Replay thực có 3 phương pháp, scope, điểm, đoạn gốc/hiển thị, rules và source. Keyboard và timer dừng khi rời. Thiếu trace, sai schema và offline xử lý được. | Dữ liệu khóa, không suy miền chuẩn hóa từ top-k. | PASS. Hai mẫu HCMUS, ba phương pháp, ba ca payload lỗi và tệp HTML mở offline. |
| C1 | P2 | Minh họa cosine, SimCSE, chunking và InfoNCE có điều khiển và nhãn mô phỏng. Chế độ trình chiếu đọc được, dừng và thoát về hành trình. | Giảm chuyển động, dùng dữ liệu minh họa ghi rõ. | PASS. Bàn phím, slider, bước phát, Escape và reduced motion; chưa thử máy chiếu thực. |
| D1 | P3 | Live chỉ được bật khi opt-in, parity, privacy, stale/cancellation và overhead đã kiểm đủ. | Dữ liệu người dùng, tính ổn định và chi phí encoder. | Deferred |
| V1 | P1 | Full suite, Chrome thật, ảnh trước/sau, parity và latency cặp, Markdown, ZIP nghiệm thu kiểm được. | Thời gian chạy, giới hạn máy và xác nhận người thật. | PASS kỹ thuật. 959 test, 25.132 giá trị score, 8.154 tuple HCMUS/UIT khớp chính xác. |

Hồ sơ cục bộ nằm ở `outputs/ux-implementation-20261210/UniSearch-SimCSE-UI-UX-After-Review.zip`. Bên trong có số đo thô, ảnh thật, kết quả hồi quy, manifest đầu vào và HTML ngoại tuyến. Việc dùng các câu đã ghi chỉ phục vụ minh họa và kiểm hồi quy. D1-test, D2-test và số liệu báo cáo thuộc các lần đo đã khóa.
