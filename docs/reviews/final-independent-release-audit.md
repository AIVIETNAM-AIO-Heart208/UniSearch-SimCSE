# Final Independent Release Audit · UniSearch-SimCSE

Ngày 10/12/2026 · Lab 03, Nhóm 14 · bản cục bộ cho vấn đáp 12/12/2026.

**READY WITH DOCUMENTED LIMITATIONS.** Ứng viên sau sửa đạt các phép kiểm kỹ thuật cho buổi vấn đáp trên Windows và Chrome. Phạm vi quan sát tại phòng và tiến độ hồ sơ nộp được ghi dưới đây.

## Phạm vi kiểm

Ứng viên là working tree của `main` trên HEAD `f7ffa5f7a6a6fdb87e6d3b07f61055af7015c926`. SHA này khớp `refs/heads/main` trên GitHub lúc kiểm. Đối chiếu ba mốc gồm HEAD công bố, snapshot Premium lưu trong hồ sơ D-48 và ứng viên sau sửa. Hồ sơ D-48 ghi 965 PASS. Bảng kiểm bên dưới dựa trên các lần chạy của audit độc lập.

Dùng CPU 4 luồng, Python 3.11.9 trong môi trường demo, checkpoint SimCSE-VN ghim ở `608779b86741a8acd8c8d38132974ff04086b138`, trọng số BM25 `0.6` và ngưỡng `0.6201629042625427`. Giữ Feature Freeze đối với ranker, checkpoint, corpus, cấu hình, nhãn và kết quả nghiên cứu. Đề Lab 03 và paper là cơ sở kiểm giải thích khoa học. [Đặc tả và quyết định](../application/PROJECT.md) · [Paper SimCSE](https://aclanthology.org/2021.emnlp-main.552/)

## Checklist

| Hạng mục | Bằng chứng kiểm |
|---|---|
| Chức năng | Gửi câu HCMUS và UIT qua endpoint thật, nhập PDF/TXT QĐ 1175 và tra cứu trên chỉ mục riêng. Kiểm chuyển nguồn, trạng thái câu hỏi, tìm lại và mở căn cứ bằng trình duyệt. |
| Chính xác khoa học | Đối chiếu 8 bảng với JSON kết quả. Kiểm BM25 minh họa, cosine và InfoNCE theo câu neo. Đọc nhãn phân biệt chỉ số STS, truy hồi, cảnh báo, phát triển D-37 và đơn vị đánh giá. |
| UI và accessibility | Kiểm Tab, phím điều khiển bước, focus, thông báo trạng thái và reflow trên 7 viewport. Chrome zoom thật 100%, 125%, 150% và 200%. Bảng BM25 giữ cuộn ngang trong vùng riêng ở 320 px. [Thứ tự focus](https://www.w3.org/WAI/WCAG22/Understanding/focus-order.html) |
| Vòng đời và đồng bộ player | Kiểm cùng mốc giữa thanh tua, node và bước. Chạy các tốc độ 0,5×, 1×, 1,5× và 2×, phát lại, tua, reduced motion và dừng khi rời trang hoặc khi document bị ẩn. |
| Tính xác thực của trace | Dựng chỉ mục HCMUS từ 273 đoạn thuộc 51 Điều, xác minh 7 tệp checkpoint và ghi lại hai lượt qua bộ chấm điểm và render. Sáu nhánh phương pháp khớp tất cả trường dữ liệu công khai ngoài thời gian ghi và SHA của renderer sau sửa. Kiểm tọa độ nguồn của các đoạn ghi. |
| Fullscreen và ngoại tuyến | Kiểm 8 ca Fullscreen native của Gradio ở 4 kích thước và 2 theme. Kiểm thêm 4 ca native trên `file://`, Esc, thoát khi đổi trang, chính sách chặn và vị trí phát. Ghi nhận 0 yêu cầu HTTP(S) trong các ca HTML offline. Liên kết văn bản, mã và paper cần nguồn tương ứng. |
| Security, privacy và integrity | Xác minh app nghe localhost, tắt analytics Gradio khi khởi tạo, giữ các tệp Git bị ignore ngoài phạm vi. Kiểm hai trace chỉ có câu hỏi công khai và đoạn quy chế dùng để trình diễn. Kiểm SHA-256, CRC và đường dẫn thành viên trong hồ sơ D-48. |
| Retrieval parity | Rebuild HCMUS và UIT từ nguồn ghim, đối chiếu vector và từ ngay trên chỉ mục. So tuyệt đối 25.132 giá trị điểm trên 30 câu HCMUS, 4 câu UIT và 4 cặp tài liệu–câu hỏi. Khớp 8.154 tuple HCMUS/UIT và 12 tuple Hybrid thư viện, kể cả mã đoạn và cosine của đoạn đầu. |
| Hồi quy | Chạy 11 ca Chrome đối chiếu giữa HEAD, Premium và ứng viên, gồm 6 HCMUS, 3 UIT và 2 thư viện. Payload Premium khớp ứng viên, với mã yêu cầu tạm thời của thư viện được chuẩn hóa. Với HEAD, so hạng, đoạn, trích dẫn, trạng thái thẻ và cảnh báo. Hồi quy `tools/check_search_ui.py --d1` đạt ở 5 kích thước, gồm gửi trùng, A/B/A, IME, lỗi đến trễ và đổi khóa. Phép kiểm tập trung đạt 40 test. `python -E -X utf8 -m pytest tests -q -rs` đạt 973 PASS, 0 FAIL, 0 SKIP, với 42 cảnh báo deprecation từ phụ thuộc. |
| Tài liệu | Chỉ đường dẫn tới HTML đã kiểm và phân biệt SHA lúc ghi trace với SHA mã hiện hành. Hướng dẫn quay sử dụng `source/BASE_COMMIT.txt` của hồ sơ chờ video. PDF IEEE build với 0 cảnh báo, 0 overfull và 0 TODO. |
| Phạm vi phát hành | Dùng danh sách tệp phía dưới. Kiểm hồi quy từ working tree và chạy `verify --prepared` trên hồ sơ quay đã ghim. Việc diễn tập máy chiếu và MP4 chính thức còn ở giai đoạn bàn giao. |

## Phát hiện đã xử lý

| Mức | Hiện tượng tái hiện | Sửa và vị trí |
|---|---|---|
| P2 | Tua tới 990 rồi phát. Ở bước 1, thanh tua đã nhảy 1000. Sau tua rồi phát, phần trăm đọc qua ARIA còn giá trị cũ. | Giữ vị trí thanh tua trong bước đang phát và cập nhật nhãn theo nguồn vị trí chung. [academic.js](../../apps/academic.js) |
| P2 | Qua ranh giới bước khi focus ở `summary` của phần giải thích, phần tử bị thay và focus về `BODY`. | Tạm dừng khi focus đi vào phần dữ liệu hoặc giải thích của bước. [academic.js](../../apps/academic.js) |
| P2 | JSON hợp lệ về cú pháp thiếu `methods.hybrid.rule` vẫn qua kiểm tra. `split()` gây lỗi trước khi khởi tạo các khu vực còn lại. | Kiểm kiểu trường được đọc, bỏ bản ghi hỏng và giữ bản ghi hợp lệ. Đồng bộ `timing_scope` ở Python. [academic.js](../../apps/academic.js) · [academic.py](../../apps/academic.py) |
| P2 | HCMUS thu gọn sau tra cứu nhưng Tab vẫn tới liên kết đã bị clip. Các nút đo kích thước của Gradio cũng nhận Tab tại HEAD và ứng viên. | Giữ heading, ẩn liên kết trong phần thu gọn và bỏ focus khỏi nút đo trong khi vẫn giữ kích thước đo. Hai nguyên nhân có ca kiểm riêng. [search.css](../../apps/search.css) |
| P2 | Clipboard từ chối sau khi đổi khu vực. Live region thông báo đã chọn mã đoạn dù văn bản bị ẩn. | Bỏ phản hồi clipboard của lượt cũ hoặc nút không còn hiển thị. [search.js](../../apps/search.js) |
| P2 | Với cosine gốc 0,58, cosine ưu tiên 0,78 và ngưỡng 0,62 của fixture, HCMUS và UIT báo đã mở dù thẻ Guarded A2 còn đóng. | Hướng dẫn mở thẻ để đối chiếu khi dưới ngưỡng, giữ trạng thái thẻ và quy tắc cảnh báo. [app.py](../../apps/app.py) |
| P2 | Trang HTML ngoại tuyến rộng 368 px ở viewport 320 px khi hiển thị bảng BM25. | Đặt phần tử chứa bảng làm containing block để giữ cuộn ngang trong bảng. Kiểm lại bằng bàn phím. [academic.css](../../apps/academic.css) |
| P2 | Khi bỏ biến môi trường, Gradio bật analytics và gọi hàm gửi metadata khởi tạo. Tái hiện với hàm gửi đã được mock. | Tắt analytics trên `gr.Blocks` trong điểm vào dùng chung. [app.py](../../apps/app.py) |
| P2 | Git có thể chuyển trace LF thành CRLF ở checkout Windows, làm SHA-256 khác dù giá trị JSON giống nhau. | Ghim `eol=lf` cho tệp trace. Đối chiếu bộ lọc checkout ở ba chế độ `core.autocrlf`. [.gitattributes](../../.gitattributes) |
| P3 | Một hướng dẫn yêu cầu so mã quay với `main`, trong khi hồ sơ chờ video ghim mốc khác. `prepare` và `build` đọc từ checkout đang dùng. | Dùng SHA trong hồ sơ quay và ghi rõ đầu vào trước khi đóng gói. [Hướng dẫn bàn giao](../README.md#báo-cáo-và-video) · [Trạng thái dự án](../application/PROJECT.md#1-current-status) |

## Hồ sơ và giới hạn

- Bản HTML cho vấn đáp nằm tại `outputs/final-presentation-20261210/independent-audit/UniSearch-SimCSE-Offline.html`. Mở bằng Chrome. Thư mục cùng cấp chứa manifest, log và bằng chứng kiểm.
- ZIP D-48 trước kiểm toán có 148 mục, gồm 147 mục được đối chiếu SHA-256 với manifest, 119 PNG và 3 WebM. SHA-256 của ZIP là `350879d450d6f61b3322d8d4d0dc0a762afb6af5ecd47019ef2ab183c5d897d5`. Bản xuất HTML sau sửa dùng đường dẫn ở trên.
- `Ho-so-cho-video.zip` qua 191 checksum, gồm 186 tệp nguồn đối chiếu với mốc quay `25f1788066b55028d54d09c329753b642ae48b61` sau chuẩn hóa xuống dòng. MP4 chính thức của Minh và việc nộp Moodle còn chờ theo [phân công](../PLAN.md).
- Template Gradio 5.49.1 yêu cầu `iframe-resizer` 4.3.1 từ `cdnjs.cloudflare.com` qua một GET cố định, với thẻ script thiếu `integrity`. Audit chặn yêu cầu này trong Chrome. Các luồng tra cứu và trình chiếu đã kiểm vẫn hoạt động. Tệp HTML ngoại tuyến tự chứa mã, giao diện và dữ liệu replay.
- Kiểm trên Windows và Chrome. Chưa có kết quả máy chiếu thật, screen reader, người dùng thật, trình duyệt khác hoặc tải đồng thời. Mô phỏng clock đo đồng bộ trình phát. Hiệu năng frame của hồ sơ cũ chỉ áp dụng cho phép đo và máy đã ghi trong hồ sơ.
- Trace K26 ở SimCSE-VN cho Điều 18 Khoản 4 khi câu hỏi hỏi tốt nghiệp và lượt đó không phát cảnh báo. Bản 2026 ghi rõ trang PDF chưa xác định. Trích dẫn K24 đã đối chiếu trang PDF 14. [Nguồn QĐ 1175](https://www.ctda.hcmus.edu.vn/wp-content/uploads/2023/03/Quy-che-dao-tao-2021.pdf#page=14)
- Phần tra cứu thật cần Gradio, checkpoint và corpus đã chuẩn bị. Tệp HTML offline phục vụ replay, Playground và các bảng nghiên cứu. Hai câu đã ghi dùng cho minh họa và hồi quy trình bày.

## Danh sách file đề xuất commit

Commit 1 `feat(demo): add verified academic presentation and offline replay`

```text
.gitattributes
apps/academic-traces.json
apps/academic.css
apps/academic.html
apps/academic.js
apps/academic.py
apps/app.py
apps/d1.css
apps/document_library.py
apps/library.js
apps/search.css
apps/search.js
apps/selectors.css
experiments/application/replay_retrieval_display.py
experiments/application/trace_semantic_display.py
tests/test_academic_experience.py
tests/test_document_library.py
tests/test_evidence_selection.py
tests/test_retrieval_app.py
tests/test_semantic_display.py
tools/check_search_ui.py
```

Commit 2 `docs(release): record independent Lab 03 defense audit`

```text
README.md
apps/README.md
docs/PLAN.md
docs/README.md
docs/UniSearch-SimCSE-Implementation-Checklist-Final.md
docs/application/PROJECT.md
docs/application/README.md
docs/reviews/academic-experience-checklist.md
docs/reviews/final-independent-release-audit.md
docs/reviews/premium-visualization.md
experiments/application/README.md
```

Phạm vi Git loại trừ `outputs/`, dữ liệu thô và corpus cục bộ, nhãn riêng, virtual environment, caches, checkpoint, bản ghi trình duyệt và Project State. `apps/academic-traces.json` gồm hai replay công khai đã kiểm nguồn. Phép kiểm whitespace áp dụng cả các tệp mới và đã bỏ dòng trắng thừa cuối 6 tệp. Phiên kiểm toán để toàn bộ tệp ở working tree và index trống.
