Viết cho: Huy, Minh và AI Agent phụ trách sửa nhánh thư viện tài liệu.

# Checklist nghiệm thu tab Tài liệu của tôi

Tài liệu ghi các phép nghiệm thu của nhánh thư viện ngày 04/12/2026. Công việc trước deadline theo [checklist Final](../UniSearch-SimCSE-Implementation-Checklist-Final.md).

**Mốc chấm ngày 04/12/2026** là nhánh `feat/document-library` tại `95df6b85200ed05bb8f14a0ef733978dac2144f1`, so với `main` tại `5958a3a`. Phạm vi gồm nhập PDF/TXT, truy hồi trong một tài liệu, kiểm chứng trích dẫn, khôi phục chỉ mục và ảnh hưởng tới HCMUS/D1. Điểm thể hiện mức sẵn sàng đưa tính năng vào bản demo của nhóm. Điểm học phần do giảng viên chấm riêng.

## Bảng điểm

| Tiêu chí | Mốc `95df6b8` | Căn cứ ở mốc trước sửa |
|---|---:|---|
| Trích dẫn đúng nguồn, Điều, Khoản và vị trí | 18/30 | Nhận đủ 24 Điều của QĐ 1175 ở cả PDF và TXT. Sai số dòng TXT (7 điểm), gán nhầm phụ lục (3 điểm), đưa số trang PDF vào chỉ mục (2 điểm). |
| Chất lượng chọn trích đoạn và bằng chứng đánh giá | 14/20 | Cả hai phương pháp truy hồi cùng hoạt động. Hybrid có thể chọn sai đoạn khi nhiều Điều đồng điểm (4 điểm). Thiếu phép kiểm lặp lại với checkpoint thật trên tài liệu nhập (2 điểm). |
| Lưu trữ, toàn vẹn và khôi phục | 15/20 | Có kiểm SHA-256 bản gốc, phát hiện chỉ mục cũ, khôi phục từ bản gốc. Chỉ mục hợp lệ về hình thức vẫn có thể cung cấp nội dung sai hoặc gây lỗi ngoài luồng khôi phục (5 điểm). |
| Giao diện và khả năng tự phục hồi | 11/15 | Chuyển tài liệu, giữ câu hỏi và ẩn kết quả cũ có kiểm trên Chrome. Lỗi nhập chỉ hiện thông báo chung (2 điểm). Nút mở thư viện trên màn hình hẹp thiếu tên truy cập (2 điểm). |
| Kiểm thử hồi quy, cài đặt và bàn giao | 10/15 | Bộ test đầy đủ đạt. Lệnh kiểm tối thiểu theo README có ca lỗi (4 điểm). Tài liệu mô tả sai số tab khi thiếu D1 (1 điểm). |
| **Tổng** | **68/100** | Mốc trước sửa. |

