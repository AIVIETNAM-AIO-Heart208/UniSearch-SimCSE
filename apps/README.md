# UniSearch-SimCSE

Demo mở ở **HCMUS** và luôn có tab **Tài liệu của tôi**. Khi có corpus D1, ứng dụng thêm tab **Quy chế UIT (ViRHE4QA)**. Mỗi nguồn có phạm vi, câu hỏi và kết quả riêng.

Thanh điều hướng chính gồm **Tra cứu**, **Cách hoạt động**, **Thực nghiệm** và **Về dự án**. Các tab nguồn nằm trong Tra cứu. Khi chuyển khu vực rồi quay lại, câu hỏi, phạm vi và kết quả đang đọc vẫn được giữ trong phiên.

## Tài liệu của tôi

Chọn **Tài liệu của tôi → Thêm tài liệu**, mở một PDF có lớp chữ hoặc TXT UTF-8 và đọc phần xem trước. Bấm **Lập chỉ mục**. Chọn tài liệu trong danh sách, gõ câu hỏi tiếng Việt và nhấn **Enter** hoặc **Tra cứu**. Đổi tài liệu rồi nhấn Enter để hỏi lại trong tài liệu vừa chọn. Mỗi lượt hiện tối đa ba đoạn trong tệp đã chọn. Dùng **Mở PDF ở trang N** để đối chiếu trang vật lý hoặc xem dải dòng ghi trong kết quả TXT. **Đọc thêm ngữ cảnh** xuất hiện khi chỉ mục có cửa sổ cùng đoạn với phần chồng lấn khớp. Với đoạn tiếp sang trang khác, mở bản PDF để đọc tiếp.

Nếu tab báo chưa nhận được kết quả lập chỉ mục, kiểm tra kết nối rồi thử lại. Tệp ở phần xem trước và tài liệu đang tra cứu vẫn được giữ, kể cả khi máy chủ đã nhận yêu cầu nhưng trình duyệt mất luồng kết quả. Khi tiêu điểm trở về **Lập chỉ mục**, nhấn **Enter** để thử lại. Nếu máy chủ đã lưu tệp thì lần thử lại chọn mục đã lưu.

Giới hạn mỗi file là 15 MiB, 150 trang PDF, 500.000 ký tự trích được và 1.200 đoạn. Với PDF có một số trang là ảnh, phần xem trước và trạng thái sau khi nhập nêu số trang có chữ. PDF scan hoàn toàn cần một bản đã nhận dạng chữ. Thư viện giữ bản gốc và chỉ mục trong `outputs/document-library/` để dùng lại sau khi tắt app. Hai file có cùng nội dung dùng chung một mục. Nếu chỉ mục cần cập nhật, chọn tài liệu và mở **Quản lý tài liệu → Lập lại chỉ mục**. Thêm `--library-path` để dùng một thư mục thư viện riêng khi thử nghiệm.

Tab dùng chung SimCSE-VN và bộ truy hồi Hybrid. Trọng số BM25 dùng giá trị của `--weight`, mặc định 0.6 khi chỉ riêng tab này không nhận giá trị từ dòng lệnh.

Với thư viện dùng chỉ mục v1–v5, chọn **Lập lại chỉ mục** một lần cho mỗi tài liệu. Chỉ mục v6 nhận tiêu đề có tên ngay sau số hoặc ký hiệu phụ lục. Với PDF, ứng dụng chỉ bỏ dòng khi chính dòng đó nằm ở lề và trùng số trang vật lý, kể cả khi thứ tự lưu chữ trong PDF khác thứ tự trên trang. Phần trích dẫn vẫn dẫn đến đúng trang của bản gốc. Chỉ mục kiểm checksum khi mở. TXT đếm số dòng theo LF, CRLF hoặc CR.

Khi chỉ mục hỏng, dùng cùng thao tác để dựng lại từ bản gốc. Nếu tệp gốc đã bị thay đổi, bị thiếu hoặc mục tài liệu gặp lỗi metadata, dùng **Thêm tài liệu** để nhập lại đúng bản gốc. Khi nhập lại cùng nội dung và định dạng, thư viện cập nhật tên hiển thị theo file vừa chọn.

