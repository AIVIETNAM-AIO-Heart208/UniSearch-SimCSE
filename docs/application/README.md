# Trợ lý tra cứu quy chế học vụ tiếng Việt (SimCSE)

Đồ án Lab 03 – Machine Learning, **Nhóm 14**, **Option 1: Practical Application**.
Ứng dụng tìm các **Điều/Khoản gần với câu hỏi của sinh viên** trong hai quy chế đào tạo của Trường ĐH Khoa học Tự nhiên – ĐHQG-HCM. Sinh viên đọc trích đoạn, kiểm tra phạm vi theo khóa và mở văn bản gốc để đối chiếu.

**Bản cục bộ phục vụ vấn đáp** có [trình phát pipeline, minh họa thuật toán và bảng thực nghiệm](../../apps/README.md#trình-diễn-học-thuật). [Trạng thái, HTML ngoại tuyến và giới hạn đã kiểm](../reviews/final-independent-release-audit.md)

> **Trạng thái:** đã tái hiện R1–R4, [chốt cấu hình trên D1-dev](../../experiments/external_dataset/results/D1-dev-tuning/handoff.md), chấm [D1-test](../../experiments/external_dataset/results/E1/d1-test.md) và [D2-test](../../experiments/application/results/D2/d2-test.md). Minh đã kiểm demo và [đo độ trễ CPU](../../experiments/application/results/E4/cpu-latency.md). Đã đối chiếu trích đoạn với nguồn, thử đổi câu, mất kết nối và BM25 trên [giao diện tra cứu](../reviews/workspace.md#trải-nghiệm-sinh-viên-và-tài-liệu). [Báo cáo IEEE](../report/README.md)
> Đã chạy ba bản thử và bản hiện tại trên [16 câu phát triển](../../experiments/application/results/clause-scope-pilot/comparison.md). Demo tiếp tục dùng Hybrid đã công bố.
> Trong [phép thử hiển thị ngoại tuyến](../../experiments/application/results/edition-display-pilot/comparison.md), khi thẻ đầu ưu tiên đúng phiên bản sinh viên yêu cầu, có thêm hai câu hiển thị ngay căn cứ đủ trả lời.
> Đã chạy sáu lượt mô phỏng và sửa liên kết PDF cho nhiệm vụ tra cứu chung. [Kết quả hai mẫu chọn khóa](../../experiments/application/results/cohort-walkthrough/comparison.md) · [Gói mô phỏng](../../experiments/application/README.md#mô-phỏng-hai-cách-chọn-khóa)
> Đã kiểm chéo và đưa ví dụ của [E5 D1-test](../../experiments/application/results/E5/d1-test.md) và [E5 D2-test](../../experiments/application/results/E5/d2-test.md) vào báo cáo. [Bộ D2 công khai dùng trong bài nộp](../../data/d2/README.md#bộ-d2-công-khai) đã tải được ẩn danh. Xem [trạng thái và việc tiếp theo](PROJECT.md#1-current-status).
> Demo cục bộ mở HCMUS theo bố cục **Folio Split v3** (hai vùng trên desktop từ `1080 px`, một cột trên màn hình hẹp, chuyển Sáng/Tối theo hệ thống, lưu cache chỉ mục kiểm checksum cục bộ cho HCMUS và D1), áp dụng chọn lọc căn cứ thận trọng trong cùng Điều **Guarded A2** (`D-44`) sau xếp hạng gốc mà giữ nguyên thứ hạng/điểm Điều cùng ưu tiên tốt nghiệp theo khóa, và có [chế độ tra cứu ViRHE4QA](../../apps/README.md#tra-cứu-virhe4qa) khi có corpus D1 cùng tab **Tài liệu của tôi**. Đã hoàn tất Independent Final Release Audit ngày 10/12 ở trạng thái `READY WITH DOCUMENTED LIMITATIONS` (`D-43`/`D-44`, đã đồng bộ báo cáo IEEE 12 trang). [Trạng thái triển khai trước deadline](../UniSearch-SimCSE-Implementation-Checklist-Final.md) · [Hướng dẫn đọc kết quả](../../apps/README.md#trích-đoạn-trên-giao-diện)
> Lượt rà ngày 01/12 và lượt nghiệm thu thư viện PDF/TXT ngày 04/12 đã được hợp nhất vào `main` cùng bản **Folio Split v3** (10/12). Hồ sơ chờ video `outputs/submission/Ho-so-cho-video.zip` gồm PDF báo cáo, mã nguồn và corpus. Minh dùng kịch bản đã đồng bộ với Folio Split v3 và Guarded A2 để quay bản chính thức. [Kết quả rà soát trước đó](../reviews/workspace.md#kiểm-tra-ngày-01122026) · [Nghiệm thu thư viện](../reviews/checklist-document-library.md#kiểm-lại-f-và-h-sau-rà-soát) · [Kịch bản quay](../README.md#kịch-bản-quay-bản-phát-hành)

> Bản hoàn thiện Guarded A2 dùng để quay mở Điều 19 Khoản 1 cho câu hỏi điều kiện tốt nghiệp ở UIT Từ xa và hiển thị đủ Khoản khi xác minh được nguồn. Đối chiếu phiên bản quay với `source/BASE_COMMIT.txt` trong hồ sơ chờ video. [Kiểm chứng tính đúng và đầy đủ](../../experiments/application/results/retrieval-display.md#kiểm-chứng-tính-đúng-và-đầy-đủ-của-guarded-a2-10122026)

> [Kiểm chứng nội dung K24](../../experiments/application/results/semantic-display-audit.md) đối chiếu các đoạn hiển thị với văn bản đã ký và hướng dẫn chuyển tiếp. CV 1856 là nguồn tham chiếu ngoài chỉ mục. Liên kết nguồn và cách mở căn cứ nằm trong [hướng dẫn đọc](../../apps/README.md#trích-đoạn-trên-giao-diện).

## Thành viên

| MSSV | Họ tên | Phụ trách chính |
|---|---|---|
| 24127177 | Thái Quang Huy | Phương pháp SimCSE, tái hiện, so sánh thực nghiệm, báo cáo |
| 24127205 | Nguyễn Văn Minh | Dữ liệu tiếng Việt, truy hồi SimCSE-VN, ứng dụng, video |

Phân công chi tiết: [docs/PLAN.md](../PLAN.md).

## Bài toán

Sinh viên hỏi bằng lời thường, còn quy chế viết bằng thuật ngữ. Ví dụ thật trong bộ dữ liệu công khai ViRHE4QA (Điều 6 trong văn bản về khóa luận tốt nghiệp hệ chính quy của UIT, câu index 9542): *"Việc làm KLTN có thể bị dừng giữa chừng không?"*. Câu trả lời nằm ở Điều 6 "Báo cáo tiến độ thực hiện KLTN", và Điều này dùng chữ "đình chỉ", không có cụm "dừng giữa chừng". Ctrl+F hoặc tìm kiếm từ khóa chỉ khớp đúng từ, nên dễ bỏ sót. Chatbot sinh câu trả lời thì có thể "bịa" và không chỉ ra căn cứ.

**Mục tiêu:** trả về 3 Điều/Khoản liên quan nhất, kèm trích đoạn, tên văn bản, số hiệu, ngày ban hành và phạm vi áp dụng.
- Corpus gồm hai phiên bản Quy chế đào tạo: QĐ 1175/2021 và QĐ 3087/2026. Điều 27 của quy chế 2026 ghi: quy chế áp dụng cho các khóa tuyển từ năm học 2026–2027; đối với các khóa tuyển sinh từ năm 2025 trở về trước, Trường lựa chọn áp dụng quy định mới có lợi hơn cho người học. Vì vậy ứng dụng giữ cả hai bản và ghi rõ phạm vi áp dụng; khóa đã chọn xác định phiên bản chính của kết quả.
- Bản 2026 là bản ChatGPT chép từ bản scan và nhóm đã hiệu đính theo PDF chính thức. Sinh viên mở số hiệu dưới trích đoạn để đọc PDF của Trường. [Cách đọc kết quả](../../apps/README.md#trích-đoạn-trên-giao-diện) · [Nguồn dữ liệu](../../data/d2/README.md#file)
- Khi độ tin cậy thấp, ứng dụng cảnh báo để người dùng tự đối chiếu.
- Nhóm dùng BM25 làm mốc so sánh trên D1-test và D2. Trên 86 câu D2 có đáp án, MRR@10 theo Điều của Hybrid là 0,8750 và của BM25 là 0,8396. [Chỉ số và khoảng tin cậy D2](../../experiments/application/results/D2/d2-test.md)

## Giải pháp

- **Encoder câu tiếng Việt huấn luyện theo SimCSE:** checkpoint cộng đồng `VoVanPhuc/sup-SimCSE-VietNamese-phobert-base`, dựa trên PhoBERT, cần tách từ bằng `pyvi`.
- **Truy hồi lai (hybrid):** BM25 cho khớp từ khóa, kết hợp SimCSE cho khớp ngữ nghĩa và câu hỏi diễn đạt khác văn bản.
- **Chunking theo cấu trúc văn bản:** chia theo Điều/Khoản, giữ metadata văn bản và phiên bản để trích dẫn chính xác.
- **Cảnh báo độ tin cậy thấp:** chọn ngưỡng trên D1-dev, sau đó đánh giá trên D1-test và D2. Trên D2, ngưỡng đánh dấu 71/106 câu tin cậy, gồm 3/20 câu ngoài phạm vi. [Biểu đồ D1-test](../../experiments/external_dataset/results/E3/d1-test-risk-coverage.png) · [Biểu đồ D2-test](../../experiments/application/results/D2/risk-coverage.png)
- Ứng dụng hiển thị trích đoạn kèm nguồn. Phần đọc có thể chứa thêm Khoản và Điểm khớp với văn bản được xác minh hoặc bảng nguồn bổ sung có xuất xứ riêng.

Phần tái hiện bài báo dùng mã nguồn chính thức [princeton-nlp/SimCSE](https://github.com/princeton-nlp/SimCSE) tại commit `235f89e0244b23673b69fbbc4a1cd9868c5a5c24`.

## Kiến trúc tổng quan

```
Quy chế đào tạo HCMUS (QĐ 1175/2021, QĐ 3087/2026) + data/d2/documents.yaml
   └─► Tách Điều/Khoản + metadata ─► Chuẩn hóa + tách từ (pyvi)
                                    ├─► BM25 index
                                    └─► SimCSE-VN embeddings (NumPy cosine)
Câu hỏi ─► Chuẩn hóa + tách từ ─► BM25 + SimCSE ─► Kết hợp điểm ─► Xếp hạng theo Điều
   └─► Giao diện Gradio: tối đa 3 chủ đề · Điều/Khoản và trích đoạn theo phiên bản · phạm vi áp dụng
```

Chi tiết xem [PROJECT.md §5](PROJECT.md#5-application-architecture--implementation).

## Công nghệ

Python · PyTorch · Hugging Face Transformers · pyvi · rank_bm25 · NumPy · Gradio. Demo chạy trên CPU.

## Cài đặt và chạy

Chạy các lệnh từ thư mục gốc repo.

### Tái hiện kết quả SimCSE gốc (đã có)

Cần Python **3.9–3.11**, vì SentEval của repo gốc yêu cầu `numpy<1.24`. Script tự tạo venv, tải code SimCSE @ `235f89e`, dữ liệu STS và checkpoint, chạy `evaluation.py` gốc, rồi lưu kết quả cùng môi trường.

```bat
experiments\reproduction\run_r1.bat
experiments\reproduction\run_r1.bat R2
experiments\reproduction\run_r1.bat R3
```

Trên Linux/macOS: `python3.11 experiments/reproduction/run_r1.py --exp R1`. Kết quả và môi trường: [experiments/reproduction/](../../experiments/reproduction/README.md).

### Kiểm tra phần thống kê

Chạy `python -m pytest tests/test_stats.py -q` từ gốc repo. Bộ kiểm thử dùng xếp hạng giả với kết quả tính tay. Đầu vào và cách dùng với xếp hạng thực được mô tả ở [PROJECT.md §5.4](PROJECT.md#54-interface--định-dạng-dữ-liệu).

### Chạy ứng dụng

Xem [hướng dẫn chạy demo Gradio](../../apps/README.md) để chuẩn bị checkpoint, dựng corpus HCMUS và khởi động giao diện cục bộ. Chữ QĐ 1175 có trong Git. Cách chuẩn bị bản ChatGPT chép từ scan của QĐ 3087 và nguồn PDF chính thức nằm ở [hướng dẫn dữ liệu HCMUS](../../data/d2/README.md).

## Dữ liệu

| Bộ dữ liệu | Vai trò | Nguồn |
|---|---|---|
| ViRHE4QA (bản con 1.000 câu hỏi trong benchmark ViRE) | Đánh giá chính trên các đoạn quy chế đi kèm D1 | [ViRHE4QA_v2.csv @ ViRE `60ea715`](https://github.com/longstnguyen/ViRE/blob/60ea7155134eaa426ab1d0a82d2bbbf327d1b470/data/ViRHE4QA_v2.csv), bài báo gốc R2GQA ([arXiv:2409.02840](https://arxiv.org/abs/2409.02840)) |
| D2: quy chế đào tạo HCMUS (QĐ 1175/2021, QĐ 3087/2026) + bộ câu hỏi nhóm tự gán nhãn | Corpus của ứng dụng; đánh giá trong bối cảnh thực tế, có câu ngoài phạm vi (chỉ dùng để test) | Nhóm tự xây dựng; mô tả ở [data/d2/](../../data/d2/README.md) |
| STS 2012–2016, STS-B, SICK-R | Tái hiện kết quả bài báo | Script của repo SimCSE |

Điều kiện sử dụng từng bộ dữ liệu xem [PROJECT.md §6](PROJECT.md#6-datasets--experimental-evaluation).

Điều kiện để thay bản truy hồi được ghi trong [thiết kế so sánh trên dữ liệu xác nhận độc lập](../../experiments/application/clause-scope-comparison.md#điều-kiện-thay-bản-hiện-tại).

## Tài liệu dự án

- **[PROJECT.md](PROJECT.md)**: đặc tả và trạng thái (phạm vi, ánh xạ yêu cầu Lab 03, nền tảng SimCSE, kiến trúc, thí nghiệm, rủi ro).
- **[docs/PLAN.md](../PLAN.md)**: checklist và phân công.

## Tham khảo

- T. Gao, X. Yao, D. Chen. *SimCSE: Simple Contrastive Learning of Sentence Embeddings.* EMNLP 2021, pp. 6894–6910. <https://aclanthology.org/2021.emnlp-main.552/>
- Mã nguồn: <https://github.com/princeton-nlp/SimCSE/tree/235f89e0244b23673b69fbbc4a1cd9868c5a5c24>
- Trường ĐH Khoa học Tự nhiên, ĐHQG-HCM. *Quy chế đào tạo trình độ đại học*, ban hành kèm QĐ 1175/QĐ-KHTN ngày 24/9/2021. <https://www.ctda.hcmus.edu.vn/wp-content/uploads/2023/03/Quy-che-dao-tao-2021.pdf>
- Trường ĐH Khoa học Tự nhiên, ĐHQG-HCM. *Quy chế đào tạo trình độ đại học*, ban hành kèm QĐ 3087/QĐ-KHTN ngày 29/9/2026. [PDF do Trường công bố](https://www.hcmus.edu.vn/wp-content/uploads/2026/10/QD3087_QD-Quy-che-dao-tao-2026.pdf).