**Bản sửa cục bộ đạt 100/100** theo cùng bảng điểm, kể cả sau khi mở rộng nghiệm thu F và H. A–H đem lại 29 điểm, I–J thêm 3 điểm. [Bằng chứng kiểm lại sau rà soát](#kiểm-lại-f-và-h-sau-rà-soát).

Mỗi ô dưới đây chỉ được cộng điểm khi người sửa đính kèm kết quả nghiệm thu trên đúng commit. Giữ bộ nhãn và cấu hình đã chốt. Một vấn đề chỉ trừ ở một tiêu chí. Chạy lại toàn bộ các phép kiểm chịu ảnh hưởng nếu sửa tiếp sau lần nghiệm thu.

## Ưu tiên cao

- [x] **A · Sửa số dòng TXT (7 điểm).**

  - **Bằng chứng.** Tại `Document.page_info` và `document_chunks`, dòng 54 và 117, `splitlines()` coi ký tự ngắt trang là một lần xuống dòng. Trong QĐ 1175, trình đọc tệp theo CR/LF có 847 dòng. Tab báo 864 dòng. Khoản 3 Điều 17 ở dòng 655 nhưng thẻ ghi 668, là đầu Khoản 4. Điều 24 ở dòng 837 nhưng thẻ ghi 854, vượt cuối tệp.
  - **Sửa** bằng cách dùng cùng quy ước LF, CRLF hoặc CR cho đếm dòng và định vị, giữ offset trên chuỗi gốc.
  - **Nghiệm thu** bằng tệp thật và fixture ngắn chứa ký tự ngắt trang. Tiêu đề Điều 17 phải ở dòng 651, Khoản 3 ở dòng 655, Điều 24 ở dòng 837. Chạy lại các ca LF/CRLF/CR, BOM và NFD. Tăng phiên bản chỉ mục khi bố cục lưu thay đổi và thử lập lại chỉ mục cũ. [Bộ đọc](../../src/simcse_lab/retrieval/library.py) · [TXT đối chiếu](../../data/d2/Quy_che_dao_tao_2021_QD1175.txt)
  - **Đã đạt.** Hai test mới trước sửa báo 6 thay vì 5 dòng ở fixture và 864 thay vì 847 dòng ở TXT thật. Sau sửa, kiểm đúng 651, 655 và 837 cùng offset trên bản gốc. Đã dựng chỉ mục v3 từ mã tại `95df6b8`, lập lại bằng v4, mở lại với đối tượng thư viện mới và kiểm dữ liệu gốc trùng từng byte. Các ca LF, CRLF, CR, BOM và NFD đều đạt. [Test hồi quy](../../tests/test_document_library.py)

- [x] **B · Kiểm toàn vẹn nội dung của chỉ mục đã lưu (5 điểm).**

  - **Bằng chứng.** `DocumentLibrary._load_index` dòng 290 xác minh nhiều điều kiện về ID và vector. Trong một bản sao thử nghiệm, chỉ đổi văn bản của một đoạn rồi ghi lại NPZ hợp lệ. Bản gốc vẫn đúng SHA-256 nhưng `load` trả văn bản đã đổi. Với danh sách từ rỗng ở mọi đoạn, cùng đường chạy phát sinh `ZeroDivisionError`.
  - **Sửa** để phát hiện chỉ mục không còn khớp lúc tạo, kiểm kiểu và ràng buộc của trường được dùng khi tìm hoặc hiển thị, trả lỗi tiếng Việt có hành động **Lập lại chỉ mục**. Nếu dùng checksum cho NPZ, cập nhật checksum và chỉ mục theo cách người đọc luôn thấy một phiên bản nhất quán.
  - **Nghiệm thu** bằng bốn ca: sửa text trong NPZ, toàn bộ từ rỗng, đọc trong lúc rebuild, và rebuild từ bản gốc sau lỗi. Phải khôi phục được đúng trích đoạn, trang/dòng và kết quả sau khởi động lại. [Lưu và đọc chỉ mục](../../src/simcse_lab/retrieval/library.py) · [Kiểm thử hiện có](../../tests/test_document_library.py)
  - **Đã đạt.** Ca đổi text và ca toàn bộ từ rỗng thất bại ở mốc cũ. Sau sửa, cả hai trả lỗi tiếng Việt có thao tác **Lập lại chỉ mục**, kể cả ca từ rỗng có checksum khớp. Đọc qua hai đối tượng thư viện trong lúc dựng chỉ mục tiếp tục thấy trích đoạn hợp lệ. Sau dựng lại và mở mới, ca PDF trả lại dữ liệu đã lưu và liên kết trang 2. Ca nâng cấp TXT trả đúng dải dòng như mục A.

- [x] **C · Sửa Hybrid chọn tiêu đề khi các Điều đồng điểm (4 điểm).**

  - **Bằng chứng.** Tại `RetrievalIndex.rank`, dòng 84–99, chuẩn hóa theo điểm lớn nhất của mỗi Điều làm mất chênh lệch giữa các đoạn nếu cực đại của tất cả Điều bằng nhau. Đã gọi trực tiếp hàm thật với hai Điều A/B, mỗi Điều có tiêu đề rồi đến nội dung. Cả BM25 và cosine lần lượt là `[0, 1, 0, 1]`. Trọng số 0 và 1 chọn A1/B1, còn 0,6 chọn A0/B0.
  - **Sửa** cách chọn trích đoạn của tab tài liệu khi kênh điểm bị suy biến.
  - **Nghiệm thu** trên cùng fixture: trả A1/B1 ở trọng số 0,6, giữ thứ tự Điều khi hòa, giữ hành vi ở hai đầu trọng số và ở tài liệu một Điều. Chạy cả test xếp hạng HCMUS/D1 theo hợp đồng đang có. [Xếp hạng](../../src/simcse_lab/retrieval/search.py) · [Nơi tab gọi truy hồi](../../apps/document_library.py)
  - **Đã đạt.** Ở mốc cũ, trọng số 0,6 chọn hai tiêu đề. Bản sửa chọn đúng Khoản 1 của cả hai Điều theo thứ tự cũ, với trọng số 0, 0,6 và 1. Ca tài liệu một Điều tiếp tục đạt. Bộ test HCMUS/D1 đạt, phát lại 16 câu HCMUS khớp bản đã lưu.

- [x] **D · Khôi phục lệnh kiểm từ cấu hình cài tối thiểu (4 điểm).**

  - **Bằng chứng.** README gốc hướng dẫn cài `.[test]` rồi chạy pytest. Trong Python hệ thống có Torch, pytest, NumPy, PyYAML và pypdf nhưng thiếu `rank_bm25`, mô-đun mới có 14 ca lỗi, 9 đạt, 1 bỏ qua. Ca `test_single_article_multiple_clauses_and_html` hỏng ngay tại import BM25.
  - **Sửa** bằng cách khai báo đủ phụ thuộc cho nhóm test được cam kết chạy và ghi rõ môi trường kiểm tích hợp gồm Playwright và Chrome. Giữ các assertion hiện có.
  - **Nghiệm thu** trên hai môi trường: từ hướng dẫn tối thiểu phải chạy được phần đã cam kết và công khai các ca cần môi trường khác. Môi trường đầy đủ phải chạy tất cả ca thư viện, bao gồm PDF, route mở tệp và Chrome, với 0 lỗi và 0 ca bỏ qua. [Lệnh cài và kiểm](../../README.md) · [Nhóm phụ thuộc](../../pyproject.toml) · [Mô-đun lỗi](../../tests/test_document_library.py)
  - **Đã đạt.** Trước sửa, chạy lại ca mẫu và nhận `ModuleNotFoundError: No module named 'rank_bm25'`. Sau sửa, `pip install ".[test]"` và `pip check` thành công trong môi trường Python 3.11.9 dành cho phép kiểm, dùng lại Torch CPU 2.5.1. `pytest tests -q -rs` đạt 869 ca, bỏ qua 5 ca Gradio và 4 ca MP4 vì hai gói thuộc môi trường tích hợp chưa được cài. Môi trường tích hợp đạt 878 ca, 0 bỏ qua, gồm cả PDF, route mở PDF và Chrome. Lệnh cài thường xử lý được lỗi `UnicodeEncodeError` của chế độ editable trên đường dẫn Windows có dấu. [Hướng dẫn tích hợp](../../apps/README.md#kiểm-thử-tích-hợp)

## Ưu tiên kế tiếp

- [x] **E · Ngừng gán nội dung phụ lục cho Khoản trước đó (3 điểm).**

  - **Bằng chứng.** `_SECTION.fullmatch`, dòng 128, nhận tiêu đề phụ lục có dấu phân cách nhưng bỏ sót tiêu đề có tên viết liền sau ký hiệu. Tạo TXT năm dòng theo thứ tự `Điều 3. Thủ tục`, `1. Nộp đơn.`, một dòng trống, `PHỤ LỤC A BIỂU MẪU`, `Mẫu đề nghị cấp lại thẻ.`. Hiện đoạn cuối cùng nằm trong Điều 3 Khoản 1.
  - **Sửa** ranh giới tiêu đề có tên phía sau và dùng trang/dòng khi không xác định được Điều.
  - **Nghiệm thu** trên TXT và PDF hai trang: biểu mẫu phải đứng ngoài Khoản 1, câu văn “xem Phụ lục A” nằm giữa khoản phải giữ Khoản 1, câu nối tiếp qua trang bình thường vẫn thuộc khoản gốc. [Parser](../../src/simcse_lab/retrieval/library.py)
  - **Đã đạt.** Ba dạng tiêu đề trên TXT có ký hiệu chữ cái, số La Mã và chữ số đã tách khỏi Khoản 1. Trích dẫn biểu mẫu dùng dòng 5–6. Trên PDF tiếng Việt hai trang, câu dẫn chiếu “xem Phụ lục A” và câu nối sang trang 2 vẫn thuộc Điều 3 Khoản 1. Biểu mẫu dùng liên kết trang 2. [Test hồi quy](../../tests/test_document_library.py)

- [x] **F · Loại số trang PDF đứng riêng khỏi căn cứ (2 điểm).**

  - **Bằng chứng.** Chạy parser trên PDF chính thức 18 trang của QĐ 1175 với bộ đếm từ đơn giản để cô lập lỗi dàn trang. Có năm đoạn chỉ gồm số, tương ứng các trang 1, 5, 6, 14 và 16. Ví dụ đoạn `14` mang nhãn Điều 16 Khoản 4.
  - **Sửa** gắn vị trí lề với đúng dòng chữ cần loại, bảo toàn offset và số trang vật lý dù thứ tự ghi chữ trong PDF thay đổi.
  - **Nghiệm thu** trên PDF thật với tokenizer thật: năm đoạn trên không xuất hiện độc lập, số trong bảng điểm và danh sách điều kiện vẫn còn. Điều 17 Khoản 3 vẫn dẫn trang 14. Fixture giữ nguyên số hợp lệ trong thân trang khi số ở lề được trích trước, sau hoặc xen giữa phần thân. [Chia đoạn](../../src/simcse_lab/retrieval/library.py) · [Metadata nguồn](../../data/d2/documents.yaml)
  - **Đã đạt.** Trên QĐ 1175, tokenizer thật lập 144 đoạn, giảm từ 149. Số trang ở lề trên của đủ 18 trang đã được bỏ khỏi chỉ mục. Bảng điểm ở trang 10 và 13, cùng đủ điểm a–f của Điều 17 Khoản 3 ở trang 14, vẫn có trong trích đoạn. Từng offset khớp chuỗi trích xuất gốc. Fixture dùng cùng số cho phần nội dung và số trang ở lề để kiểm ứng dụng giữ đúng số trong nội dung.

- [x] **G · Thêm phép kiểm chất lượng lặp lại trên tài liệu nhập (2 điểm).**

  - **Bằng chứng.** Test hiện dùng `CountingEncoder`. Đã có phiếu baseline cho năm câu phát triển trên PDF 2021. Đưa phép đối chiếu này vào lệnh có thể chạy lại trên cùng bộ câu và cùng PDF trước khi đổi truy hồi.
  - **Nghiệm thu** bằng một lệnh chạy ngoại tuyến được ghi trong README: cố định hash tài liệu, checkpoint, trọng số, ID câu, top 3 và điểm BM25 đối chứng. Với mỗi câu trong phạm vi, ghi Điều/Khoản, trang và kiểm xem trích đoạn chứa đủ căn cứ. Với câu ngoài phạm vi, ghi người dùng thấy gì. Lưu so sánh trước/sau, giải thích từng ca đổi đúng thành sai. D2-test dành riêng cho đánh giá cuối. [Bộ phát triển](../../data/development/clause-scope-pilot.jsonl) · [Căn cứ đã xác định trước](../../experiments/application/compare_clause_scope.py)
  - **Đã đạt.** Lệnh `experiments.application.compare_document_library` chạy lại đủ 5 câu với PDF và checkpoint đã xác minh hash. Lần chạy thứ hai chặn kết nối mạng trong tiến trình Python và cho tệp JSON trùng từng byte. Cả 30 trích dẫn của lần chạy khớp lượt E–F và có điểm xếp hạng. Hybrid đủ căn cứ ngay ở hạng 1 cho 4/4 câu có đáp án và BM25 đạt 3/4, cùng kết quả với mốc `95df6b8`. Không có ca từ đủ căn cứ thành thiếu căn cứ. Với câu ngoài phạm vi `pilot-16`, HTML ghi các thẻ Hybrid thực tế, dẫn đầu là Điều 13 Khoản 1 trang 10. Sáu test riêng và bộ kiểm liên quan gồm 76 test đều đạt. [Lệnh chạy](../../experiments/application/README.md#phát-lại-đối-chiếu-thư-viện-tài-liệu) · [Đầu ra có điểm và trích đoạn](../../experiments/application/results/workspace-audit/2026-12-04-document-library-replay.json)

- [x] **H · Hướng dẫn thử lại khi mất kết nối lúc nhập (2 điểm).**

  - **Bằng chứng.** Chrome ở 320 px: chọn TXT hợp lệ, đợi xem trước, ngắt một yêu cầu lúc bấm **Lập chỉ mục**. Gradio hiện nhiều nhãn `Error`, không có câu tiếng Việt giải thích. Tệp được giữ và bấm lại thành công sau khi có kết nối.
  - **Sửa** thông báo lỗi truyền tải ngay trong vùng trạng thái của tab và đóng luồng lỗi để lần thử lại nhận được kết quả.
  - **Nghiệm thu** khi ngắt đúng một lần trên `/queue/join`, hoặc ngắt `/queue/data` sau khi máy chủ nhận yêu cầu. Chrome có thông báo tiếng Việt qua `role=status`, giữ tệp và tài liệu đang chọn, đưa tiêu điểm về nút **Lập chỉ mục**. Nhấn Enter để thử lại, chọn đúng một mục và tra cứu được. [Sự kiện nhập](../../apps/document_library.py) · [Phản hồi trình duyệt](../../apps/library.js)
  - **Đã đạt.** Test Chrome 320 × 740 ngắt đúng một yêu cầu `/gradio_api/queue/join` sau khi xem trước TXT. Trước sửa, test thất bại vì thiếu thông báo tiếng Việt. Sau sửa, thông báo có `role=status`, tệp B còn ở phần xem trước và tài liệu A vẫn được chọn. Tiêu điểm về nút **Lập chỉ mục**. Nhấn Enter để nhập B, thông báo thử lại biến mất và danh sách có đúng một mục B. Lượt kiểm riêng xác nhận lớp thông báo `Error` gốc của Gradio có độ mờ 0. Bộ kiểm thư viện, phát lại và app đạt 82 test, 0 bỏ qua, 31 cảnh báo. [Test hồi quy](../../tests/test_document_library.py)

- [x] **I · Sửa hướng dẫn cho máy thiếu corpus D1 (1 điểm).**

  - **Bằng chứng trước sửa.** README ứng dụng từng ghi khi thiếu D1 thì app mở riêng HCMUS. Hàm `main` luôn truyền thư viện cho `create_demo`, còn điều kiện D1 chỉ điều khiển tab ViRHE4QA.
  - **Nghiệm thu** bằng hai cấu hình: khi thiếu D1 có HCMUS và Tài liệu của tôi; khi có D1 có đủ ba tab. Ghi vào hướng dẫn chạy và sơ đồ ứng dụng phần liên quan, gồm đường dẫn lưu tài liệu, cách cài pypdf và lệnh kiểm. Chạy checker Markdown. [Hướng dẫn](../../apps/README.md) · [Điểm khởi chạy](../../apps/app.py) · [Đặc tả](../application/PROJECT.md#54-interface--định-dạng-dữ-liệu)
  - **Đã đạt.** Hai ca qua `apps.app.main` dùng corpus kiểm thử cục bộ và kiểm trực tiếp trên Chrome ở 1440 px. Khi đường dẫn D1 mặc định không có tệp, giao diện hiện HCMUS và Tài liệu của tôi. Khi đặt corpus D1 tại đường dẫn mặc định, giao diện có thêm ViRHE4QA (D1). Cả hai cấu hình mở được thư viện. Hướng dẫn và sơ đồ nêu mặc định tìm corpus, cách chỉ định tệp khác, nơi lưu chỉ mục, nhóm cài pypdf và lệnh chạy hai ca. [Hướng dẫn tích hợp](../../apps/README.md#kiểm-thử-tích-hợp)

- [x] **J · Đặt tên cho nút mở danh sách nguồn ở màn hình hẹp (2 điểm).**

  - **Bằng chứng.** Khi bật đủ ba nguồn ở 320 px, Gradio chuyển Tài liệu của tôi vào menu dấu ba chấm. Cây trợ năng của Chrome chỉ hiển thị `button` và hình bên trong. Đã mở đúng nút bằng Enter rồi truy hồi được Điều 18 Khoản 4 trên trang 15.
  - **Sửa** để nút có tên tiếng Việt diễn tả tác dụng và trạng thái đóng/mở.
  - **Nghiệm thu** từ HCMUS bằng bàn phím ở 320 px: đến nút bằng Tab, trình duyệt công bố tên và trạng thái, mở bằng Enter, chọn thư viện, gửi câu hỏi, trở lại HCMUS. Kiểm thêm ở 1440 px khi các tab hiển thị trực tiếp. [Bộ chọn nguồn](../../apps/app.py) · [Điều khiển bàn phím](../../apps/search.js)
  - **Đã đạt.** Ca Chrome 320 px thất bại trước sửa vì nút không có tên truy cập. Sau sửa, Tab từ HCMUS tới nút **Các nguồn tra cứu khác** với viền tiêu điểm. Enter mở và Space đóng danh sách. Sau khi chọn thư viện bằng Tab và Enter, tiêu điểm trở lại nút chọn nguồn, người dùng gửi được câu hỏi rồi trở về HCMUS bằng bàn phím. Ở 1440 px, ba nguồn hiện trực tiếp. Trên app dùng checkpoint thật, Chrome 158.0.8127.89 ghi tên nút và `aria-expanded` theo chuỗi `false → true → false`. [Test hồi quy](../../tests/test_document_library.py)

## Bằng chứng trên mốc 95df6b8

- **Kiểm thử.** Python 3.11.9, CPU, Gradio 5.49.1, pypdf 6.10.0, Playwright 1.56.0. Lệnh `python -X utf8 -m pytest tests -q -rs --disable-warnings` đạt 870 test, 0 bỏ qua, 25 cảnh báo trong 177,30 giây. Lượt riêng trên Python 3.14 với `outputs/d1-runtime` đạt 73 test, bỏ qua 5 do thiếu Gradio ở ba mô-đun thư viện, truy hồi D1 và app. Môi trường dùng để tái hiện D bỏ đường dẫn `outputs/d1-runtime`.
- **Ba nguồn trên Chrome.** Điểm khởi chạy `apps/app.py` dùng checkpoint đã kiểm hash, corpus HCMUS và D1 thật, CPU 4 luồng, trọng số 0,6 và ngưỡng 0,6201629042625427 của demo. Các hành trình `check_journey` và `check_d1` đạt ở 1440 × 960 và 320 × 740. Tại 1440 px đã nhập PDF QĐ 1175 qua giao diện, chờ lập chỉ mục, gửi năm câu và đối chiếu byte PDF tải từ cả năm liên kết. Tại 320 px đã kiểm riêng thao tác vào menu trên bố cục ba nguồn và truy hồi bằng chỉ mục thật đã lưu. Khung nội dung rộng đúng 320 px. Lỗi timeout ban đầu thuộc bộ kiểm vì tìm tab trực tiếp. Phát hiện J dựa trên cây trợ năng sau khi kiểm đúng menu.
- **Căn cứ trả về.** PDF QĐ 1175 có 18 trang và lập được 149 đoạn với checkpoint thật. Với bốn câu phát triển có đáp án trong văn bản này, Hybrid trả đúng Điều/Khoản, đúng trang ở hạng 1 và trích đoạn chứa đủ cụm căn cứ đã xác định trước ở cả bốn. BM25 đạt cùng điều kiện ở ba câu; với `pilot-15`, đáp án đứng thứ hai. Với `pilot-16` hỏi cước tem đi Nhật, cả hai vẫn trả Điều 13 Khoản 1 trang 10. Đây là quan sát trên các câu đã nêu. Khi thiết kế giao diện cho câu ngoài phạm vi, ưu tiên diễn đạt rõ đây là đoạn gần nhất và cần đối chiếu, kiểm trên tập phát triển riêng trước khi thêm ngưỡng. [Cấu hình, hash, ID đoạn, trang và top 3 cho từng phương pháp](../../experiments/application/results/workspace-audit/2026-12-04-document-library.json)
- **Giới hạn đầu vào.** Đã thử TXT 500.000 và 500.001 ký tự, tài liệu 1.200 và 1.201 đoạn, cùng PDF 151 trang. Các ca trong giới hạn đã nêu được nhận, các ca vượt giới hạn bị từ chối. Đã kiểm mã Gradio cho đường nhận file có `preprocess=False` và kiểm mã ứng dụng cho đường mở PDF. [Mã Gradio 5.49.1](https://github.com/gradio-app/gradio/blob/gradio%405.49.1/gradio/blocks.py#L1620)
- **Hiệu năng và phần chưa kiểm.** Với 1.200 đoạn TXT tổng hợp và vector giả 768 chiều, trung vị của 10 lượt `load` sau một lượt làm nóng là 34,1 ms trên Python 3.14, NumPy 2.3.4 trên máy kiểm. Đây chỉ là thời gian nạp lại chỉ mục. Chưa đo độ trễ đầu cuối trên PDF gần 15 MiB, tải đồng thời nhiều tiến trình, hoặc dùng trình đọc màn hình thật. Giữ các việc đo này ngoài số điểm trừ khi có yêu cầu tương ứng.

## Kiểm lại bản sửa A–D

- **Test trước và sau sửa.** Tám ca được chọn cho A–C có 5 ca lỗi và 3 ca đối chứng đạt trên mã gốc. Sau sửa, cả 8 ca đạt. Lệnh `python -X utf8 -m pytest tests -q -rs --disable-warnings` đạt 878 test, 0 bỏ qua và 25 cảnh báo trong môi trường tích hợp. Xem hai môi trường tại mục D.
- **HCMUS và D1.** Phát lại bộ hiển thị HCMUS cho kết quả của cả 16 câu trùng bản đã lưu, cùng hash đầu vào. `check_journey` và `check_d1` trong `tools/check_search_ui.py` đều đạt ở 1440 × 960 và 320 × 740, dùng corpus thật, checkpoint đã kiểm hash, trọng số BM25 0,6 và ngưỡng 0,6201629042625427.
- **So lại tài liệu nhập.** Trên cùng PDF QĐ 1175, cùng checkpoint và năm câu phát triển, cả 30 vị trí trong top 3 của BM25 và Hybrid khớp mốc `95df6b8` về ID trích đoạn, Điều, Khoản và trang. Đối chiếu các cụm căn cứ đã xác định trước cũng cho cùng kết quả. Chrome desktop tải lại đúng byte PDF qua cả năm liên kết. Ở 320 px, lượt kiểm riêng mở thư viện bằng bàn phím, tra đúng Điều 18 Khoản 4 trang 15 và tải lại PDF trùng bản gốc với HTTP 200. [Kết quả, cấu hình và hash của bản sửa](../../experiments/application/results/workspace-audit/2026-12-04-document-library-abcd.json)

## Kiểm lại bản sửa E–F

- **Tái hiện trước khi sửa.** Sáu ca mới cho kết quả 5 lỗi, 1 ca đối chứng đạt trên bản A–D. Bản E–F đạt tất cả sáu ca. `python -X utf8 -m pytest tests -q -rs --disable-warnings` chạy trên Python 3.11.9 và đạt **884 test, 0 bỏ qua**, với 25 cảnh báo. `pip check` ở môi trường tối thiểu không có xung đột. Mô-đun thư viện trong môi trường này đạt **37 test**, bỏ qua một ca Gradio đã ghi trong hướng dẫn.
- **Lập lại chỉ mục v4.** Đã dùng chỉ mục QĐ 1175 thực tế từ lượt A–D. Lượt v5 yêu cầu lập lại. Sau lập lại và mở thư viện ở đối tượng mới, trích dẫn Điều 17 Khoản 3 mở trang 14 và bytes PDF vẫn trùng tệp gốc.
- **Đối chiếu trên năm câu phát triển.** Hybrid tiếp tục mở đủ căn cứ hạng 1 ở 4/4 câu có đáp án. BM25 tiếp tục đạt 3/4. Bốn câu có đáp án giữ cùng Điều, Khoản và trang trong top 3 của cả hai phương pháp. Với `pilot-16`, câu ngoài phạm vi, Hybrid đổi thẻ hạng 3 từ Điều 20 Khoản 1 sang tiêu đề Điều 20, cùng trang 16. Hạng 1 của câu này vẫn là Điều 13 Khoản 1. [Cấu hình, hash và kết quả từng câu](../../experiments/application/results/workspace-audit/2026-12-04-document-library-ef.json)

## Kiểm lại bản sửa I–J và nghiệm thu cuối

- **Kiểm hồi quy.** `python -X utf8 -m pytest tests -q -rs --disable-warnings` trên Python 3.11.9 đạt 893 test, 0 bỏ qua, 35 cảnh báo. Kiểm cú pháp `node --check apps/search.js` và checker Markdown đạt.
- **App và dữ liệu thật.** `python -X utf8 tools/check_search_ui.py --d1` đạt HCMUS và ViRHE4QA tại 1440 × 960 và 320 × 740. App nạp toàn bộ hai corpus trên máy, xác minh checkpoint, dùng CPU 4 luồng, trọng số BM25 0,6 và ngưỡng 0,6201629042625427. Tại cả hai kích thước, đã nhập và tra cứu PDF QĐ 1175 cùng một TXT kiểm thử. Liên kết Điều 18 Khoản 4 mở đúng trang 15 và trả PDF trùng từng byte với bản gốc.
- **Chất lượng thư viện.** Chạy lại lệnh G trên bản cuối và đối chiếu với phiếu G. Cấu hình, trích đoạn và toàn bộ điểm xếp hạng của năm câu đều khớp. [Phiếu đối chiếu G](../../experiments/application/results/workspace-audit/2026-12-04-document-library-replay.json)

## Kiểm lại F và H sau rà soát

- **F · Trước và sau sửa.** Bốn ca PDF thất bại khi phần thân và lề dùng cùng chữ số nhưng thứ tự ghi chữ khác thứ tự trên trang. Sau sửa, cả bốn ca giữ đúng số trong nội dung, cắt đúng dòng ở lề và giữ offset trích đoạn. Chỉ mục v6 yêu cầu lập lại từ bản gốc. Kiểm thử v5 xác nhận bản cũ được phát hiện, dựng lại và tra cứu được sau khi mở thư viện mới. [Test PDF và nâng cấp](../../tests/test_document_library.py)
- **H · Trước và sau sửa.** Trước sửa, Chrome ở 320 × 740 không hiện hướng dẫn khi `/queue/join` đã trả HTTP 200 nhưng kết nối tới `/queue/data` bị ngắt. Ca ngắt thân phản hồi sau khi `/queue/data` trả HTTP 200 và đã gửi dữ liệu phát hiện cùng hiện tượng. Sau sửa, cả hai ca và ca `/queue/join` đều hiện thông báo tiếng Việt, giữ tệp cùng tài liệu đang chọn, trả tiêu điểm về nút nhập và cho nhấn Enter để thử lại. Sau khi thử lại có đúng một mục và tra cứu được. [Test Chrome](../../tests/test_document_library.py)
- **Phát lại QĐ 1175.** Python 3.11 dùng checkpoint đã xác minh hash, CPU 4 luồng, trọng số BM25 0,6, top 3. Năm câu phát triển khớp phiếu trước về toàn bộ trích đoạn và điểm. Hybrid đủ căn cứ hạng 1 cho 4/4 câu có đáp án, BM25 đạt 3/4. Câu ngoài phạm vi vẫn trả thẻ truy hồi. Cấu hình phát lại chỉ đổi phiên bản chỉ mục từ v5 lên v6. [Kết quả trên bản hiện tại](../../experiments/application/results/workspace-audit/2026-12-04-document-library-fh.json)
- **Hồi quy A–J.** `python -X utf8 -m pytest tests -p no:cacheprovider -q -rs --disable-warnings --tb=short` đạt 900 test, 0 bỏ qua, 54 cảnh báo trong môi trường demo Python 3.11.9. Môi trường cài tối thiểu đạt 42 ca thư viện và bỏ qua 6 ca cần Gradio. `pip check` ở môi trường tối thiểu không có xung đột. Bản sửa giữ nút lập chỉ mục ở trạng thái vô hiệu và ẩn nút xóa tệp trong lúc chờ máy chủ. [Test thư viện và nguồn tra cứu](../../tests/test_document_library.py)
- **Chrome với dữ liệu thật.** Chrome 158.0.8127.108 ở 320 × 740 mở và đóng được bộ chọn nguồn bằng bàn phím. Chỉ mục QĐ 1175 v6 có 144 trích đoạn khớp offset. Đã đối chiếu phần thân của cả 18 trang sau khi bỏ đúng số ở lề. Câu hỏi về giấy phát kèm bằng mở Điều 18 Khoản 4 trang 15 và tải lại PDF trùng từng byte. Ca nhập TXT ngắt `/queue/data` sau HTTP 200 của `/queue/join` giữ tệp, hiện tiếng Việt và tra cứu được sau khi thử lại bằng Enter. Với HCMUS, câu hỏi mẫu trả chủ đề hoãn thi. Với ViRHE4QA, truy vấn tốt nghiệp UIT hệ Chính quy trả Điều 33. Hai ca có và thiếu D1 ở 1440 px chạy trong bộ pytest với corpus kiểm thử. Lượt chạy lại toàn bộ hành trình Chrome dùng corpus thật hết thời gian ở lượt đầu. Các kết quả ở đây là lượt kiểm tập trung trên 320 px.
- **Báo cáo.** Phần Application có mục *Search in an Imported Document* mô tả và ghi kết quả trên đúng bộ phát triển. Bản PDF dựng được 12 trang, 0 cảnh báo và 0 TODO. Đã kiểm bố cục trên trang 10 và phần nối nội dung ở trang 11. [Nguồn LaTeX](../report/sections/application.tex)

## Kiểm lại khi có thay đổi

1. Dùng [lệnh phát lại thư viện](../../experiments/application/README.md#phát-lại-đối-chiếu-thư-viện-tài-liệu) để kiểm hồi quy chất lượng sau mỗi thay đổi truy hồi của tab. Nếu cách lưu hoặc cách chia đoạn thay đổi, kiểm việc lập lại chỉ mục từ phiên bản đang dùng.
2. Với mỗi ô, ghi phiên bản đã kiểm, lệnh, kết quả trước/sau và vị trí bằng chứng. Chỉ đánh dấu hoàn tất khi đáp ứng đủ tình huống trong ô.
3. Chạy lại `python -m pytest tests -q -rs`, `python -X utf8 tools/check_docs.py`, và `python -X utf8 tools/check_search_ui.py --d1` trên app dùng checkpoint thật. Kiểm riêng hành trình tải PDF/TXT ở 1440 px và 320 px. Chỉ chấm 100/100 khi tất cả A–J đạt trên cùng bản và các đường dùng cũ vẫn đạt.
4. Huy quyết định có đưa nhánh này vào video/gói nộp hay không. Gói chờ hiện tại dùng nền `5958a3a`, đã kiểm 171 SHA-256. Nếu chọn bản mới, đối chiếu lại commit của mã, ZIP và video theo [quy trình bàn giao](../README.md#báo-cáo-và-video).
