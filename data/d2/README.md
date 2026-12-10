# D2: bộ test quy chế đào tạo của Trường ĐH KHTN (HCMUS)

D2 là bộ câu hỏi kiểu sinh viên do nhóm xây dựng về quy chế đào tạo của trường mình và **chỉ dùng để test**. Quyết định D-17 nằm trong [PROJECT.md §8.3](../../docs/application/PROJECT.md#83-decision-log). Quy tắc gán nhãn nằm trong [PROJECT.md §6.2](../../docs/application/PROJECT.md#62-tiền-xử-lý-gán-nhãn-và-chia-dữ-liệu).

Việc thử cải tiến cách chọn Khoản và cảnh báo dùng một đợt câu hỏi HCMUS riêng. [Dữ liệu phát triển và cách loại trùng với D2](../../experiments/application/clause-scope-comparison.md#dữ-liệu-phát-triển-và-nhãn-giữ-kín)

D2 bù ba chỗ D1 (ViRHE4QA) không có:
- Câu hỏi diễn đạt khác văn bản. Câu hỏi D1 được viết từ chính văn bản, nên trùng từ nhiều.
- Câu hỏi ngoài phạm vi, để đo cảnh báo độ tin cậy.
- Văn bản thật của trường mình, có số hiệu, ngày ban hành và hiệu lực, để ứng dụng hiển thị đúng phiên bản.

## Bộ D2 công khai

Đường dẫn dành cho giảng viên trong bài nộp là [thư mục D2 công khai của Nhóm 14 trên Google Drive](https://drive.google.com/drive/folders/1ZYuuuSYIx_ofhoVaXpz-S7e1TYIJkI5d).

Thư mục có một tệp `HCMUS-D2-Group14-2026-11-26.zip`. Bốn tệp dữ liệu gồm câu hỏi và nhãn đã chốt (`queries_d2.jsonl`), bảng đối ứng Điều–chủ đề (`article_map.tsv`), metadata nguồn (`documents.yaml`) và chữ QĐ 1175 (`Quy_che_dao_tao_2021_QD1175.txt`). Chúng giữ nguyên byte từ [phiên bản dùng để đóng gói](https://github.com/AIVIETNAM-AIO-Heart208/UniSearch-SimCSE/tree/bf0ba9537d9762e50c67d1cc98ba3af401764183/data/d2).

Ngày 26/11 và 27/11/2026, nhóm đã mở thư mục và tải ZIP khi chưa đăng nhập. SHA-256 của tệp tải về là `0681d80829eea1895912074999315b92e05d5796b407d5c5099dcffd6bb3b653`. Sau khi giải nén, chạy `sha256sum -c SHA256SUMS.txt` trong Git Bash từ thư mục chứa bảng mã để kiểm bốn tệp dữ liệu và hướng dẫn đọc.

## Corpus: 2 văn bản, 51 Điều

| doc_id | Văn bản | Số Điều | Văn bản dùng làm corpus |
|---|---|---|---|
| `hcmus-qcdt-2021` | Quy chế đào tạo trình độ đại học, QĐ 1175/QĐ-KHTN ngày 24/9/2021 | 24 | Nguyên văn, trích từ PDF có lớp chữ (công khai) |
| `hcmus-qcdt-2026` | Quy chế đào tạo trình độ đại học, QĐ 3087/QĐ-KHTN ngày 29/9/2026 | 27 | Bản ChatGPT chép từ scan, nhóm làm sạch lỗi OCR; **không phải nguyên văn** |

**Vì sao giữ cả hai phiên bản:**
- QĐ 3087 thay thế QĐ 1175.
- Theo Điều 27 của quy chế 2026, quy chế mới áp dụng cho các khóa tuyển từ năm học 2026–2027. Với khóa tuyển sinh từ năm 2025 trở về trước, Trường lựa chọn áp dụng quy định mới có lợi hơn cho người học.
- Người dùng thật của ứng dụng (sinh viên K21–K25) vì vậy cần tra được cả hai văn bản và biết mỗi Điều thuộc phiên bản nào.

Chỉ các Điều của quy chế được đưa vào corpus. File 2026 có kèm Quyết định ban hành (3 Điều); ba Điều này không được đưa vào, để số Điều không bị trùng. File PDF 2021 chỉ có phần quy chế.

Số hiệu, ngày ban hành, phạm vi áp dụng, tình trạng thay thế, nguồn và mã kiểm tra SHA-256 của từng văn bản nằm trong [documents.yaml](documents.yaml).

## Nguồn bổ sung dùng trong giao diện

- [Bảng hiển thị theo QĐ 91](hcmus-amendment-display.json) ghi riêng các dải điểm đã đối chiếu với PDF ký ngày 18/01/2023. Tiêu đề và danh mục của Trường chỉ điểm b Khoản 2 Điều 15, còn câu dẫn ở Điều 1 của bản ký in Điều 5. Giao diện giữ bảng gốc 2021 với nhãn lịch sử và dẫn bản ký để người đọc kiểm hai trang của bảng sửa đổi. [Danh mục văn bản của Trường](https://ttpc.hcmus.edu.vn/he-thong-van-ban-quan-ly-noi-bo/)
- [Dẫn chiếu Công văn 1856](hcmus-transition-links.json) ghi vị trí và liên kết hướng dẫn của Trường cho K2025 trở về trước. Ứng dụng dẫn mục và trang đã kiểm chứng. Công văn tiếp tục là nguồn tham chiếu ngoài chỉ mục. Đối với K24, cần đọc cột áp dụng trong công văn cùng điều khoản gốc để xác định điều kiện đang áp dụng. [Thông báo công bố ngày 09/12/2026](https://hcmus.edu.vn/huong-dan-ap-dung-quy-che-dao-tao-dai-hoc-nam-2026-doi-voi-sinh-vien-khoa-2025-ve-truoc/)

Hai tệp này phục vụ phần đọc. Chuẩn bị corpus và đánh giá D2 tiếp tục dùng các nguồn đóng băng. [Kiểm chứng nguồn và hiển thị](../../experiments/application/results/semantic-display-audit.md)

## Đối ứng 2021 ↔ 2026

[article_map.tsv](article_map.tsv) gộp 51 Điều thành 26 chủ đề. **Đã duyệt ngày 24/11 (D-18)** sau khi đối chiếu nội dung các cặp có tiêu đề khác nhau. Git giữ nguyên byte CRLF của bảng để SHA-256 trong [kết quả D2](../../experiments/application/results/D2/summary.json) kiểm được trên cả Windows và Linux.
- 22 chủ đề có ở cả hai bản; 4 Điều chỉ có ở bản 2026 (Điều 2, 9, 24, 26).
- Bảng được dựng từ tiêu đề Điều; ba cặp khó (Điều 4, 5, 24 của bản 2021) đã đối chiếu thêm nội dung. Script dựng bảng (`build_article_map.py`, kiểm mỗi Điều xuất hiện đúng một lần) ở `data/raw/d2/verification/scripts/`.
- T02, T09, T16 gộp hai Điều của **cùng một** phiên bản (một bản tách thành hai Điều nội dung mà bản kia gộp trong một Điều). Đã đối chiếu nội dung và giữ (D-18).
- **Cách dùng** (PROJECT.md §5.3, §6.3):
  - Khi hiển thị, các Điều cùng chủ đề gộp thành một kết quả; khóa tuyển sinh quyết định bản hiển thị. [Quy tắc theo khóa](../../apps/README.md#tra-cứu-hcmus)
  - Khi đánh giá, D2 báo hai mức. **Theo Điều** là mức chặt, không gộp. **Theo chủ đề** khớp với giao diện nhưng dễ hơn: Điều của phiên bản kia hoặc Điều cùng chủ đề cũng được tính đúng. Luôn báo cả hai mức, không báo mức theo chủ đề một mình.

## File

Sau khi giải nén hồ sơ chờ video hoặc gói nộp, các đường dẫn dưới đây tính từ thư mục `source/`. Cả hai gói chứa bản chép hiệu đính dùng để lập chỉ mục và corpus đủ hai quy chế. [Nội dung gói và cách kiểm SHA-256](../../docs/README.md#báo-cáo-và-video)

| File | Nội dung | Trong Git? |
|---|---|---|
| `data/d2/README.md`, `data/d2/documents.yaml`, `data/d2/article_map.tsv` | Mô tả D2, thông tin văn bản, đối ứng Điều 2021 ↔ 2026 | Có |
| `data/d2/Quy_che_dao_tao_2021_QD1175.txt` | Chữ trích từ PDF công khai, dùng làm corpus 2021. `.gitattributes` giữ nguyên byte để sha256 khớp | Có |
| `data/raw/d2/Quy_che_dao_tao_2021_QD1175.pdf` | Bản PDF công khai (tải lại từ `source_url`) | Không (`data/raw/` bị bỏ qua) |
| `data/raw/d2/Quy_che_dao_tao_2026_QD3087.md` | Bản ChatGPT chép từ scan (bản gốc, giữ nguyên) | Không |
| `data/raw/d2/Quy_che_dao_tao_2026_QD3087_clean.md` | Bản sau hai lượt làm sạch, đầu vào của `prepare_2026.py` | Không |
| `data/raw/d2/Quy_che_dao_tao_2026_QD3087_verified.md` | Bản dùng để lập chỉ mục sau khi hiệu đính theo PDF đã ký | Không |
| [prepare_2026.py](prepare_2026.py) | Tạo bản hiệu đính và kiểm SHA-256 đầu vào, đầu ra | Có |
| `data/raw/d2/Quy_che_dao_tao_2026_QD3087_corrections.md` | Nhật ký 165 chỗ sửa (hai lượt) | Không |
| `data/raw/d2/verification/` | Đầu vào, script và kết quả kiểm chứng bản chép 2026 và bảng đối ứng | Không |
| [queries_d2.jsonl](queries_d2.jsonl) | Bộ câu hỏi và nhãn D2 đã chốt để đánh giá | Có |

Chữ QĐ 1175 có trong Git. QĐ 3087 đã có [PDF chính thức của Trường](https://www.hcmus.edu.vn/wp-content/uploads/2026/10/QD3087_QD-Quy-che-dao-tao-2026.pdf). Khi chia sẻ, dẫn tới PDF này. Bản ChatGPT chép từ scan và nhóm làm sạch dùng để lập chỉ mục, nộp kèm trong `[Group14].zip` theo D-18.

Từ gốc repo, chạy `python data/d2/prepare_2026.py` khi đã có bản `_clean.md` trong `data/raw/d2/`. Đường dẫn và SHA-256 của PDF chính thức, bản đầu vào và bản dùng để lập chỉ mục nằm trong [documents.yaml](documents.yaml). Các hiệu đính gồm mốc tín chỉ làm khóa luận (Điều 12), thành phần hội đồng (Điều 13), cách xếp loại (Điều 16) và số lần cảnh báo liên tiếp (Điều 17).

Dùng [lệnh `prepare-hcmus`](../../experiments/external_dataset/README.md#lệnh-chuẩn-bị-hcmus-và-đánh-giá-d2) để tạo `data/processed/d2/corpus.jsonl` từ hai nguồn đã kiểm SHA-256 và checkpoint đã ghim. Git bỏ qua file corpus đã xử lý.

## Câu hỏi và nhãn D2 đã chốt

- **Bộ đánh giá** gồm 106 câu, với 86 câu có đáp án trong ít nhất một quy chế và 20 câu ngoài phạm vi. Ngày chốt và SHA-256 của [queries_d2.jsonl](queries_d2.jsonl) nằm ở mục `test_queries` trong [documents.yaml](documents.yaml). Nhóm chốt nhãn trước khi xem dự đoán trên D2.
- **Nguồn câu hỏi** gồm 55 câu Huy tự soạn (45 trong phạm vi, 10 ngoài phạm vi) và 51 câu Minh duyệt từ [bản nháp do trợ lý soạn](queries_draft.jsonl) (41 trong phạm vi, 10 ngoài phạm vi). [Bản dành cho lượt gán nhãn độc lập của Huy](queries_blind.jsonl) trộn 51 câu với seed 42 và dùng mã rà soát. Khi đối chiếu hai lượt, nhóm ghép theo nguyên văn câu hỏi và giữ mã rà soát trong tệp đã chốt để tra lại phiếu.
- **Trước khi thảo luận**, hai lượt nhãn độc lập có trợ lý hỗ trợ soạn bản nháp và thống nhất phạm vi 106/106 câu. Hai tập nhãn trùng hoàn toàn ở 95/106 câu theo Điều (89,6%) và 88/106 câu theo Khoản (83,0%), tính cả câu ngoài phạm vi có tập nhãn rỗng. Trong 86 câu có đáp án, các tỷ lệ tương ứng là 75/86 (87,2%) và 68/86 (79,1%). Phiếu đối chiếu nội bộ lưu 18 điểm khác nhau, gồm một mã Khoản lặp và 17 phương án nội dung đã được Huy và Minh thống nhất.
- **Rà trùng** dùng nguyên văn đã chuẩn hóa Unicode, chữ hoa/thường và khoảng trắng, rồi đọc các câu cùng chủ đề để đối chiếu thông tin được hỏi. Loại 0 câu. Ví dụ, `d2-minh-review-016` hỏi điều kiện chuyển trường và `d2-huy-review-051` hỏi thứ tự xin phép chuyển trường.
- **Định dạng** theo [PROJECT §5.4](../../docs/application/PROJECT.md#54-interface--định-dạng-dữ-liệu). Mọi dòng có `split: "test"`, `source: "d2"` và `origin: "team"`. Cả 86 câu trong phạm vi có mã Điều và Khoản hợp lệ. Câu ngoài phạm vi có hai danh sách nhãn rỗng.
- **Cách viết và thiên lệch (D-18).** Câu hỏi dùng cách diễn đạt của sinh viên và có thể dùng thuật ngữ phổ biến. Do được soạn sau khi đã biết nội dung quy chế, mức trùng từ với văn bản có thể thấp hơn câu hỏi tự nhiên, gây bất lợi cho BM25.

### Mã Điều và Khoản

- `gold_article_ids` dùng mã như `hcmus-qcdt-2026:dieu-15`. `gold_clause_ids` dùng mã như `hcmus-qcdt-2026:dieu-15:khoan-1` khi xác định được Khoản trả lời trong Điều gold.
- Điều 8 bản 2021 có hai mục cùng ghi Khoản 3. Chọn `hcmus-qcdt-2021:dieu-8:khoan-3:1` cho mục xuất hiện trước hoặc `hcmus-qcdt-2021:dieu-8:khoan-3:2` cho mục xuất hiện sau, theo nội dung trả lời trong văn bản. Corpus giữ `clause: 3` ở cả hai mục và giữ offset để đối chiếu nguyên văn.
- Với `d2-minh-review-003`, nhãn dùng mục Khoản 3 xuất hiện trước ở bản 2021 và Khoản 3 Điều 8 ở bản 2026. Với `d2-huy-review-049`, Khoản 3 Điều 19 bản 2026 lấy khối lượng học phần phải học lại chia cho khối lượng học tập chuẩn.
- Corpus HCMUS xuất `clause_id` cho mỗi chunk. Các cửa sổ của một Khoản có chung mã, còn phần đầu Điều không có số Khoản dùng `null`. [Bộ chấm D2](../../experiments/application/README.md#chấm-d2-test) có thể tra mã từ offset đối với corpus cũ và kiểm mã trong nhãn chính thức trước khi tính Clause@1.
