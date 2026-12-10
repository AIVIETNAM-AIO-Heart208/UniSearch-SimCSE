# Đánh giá ứng dụng

Nhóm so sánh BM25, SimCSE-VN và Hybrid trên cùng câu hỏi, với cấu hình chốt ở D1-dev. Các phép đo gồm xếp hạng Điều, chủ đề và Khoản trên D2, cảnh báo, và [độ trễ truy hồi trên CPU](results/E4/cpu-latency.md). Các ví dụ E5 bên dưới giúp kiểm tra lỗi trên văn bản nguồn.

Lượt [đối chiếu giao diện trước và sau](results/ui-review/search-behavior.json) lưu các căn cứ hiển thị của bản lịch sử. Việc triển khai trước deadline theo [checklist Final](../../docs/UniSearch-SimCSE-Implementation-Checklist-Final.md).

## Kiểm chứng ngữ nghĩa K24

[Bộ đáp án đã chốt trước khi chạy](../../data/development/semantic-display-audit.json) dùng cho sửa hiển thị và tách khỏi benchmark gốc. Khi chạy lại, dùng môi trường demo có Playwright và Chrome, từ gốc bản mã nguồn tương ứng. Chọn một đường dẫn đầu ra mới.

```powershell
$env:PYTHONPATH = 'src'
$auditPython = '.\outputs\demo-venv\Scripts\python.exe'
$auditOracle = (Get-FileHash data/development/semantic-display-audit.json -Algorithm SHA256).Hash.ToLowerInvariant()
& $auditPython -X utf8 -m experiments.application.trace_semantic_display --output outputs/development/semantic-correctness-audit/trace-replay.json
& $auditPython -X utf8 -m experiments.application.check_semantic_display --oracle-sha256 $auditOracle --include-details --output outputs/development/semantic-correctness-audit/chrome-replay.json
```

Trình kiểm Chrome chạy ba chế độ được hỗ trợ tại cùng cấu hình và đọc thật phần mở mặc định, mục lục, Điều cùng chủ đề, nguồn, bảng, lời giải thích và đoạn truy xuất ban đầu. Dùng `--methods bm25`, `dense` hoặc `hybrid` để chạy riêng từng phương pháp. [Bảng đối chiếu và bằng chứng](results/semantic-display-audit.md)

