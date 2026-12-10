# Checklist Lab 03 · Trợ lý tra cứu quy chế học vụ

**Nhóm 14** · Deadline: **23:59 ngày 11/12/2026** · Hạn từng phase: [PROJECT.md §7.2](application/PROJECT.md#72-lịch-theo-planmd)

**Thái Quang Huy** phụ trách phương pháp SimCSE và so sánh thực nghiệm. **Nguyễn Văn Minh** phụ trách dữ liệu tiếng Việt, đánh giá truy hồi bằng SimCSE-VN và ứng dụng. Mỗi ô ghi người chủ trì và đầu ra cần kiểm tra. [Thiết kế kỹ thuật](application/PROJECT.md)

## Phase 1 – Nghiên cứu paper

*Mục 3.1–3.2 · Hai người đọc cùng paper, mỗi người viết một phần.*

- [x] **Huy** — Viết phần bài toán, lý do chọn SimCSE, thông tin xuất bản và hạng CORE. Giải thích hai cách huấn luyện bằng ví dụ về dropout, cặp dương, mẫu âm và contrastive loss. *Bản nháp xong 23/11 (`introduction.tex`, `method.tex`), đã đọc chéo.*
  - *Bài toán, kèm ví dụ lexical gap thật từ D1:* câu index 9542, hỏi "bị dừng giữa chừng" trong khi Điều 6 dùng "đình chỉ".
  - *Lý do chọn SimCSE, thông tin xuất bản, hạng CORE, SimCSE khác cách làm trước thế nào.*
  - *Ví dụ tính tay cho cả hai cách huấn luyện* (§Worked Example). Câu lấy từ Figure 1 của paper; cosine là giá trị minh hoạ; số liệu kiểm bằng `tests/test_worked_example.py`.
- [x] **Minh** — Lập bảng tóm tắt dữ liệu, cách chia tập, baseline, chỉ số Spearman và kết quả chính. Giải thích một hạn chế khi dùng kết quả STS tiếng Anh để dự đoán chất lượng tra cứu quy chế tiếng Việt. [Experimental Setup](report/sections/experimental-setup.tex) · [Results and Discussion](report/sections/results.tex)
- [x] **Huy** — Related Work (mục 3.2.2), biểu diễn câu trước SimCSE và học tương phản. Bản nháp ngày 24/11 đối chiếu các phương pháp và kết quả STS với bài gốc. [Mục II-A](report/sections/related-work.tex)
- [x] **Minh** — Related Work (mục 3.2.2), BM25 và truy hồi bằng vector cho tiếng Việt. [Mục II-B](report/sections/related-work.tex)
- [x] **Cả hai** — Đọc chéo hai phần. Huy giải thích cách tính một kết quả trong bảng, Minh diễn giải được cách tạo cặp huấn luyện. Minh xác nhận đã trao đổi xong.

## Phase 2 – Triển khai và tái hiện

*Mục 3.3 · Hai thí nghiệm độc lập, mỗi người tự chạy được từ dữ liệu đến kết quả.*

- [x] **Huy** — Chạy checkpoint supervised SimCSE gốc trên 7 tác vụ STS. Lưu môi trường, commit, checkpoint, cấu hình, lệnh chạy và bảng Spearman. R1 đạt 81,58, cao hơn trung bình của bài báo 0,01 điểm. R2 và R3 đạt đúng trung bình công bố 76,25 và 56,70. [Bảng đối chiếu](../experiments/reproduction/README.md)
- [x] **Huy** — Giải thích luồng nạp dữ liệu, huấn luyện và suy luận. Tự cài InfoNCE, kiểm thử cả trường hợp có hard negative. *Xong 23/11:*
  - *Phần giải thích luồng code mới là bản nháp, ở §Execution Flow của `docs/report/sections/method.tex`.*
  - *InfoNCE (R4): 689 test pass, ở float64 lệch ≤ 1,4e-9 so với `cl_forward`. Xem [experiments/reproduction/](../experiments/reproduction/README.md).*
- [x] **Minh** — Chuẩn bị ViRHE4QA (D1): xuất corpus, câu hỏi và mã đoạn đúng. Chia **câu hỏi** theo nhóm đoạn nguồn để cùng một đoạn không xuất hiện làm đáp án ở cả dev và test. Giữ chung corpus tra cứu. *Đã xác minh 224 câu dev, 759 câu test và 297 context sau khi bỏ 17 dòng trùng.* [Thống kê split](../experiments/external_dataset/results/D1-dev/metrics.json)
  - Không dùng cột `split` gốc: cách chia này bị rò rỉ, cùng một đoạn có câu hỏi ở cả train và test.
  - **Bắt buộc:** nhóm đoạn "Điều 6. Báo cáo tiến độ thực hiện KLTN" (chứa câu index 9542, 4 câu hỏi) phải vào D1-dev, vì câu 9542 đã dùng làm ví dụ trong Introduction.
- [x] **Minh** — Mã hóa câu hỏi và các đoạn bằng SimCSE-VN, xếp hạng theo cosine và gộp về mã Điều/đoạn nguồn. Kiểm tra Hit@1, Hit@3, MRR@10 bằng ví dụ tính tay. Đã lưu lệnh chạy, top 20 theo từng câu và bảng điểm D1-dev. [Hướng dẫn và kết quả](../experiments/external_dataset/README.md)

## Phase 3 – Xây dựng ứng dụng

*Mục 3.4 · Option 1. Minh xây ứng dụng trong lúc Huy chuẩn bị phép so sánh trên đầu ra Phase 2.*

- [x] **Huy** — Duyệt bảng đối ứng Điều 2021 ↔ 2026 ([`data/d2/article_map.tsv`](../data/d2/article_map.tsv), gồm ba chủ đề gộp hai Điều cùng phiên bản T02/T09/T16) và quy tắc viết câu D2. *Xong 24/11 (D-18): đã đối chiếu nội dung, giữ T02/T09/T16; câu D2 viết kiểu gập sách; bản 2026 hiển thị trước.*
- [x] **Huy** — Rà toàn văn bản chép QĐ 3087 tìm lỗi OCR còn sót, sửa có ghi nhật ký và cập nhật sha256 trong `documents.yaml`. *Xong 24/11: lượt 2 sửa thêm 7 lỗi dấu (vd. "đơn vi" → "đơn vị"); sau đó đối chiếu các đoạn sai với PDF đã ký. Xem [cách tạo bản dùng để lập chỉ mục](../data/d2/README.md#file).*
- [x] **Minh** — Dựng corpus của ứng dụng từ hai quy chế đào tạo HCMUS trong [`data/d2/`](../data/d2/README.md): QĐ 1175/2021 (24 Điều) và QĐ 3087/2026 (27 Điều). Chữ QĐ 1175 có trong `data/d2/`; bản chép QĐ 3087 nằm trên máy, chạy `python data/d2/prepare_2026.py` với bản nhóm đã chia sẻ.
  - Tách Điều/Khoản, kiểm tra số Điều (24 và 27) và kiểm tra mỗi chunk khớp đúng văn bản trong `data/raw/d2/`.
  - Gắn metadata từ `documents.yaml`: văn bản, số hiệu, ngày ban hành, phạm vi áp dụng.
  - Đã xuất và kiểm file corpus hai phiên bản trên máy Huy ngày 25/11. [Cách tạo lại corpus](../data/d2/README.md#file). Việc chạy demo được theo dõi ở mục riêng phía dưới.
  - Khi minh họa hạn chế của Ctrl+F bằng câu 9542 trong Introduction, chạy trên các đoạn quy chế của D1.
- [x] **Huy** — Kiểm thử khoảng tin cậy 95% cho chênh lệch giữa hai phương pháp và phép đo cảnh báo bằng ví dụ tính tay. *Xong 24/11, giao diện ở [PROJECT.md §5.4](application/PROJECT.md#54-interface--định-dạng-dữ-liệu).*
- [x] **Huy** — Kiểm chứng phép xếp hạng BM25 trên D1-dev (E0). Tính lại điểm từng chunk cho câu 9542 và đối chiếu thứ tự của 20 đoạn đầu với gói bàn giao. [Ghi chú E0](../experiments/external_dataset/results/E0/d1-dev.md)
- [x] **Huy** — Chuẩn bị bảng so sánh trên D1-dev từ điểm của BM25, SimCSE-VN và Hybrid. [Bảng so sánh](../experiments/external_dataset/results/D1-dev-tuning/handoff.md#kết-quả-trên-224-câu-d1-dev)
- [x] **Minh** — Thêm BM25 và Hybrid vào phần truy hồi tiếng Việt. Giao cho Huy lệnh chạy ba phương pháp trên D1 và trên corpus HCMUS (D2), cho phép đổi trọng số Hybrid. Runs theo định dạng [PROJECT.md §5.4](application/PROJECT.md#54-interface--định-dạng-dữ-liệu), gồm Khoản tốt nhất và cosine của Khoản tốt nhất trong Điều đứng đầu. Dựng giao diện Gradio song song với việc Huy chọn cấu hình.
  - Đã kiểm chứng gói D1-dev trên 224 câu. Cả ba bảng xếp hạng khớp SHA-256, mã câu, thứ tự xếp hạng và chỉ số tính lại. Đã kiểm demo trên 51 Điều với checkpoint thật. [Lệnh bàn giao](../experiments/external_dataset/README.md#bàn-giao-cho-huy)
- [x] **Huy và Minh** — Chuẩn bị câu hỏi, gán nhãn độc lập và duyệt các điểm khác nhau trên hai quy chế đào tạo HCMUS. Minh gửi phiếu tổng hợp đề xuất. Huy xác nhận toàn bộ phương án, giao Codex rà câu gần trùng và xuất [tệp nhãn D2](../data/d2/queries_d2.jsonl). Nhóm chốt nhãn ngày 26/11, trước hạn 02/12 và trước khi xem dự đoán. Xem [nguồn câu hỏi và kết quả đối chiếu](../data/d2/README.md#câu-hỏi-và-nhãn-d2-đã-chốt).
- [x] **Huy** — Chọn trọng số Hybrid và ngưỡng cảnh báo trên D1-dev. [Phiếu cấu hình cho Minh](../experiments/external_dataset/results/D1-dev-tuning/handoff.md). Minh đã dùng cấu hình này cho demo và E4.
- [x] **Huy** — Chạy BM25, SimCSE-VN và Hybrid trên D1-test với cấu hình chốt từ dev. Xuất bảng truy hồi, khoảng tin cậy Hybrid so với BM25 và số liệu cảnh báo ở ngưỡng cố định. [Kết quả D1-test](../experiments/external_dataset/results/E1/d1-test.md)
- [x] **Huy** — So sánh ba phương pháp theo mức trùng từ trên D1-test. Báo số câu, chỉ số và khoảng tin cậy ghép cặp trong từng nhóm. [Kết quả E2 trên D1-test](../experiments/application/results/E2/d1-test.md)
- [x] **Huy** — Vẽ đường cong risk–coverage của Hybrid trên D1-test và đánh dấu ngưỡng cảnh báo đã chốt. [Biểu đồ E3 trên D1-test](../experiments/external_dataset/results/E3/d1-test-risk-coverage.png)
- [x] **Huy** — Chuẩn bị mã Khoản ổn định và bộ chấm ba bảng xếp hạng D2 cho E2 và E3. Kiểm tra bằng nhãn và xếp hạng giả. [Cách chấm D2](../experiments/application/README.md#chấm-d2-test)
- [x] **Huy** — So sánh BM25, SimCSE-VN và Hybrid trên D2 đã chốt nhãn. Codex đã chạy ngày 26/11 bằng cấu hình D1-dev và xuất chỉ số E2 theo Điều, chủ đề, Khoản và mức trùng từ, cùng chỉ số cảnh báo E3. [Bảng E2 và E3](../experiments/application/results/D2/d2-test.md) · [Biểu đồ risk–coverage](../experiments/application/results/D2/risk-coverage.png)
- [x] **Minh** — Áp dụng cấu hình cố định vào demo CPU. Các Điều cùng chủ đề gộp vào một trong ba kết quả. Bản đo E4 dùng chế độ xem bản 2026 trước. Demo có Khoản trích dẫn, tên văn bản, số hiệu, ngày ban hành, phạm vi áp dụng, cảnh báo và kết quả BM25 để đối chiếu. Đã lưu [kết quả E4 và mẫu đo](../experiments/application/results/E4/cpu-latency.md).
- [x] **Huy** — Đối chiếu 20 câu Hybrid trượt Hit@1 trên D1-test và chọn ví dụ cho E5. [Bảng phân loại và ví dụ](../experiments/application/results/E5/d1-test.md)
- [x] **Huy** — Hoàn thành E5 trên D2-test. Đối chiếu xếp hạng và nguyên văn quy chế cho toàn bộ 3 câu ngoài phạm vi bị đánh dấu tin cậy và 5 ca trượt hạng 1 theo Điều. Nêu hướng cải thiện từ các ca đã đọc. [Bảng E5 D2-test](../experiments/application/results/E5/d2-test.md)
- [x] **Huy tổng hợp, Minh đối chiếu** — Hoàn tất kiểm chéo E5 trên D1-test ngày 26/11. Minh đã kiểm chéo nội dung và Codex đã xác minh thứ hạng của 20 ca lỗi và 2 ca xếp đúng từ ba bảng xếp hạng gốc. [Kết quả kiểm chéo D1-test](../experiments/application/results/E5/d1-test.md#kiểm-chéo-thứ-hạng-và-nội-dung)

## Phase 4 – Hoàn thiện và nộp bài

*Mục 4 · Huy phụ trách báo cáo, Minh quay video. Codex thực hiện các phép kiểm và đóng gói.*

Tiến độ và điều kiện nghiệm thu phần triển khai trước deadline theo [checklist chính thức](UniSearch-SimCSE-Implementation-Checklist-Final.md). Các dòng dưới đây ghi phân công và mốc đã thực hiện.

- [x] **Codex, theo yêu cầu của Huy** — Thêm [tab tra cứu ViRHE4QA](../apps/README.md#tra-cứu-virhe4qa) vào demo cục bộ. HCMUS là nguồn mặc định. Đã thêm bộ chọn khóa HCMUS và hệ UIT trước khi hỏi. Đã thêm [căn cứ văn bản cho toàn bộ D1](../data/README.md#nguồn-văn-bản-d1).
- [x] **Codex** — Chọn khoản điều kiện tốt nghiệp theo khóa trong demo HCMUS và [so sánh trên bộ phát triển](../experiments/application/README.md#kiểm-tra-khoản-điều-kiện-tốt-nghiệp).
- [x] **Codex** — Hiển thị [lý do chọn đoạn trích](../apps/README.md#trích-đoạn-trên-giao-diện) và kiểm hai tab trên Chrome.
- [x] **Codex** — Hiện điểm xếp hạng trên cả hai nguồn và kiểm nhãn của khoản tốt nghiệp được ưu tiên theo khóa.
- [x] **Codex** — Rà lại hai nguồn trên Chrome, kiểm các số liệu đã lưu, đường dẫn dữ liệu và điều kiện của video trong gói nộp. [Checklist và tình huống tái hiện ngày 27/11](reviews/workspace.md#kiểm-tra-ngày-27112026)

- [x] **Huy** — Tổng hợp báo cáo theo mẫu IEEE và xuất PDF từ [mã nguồn báo cáo](report/README.md).
  - [x] Hoàn thành [Abstract](report/sections/abstract.tex) và đoạn cuối [Introduction](report/sections/introduction.tex) ngày 26/11 từ kết quả tái hiện, D1-test và D2-test.
  - [x] Hoàn thành [Conclusion](report/sections/conclusion.tex) ngày 26/11 từ kết quả đã kiểm và các giới hạn ghi nhận trong E5.
- [x] **Minh phụ trách ứng dụng, Huy tổng hợp** — Hoàn tất [Application](report/sections/application.tex), [Team Contributions](report/sections/contributions.tex) và [hướng dẫn dựng corpus, chạy demo](../apps/README.md) từ các đầu ra đã bàn giao.
- [x] **Huy** — Rà mã, dữ liệu, báo cáo, đường dẫn và khả năng tái lập. Xem [checklist lỗi và phép kiểm](reviews/workspace.md).
- [x] **Huy** — Rà lại cách đọc kết quả trước khi quay video. Đối chiếu bảng, công thức, ngắt trang với PDF và thử cả hai tab trên màn hình rộng và hẹp. [Checklist giao diện](reviews/workspace.md#kiểm-tra-giao-diện-tra-cứu)
- [x] **Huy** — Kiểm hành trình tra cứu khi sửa câu, mất kết nối hoặc thiếu từ khóa. Đối chiếu tên tệp và mô tả giao diện với bản đang chạy. [Kết quả rà soát](reviews/workspace.md#trải-nghiệm-sinh-viên-và-tài-liệu)
- [x] **Huy** — Công bố bộ D2 theo D-18 trong thư mục Drive riêng. Ngày 26/11 đã tải thử ẩn danh và kiểm SHA-256. [Link dùng trong bài nộp](../data/d2/README.md#bộ-d2-công-khai)
- [x] **Codex** đã chuẩn bị slide có ghi chú, bản PDF xem trước và ảnh gốc để Minh quay video, đồng thời kiểm đường dẫn tải từ Drive. [Nội dung tư liệu](README.md#báo-cáo-và-video)
- [x] **Codex** đã dựng PDF, chạy kiểm thử và chuẩn bị hồ sơ mã nguồn cùng dữ liệu trong `Ho-so-cho-video.zip`. [Lệnh đối chiếu](README.md#báo-cáo-và-video)
- [x] **Codex** rà lại workspace ngày 01/12 trên commit nền `b97dcae`: sửa lệnh D1 ghi đè kết quả, đối chiếu số liệu đã lưu, kiểm Chrome và đồng bộ mô tả giới hạn dữ liệu. [Checklist và bằng chứng](reviews/workspace.md#kiểm-tra-ngày-01122026)
- [x] **Codex** rà nhánh thư viện PDF/TXT của Minh theo yêu cầu Huy và lập [checklist nghiệm thu riêng cho nhánh](reviews/checklist-document-library.md).
- [x] **Codex** sửa và kiểm lại A–D trên nhánh thư viện. [Kết quả nghiệm thu](reviews/checklist-document-library.md#kiểm-lại-bản-sửa-ad)
- [x] **Codex** sửa và kiểm lại E–F trên nhánh thư viện. [Kết quả nghiệm thu](reviews/checklist-document-library.md#kiểm-lại-bản-sửa-ef)
- [x] **Codex** nghiệm thu mục G trên nhánh thư viện bằng hai lần chạy lại phép đối chiếu BM25 và Hybrid. [Lệnh chạy](../experiments/application/README.md#phát-lại-đối-chiếu-thư-viện-tài-liệu)
- [x] **Codex** nghiệm thu H trên Chrome bằng phép ngắt kết nối lúc lập chỉ mục và gửi lại TXT bằng bàn phím. [Kết quả](reviews/checklist-document-library.md)
- [x] **Codex** nghiệm thu I–J và kiểm lần cuối cả 10 mục của nhánh thư viện. [Kết quả](reviews/checklist-document-library.md#kiểm-lại-bản-sửa-ij-và-nghiệm-thu-cuối)
- [x] **Codex** sửa hai tình huống phát hiện sau lượt rà nhánh thư viện và bổ sung luồng nhập, truy hồi tài liệu vào phần Application của báo cáo. [Nghiệm thu F và H](reviews/checklist-document-library.md#kiểm-lại-f-và-h-sau-rà-soát) · [Báo cáo](report/sections/application.tex)
- [x] **Antigravity, theo phê duyệt của Huy** — Triển khai **Folio Split v3** (`D-42`), hoàn tất audit độc lập cuối cùng (`D-43`, trạng thái `READY WITH DOCUMENTED LIMITATIONS`, bỏ kiểm thử 3–5 sinh viên do sát deadline) và xử lý 6 phát hiện kỹ thuật hậu commit `078ed9b` (khôi phục cache NPZ hỏng/cắt cụt & đủ khóa phiên bản/logic, tách ID HTML/ARIA khi `weight=1`, tọa độ trang PDF theo dải trích đoạn mở rộng, kiểm đủ luồng hình + tiếng + thời lượng MP4 và đồng bộ tài liệu bàn giao). [Bằng chứng kỹ thuật](../experiments/application/results/retrieval-display.md#audit-độc-lập-cuối-cùng-sau-folio-split-v3-10122026)
- [x] **Antigravity, theo phê duyệt của Huy** — Triển khai **Guarded A2** (`D-44`, `apps/evidence_selection.py`) và hoàn tất **Independent Final Release Audit** (10/12): chọn lọc Khoản căn cứ thận trọng trong cùng Điều trên HCMUS, ViRHE4QA và Thư viện PDF/TXT; vá các lỗi cực tính phủ định/chế tài, trùng dấu `cần đặt`, câu hỏi có/không dài theo câu, `loại giỏi`/tránh chế tài, tie-break BM25, `max_cos` tiêu đề, chuẩn hóa suy biến, dẫn chiếu nội dòng và minh bạch bản đối chiếu; đồng bộ `docs/report/sections/application.tex` (PDF 12 trang, 0 cảnh báo, 0 TODO); bảo toàn 100% thứ hạng/điểm cấp Điều, luật tốt nghiệp A và benchmark (`931/931` test). [Kết quả audit cuối và giới hạn](../experiments/application/results/retrieval-display.md#independent-final-release-audit-hậu-guarded-a2-10122026)
- [x] **Codex** kiểm chứng lại bản phát hành trên ứng dụng thật, chạy hồi quy, đối chiếu benchmark đã ghim và chuẩn bị kịch bản cho Minh. [Kết quả xác minh](../experiments/application/results/retrieval-display.md#xác-minh-bản-phát-hành-10122026) · [Kịch bản quay](README.md#kịch-bản-quay-bản-phát-hành)
- [x] **Codex** kiểm và hoàn thiện tính đúng của Khoản Guarded A2 sau `a4d7280`, gồm UIT Từ xa, cực tính và phần tiếp nối theo nguồn. [Đối chiếu trước và sau](../experiments/application/results/retrieval-display.md#kiểm-chứng-tính-đúng-và-đầy-đủ-của-guarded-a2-10122026)
- [x] **Codex** kiểm tính đúng và khả năng đọc căn cứ trên bộ nghiệm thu K24, gồm các biến thể hỏi về luồng xử lý hồ sơ. [Đáp án, đối chiếu và trạng thái](../experiments/application/results/semantic-display-audit.md)
- [x] **Codex** hoàn thiện bản cục bộ phục vụ vấn đáp với điều hướng học thuật, replay trên hai lượt thật, minh họa thuật toán và kiểm trước/sau. [Nghiệm thu trải nghiệm học thuật](reviews/academic-experience-checklist.md)
- [x] **Codex** nâng cấp Pipeline Studio, Playground, phần Thực nghiệm và chế độ trình chiếu. Hồ sơ cục bộ gồm HTML ngoại tuyến, ảnh A/B, clip WebM và kiểm bất biến truy hồi. [Nghiệm thu Studio](reviews/premium-visualization.md)
- [x] **Codex** hoàn thiện vòng polish trước vấn đáp, kiểm vùng nhãn, chuyển động, Fullscreen và bản HTML ngoại tuyến trên Chrome. [Đối chiếu bản Premium và bản trình chiếu](reviews/premium-visualization.md#vòng-chỉnh-cuối-cho-trình-chiếu)
- [x] **Codex** kiểm toán độc lập ứng viên cục bộ trước vấn đáp, sửa các lỗi đã tái hiện và xuất lại HTML. [Kết luận, bằng chứng và giới hạn](reviews/final-independent-release-audit.md)
- [x] **Minh & Huy** — Hoàn tất video Lab 03 và Huy đã duyệt nội dung tại [liên kết Google Drive chính thức](https://drive.google.com/file/d/1Fh-TkFURXXgWWJ4wFQjMnbCG-aP4X5t0/view?usp=drive_link). [Kịch bản quay](README.md#kịch-bản-quay-bản-phát-hành)
- [ ] **Huy / Agent** — Đã rà soát báo cáo IEEE 12 trang, cập nhật trình đóng gói (`README.md` gốc ZIP và `Demo-video-link.txt`) và dựng, kiểm SHA-256 cho `outputs/submission/[Group14].zip`. Việc còn lại: Huy kiểm ẩn danh quyền công khai của link video + thư mục D2 trên Drive, quyết định commit/push bản sửa cuối nếu muốn đồng bộ GitHub, và đại diện nhóm nộp `[Group14].zip` lên Moodle trước 23:59 ngày 11/12/2026.

## Kiểm thử ngoại tuyến đã hoàn thành

- [x] **Huy phụ trách so sánh.** Codex đã điền [16 câu phát triển cho Huy và Minh](../data/development/clause-scope-pilot.jsonl), chạy bốn bản và đối chiếu từng lỗi trên giao diện. [Kết quả trên bộ mở](../experiments/application/results/clause-scope-pilot/comparison.md) · [Thiết kế cho lần xác nhận độc lập](../experiments/application/clause-scope-comparison.md)
- [x] **Huy phụ trách thử cách mở phiên bản.** Codex đã phát lại bản Hybrid, so câu có năm văn bản, câu chỉ nêu năm học và câu không nêu năm, rồi kiểm các căn cứ nhìn thấy trong Chrome ngoại tuyến. [Kết quả và đề xuất về chọn khóa](../experiments/application/results/edition-display-pilot/comparison.md)
- [x] **Codex** dựng hai mẫu dùng chung câu hỏi, ba tình huống và căn cứ tham chiếu. [Gói mô phỏng ngoại tuyến](../experiments/application/README.md#mô-phỏng-hai-cách-chọn-khóa)
- [x] **Chạy thử cho Huy và Minh.** Codex đã điền phiếu cho đủ sáu tổ hợp mô phỏng, kiểm từng căn cứ và sửa liên kết tới trang PDF ở nhiệm vụ tra chung. [Kết quả từng lượt](../experiments/application/results/cohort-walkthrough/comparison.md)