[Lệnh so BM25 và Hybrid ngoại tuyến trên PDF QĐ 1175](../experiments/application/README.md#phát-lại-đối-chiếu-thư-viện-tài-liệu) lưu trích đoạn, điểm và phần căn cứ của năm câu phát triển đã chốt.

## Tra cứu ViRHE4QA

Chọn **Chính quy**, **Từ xa** hoặc **Tra cứu chung** trước khi nhập câu hỏi. Hai lựa chọn theo hệ chỉ tìm trong văn bản đã xác định hệ qua tên nguồn. Tra cứu chung tìm trên toàn bộ D1, kể cả các văn bản chưa xác định hệ.

Thử câu **Điều kiện xét công nhận tốt nghiệp là gì** rồi nhấn **Enter** hoặc **Tra cứu**. Lượt kiểm với câu này mở **Điều 33 Khoản 1** cho Chính quy và **Điều 19 Khoản 1** cho Từ xa. Với biến thể Từ xa có dấu hỏi cuối câu, kết quả có thể khớp tiêu đề **Điều 19**, rồi mở phần đọc thêm chứa Khoản 1 và ba điều kiện ở dòng 1273. Phần giải thích ghi rõ đối tượng của cosine. Giao diện ghi rõ giới hạn đối chiếu trang PDF cho hệ này.

Mở thẻ để xem trích đoạn, tên văn bản và dòng trong bộ dữ liệu của tác giả. Nếu kết quả đầu tiên mở ra và chỉ khớp với tiêu đề Điều, thẻ mở phần nguồn để bạn đọc nội dung bên dưới. **Vì sao có kết quả này?** cho biết mã đoạn và điểm của tiêu đề. Khi chưa kiểm được phần nối, ứng dụng hiện từng đoạn riêng.

Chọn **Mở PDF UIT** để tới đúng trang đã kiểm. Với hai văn bản dùng Internet Archive, liên kết ghi **Mở bản lưu PDF UIT**. Nếu dịch vụ lưu trữ tạm ngừng cho tải, chọn **Bộ dữ liệu gốc ViRHE4QA** và tìm dòng được ghi trong `raw_excel/train.xlsx`. D1 tra cứu phiên bản văn bản trong bộ dữ liệu, gồm cả văn bản cũ. [Độ phủ theo văn bản](../data/README.md#nguồn-văn-bản-d1)

Từ gốc repo, chạy cùng lệnh mở app ở mục [Chạy cục bộ](#chạy-cục-bộ). App tự tìm corpus theo thứ tự `outputs/d1-test/inputs/corpus.jsonl`, `data/processed/d1/dense/corpus.jsonl`, rồi `data/processed/d1/corpus.jsonl`. Có thể chỉ định tệp bằng `--d1-corpus "đường-dẫn/corpus.jsonl"`. Nếu không tìm thấy corpus D1, hai tab **HCMUS** và **Tài liệu của tôi** vẫn sử dụng được. Để bật D1 từ bản clone hoặc gói giải nén, tải CSV đã ghim và chạy `data/prepare_virhe4qa.py` theo [hướng dẫn dữ liệu D1](../experiments/external_dataset/README.md), rồi mở lại app. HCMUS và D1 lập chỉ mục riêng từ cùng checkpoint và lưu cache NPZ có kiểm checksum SHA-256 trong `<library-path>/.index-cache` (lần chạy lạnh đầu tiên trên CPU cần khoảng 1 phút cho HCMUS và khoảng 3 phút nền cho D1, giao diện hiện thông báo đợi sau 5 giây với giới hạn 360 giây; từ lần mở sau cả hai nguồn nạp dưới 1 giây). Thư viện lưu chỉ mục theo từng tệp đã nhập.

## Tra cứu HCMUS

Chọn khóa tuyển sinh trước khi nhập câu hỏi. K21–K25 tra văn bản gốc năm 2021 và có thể mở quy chế 2026 cùng chủ đề để đối chiếu theo Điều 27. Đọc thêm hướng dẫn của Trường dành cho K2025 trở về trước để xác định điều khoản được áp dụng. Từ K26, cả hai tab kết quả chỉ tra quy chế 2026. Chọn **Trước K21** sẽ thấy ngay thông báo thiếu quy chế nền. Chọn **Tra cứu chung** để tham khảo cả hai bản hiện có. Đổi khóa rồi nhấn **Enter** để tra lại câu đang nhập.

Hỏi **Điều kiện xét công nhận tốt nghiệp là gì** để mở danh sách điều kiện trong **Điều 17 khoản 3** với K21–K25, hoặc **Điều 19 khoản 1** từ K26. Demo nhận diện các cách hỏi chung về điều kiện và kiểm tra câu dẫn cùng danh sách trong nguồn. Khi tìm thấy đúng một khoản như vậy ở phiên bản đang hiển thị, demo đưa khoản đó lên đầu và mở trọn danh sách từ điểm a đến điểm f. Các câu hỏi cụ thể về nộp hồ sơ, người ký hoặc xếp hạng vẫn dùng cách xếp hạng thông thường.

Nhập câu hỏi về quy chế đào tạo của HCMUS và nhấn **Enter** hoặc **Tra cứu**. Cả **Kết quả kết hợp (Hybrid)** và **Từ khóa (BM25)** dùng cảnh báo và quy tắc mở thẻ đầu theo đoạn của chính tab. Bạn vẫn có thể mở thẻ khi độ khớp thấp. Với học bổng, học phí hoặc chính sách khác, liên kết **Tra văn bản khác của Trường** mở [danh mục của Phòng Thanh tra – Pháp chế](https://ttpc.hcmus.edu.vn/he-thong-van-ban-quan-ly-noi-bo/).

## Trích đoạn trên giao diện

- **Bố cục Folio Split và chế độ Sáng/Tối:** từ chiều rộng `1080 CSS px` trở lên, cả ba nguồn hiển thị theo bố cục hai vùng Master–Detail gồm cột danh sách kết quả bên trái (`356 px`, không cắt tiêu đề Điều) và vùng đọc bên phải; dưới `1080 CSS px` tự thu về một cột xếp gọn trên cùng một DOM. Thanh đầu trang có nút chuyển Sáng/Tối (Archival Stone / Neutral Obsidian) mặc định theo cài đặt hệ thống và ghi nhớ lựa chọn trên trình duyệt. Khi tiêu điểm nằm trong cột kết quả bên trái, dùng **↑** / **↓** / **Home** / **End** để chuyển kết quả mà không nhảy cuộn.
- HCMUS hiện tối đa ba chủ đề. Mỗi thẻ lấy Điều đứng đầu của chủ đề trong phạm vi đang tra cứu; khi tra chung, Điều dẫn đầu có thể thuộc bản 2021 hoặc 2026. Mở **Điều cùng chủ đề** để đọc những Điều liên quan, cũng như bản đối chiếu nếu có.
- Mở **Xem các Khoản của Điều X** (lưới 2 cột gọn, nhấn **Escape** để đóng và trả tiêu điểm) rồi chọn một Khoản để đọc tại chỗ cùng thanh chuyển nhanh 1 hàng mà không nhảy cuộn. Hai Khoản cùng số được phân biệt theo lần xuất hiện. **Về đoạn được tìm thấy** (hoặc **Về đoạn ưu tiên** trên thẻ ưu tiên tốt nghiệp) trở về đúng đoạn, nguồn và điểm ban đầu. Nếu chưa đối chiếu được toàn văn Điều với chỉ mục, dùng đường dẫn văn bản gốc.
- Với HCMUS, phần đọc có thể hiện các bước thủ tục và điều kiện đã xác minh, kể cả với cách hỏi hồ sơ được xử lý ra sao. Khi trích đoạn chưa nêu đủ thành phần hồ sơ hoặc lịch nộp, khối thủ tục hướng người đọc đến thông báo của Trường. **Căn cứ dẫn chiếu** mở điều khoản được nêu trong cùng quy chế. Nhãn **Căn cứ gián tiếp** xuất hiện khi đoạn liệt kê điều kiện theo hướng ngược với câu hỏi. Các phần đọc thêm giữ nguồn, Khoản, Điểm và trang riêng. [Cách chấm và các ca đã kiểm](../experiments/application/results/semantic-display-audit.md)
- **Chọn lọc căn cứ thận trọng trong cùng Điều (Guarded A2).** Ứng dụng chọn đoạn sau xếp hạng gốc và giữ điểm, thứ tự Điều và luật ưu tiên tốt nghiệp D-37. `G1_heading_only` chỉ thay tiêu đề trống nội dung bằng Khoản phù hợp. `G2_statutory_list` kiểm Khoản liệt kê điều kiện cho câu hỏi cần danh sách, kể cả khi câu dẫn đặt điều kiện trước kết quả như “có đủ các điều kiện sau đây có thể …”. Câu hỏi có hướng tích cực hoặc tiêu cực đòi căn cứ cùng hướng. Câu hỏi trung tính có thể nhận căn cứ có hướng xác định. Khoản có hướng hỗn hợp hoặc chưa xác định không dùng để thay tiêu đề hay trích dẫn phụ cho câu hỏi có hướng rõ. [Quyết định và ngưỡng D-44](../docs/application/PROJECT.md#83-decision-log)
- Thẻ được đổi hiện **Chọn Khoản nội dung** hoặc **Chọn Khoản điều kiện**. Phần đọc mở trọn Khoản khi xác minh được ranh giới bằng nguồn. Thư viện cập nhật dải trang PDF hoặc dòng TXT theo nội dung thực sự hiển thị. UIT dùng phạm vi đã xác minh trong đoạn nguồn ViRHE4QA. Nếu phần tiếp nối chưa xác minh được, thẻ báo rõ phạm vi trích đoạn.
- **Điểm xếp hạng Điều**, **Cosine gốc / ưu tiên** của hai đoạn trong chỉ mục và **Xem đoạn truy xuất ban đầu** nằm trong phần giải thích. HCMUS và UIT xét cảnh báo theo cosine nhỏ hơn của hai đoạn và giữ thẻ dưới ngưỡng ở trạng thái thu gọn. Thư viện hiện dòng nhắc tham khảo khi cosine dưới `0,62` ở chế độ Hybrid hoặc Dense. [Chi tiết các ca kiểm chứng](../experiments/application/results/retrieval-display.md#kiểm-chứng-tính-đúng-và-đầy-đủ-của-guarded-a2-10122026)
- Mở **Vì sao có kết quả này?** trên HCMUS hoặc UIT (hoặc **Vì sao mở đoạn này?** khi Guarded A2 kích hoạt trong **Tài liệu của tôi**) để xem tên phương pháp, điểm xếp hạng và cosine của đoạn hoặc tiêu đề truy xuất. Với lượt thay đoạn hay đổi thứ tự do ưu tiên tốt nghiệp, nhãn **Chọn theo khóa** hoặc **Chọn theo điều kiện tốt nghiệp** xuất hiện và phần giải thích cho biết đoạn truy xuất ban đầu. Thẻ ưu tiên tốt nghiệp có thể mở dưới ngưỡng và vẫn hiện cảnh báo.
- Nguồn HCMUS ghi quyết định, ngày, Điều/Khoản và trang vật lý PDF nếu đã xác minh. Với QĐ 3087, giao diện ghi rõ nội dung từ bản ChatGPT chép scan đã hiệu đính và dẫn PDF của Trường để đối chiếu. Khi nguồn có sửa đổi, ghi chú và liên kết quyết định sửa đổi nằm cạnh đoạn liên quan.
- **Xem bảng theo QĐ 91/QĐ-KHTN** mở bảng đã đối chiếu từ bản ký. Bảng gốc năm 2021 vẫn đọc được với nhãn nguồn lịch sử. Các đoạn 2021 liên quan tới CV 1856 dẫn đúng mục trong hướng dẫn cho K2025 trở về trước. [Phạm vi nguồn bổ sung](../data/d2/README.md#nguồn-bổ-sung-dùng-trong-giao-diện)
- Tab **Từ khóa (BM25)** liệt kê những chủ đề có điểm từ khóa khác 0 trong phạm vi đã chọn. Khi phạm vi này thiếu tín hiệu từ khóa, tab gợi ý đổi từ khóa hoặc mở riêng danh sách điều kiện D-37 đã xác minh. Trường hợp D-37 ghi rõ điểm BM25 bằng 0 và vẫn giữ cảnh báo cosine.
- Khi sửa câu hỏi hoặc đổi lựa chọn, giao diện gỡ kết quả cũ. Trong lúc chờ, thông báo ghi **Đang tìm các đoạn trong tài liệu…**. Nếu gửi thất bại, bạn có thể gửi lại câu hỏi đang nhập.
- Dùng phím **Tab** để tới ô hỏi hoặc nhóm tab. Khi tiêu điểm nằm trên tên tab, dùng **←** hoặc **→** để chuyển giữa các tab hiện trên hàng. Trên màn hình hẹp, dùng **Tab** tới nút dấu ba chấm **Các nguồn tra cứu khác**. Nhấn **Enter** hoặc **Space** để mở hoặc đóng danh sách. Khi danh sách mở, dùng **Tab** tới nguồn cần chọn và **Enter** để mở nguồn đó, hoặc nhấn **Escape** để đóng danh sách và đưa tiêu điểm về nút nguồn.
- Giao diện nối các dòng của cùng đoạn, bỏ dấu dàn trang, trình bày danh sách, công thức và bảng bằng các phần tử riêng. Nếu đoạn khớp bắt đầu hoặc kết thúc giữa một đoạn văn hay bảng, ứng dụng dùng vị trí ký tự trùng khớp trong cùng Khoản để hiển thị trọn phần đó. Điểm truy hồi được giữ nguyên khi hiển thị trích đoạn. Với câu hỏi về điểm trung bình, mở **Xem bảng xếp loại** để đọc từng khoảng điểm.
- Bản ChatGPT chép từ bản scan của QĐ 3087 được nhóm hiệu đính theo PDF chính thức. Thông tin ghi công nằm trong [hồ sơ dữ liệu](../data/d2/README.md#file). Sinh viên thấy số hiệu, ngày ban hành và liên kết đến PDF khi tra cứu. [Checklist rà giao diện](../docs/reviews/workspace.md#kiểm-tra-giao-diện-tra-cứu)

## Chạy cục bộ

Ứng dụng dùng corpus có đủ hai phiên bản, tiêu đề Điều, thông tin hiệu lực và liên kết sửa đổi QĐ 91/2023 của Điều 15 bản 2021.

Nếu mở từ hồ sơ chờ video hoặc gói nộp đã giải nén, chạy các lệnh dưới trong thư mục `source`. Corpus đã có tại `data/processed/d2/corpus.jsonl`. Khi đã có checkpoint và môi trường, app chạy được ngoại tuyến.

Trên Windows, tạo môi trường Python 3.11 từ gốc mã nguồn. Nếu đã có môi trường demo, đặt `$d1Python` thành đường dẫn Python của môi trường đó.

```powershell
py -3.11 -m venv outputs/demo-venv
$d1Python = '.\outputs\demo-venv\Scripts\python.exe'
```

Cài môi trường của bản demo và tải bảy tệp checkpoint theo phiên bản đã ghim. Nhóm `[demo]` cài Gradio và pypdf để đọc PDF trong thư viện. Lần tải đầu cần khoảng 520 MiB. Nếu đã có checkpoint đúng phiên bản ở `outputs/d1-model`, chuyển sang bước mở app.

```powershell
& $d1Python -X utf8 -m pip install ".[test,retrieval,demo]" "torch==2.5.1" "transformers==4.46.3" "huggingface-hub==0.36.2" "numpy==1.23.5" "scikit-learn==1.2.2"
& $d1Python -c "from huggingface_hub import snapshot_download; from simcse_lab.model.encoders import MODEL_ID, REVISION, SNAPSHOT_HASHES; snapshot_download(MODEL_ID, revision=REVISION, allow_patterns=list(SNAPSHOT_HASHES), local_dir='outputs/d1-model')"
```

Với bản clone, [chuẩn bị corpus HCMUS](../experiments/external_dataset/README.md#lệnh-chuẩn-bị-hcmus-và-đánh-giá-d2) sau khi có đủ hai nguồn. Với bản giải nén, mở app ngay bằng lệnh dưới rồi vào địa chỉ cục bộ Gradio in ra.

```powershell
& $d1Python apps/app.py --model-path outputs/d1-model --corpus data/processed/d2/corpus.jsonl `
  --weight '0.6' --threshold '0.6201629042625427'
```

Nếu môi trường demo đã có từ trước hoặc sau khi chỉnh mã trong `src/simcse_lab/`, cài lại gói cục bộ một lần từ gốc repo để lệnh chạy với `-E` luôn dùng đúng mã mới.

```powershell
& .\outputs\demo-venv\Scripts\python.exe -E -X utf8 -m pip install --no-deps --force-reinstall .
& .\outputs\demo-venv\Scripts\python.exe -E apps/app.py --model-path outputs/d1-model --corpus data/processed/d2/corpus.jsonl --weight 0.6 --threshold 0.6201629042625427
```

Hai tham số lấy từ [cấu hình đã chốt trên D1-dev](../experiments/external_dataset/results/D1-dev-tuning/handoff.md). Khi bỏ trọng số, tab tra cứu dùng dense SimCSE-VN. Khi bỏ ngưỡng, tab này báo chưa cấu hình cảnh báo.

### Chọn CPU hoặc GPU

Mặc định `--device auto` dùng CUDA cho encoder SimCSE-VN khi PyTorch nhận GPU NVIDIA. Nếu CUDA không khả dụng, app chọn CPU. Terminal in `SimCSE encoder: CUDA (tên GPU)` hoặc `SimCSE encoder: CPU` khi khởi động.

Trên máy Windows có GPU NVIDIA và driver tương thích CUDA 12.4, có thể cài bản PyTorch CUDA 2.5.1 vào chính môi trường demo. Chạy lệnh cài một lần từ gốc repo.

```powershell
$d1Python = '.\outputs\demo-venv\Scripts\python.exe'
& $d1Python -E -m pip install --index-url https://download.pytorch.org/whl/cu124 'torch==2.5.1+cu124'
& $d1Python -E -c "import torch; print(torch.__version__, torch.cuda.is_available())"
```

Chọn một trong ba lệnh mở app dưới đây.

```powershell
$d1Python = '.\outputs\demo-venv\Scripts\python.exe'
$demoArgs = @('apps/app.py', '--model-path', 'outputs/d1-model', '--corpus', 'data/processed/d2/corpus.jsonl', '--weight', '0.6', '--threshold', '0.6201629042625427')
& $d1Python -E @demoArgs               # Mặc định ưu tiên CUDA
& $d1Python -E @demoArgs --device cuda # Báo lỗi nếu thiếu CUDA
& $d1Python -E @demoArgs --device cpu  # Chọn CPU
```

## Trình diễn học thuật

1. Mở **Về dự án**, sau đó tra một câu tùy ý trong **Tra cứu**. Đọc phiên bản và mở nguồn nếu có.
2. Mở **Cách hoạt động** và chọn một lượt HCMUS đã ghi. Bấm nút trên sơ đồ hoặc bước để xem dữ liệu. Dùng thanh tua để dừng ở một vị trí trong bước, **Phát** để tiếp tục, hoặc **Phát lại** để bắt đầu từ đầu. Có bốn tốc độ từ 0,5× đến 2×. Dùng ←, →, Home và End khi focus danh sách bước. **Trình chiếu** mở sơ đồ lớn. Chọn **Toàn màn hình** nếu trình duyệt cho phép. Nhấn Esc để về bố cục thường và giữ trạng thái phát. Trình phát tạm dừng khi chuyển trang hoặc khi focus vào điều khiển trong dữ liệu và phần giải thích của bước.
3. Ở **Xếp hạng**, chuyển giữa BM25, SimCSE-VN và Hybrid để theo dõi thứ tự ứng viên. Ví dụ Hybrid cho xem hai điểm gốc, miền chuẩn hóa trên 51 Điều, các trọng số và điểm cấp Điều. Mở **Đoạn tạo điểm cực đại và đoạn Hybrid** để đối chiếu mã đoạn. **Phạm vi & căn cứ** cho xem đoạn truy xuất và đoạn được chọn bởi D-37, Guarded A2 hoặc quy tắc giữ đoạn. Replay dùng lại dữ liệu đã ghi. Thời gian chuyển động thuộc phần trình diễn.
4. Trong **Khám phá thuật toán**, thử BM25, embedding, cosine, SimCSE học tương phản, InfoNCE và chia đoạn. Ví dụ embedding dùng token từ lượt đang chọn. Các bài còn lại dùng dữ liệu minh họa. Mở **Thực nghiệm** để xem STS, InfoNCE, D1-dev, D1-test, D2-test, cảnh báo và phép kiểm hiển thị D-37 theo đơn vị riêng.

Tệp HTML ngoại tuyến dùng lại cùng giao diện học thuật và dữ liệu đã đóng gói. Từ gốc repo, chọn một đường dẫn chưa có:

```powershell
python -X utf8 -m apps.academic --offline outputs/UniSearch-SimCSE-Offline.html
```

Mở tệp HTML trong Chrome. Trình phát, bài minh họa và bảng thực nghiệm hoạt động cục bộ. Các liên kết PDF và GitHub cần truy cập được nguồn tương ứng. Để khởi chạy ứng dụng Gradio đã cài checkpoint khi mất mạng, đặt `HF_HUB_OFFLINE=1` trong terminal của phiên. Bản demo lắng nghe trên `127.0.0.1` và tắt analytics của Gradio ngay khi khởi tạo.

Các số liệu đọc từ JSON kết quả đã lưu. Hai trace nhỏ có thể ghi lại bằng [công cụ đối chiếu hiện hành](../experiments/application/README.md#ghi-hai-lượt-phát-lại-học-thuật). [Storyboard và quyết định](../docs/reviews/premium-visualization.md) · [Kiểm toán phát hành cho vấn đáp](../docs/reviews/final-independent-release-audit.md)

## Kiểm thử tích hợp

Dùng Python 3.11 trong môi trường demo đã cài ở trên và Google Chrome. Lệnh dưới cài các phụ thuộc của bộ test đầy đủ, gồm Playwright cho Chrome và thư viện kiểm MP4. Ca đối chiếu với mã SimCSE gốc cần bản mã tại phiên bản ghim của [quy trình tái hiện](../experiments/reproduction/README.md).

```powershell
& $d1Python -X utf8 -m pip install ".[test,retrieval,evaluation,demo,submission]" "playwright==1.56.0"
& $d1Python -m pytest tests -q -rs
```

Để chạy riêng phần thư viện, mở từ gốc repo và dùng `& $d1Python -m pytest tests/test_document_library.py -q -rs`. Trong môi trường tích hợp, kết quả phải có cả các ca PDF, route mở tệp và Chrome.

Để kiểm riêng hai cấu hình có và thiếu corpus D1, cùng thao tác bàn phím trên màn hình hẹp, dùng `& $d1Python -m pytest tests/test_document_library.py -k source_tabs_and_keyboard_disclosure -q -rs`. Hai ca đi qua điểm khởi chạy với corpus kiểm thử cục bộ.

Sau khi `/config` trả HTTP 200, kiểm hành trình tra cứu bằng Chrome và Python có Playwright (đã thử với Playwright 1.56.0). Thêm `--d1` khi đã nạp ViRHE4QA. Lệnh kiểm từ 1440 đến 320 CSS px, mở Khoản bằng bàn phím, nguồn đã đối chiếu, mất kết nối, IME và phản hồi đến muộn. Để lưu ảnh PNG, thêm `--screenshots` và đường dẫn thư mục mới.

```powershell
python -X utf8 tools/check_search_ui.py --url http://127.0.0.1:7860
```
