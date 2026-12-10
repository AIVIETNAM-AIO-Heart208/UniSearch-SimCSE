# Kiểm chứng nội dung và căn cứ hiển thị HCMUS K24

Lấy commit `25f1788066b55028d54d09c329753b642ae48b61` làm mốc đối chiếu cho 25 câu nghiệm thu. Đây là bộ dùng để phát hiện lỗi hiển thị và kiểm lại bản sửa. Các kết quả D1-test và D2-test giữ vai trò benchmark của đồ án.

## Đáp án chuẩn và nguồn

[Đáp án đã chốt](../../../data/development/semantic-display-audit.json) có SHA-256 `a9384898237cb3676fc8d16206ae586bdc9f520ab3b89a46dd934f0971c6a4c1`. Dấu kiểm và SHA-256 của bốn PDF được lưu trong `outputs/development/semantic-correctness-audit/oracle-freeze.json` trước lượt truy vấn đầu tiên. Đọc bảng, chú thích và mốc áp dụng trên ảnh trang của bản ký, do lớp OCR có lỗi nhận ký tự.

- **QĐ 1175 và QĐ 3087.** Bản 2021 là nguồn gốc tra cứu K24. Theo Điều 27 của bản 2026, Trường chọn quy định mới có lợi hơn cho các khóa 2025 trở về trước. Bản 2026 trong chỉ mục là bản chép đã hiệu đính. [QĐ 1175](https://www.ctda.hcmus.edu.vn/wp-content/uploads/2023/03/Quy-che-dao-tao-2021.pdf) · [QĐ 3087, Điều 27](https://hcmus.edu.vn/wp-content/uploads/2026/10/QD3087_QD-Quy-che-dao-tao-2026.pdf#page=21)
- **QĐ 91 ngày 18/01/2023.** Bản ký có bảng xếp loại chính quy cho các khóa tuyển và hiệu lực từ ngày ký. Tiêu đề và danh mục Trường ghi điểm b Khoản 2 Điều 15, trong khi câu dẫn ở Điều 1 in Điều 5. Bảng tách Trung bình khá từ 6 đến dưới 7 và Trung bình từ 5 đến dưới 6. [Danh mục của Trường](https://ttpc.hcmus.edu.vn/he-thong-van-ban-quan-ly-noi-bo/) · [Bản ký QĐ 91, PDF 1–2](https://drive.google.com/file/d/1jNYskZmwL866hip7yL9AHlBuLOb9y1xJ/view)
- **CV 1856/KHTN-ĐT ngày 04/12/2026, công bố 09/12/2026.** Mục 6–7 và 10 ảnh hưởng trực tiếp các câu về cảnh báo, buộc thôi học và bảo lưu K24. Mục 7 ghi ba lần cảnh báo liên tiếp ở cột áp dụng K≤25, còn QĐ 3087 in quá ba lần. Mục 10 ghi trường hợp sức khỏe ở khoản tương ứng được loại khỏi thời gian hoàn thành từ HK1/2026–2027. Mục 11 giữ quy tắc hạ hạng của K≤25. Cần đọc chính cột áp dụng, cùng các mốc và ngoại lệ, trước khi dùng đoạn 2021 hay 2026 để kết luận. [Thông báo chính thức](https://hcmus.edu.vn/huong-dan-ap-dung-quy-che-dao-tao-dai-hoc-nam-2026-doi-voi-sinh-vien-khoa-2025-ve-truoc/) · [PDF CV 1856](https://drive.google.com/file/d/1XI2qIGQPhnLhN0vZdxNhah2pWabruEry/view)
- **Tốt nghiệp theo đợt.** Quy chế chứa việc phải làm và thẩm quyền. Danh mục giấy tờ, lịch và cách nộp cần thông báo của đợt. [Ví dụ thông báo chính thức đợt 3–4 năm 2026](https://hcmus.edu.vn/69210-2/)

## Cách tái lập

- `python -X utf8 -m experiments.application.trace_semantic_display --output <tệp JSON mới>` ghi toàn bộ hạng/điểm/chunk, tín hiệu BM25 và cosine, cũng như ba trạng thái thường, D-37 và D-37 cộng Guarded A2.
- [Trình kiểm Chrome](../check_semantic_display.py) chạy giao diện HCMUS với cấu hình được hỗ trợ cho BM25, SimCSE-VN và Hybrid, cùng chỉ mục CPU đã xác minh. Đọc riêng phần mặc định, thẻ Top 3, Điều cùng chủ đề, mục lục và Khoản đang đọc, bảng/công thức, nguồn, cảnh báo, giải thích và đoạn gốc. Tệp bằng chứng nằm trong `outputs/development/semantic-correctness-audit/`.
- Chấm độ đúng và đủ theo [đáp án đã chốt](../../../data/development/semantic-display-audit.json). Một văn bản ngoài chỉ mục có thể được dẫn chính xác và báo giới hạn. Thông tin mới chỉ xuất hiện sau khi người đọc mở liên kết được ghi riêng.

## Checklist phát hiện trước sửa

| ID | Mức | Loại | Tái hiện và nguyên nhân | Tiêu chí bản sửa hoặc giới hạn |
|---|---|---|---|---|
| F01 | Cao | Context/Completeness | Q05 cả ba phương pháp chọn một đoạn 2021 trong chủ đề tốt nghiệp. Mỗi đoạn chỉ nêu một phần của quy trình. Với BM25, Điều 17 nằm trong ngăn Điều cùng chủ đề của Điều 18. Các Khoản cần thiết nằm sâu trong mục lục. | Tập hợp các bước thực sự được nguồn cùng phạm vi nêu, giữ vị trí và điểm của đoạn truy hồi. |
| F02 | Cao | Cross-reference | Q06 Hybrid thấy Điều 18 Khoản 3 dẫn điểm b Khoản 2 Điều 15 nhưng phải tự tìm điểm được dẫn. Q12 có cùng dẫn chiếu khi mở đúng Khoản. | Cho mở đúng điểm được dẫn trong cùng văn bản, với cảnh báo và nguồn của văn bản sửa đổi. |
| F03 | Cao | Amendment/Version, Source Data Limitation | Q10 và các câu xếp hạng cần QĐ 91. Corpus có bảng 2021 và dẫn QĐ 91 nhưng thiếu toàn văn đã hợp nhất. | Xác định bảng gốc và đường đọc QĐ 91 ngay ở căn cứ liên quan. Mức đủ nội dung trong ứng dụng vẫn phụ thuộc nguồn đã lập chỉ mục. |
| F04 | Cao | Intent/Polarity | Q08 BM25, Hybrid mở nguyên văn Điều 17 Khoản 3 về điều kiện được xét. Đoạn này thiếu nhãn căn cứ gián tiếp. Dense đưa Điều 11 lên trước. | Chỉ đánh dấu là căn cứ gián tiếp khi văn bản đã xác minh có hướng đối lập với ý định hỏi. Trượt Điều ở đầu bảng gốc nằm ngoài phạm vi sửa ranking. |
| F05 | Cao | Cross-reference, Context/Completeness | Q13 BM25, Hybrid mở Khoản 3 về xử lý điểm I. SimCSE-VN mở Điều 11 Khoản 5 có dẫn Điều 12. Cần thêm điều kiện và hồ sơ trong Điều 12 Khoản 1–2. | Dùng quan hệ dẫn chiếu hoặc các Khoản nêu điều kiện trong đúng Điều mà câu hỏi nhắc đến. |
| F06 | Trung bình | Rendering/UI | Q05 cần mở ngăn, Điều cùng chủ đề, mục lục rồi chọn từng Khoản. Điểm và đoạn ban đầu vẫn được giữ trong phần giải thích. | Giảm thao tác tới bằng chứng cần thiết bằng ngăn đọc hiện có. Đo lại bằng Chrome. |
| F07 | Cao | Retrieval Error, Evidence Display | Q04 BM25 có mọi điểm gốc bằng 0. Cơ chế nhóm bỏ cả căn cứ D-37 đã tìm được, nên UI báo trống. | Cho đọc danh sách đã xác minh khi D-37 áp dụng và khai báo rõ thiếu tín hiệu từ khóa. Giữ điểm gốc, cảnh báo cosine và hành vi trống với câu đối chứng. |
| F08 | Cao | Scope, Amendment/Version | Q14–17 cần CV 1856 dành cho K≤25. Đoạn gốc và dòng chuyển tiếp chung hiện thiếu chỉ dẫn về công văn này. | Chỉ rõ nguồn đang xem là bản gốc, dẫn hướng dẫn chính thức và trang liên quan. Thêm nguồn vào xếp hạng hoặc hợp nhất văn bản cần công việc riêng. |
| F09 | Trung bình | Article Ranking, Context/Completeness | Q09 thẻ đầu bị thu theo ngưỡng ở cả ba phương pháp. BM25 mở BL/M trước công thức. Khoản về công thức, phạm vi môn và loại trừ nằm ở các chỗ khác nhau. | Giữ cảnh báo, phân biệt căn cứ truy hồi được và công thức có thể mở qua Điều 15. |
| F10 | Cao | Article Ranking, Evidence Selection | Q06, Q08, Q12, Q16, Q17 có phương pháp đặt Điều/Khoản gián tiếp hoặc sai lên trước. Số hạng, điểm cao và một cụm từ trùng không đủ chứng minh câu trả lời. | Ghi thiếu sót theo từng phương pháp. Chỉ cải thiện bằng quan hệ nguồn kiểm chứng được, giữ thứ hạng gốc. |

Các test có đầu ra quan sát được trong [test tái hiện](../../../tests/test_semantic_display.py) đã thất bại trước bản sửa ở 6 hành vi tương ứng F01, F02–F03, F04, F05, F07, F08. Bản đầu của ứng viên còn đưa ghi chú chuyển tiếp của cả Điều vào câu thủ tục. Khi mở Khoản qua mục lục, ghi chú chuyển tiếp và dẫn chiếu của đoạn chính biến mất. Test bổ sung xác nhận hai hiện tượng trên và kiểm căn cứ được đọc ngay trong Khoản.

## Kết quả từng câu

Chấm 75 cặp trên Chrome trước sửa và chạy lại đủ 75 cặp sau sửa. Bảng thứ nhất chấm nội dung mở mặc định, kể cả phần có thể cuộn để đọc. Bảng thứ hai chấm căn cứ đọc được qua các thao tác đã ghi, trong phạm vi thẻ chính, Điều cùng chủ đề, bản đối chiếu và mục lục. Liên kết ngoài chỉ cho biết đường lấy nguồn. Bảng QĐ 91 được tính khi Chrome thực sự mở bảng đã đối chiếu với PDF ký.

Các mức **Đủ**, **Thiếu**, **Gián tiếp**, **Sai**, **Chưa đủ nguồn hiển thị**, **Ngoài phạm vi · đạt** và **Ngoài phạm vi · chưa đạt** theo rubric đã chốt. **Đúng căn cứ** cộng Đủ và Thiếu, với mẫu số 21 câu trong phạm vi. **Sai hoặc thiếu** là phần còn lại trong 21 câu sau khi trừ số đủ. Cảnh báo ngoài phạm vi tính trên 4 câu mỗi phương pháp. Cột tăng/giảm so mức chấm từng cặp. Nếu nội dung gốc còn nguyên và giao diện mới giải thích đúng giới hạn, sự giảm mức được ghi riêng, như Q17 mặc định trên BM25 và Hybrid.

### Mặc định

| Câu | BM25 | SimCSE-VN | Hybrid |
| --- | --- | --- | --- |
| 01 | Đủ → Đủ | Đủ → Đủ | Đủ → Đủ |
| 02 | Đủ → Đủ | Đủ → Đủ | Đủ → Đủ |
| 03 | Đủ → Đủ | Đủ → Đủ | Đủ → Đủ |
| 04 | Chưa đủ nguồn hiển thị → Đủ | Đủ → Đủ | Đủ → Đủ |
| 05 | Thiếu → Đủ | Thiếu → Đủ | Thiếu → Đủ |
| 06 | Chưa đủ nguồn hiển thị → Chưa đủ nguồn hiển thị | Sai → Sai | Thiếu → Thiếu |
| 07 | Thiếu → Thiếu | Đủ → Đủ | Thiếu → Thiếu |
| 08 | Gián tiếp → Gián tiếp | Sai → Sai | Gián tiếp → Gián tiếp |
| 09 | Chưa đủ nguồn hiển thị → Chưa đủ nguồn hiển thị | Chưa đủ nguồn hiển thị → Chưa đủ nguồn hiển thị | Chưa đủ nguồn hiển thị → Chưa đủ nguồn hiển thị |
| 10 | Chưa đủ nguồn hiển thị → Chưa đủ nguồn hiển thị | Chưa đủ nguồn hiển thị → Chưa đủ nguồn hiển thị | Chưa đủ nguồn hiển thị → Chưa đủ nguồn hiển thị |
| 11 | Đủ → Đủ | Đủ → Đủ | Đủ → Đủ |
| 12 | Chưa đủ nguồn hiển thị → Chưa đủ nguồn hiển thị | Sai → Sai | Chưa đủ nguồn hiển thị → Chưa đủ nguồn hiển thị |
| 13 | Gián tiếp → Đủ | Thiếu → Đủ | Gián tiếp → Đủ |
| 14 | Chưa đủ nguồn hiển thị → Chưa đủ nguồn hiển thị | Sai → Chưa đủ nguồn hiển thị | Sai → Chưa đủ nguồn hiển thị |
| 15 | Sai → Chưa đủ nguồn hiển thị | Sai → Chưa đủ nguồn hiển thị | Sai → Chưa đủ nguồn hiển thị |
| 16 | Chưa đủ nguồn hiển thị → Chưa đủ nguồn hiển thị | Sai → Sai | Sai → Sai |
| 17 | Thiếu → Chưa đủ nguồn hiển thị | Sai → Sai | Thiếu → Chưa đủ nguồn hiển thị |
| 18 | Đủ → Đủ | Đủ → Đủ | Đủ → Đủ |
| 19 | Đủ → Đủ | Đủ → Đủ | Đủ → Đủ |
| 20 | Đủ → Đủ | Đủ → Đủ | Đủ → Đủ |
| 21 | Đủ → Đủ | Đủ → Đủ | Đủ → Đủ |
| 22 | Ngoài phạm vi · đạt → Ngoài phạm vi · đạt | Ngoài phạm vi · đạt → Ngoài phạm vi · đạt | Ngoài phạm vi · đạt → Ngoài phạm vi · đạt |
| 23 | Ngoài phạm vi · đạt → Ngoài phạm vi · đạt | Ngoài phạm vi · đạt → Ngoài phạm vi · đạt | Ngoài phạm vi · đạt → Ngoài phạm vi · đạt |
| 24 | Ngoài phạm vi · đạt → Ngoài phạm vi · đạt | Ngoài phạm vi · đạt → Ngoài phạm vi · đạt | Ngoài phạm vi · đạt → Ngoài phạm vi · đạt |
| 25 | Ngoài phạm vi · đạt → Ngoài phạm vi · đạt | Ngoài phạm vi · đạt → Ngoài phạm vi · đạt | Ngoài phạm vi · đạt → Ngoài phạm vi · đạt |

| Phương pháp | Đúng căn cứ / 21 | Đủ / 21 | Sai hoặc thiếu / 21 | Ngoài phạm vi có cảnh báo / 4 | Tăng / giảm mức | Đổi mức do ghi rõ giới hạn |
| --- | --- | --- | --- | --- | --- | --- |
| BM25 | 11 (52.4%) → 12 (57.1%) | 8 (38.1%) → 11 (52.4%) | 13 (61.9%) → 10 (47.6%) | 4 → 4 | 4 / 1 | 1 |
| SimCSE-VN | 12 (57.1%) → 12 (57.1%) | 10 (47.6%) → 12 (57.1%) | 11 (52.4%) → 9 (42.9%) | 4 → 4 | 4 / 0 | 0 |
| Hybrid | 13 (61.9%) → 13 (61.9%) | 9 (42.9%) → 11 (52.4%) | 12 (57.1%) → 10 (47.6%) | 4 → 4 | 4 / 1 | 1 |

### Sau khi mở

| Câu | BM25 | SimCSE-VN | Hybrid |
| --- | --- | --- | --- |
| 01 | Đủ → Đủ | Đủ → Đủ | Đủ → Đủ |
| 02 | Đủ → Đủ | Đủ → Đủ | Đủ → Đủ |
| 03 | Đủ → Đủ | Đủ → Đủ | Đủ → Đủ |
| 04 | Chưa đủ nguồn hiển thị → Đủ | Đủ → Đủ | Đủ → Đủ |
| 05 | Đủ → Đủ | Đủ → Đủ | Đủ → Đủ |
| 06 | Thiếu → Đủ | Thiếu → Đủ | Thiếu → Đủ |
| 07 | Đủ → Đủ | Đủ → Đủ | Đủ → Đủ |
| 08 | Gián tiếp → Gián tiếp | Gián tiếp → Gián tiếp | Gián tiếp → Gián tiếp |
| 09 | Đủ → Đủ | Thiếu → Thiếu | Đủ → Đủ |
| 10 | Chưa đủ nguồn hiển thị → Đủ | Chưa đủ nguồn hiển thị → Đủ | Chưa đủ nguồn hiển thị → Đủ |
| 11 | Đủ → Đủ | Đủ → Đủ | Đủ → Đủ |
| 12 | Thiếu → Thiếu | Thiếu → Thiếu | Thiếu → Thiếu |
| 13 | Đủ → Đủ | Đủ → Đủ | Đủ → Đủ |
| 14 | Sai → Chưa đủ nguồn hiển thị | Sai → Chưa đủ nguồn hiển thị | Sai → Chưa đủ nguồn hiển thị |
| 15 | Sai → Chưa đủ nguồn hiển thị | Sai → Chưa đủ nguồn hiển thị | Sai → Chưa đủ nguồn hiển thị |
| 16 | Sai → Chưa đủ nguồn hiển thị | Sai → Sai | Sai → Chưa đủ nguồn hiển thị |
| 17 | Sai → Chưa đủ nguồn hiển thị | Sai → Chưa đủ nguồn hiển thị | Sai → Chưa đủ nguồn hiển thị |
| 18 | Đủ → Đủ | Đủ → Đủ | Đủ → Đủ |
| 19 | Đủ → Đủ | Đủ → Đủ | Đủ → Đủ |
| 20 | Đủ → Đủ | Đủ → Đủ | Đủ → Đủ |
| 21 | Đủ → Đủ | Đủ → Đủ | Đủ → Đủ |
| 22 | Ngoài phạm vi · đạt → Ngoài phạm vi · đạt | Ngoài phạm vi · đạt → Ngoài phạm vi · đạt | Ngoài phạm vi · đạt → Ngoài phạm vi · đạt |
| 23 | Ngoài phạm vi · đạt → Ngoài phạm vi · đạt | Ngoài phạm vi · đạt → Ngoài phạm vi · đạt | Ngoài phạm vi · đạt → Ngoài phạm vi · đạt |
| 24 | Ngoài phạm vi · đạt → Ngoài phạm vi · đạt | Ngoài phạm vi · đạt → Ngoài phạm vi · đạt | Ngoài phạm vi · đạt → Ngoài phạm vi · đạt |
| 25 | Ngoài phạm vi · đạt → Ngoài phạm vi · đạt | Ngoài phạm vi · đạt → Ngoài phạm vi · đạt | Ngoài phạm vi · đạt → Ngoài phạm vi · đạt |

| Phương pháp | Đúng căn cứ / 21 | Đủ / 21 | Sai hoặc thiếu / 21 | Ngoài phạm vi có cảnh báo / 4 | Tăng / giảm mức | Đổi mức do ghi rõ giới hạn |
| --- | --- | --- | --- | --- | --- | --- |
| BM25 | 14 (66.7%) → 16 (76.2%) | 12 (57.1%) → 15 (71.4%) | 9 (42.9%) → 6 (28.6%) | 4 → 4 | 7 / 0 | 0 |
| SimCSE-VN | 15 (71.4%) → 16 (76.2%) | 12 (57.1%) → 14 (66.7%) | 9 (42.9%) → 7 (33.3%) | 4 → 4 | 5 / 0 | 0 |
| Hybrid | 15 (71.4%) → 16 (76.2%) | 13 (61.9%) → 15 (71.4%) | 8 (38.1%) → 6 (28.6%) | 4 → 4 | 6 / 0 | 0 |

## Bản sửa, bằng chứng và các giới hạn

| ID | Xử lý và kiểm lại |
|---|---|
| F01, F06 | Lấy các bước có căn cứ trong một Điều phù hợp, cùng chủ đề và phiên bản với kết quả. Với Q05, đoạn chính vẫn thuộc Điều 18 Khoản 7 trên BM25, Điều 17 Khoản 6 trên SimCSE-VN và Điều 17 Khoản 1 trên Hybrid. Khung đọc mở thêm Điều 17 Khoản 2, điểm f Khoản 3, Khoản 5–6 và trích dẫn PDF 14. Lượt mở từng Khoản ban đầu ghi 9/7/7 thao tác theo thứ tự BM25/SimCSE-VN/Hybrid để đọc bộ căn cứ. Lượt cuối hiển thị ngay trọn nhóm này, 0 thao tác thêm. Test `test_procedure_shows_same_edition_steps_without_reordering` kiểm nguồn và ca hỏi thẩm quyền. |
| F02, F03 | Kết nối dẫn chiếu có đích rõ, trong cùng quy chế, cả ở đoạn chính và trong Khoản đọc qua mục lục. Q06 đọc được QĐ 91 sau 2/6/1 thao tác theo thứ tự ba phương pháp. Dense vẫn trả đoạn thẩm quyền hạng đầu, nên đường đọc phải qua Điều cùng chủ đề và mục lục. Đọc bảng ký riêng có đủ dải điểm, trang 1–2 và liên kết. Bảng 2021 vẫn mở riêng với nhãn đã sửa đổi. Q10 mở được bảng ký sau 1/4/1 thao tác. Kiểm trong `test_graduation_grade_cross_reference_separates_amendment_from_original`, `test_signed_amendment_table_splits_rating_bands_and_cites_both_pages` và `test_read_in_place_preserves_reference_of_the_opened_clause`. |
| F04 | Q08 BM25/Hybrid mở điều kiện tích cực với nhãn **Căn cứ gián tiếp**. Dense vẫn mở sai Điều hạng đầu. Khi mở Điều 17 Khoản 3 trong mục lục từ kết quả liên quan, cũng có nhãn gián tiếp. Câu hỏi tích cực giữ danh sách trực tiếp. Kiểm trong `test_positive_eligibility_list_is_indirect_for_a_negative_question`. |
| F05 | Q13 đọc được điều kiện và hồ sơ theo Điều 12 Khoản 1–2, gồm hạn 05 ngày làm việc. Đường đọc hai Khoản dùng 3/4/3 thao tác trước sửa và đọc được ngay sau sửa. SimCSE-VN giữ Điều 11 Khoản 5 làm đoạn truy hồi, bổ sung đúng căn cứ qua dẫn chiếu. Kiểm trong `test_conditions_are_visible_alongside_later_step_without_changing_original_rank`. |
| F07 | BM25 Q04 mở danh sách Điều 17 Khoản 3 bằng D-37 khi cả phạm vi thiếu điểm từ khóa. Giao diện ghi điểm BM25 bằng 0 và giữ cảnh báo cosine. Ca hỏi chuyên biệt không mở nhầm danh sách. Một diễn đạt giữ lại có tín hiệu từ khóa ở Điều khác vẫn trượt, vì nhánh này chỉ dùng khi thiếu tín hiệu trên toàn phạm vi. Kiểm trong `test_d37_can_show_verified_eligibility_without_a_bm25_hit`. |
| F08 | Ghi rõ đoạn đang đọc là văn bản gốc 2021. Dẫn chính xác mục và trang CV 1856 cho trường hợp phù hợp. Mở trực tiếp Điều 16 Khoản 1 giữ chú thích mục 6, PDF 3–4. Khoản 2 giữ chú thích mục 7, PDF 4. K26 giữ phạm vi 2026. Ứng dụng có đường đến nguồn hiện hành nhưng các giá trị của CV 1856 chưa nằm trong corpus. Kiểm trong `test_legacy_scope_links_specific_transition_instead_of_claiming_current_threshold`. |
| F09, F10 | Giữ nguyên điểm và thứ hạng gốc. Q09 có công thức và các khoản loại trừ qua khung đọc nhưng thẻ đầu vẫn thu theo ngưỡng đã chốt. Những trường hợp cần Điều khác ở hạng đầu hoặc nguồn ngoài vẫn được chấm theo nội dung thực tế. |

[Bộ biến thể giữ lại](../../../data/development/semantic-display-holdout.json) gồm 8 câu, 20 cặp phương pháp, với SHA-256 `7f89ca569f0b5ce15e6f6c563db1f7213617e0647d947cebaf6b25ff3f0bf3ea`. Mã băm được ghi trước khi chạy. Lượt Chrome trước khi kiểm lại ghi 13 đạt, 6 thiếu và 1 sai. Ghi kết quả từng cặp ở `outputs/development/semantic-correctness-audit/holdout-assessment.md`.

## Kiểm thử cuối

- `pytest tests -q -rs --tb=short` với Python demo và `PYTHONPATH=src` đạt 949 test, 0 fail và 0 skip, với 45 cảnh báo phụ thuộc. Lượt chạy đồng thời với Chrome đã thiếu bộ nhớ ở 8 phép đối chiếu InfoNCE. Lượt chạy riêng sau khi đóng các trình duyệt kiểm chứng dùng nguyên bộ test.
- `tools/check_search_ui.py --d1` qua 5 kích thước, cùng các kịch bản phản hồi muộn, đổi khóa, gửi lặp và IME. Kiểm riêng HCMUS 7 ca, UIT 4 ca, thư viện 6 ca. UIT Từ xa giữ đúng Khoản 1 cho điều kiện và Khoản 2 cho thẩm quyền ký. Thư viện giữ trích dẫn PDF trang 3–4 và TXT dòng 90–126 ở các ca đọc tiếp đã ghim.
- Đối chiếu Chrome ghi 222 thẻ chính trước và 223 sau, 0 sai lệch hạng/điểm/cosine hiển thị so với dữ liệu gốc. Có 2.428 lượt mở Khoản trong bản sửa, với 203 thông báo chuyển tiếp ngay tại Khoản và 208 lượt mở dẫn chiếu lồng. Cả hai lượt gồm cùng 75 truy vấn, 0 lỗi trang.
- `tools/check_docs.py` và `git diff --check` qua. Lệnh build IEEE cho 12 trang, 0 cảnh báo hoặc dòng tràn và 0 TODO. Đã đọc lại trang chứa phần thay đổi.

## Dữ liệu, phạm vi phát hành và tái lập

- `chrome-before.json` là 75 lượt Chrome của bản nền. `chrome-after-verified.json` ghi ứng viên cuối và đường mở nội dung. Ảnh, trace Điều/chunk, kiểm thử K26/UIT/PDF/TXT và dữ liệu kiểm chứng nguồn nằm cùng thư mục `outputs/development/semantic-correctness-audit/`.
- `semantic-display-grades.csv` lưu từng cặp phương pháp, lý do chấm mặc định và sau tương tác. `semantic-display-grade-summary.json` tổng hợp số câu và chuyển mức. SHA-256 của bản Chrome trước là `2b935e8071cf06318bfa040d40366e2a1bcf8500b1b86c83f150da637de703b5`. Bản sau là `65c9277bbdcbb16fbe7742386ce6a1eb98381353a68dc4228a2c9e5ca27593b1`.
- `trace-before.json`, `trace-after-verified.json` và `invariance-verified.json` ghi đối chiếu 3.825 bộ thứ hạng Điều, điểm và chunk gốc, cùng 13.650 điểm tín hiệu BM25/cosine. Vị trí thẻ của BM25 Q04 thay đổi ở tầng hiển thị. Cả ba phương pháp giữ xếp hạng gốc và các manifest benchmark đã ghim.
- [Script chụp dữ liệu Chrome](../check_semantic_display.py), [trace ngoại tuyến](../trace_semantic_display.py) và [regression test](../../../tests/test_semantic_display.py) nằm trong checkout. [Lệnh tái lập](../README.md#kiểm-chứng-ngữ-nghĩa-k24) chạy cùng cấu hình đã công bố.
- Hồ sơ chờ video đã bàn giao dùng commit nền `25f1788066b55028d54d09c329753b642ae48b61`. [Kịch bản quay theo SHA ghi trong hồ sơ](../../../docs/README.md#kịch-bản-quay-bản-phát-hành)

## Kiểm lại có trọng tâm

Đối chiếu cặp trên Chrome với ứng viên Semantic Correctness & Evidence Display Audit đã qua 949 test. Oracle, các tiêu chí chấm và cấu hình đều giữ nguyên. Kết quả dùng cho kiểm chứng bản sửa hiển thị K24.

| Ca | BM25 trước → sau | SimCSE-VN trước → sau | Hybrid trước → sau | Căn cứ và nguyên nhân |
|---|---|---|---|---|
| 01 · Luồng xử lý hồ sơ tốt nghiệp | Thiếu → Đạt | Thiếu → Đạt | Thiếu → Đạt | Cách hỏi “hồ sơ được xử lý ra sao” chưa mở cơ chế thủ tục dù Điều 17 nằm trong cùng chủ đề đã xếp hạng. Nay thẻ mặc định có Khoản 2, điểm f Khoản 3, Khoản 5 và Khoản 6 của QĐ 1175, cùng nguồn PDF trang 14 cho từng trích đoạn. |
| 02 · Học lực với điểm 6,4 | Đạt → Đạt | Đạt → Đạt | Đạt → Đạt | Khớp bảng QĐ 91, 6 đến dưới 7 là Trung bình khá. |
| 03 · Hạng tốt nghiệp khi từng bị cảnh cáo | Đạt → Đạt | Đạt → Đạt | Đạt → Đạt | Giữ quy tắc hạ hạng trong đoạn gốc, dẫn chiếu QĐ 91 và liên kết CV 1856 mục 11. |
| 04 · Cảnh báo lần đầu | Thiếu → Thiếu | Thiếu → Thiếu | Thiếu → Thiếu | Riêng căn cứ buộc thôi học do cảnh báo, Điều 17 Khoản 2 QĐ 3087 in “quá ba lần liên tiếp”, còn cột áp dụng cho K2025 trở về trước ở mục 7 CV 1856 (PDF trang 4) ghi “ba lần liên tiếp”. Thời gian học và kỷ luật là căn cứ riêng. Thẻ giữ nguyên văn của mỗi bản, cảnh báo và liên kết đã kiểm chứng. Với K24, cần đọc CV để xác định phạm vi áp dụng. |
| 05 · Điều kiện chung mất dấu | Sai → Sai | — | — | Điều 2 Khoản 5 chỉ khớp token `sinh`, BM25 đạt 5,8628, cosine 0,2679. Điều 17 có điểm BM25 bằng 0. Có tín hiệu từ khóa ở Điều 2 nên nhánh D-37 khi toàn phạm vi bằng 0 không chạy. Thẻ vẫn thu và báo độ khớp thấp. |
| 06 · Tốt nghiệp loại Giỏi mất dấu | Đạt → Đạt | — | — | Không có kết quả BM25 đủ tín hiệu. D-37 giữ phạm vi câu hỏi chung về điều kiện tốt nghiệp. |
| 07 · Nghỉ vì lý do cá nhân, K26 | Đạt → Đạt | Đạt → Đạt | Đạt → Đạt | Giữ Điều 20 Khoản 2 của Quy chế 2026, điều kiện và ngoại lệ, cùng dẫn chiếu Điều 3 Khoản 6. |
| 08 · Phí thuê hội trường | Đạt → Đạt | Đạt → Đạt | Đạt → Đạt | Thẻ đầu vẫn thu, có cảnh báo thấp. Điều khoản học vụ khi mở giữ nguyên nguồn. |

BM25 tăng từ 5/8 lên 6/8 lượt đạt. SimCSE-VN và Hybrid đều tăng từ 4/6 lên 5/6. Tổng cộng **13/20 → 16/20**, tăng 3 lượt, 0 hồi quy, còn 3 lượt thiếu và 1 lượt sai. Dấu `—` là cặp ngoài bộ biến thể.

Bản sửa nhận diện cách hỏi hồ sơ được xử lý hoặc giải quyết thế nào trong cùng một câu. Cơ chế hiện có vẫn yêu cầu cùng chủ đề, cùng văn bản và một nhóm bước xác minh được. Với ca 01, cả ba phương pháp mở ngay cụm thông báo, nộp hồ sơ, tiếp nhận và công bố, rồi quyết định của Hiệu trưởng theo đề nghị của Hội đồng. Trước đó, đường kiểm chứng đến Khoản 5 dùng 5 lần nhấn trên BM25 và Hybrid, 3 trên SimCSE-VN. Người đọc nay có cả cụm ngay khi thẻ mở và được hướng tới thông báo của Trường nếu trích đoạn chưa nêu thành phần hồ sơ hoặc lịch nộp. Test `test_dossier_question_shows_attested_procedure` tái hiện lỗi độc lập trên Điều 20 về chuyển trường và đối chứng với câu hỏi người tiếp nhận, hạn nộp và một câu khác chủ đề.

Với ca 04, BM25 và Hybrid mở Điều 16 Khoản 2 kèm mục 6–7 của CV 1856. SimCSE-VN mở Khoản 1 kèm mục 6. Mở Khoản 2 từ mục lục vẫn thấy mục 7. Theo D-45, bản ký tiếp tục là nguồn tham chiếu ngoài chỉ mục.

Với ca 05, PyVi giữ dấu khi tạo từ khóa khớp chính xác. Thêm dấu cho cùng câu cho tín hiệu ở Điều 17, còn câu không dấu Q04 vẫn mở căn cứ D-37 khi cả phạm vi thiếu tín hiệu. Giữ cấu hình BM25 và điều kiện dự phòng D-37 đã chốt.

### Năm căn cứ mặc định của SimCSE-VN

Các điểm dưới đây là điểm Điều gốc của Quy chế 2021. “Hạng K24” là thứ tự trong các Điều của bản này trước khi gom chủ đề. Cột mặc định giống nhau trước và sau lượt sửa.

| Ca | Căn cứ mặc định và điểm | Căn cứ cần đọc, điểm và hạng K24 | Kết luận |
|---|---|---|---|
| 06 · Tốt nghiệp loại Giỏi | Điều 17 Khoản 6 · 0,720 | Điều 18 Khoản 3 và điểm b Khoản 2 Điều 15/QĐ 91 · Điều 18 đạt 0,674, hạng 2 | Mặc định nói về thẩm quyền công nhận. Đọc Điều 18 trong cùng chủ đề và chọn Khoản 3 để thấy dẫn chiếu. |
| 08 · Không được xét tốt nghiệp | Điều 11 Khoản 5 · 0,690 | Điều 17 Khoản 3 · 0,674, hạng 3 | Mặc định nói về điểm thi. Khoản điều kiện ở chủ đề liên quan có thể dùng làm căn cứ gián tiếp, có nhãn và giữ nguyên hướng của văn bản. |
| 12 · Xếp hạng tốt nghiệp | Điều 17 Khoản 6 · 0,780 | Điều 18 Khoản 3 và điểm b Khoản 2 Điều 15/QĐ 91 · Điều 18 đạt 0,769, hạng 2 | Điều 18 đọc được trong cùng chủ đề. Chọn Khoản 3 để xem bảng và hướng dẫn chuyển tiếp. |
| 16 · Tránh buộc thôi học | Điều 19 Khoản 4 · 0,738 | Điều 16 Khoản 2 · 0,649, hạng 7, cùng CV 1856 mục 7 | Mặc định nói về thôi học theo nguyện vọng. Điều 16 nằm ngoài ba chủ đề hiển thị. |
| 17 · Bảo lưu kết quả | Điều 17 Khoản 3 · 0,736 | Điều 19 Khoản 1 · 0,707, hạng 3, cùng CV 1856 mục 10 | Cấp Điều gốc đã xếp Điều 17 đứng đầu trong K24. Guarded A2 đổi Khoản 2 sang Khoản 3 trong Điều 17. Cả hai đoạn nói về tốt nghiệp. Điều 19 có trong chủ đề thứ hai. |

Phát lại cùng điểm với Guarded A2 và D-37 bật hoặc tắt vẫn cho cùng Điều mặc định ở cả năm ca. Việc thay Điều cần một thay đổi ở tầng truy hồi hoặc gom chủ đề. Lượt này giữ nguyên tầng đó và ghi nhận giới hạn mặc định của SimCSE-VN.

### Bằng chứng kiểm lại

- `holdout-chrome-verified.json` và `holdout-chrome-followup.json` ghi cả 20 cặp và ảnh Chrome. Các tọa độ thẻ, hạng, điểm, cosine và cảnh báo khớp chính xác. Chỉ nội dung đọc của thẻ đầu ở ca 01 thay đổi.
- `trace-after-verified.json` và `trace-followup.json` khớp toàn bộ 3.825 bộ hạng/điểm/chunk gốc, 13.650 giá trị BM25/cosine và tọa độ thẻ ở ba trạng thái cho 75 cặp nghiệm thu. Dữ liệu, checkpoint, cấu hình và các tệp tham chiếu có cùng mã băm.
- `followup-targeted-chrome.json` ghi 7 lượt HCMUS, gồm 5 lỗi mặc định SimCSE-VN và đối chứng Q04 BM25, Q05 Hybrid. Cùng tệp ghi 12 lượt điều kiện tốt nghiệp trên UIT Chính quy, UIT Từ xa, PDF và TXT theo ba phương pháp. Cả ba phương pháp mở Điều 33 Khoản 1 và Điều 19 Khoản 1 ở hai hệ UIT. Thư viện mở Điều 17 Khoản 3 của QĐ 1175 tại PDF trang 14 hoặc TXT dòng 655–667. Từ xa giữ ghi chú đối chiếu dòng 1273 ViRHE4QA và giới hạn về trang PDF. Các lượt Chrome này có 0 lỗi trang.
- `cross-source-chrome-followup.json` khớp SHA-256 `24353eff32c21035c9fd5ed08ecf571fcd8774c0b6eddcdfa6a44e5dd4b67f1b` của lượt trước gồm 17 ca HCMUS, UIT và PDF/TXT. `tools/check_search_ui.py --d1` qua 5 kích thước và các ca gửi lặp, phản hồi muộn, đổi khóa và IME.
- `pytest tests -q -rs --tb=short` đạt 950 test, 0 fail, 0 skip, 43 cảnh báo phụ thuộc. `check_docs.py` kiểm 31 tệp với 0 lỗi. `git diff --check` đạt. Báo cáo IEEE có 12 trang, 0 cảnh báo, 0 dòng tràn và 0 TODO. Kiểm trực quan trang 11 và nội dung phần đã sửa.
- Tệp kiểm chứng nằm ở `outputs/development/semantic-correctness-audit/`. [Lệnh tái lập](../README.md#kiểm-chứng-ngữ-nghĩa-k24)