Để phát lại [lượt kiểm có trọng tâm](results/semantic-display-audit.md#kiểm-lại-có-trọng-tâm), dùng hai script lưu cùng bằng chứng cục bộ. Script thứ hai đọc các chỉ mục và PDF/TXT đã chuẩn bị trong `outputs/development/final-release-audit/library/`. Dùng đích mới và giữ cấu hình demo trong khối trên.

```powershell
& $auditPython -X utf8 outputs/development/semantic-correctness-audit/check-holdout.py --output outputs/development/semantic-correctness-audit/holdout-replay.json
& $auditPython -X utf8 outputs/development/semantic-correctness-audit/check-followup-chrome.py --output outputs/development/semantic-correctness-audit/followup-targeted-replay.json
```

## Kiểm hiển thị trước deadline

Dùng môi trường demo và checkpoint cục bộ. Mốc `d167964` chạy lệnh `compare_clause_scope` bên dưới với đích `baseline-pilot`. Trên bản đã cập nhật hiển thị, chạy lại với đích `after-pilot`, rồi dùng hai bản chụp để đối chiếu. Các tệp đã công bố vẫn là kết quả của cấu hình và giao diện ghi trong manifest của chúng.

```powershell
python -X utf8 -m experiments.application.compare_clause_scope --output outputs/development/pre-deadline-display/after-pilot
python -X utf8 -m experiments.application.replay_retrieval_display --output outputs/development/pre-deadline-display/replay.json
```

Kết quả gồm đối chiếu điểm và mã đoạn trước lớp hiển thị, ca Điều đúng nhưng Khoản chưa đúng trên run D2 đã ghim, và phép thử bật/tắt ưu tiên tốt nghiệp trên cùng giao diện. [Kết quả và giới hạn kiểm](results/retrieval-display.md)

## E2 trên D1-test

[Bảng chỉ số theo mức trùng từ](results/E2/d1-test.md) dùng ba bảng xếp hạng E1 đã lưu. Để tái lập, chạy từ gốc repo trong [môi trường truy hồi D1](../external_dataset/README.md#truy-hồi-phase-3).

```powershell
& $d1Python -m experiments.application.analyze_d1_overlap --e1-summary outputs/d1-test-rerun/summary.json --output outputs/d1-test-overlap/replay.json
```

Lệnh trên đọc lượt E1 vừa chạy, đối chiếu SHA-256 của câu hỏi và từng bảng xếp hạng trước khi chấm. Nếu giữ nguyên các tệp đầu vào tại đường dẫn của lượt đã công bố, có thể bỏ `--e1-summary` để dùng [manifest E1 đã kiểm](../external_dataset/results/E1/d1-test.json). Dùng `--input` khi CSV đúng checksum nằm ở đường dẫn khác. File kết quả lưu mốc Jaccard, mã câu từng nhóm, chỉ số và khoảng tin cậy.

## Chấm D2-test

[Bảng E2 và E3 của lượt chạy 26/11](results/D2/d2-test.md), [dữ liệu kết quả và cấu hình](results/D2/summary.json) và [biểu đồ risk–coverage](results/D2/risk-coverage.png) dùng toàn bộ bộ nhãn đã chốt. Ba bảng xếp hạng của lượt chạy này nằm trong `outputs/d2-test/runs/` trên máy Huy.

Dùng [nhãn D2 đã chốt](../../data/d2/queries_d2.jsonl) với [lệnh truy hồi HCMUS](../external_dataset/README.md#lệnh-chuẩn-bị-hcmus-và-đánh-giá-d2) để lưu xếp hạng đủ 51 Điều của BM25, SimCSE-VN và Hybrid. Chạy lệnh sau từ gốc repo bằng môi trường truy hồi có Matplotlib. Lệnh đọc lại ba xếp hạng đã lưu và hai văn bản nguồn đã kiểm SHA-256.

```powershell
$env:PYTHONPATH = 'src'
& $d1Python -m experiments.application.evaluate_d2 --chunks data/processed/d2/corpus.jsonl --runs outputs/d2-test --output outputs/d2-evaluation
```

Bộ chấm lấy trọng số, ngưỡng và checkpoint từ [cấu hình chốt trên D1-dev](../external_dataset/results/D1-dev-tuning/summary.json). Với lượt truy hồi có checksum trong `summary.json`, lệnh đối chiếu SHA-256 của corpus, nhãn và cả ba xếp hạng. Với bản xuất cũ, bảng kết quả ghi rõ checksum được tính khi chấm. Dùng `--queries` nếu file nhãn đã chốt nằm ở đường dẫn khác và chỉ định một thư mục đầu ra mới.

- `d2-test.md` ghi Hit@k và MRR@10 theo Điều và chủ đề, Clause@1 trên câu có nhãn Khoản, chênh lệch Hybrid so với BM25 cùng khoảng tin cậy 95%. Bảng có số câu, kết quả chung, các nhóm trùng từ và nhóm `origin: form` nếu có.
- `summary.json` ghi mã câu từng nhóm, mốc Jaccard, số liệu cảnh báo tại ngưỡng cố định, từng điểm risk–coverage và checksum đầu vào. Chỉ số có mẫu số bằng 0 ghi `null`.
- `risk-coverage.png` có đường theo Điều và theo chủ đề khi có câu trong phạm vi. Độ bao phủ tính trên toàn bộ câu, risk tính trên câu trong phạm vi đã được đánh dấu tin cậy, và false-confidence tính riêng trên các câu ngoài phạm vi. Xem [quy tắc tính](../../docs/application/PROJECT.md#63-baseline-và-metrics).

Lượt chạy đã kiểm SHA-256 của đầu vào và cả ba bảng xếp hạng. Chỉ số E2, khoảng tin cậy và cảnh báo E3 đã được tính lại độc lập từ các xếp hạng lưu.

## Phân tích lỗi E5

[Bảng D1-test](results/E5/d1-test.md) ghi kết quả kiểm chéo thứ hạng và chunk được chọn từ ba bảng xếp hạng gốc. [Bảng D2-test](results/E5/d2-test.md) đối chiếu thứ hạng theo Điều và chủ đề, Khoản được chọn, điểm cảnh báo và nguyên văn hai quy chế.

## So sánh trước khi thay bản truy hồi

[Kết quả trên 16 câu phát triển](results/clause-scope-pilot/comparison.md) đối chiếu từng câu trên Hybrid hiện tại và ba bản thử. Bộ kiểm tra đồng thuận vẫn chấp nhận sai câu đăng ký bù và cảnh báo thêm ba câu có đáp án. [Nhãn và căn cứ nguồn](../../data/development/clause-scope-pilot.jsonl) · [Thiết kế và tiêu chí thay bản](clause-scope-comparison.md)

Chạy từ gốc repo bằng môi trường truy hồi đã chuẩn bị checkpoint và corpus HCMUS. Chọn một thư mục đầu ra mới.

```powershell
$env:PYTHONPATH = 'src'
& $d1Python -m experiments.application.compare_clause_scope --model-path outputs/d1-model --output outputs/development/clause-scope-replay
```

Lệnh kiểm checksum trước khi chạy, gửi từng câu riêng và lưu hai tệp kết quả cùng 64 bản HTML trong `html/`. [Manifest](results/clause-scope-pilot/summary.json) ghi thứ tự đoạn, cấu hình và mã thực chạy. [Dự đoán từng câu](results/clause-scope-pilot/predictions.jsonl) lưu điểm thô dùng chung, đủ 51 Điều, các Khoản của A và K, quyết định và bằng chứng hiển thị của cả bốn bản. Với `evidence_path`, danh sách rỗng nghĩa là thấy căn cứ ngay, danh sách có phần tử là các thao tác cần mở, còn `null` nghĩa là thiếu căn cứ trong chủ đề đầu hoặc câu nằm ngoài phạm vi. Các bản HTML tái tạo cục bộ có trích đoạn từ văn bản nguồn.

## Phát lại đối chiếu thư viện tài liệu

Từ gốc repo, dùng Python 3.11 trong [môi trường demo](../../apps/README.md#chạy-cục-bộ), PDF QĐ 1175 đã ghi trong [metadata D2](../../data/d2/documents.yaml) và checkpoint đã tải đủ. Nếu lưu PDF hoặc checkpoint ở vị trí khác, dùng `--pdf` hoặc `--model-path`. Lệnh chạy ngoại tuyến với các tệp cục bộ đã xác minh SHA-256. Chọn một tệp JSON mới trong thư mục đã có.

```powershell
$env:PYTHONPATH = 'src'
$env:HF_HUB_OFFLINE = '1'
& $d1Python -X utf8 -m experiments.application.compare_document_library --output outputs/development/document-library-replay.json
```

Lệnh dựng chỉ mục tạm qua cùng luồng nhập PDF của tab Tài liệu của tôi. Nó dùng đúng năm câu phát triển `pilot-01`, `pilot-03`, `pilot-05`, `pilot-15`, `pilot-16`, đối chiếu top 3 của BM25 và Hybrid ở trọng số BM25 0,6 với [mốc `95df6b8`](results/workspace-audit/2026-12-04-document-library.json). JSON ghi Điều, Khoản, trang, trích đoạn và điểm xếp hạng của lần chạy. Mốc cũ lưu trích dẫn và kết quả đối chiếu cụm từ.

[Kết quả trên chỉ mục v6](results/workspace-audit/2026-12-04-document-library-fh.json) là nguồn số liệu của phần thư viện trong báo cáo Application. So với [phiếu v5](results/workspace-audit/2026-12-04-document-library-replay.json), kết quả của cả năm câu trùng về trích đoạn, thứ hạng và điểm.

Ở bốn câu có đáp án trong PDF, hạng 1 đạt khi đúng Điều, Khoản, trang và chứa đủ cụm từ đã xác định trước. `regression_reasons` cho biết ca nào đang đạt ở mốc cũ rồi mất căn cứ, kèm sai vị trí hoặc cụm từ bị thiếu. Với `pilot-16`, JSON ghi HTML của thẻ Hybrid người dùng nhìn thấy và để trống kết quả chấm hạng 1. Đây là phép kiểm hồi quy trên bộ phát triển.

## Thử mở phiên bản được hỏi

Phát lại điểm của **bản A** trên cùng 16 câu. Đối chứng đưa bản 2026 lên đầu mỗi chủ đề. Bản thử chỉ đưa văn bản sinh viên nêu đích danh lên đầu trong các phiên bản sẵn có của chủ đề. Câu chỉ nhắc khóa tuyển, năm học, hai phiên bản hoặc không nêu năm dùng thứ tự đối chứng. Cả hai cách dùng cùng 51 Điều, các đoạn đã chọn và quyết định cảnh báo trước khi gộp chủ đề.

Chỉ tính “thấy ngay” khi câu có đáp án và sinh viên đọc được căn cứ đủ trả lời trong đúng phiên bản, ngay trong thẻ đầu ở trạng thái mặc định. Báo số cặp được lợi hoặc mất căn cứ, tách câu yêu cầu bản 2021, bản 2026, câu chỉ nhắc năm học và câu không nêu năm. Hiệu quả của việc yêu cầu sinh viên chọn khóa là câu hỏi UX riêng.

```powershell
$env:PYTHONPATH = 'src'
& $d1Python -m experiments.application.compare_edition_display --output outputs/development/edition-display-replay
```

Lệnh so phiên bản lịch sử đọc renderer đã ghim ở `2db2021` từ Git và đối chiếu SHA-256 trước khi phát lại. Chạy trong checkout có lịch sử đó để giữ nguyên HTML đối chứng khi app hiện tại đã thay giao diện.

Lệnh cần corpus HCMUS và dùng điểm truy hồi đã lưu trong repo. Thư mục mới sẽ có `summary.json` và hai bản HTML cho mỗi câu trong `html/`. [Kết quả và các câu thay đổi](results/edition-display-pilot/comparison.md)

### Mô phỏng hai cách chọn khóa

Gói ngoại tuyến có hai giao diện dùng **cùng 17 câu**. Mẫu A yêu cầu chọn khóa ở màn hình đầu. Mẫu B nhận câu hỏi ngay và chỉ hỏi năm nhập học khi cần xác định quy chế áp dụng cho cá nhân. Hai mẫu dùng chung kết quả đã kiểm của 16 câu phát triển, kể cả thứ tự phiên bản và cảnh báo. Câu thứ 17 tra trực tiếp Điều 27 của quy chế 2026. Khi câu hỏi nêu rõ năm văn bản, lựa chọn khóa trong phiên vẫn cho phép mở đúng văn bản được hỏi. [Ba tình huống và câu hỏi chung](cohort_study/study.json)

Giải nén `mo-phong-chon-khoa.zip` và mở `huong-dan-mo-phong.html` để xem hai mẫu, ba tình huống và căn cứ đối chiếu. K24 và K26 dùng cùng một câu hỏi về quy chế áp dụng cho mình. Tình huống tra cứu chung hỏi về điểm chuyên cần của học phần thực hành. Các nguồn mở cục bộ. Lựa chọn khóa chỉ tồn tại trong trang đang mở.

Để dựng lại từ gốc repo, dùng Python có PyYAML. Bộ dựng kiểm SHA-256 của trang kết quả và các bản sao văn bản. Nếu thiếu thư mục phát lại, bộ dựng dùng quy trình ở mục trên với môi trường và corpus HCMUS của nhóm. Nguồn cục bộ gồm PDF 2021 trong `data/raw/d2/`, PDF 2026 `QD3087-official.pdf` và hai ảnh `qd-91-trang-1.png`, `qd-91-trang-2.png` trong `outputs/d2/e5-source-review/`. Có thể truyền `--documents "đường dẫn tới thư mục van-ban đã giải nén"` để dùng lại nguồn của một gói trước.

```powershell
$env:PYTHONPATH = 'src'
python -m experiments.application.cohort_study.build --output outputs/development/mo-phong-chon-khoa
```

Phép kiểm bên dưới cần Chrome và Python có Playwright. Nó giải nén ZIP vào thư mục tạm, ngắt mạng của trình duyệt, thử đủ ba nhiệm vụ ở cả hai mẫu, đối chiếu 16 cặp kết quả và kiểm tra liên kết nguồn. Thêm `--screenshots outputs/development/anh-thu-nghiem-chon-khoa` để tạo riêng bộ ảnh phục vụ đánh giá giao diện. Dùng thư mục đích mới cho mỗi lần đóng gói hoặc xuất ảnh.

```powershell
python -m experiments.application.cohort_study.check_ui outputs/development/mo-phong-chon-khoa/mo-phong-chon-khoa.zip
```

### Chạy sáu lượt mô phỏng

Lệnh mở gói trong Chrome ngoại tuyến, nhập câu của từng tình huống, kiểm đoạn căn cứ đầu tiên đang hiện và bấm mở văn bản nguồn. Mỗi tổ hợp giữa hai mẫu và ba tình huống dùng một phiên mới. Cần Chrome và Python có Playwright. [Kết quả, cách tính thao tác và lỗi đã sửa](results/cohort-walkthrough/comparison.md)

```powershell
python -m experiments.application.cohort_study.run_walkthrough outputs/development/mo-phong-chon-khoa/mo-phong-chon-khoa.zip --output outputs/development/kiem-tra-mo-phong-chon-khoa
```

Chọn thư mục đích mới khi chạy lại. Thư mục chứa bảng TSV ghi kết quả từng lượt, nhật ký sự kiện, sáu ảnh PNG và một ZIP để đối chiếu.

## Kiểm tra khoản điều kiện tốt nghiệp

Hai tệp kết quả dưới đây ghi nhận giao diện ở thời điểm D-37. D-38 bổ sung phần giải thích cho từng đoạn. D-39 hiển thị thêm điểm hoặc căn cứ ưu tiên trên tiêu đề thẻ. Phép so toàn bộ phản hồi theo byte cũng ghi nhận thay đổi giao diện này.

Câu hỏi chung về điều kiện tốt nghiệp được kiểm ở K24 (Điều 17 khoản 3, bản 2021) và K26 (Điều 19 khoản 1, bản 2026). Thành công yêu cầu đúng năm, Điều, Khoản ở thẻ đầu và thẻ đã mở. Câu hỏi về hồ sơ và người ký là đối chứng để phát hiện trường hợp bị chuyển nhầm sang danh sách điều kiện.

Trên demo CPU với trọng số Hybrid 0,6 và ngưỡng 0,6201629042625427 đã chốt, ba cách hỏi điều kiện trên hai khóa tăng từ **0/6 lên 6/6** lượt mở đúng. Bốn lượt đối chứng (hai câu trên hai khóa) có phản hồi trùng từng byte. Cả 16 câu trong bộ phát triển mở cũng có phản hồi trùng từng byte, gồm HTML tra cứu, HTML từ khóa và thông báo. Tám câu có nhãn Khoản, tám câu ngoài phạm vi. Câu hỏi nêu bản 2021 được thử ở K24, câu nêu bản 2026 ở K26, các câu còn lại ở Tra cứu chung. Đây là phép kiểm thay đổi trên dữ liệu phát triển, không phải ước lượng chất lượng trên câu hỏi mới. [Bản trước](results/graduation-excerpts/before.json) · [Bản sau](results/graduation-excerpts/after.json)

Mở [demo theo cấu hình đã đo](../../apps/README.md#chạy-cục-bộ), rồi chạy trong môi trường demo từ gốc repo. Mỗi lần chạy dùng một tệp đầu ra mới. Bộ kiểm đọc trọng số và ngưỡng do chính máy chủ khai báo. Khi truyền `--baseline`, cấu hình và bộ câu phát triển phải khớp trước khi so. Dùng `--url` nếu demo chạy ở địa chỉ khác. Kiểm Chrome với `tools/check_search_ui.py --d1` kiểm thêm nội dung danh sách điều kiện ở cả hai khóa.

```powershell
python -m experiments.application.check_graduation_excerpts --output outputs/development/graduation-replay.json --baseline experiments/application/results/graduation-excerpts/before.json
```
## Ghi hai lượt phát lại học thuật

Chạy từ gốc repo trong môi trường demo có checkpoint và corpus HCMUS đã ghim. Dùng thư mục cache riêng nếu đang đối chiếu giao diện.

```powershell
$env:PYTHONPATH = 'src'
python -X utf8 -m experiments.application.trace_semantic_display --explorer --cache-dir outputs/academic-cache --output outputs/academic-traces-check.json
```

Hai câu công khai chạy qua bộ chấm điểm và bộ render thật. Miền min–max dùng toàn bộ cực đại theo Điều của chỉ mục HCMUS. Bảng xuất chỉ giữ một số ứng viên và đoạn công khai cần cho Explorer. Độ trễ trong trace là của công việc thu bản ghi, có thể khác giữa lần chạy. `commit` nhận diện HEAD lúc ghi, còn `renderer_sha256` nhận diện byte của `apps/app.py` lúc ghi, kể cả khi có diff cục bộ. Tệp trace phát hành dùng LF để giữ SHA-256 khi checkout trên Windows. [Bản ghi được dùng trong ứng dụng](../../apps/academic-traces.json) · [Kết quả tái ghi độc lập](../../docs/reviews/final-independent-release-audit.md)
