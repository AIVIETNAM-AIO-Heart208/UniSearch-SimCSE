# UniSearch-SimCSE: Checklist triển khai chính thức trước deadline

Tài liệu triển khai dành cho Nhóm 14 và AI Agent. Bản hợp nhất ngày 09/12/2026: giữ các công việc của Implementation Checklist và bổ sung đặc tả UI/UX, tính nhất quán dữ liệu và kiểm thử. Đây là tài liệu triển khai chính thức trước deadline, thay thế các checklist trước đó; không thay thế tài liệu nghiên cứu hoặc quy chế gốc. Các ô chưa đánh dấu là công việc chưa được nghiệm thu. [Kết quả đối chiếu trước/sau](../experiments/application/results/retrieval-display.md)

Repository: https://github.com/AIVIETNAM-AIO-Heart208/UniSearch-SimCSE

**Trạng thái bàn giao ngày 10/12/2026: READY WITH DOCUMENTED LIMITATIONS.** Đã hoàn tất và xác minh kỹ thuật **99/102** mục (100% các mục kỹ thuật bắt buộc về hiển thị, nguồn trích dẫn, Điều/Khoản, phiên bản, phản hồi bất đồng bộ, thư viện tài liệu, khả năng khởi động/trình diễn và bất biến truy hồi). Thiết kế **Folio Split v3** (`D-42`) đã được audit độc lập cuối cùng, sửa toàn bộ 10 nhóm lỗi phát hiện (gồm cache chỉ mục NPZ kiểm checksum khắc phục timeout nạp lạnh D1 trên CPU, biểu tượng Dark Mode, quickbar đọc trọn Khoản, kiểm tra đầu vào trước tra cứu, khóa thu gọn vùng đọc desktop, tab `320 px`, chống chồng lấp header WCAG 1.4.12 ở `1080–1440 px`, sửa script phát lại ngoại tuyến, hoàn thiện UI Thư viện tài liệu và chi tiết Prototype v3) và giữ nguyên phương án A cho ưu tiên tốt nghiệp cùng toàn bộ backbone truy hồi. Theo quyết định ngày 10/12/2026 (`D-43`) do sát deadline, nhóm bỏ yêu cầu kiểm thử với 3–5 sinh viên; **3/102** mục quan sát/đo trên người dùng thật vẫn để trống có chủ đích và ghi nhận trung thực giới hạn chưa kiểm thử người dùng thật. Bổ sung hậu `D-43`: theo quyết định **`D-44`** (`10/12/2026`), ứng dụng áp dụng lớp chọn lọc căn cứ thận trọng trong cùng Điều (**Guarded A2**, `apps/evidence_selection.py`) sau xếp hạng gốc với nhãn tách bạch, `Cosine gốc / ưu tiên` và khối **Xem đoạn truy xuất ban đầu**, giữ nguyên thứ hạng/điểm cấp Điều, luật tốt nghiệp A (`D-37`) và benchmark (đã đồng bộ `docs/report/sections/application.tex` và hoàn tất Independent Final Release Audit ở trạng thái `READY WITH DOCUMENTED LIMITATIONS`). [Tổng hợp audit cuối, lệnh kiểm và giới hạn](../experiments/application/results/retrieval-display.md#independent-final-release-audit-hậu-guarded-a2-10122026)

Mã nguồn đã được đối chiếu trong lần audit trước: commit `d1679645c6957eb41ef3bcfa49b9d7af9135eae4`. Kiểm tra commit và trạng thái repository thực tế trước khi bắt đầu. Tài liệu này được viết dựa trên Implementation Checklist, Master Checklist Pre-Deadline V2, `retrieval-display.md` và các hướng dẫn thực hành được đọc từ kho kiến thức Google Drive (mục 14); chưa phải kết quả triển khai hay kiểm thử ứng dụng.

## 1. Mục tiêu và phạm vi

Mục tiêu quan trọng nhất là giúp sinh viên nhìn thấy đúng kết quả mà hệ thống tìm được, đọc đầy đủ nội dung cần thiết và kiểm chứng được văn bản gốc. Giao diện phải rõ ràng, dễ đọc, dễ thao tác và không gây hiểu nhầm về độ chính xác của kết quả.

Do gần deadline, giữ nguyên backbone nghiên cứu. Không viết lại ứng dụng, không đổi Gradio và không mở rộng thành một hệ thống hỏi đáp sinh văn bản.

### Những phần phải giữ nguyên

- Model SimCSE-VN, PhoBERT, PyVi, pooling, cách mã hóa văn bản và checkpoint.
- BM25, Dense, Hybrid, MaxP, công thức chuẩn hóa và kết hợp điểm, cách xử lý điểm bằng nhau.
- Dữ liệu D1/D2, nhãn đánh giá, cách chia đoạn, ánh xạ chủ đề, chỉ mục và nguồn quy chế.
- Cấu hình thực tế đã đánh giá. Cấu hình nghiên cứu đã công bố dùng trọng số BM25 0,6 và ngưỡng cosine 0,6201629042625427.
- Kết quả nghiên cứu và số liệu thực nghiệm lịch sử; không ghi đè hoặc sửa chúng để kết quả mới trông tốt hơn.
- Ba nhóm chủ đề HCMUS, lựa chọn khóa tuyển sinh, lựa chọn hệ đào tạo D1, tài liệu được chọn trong thư viện, giới hạn tệp và cơ chế lưu chỉ mục.
- Môi trường chạy local, offline, API/CLI và khả năng chạy CPU/GPU hiện có.

Được sửa phần dựng kết quả, HTML, CSS, JavaScript, callback giao diện, cách tổ chức dữ liệu để hiển thị, các hàm đọc ngữ cảnh từ dữ liệu sẵn có, kiểm thử và tài liệu. Không thay đổi đầu ra truy hồi thô. Việc thử bỏ luật ưu tiên tốt nghiệp là một ngoại lệ có điều kiện ở mục 5, vì đây là hậu xử lý sau xếp hạng chứ không đơn thuần là chỉnh CSS.

Không bổ sung reranker, RAG, LLM, OCR, mô hình mới, bộ phân tích câu hỏi mới, parser/index mới, tìm kiếm nhiều tài liệu cùng lúc hoặc luật riêng cho từng câu hỏi. Nếu phát hiện lỗi nghiêm trọng nằm ngoài phạm vi, báo cáo cho nhóm quyết định thay vì tự mở rộng.

### Vì sao chọn hướng này?

Theo `retrieval-display.md`, trên 86 câu có đáp án của D2, Hybrid tìm đúng Khoản ở hạng đầu trong 59 câu. Có 9 câu đúng Điều nhưng sai Khoản, và cả 9 Điều đó đều chứa ít nhất một Khoản đúng theo nhãn. Còn 18 câu sai ngay từ Điều đầu.

Cho phép đọc các Khoản của chính Điều đang xem có thể giúp sinh viên tiếp cận căn cứ ở nhóm 9 câu mà không cần thay đổi thuật toán. Điều này không bảo đảm sinh viên sẽ tìm được đáp án, và không giải quyết được 18 câu sai Điều chỉ bằng giao diện.

Hybrid có MRR@10 trên D1-test là 0,8108 so với 0,7918 của BM25; trên D2 cấp Điều là 0,8750 so với 0,8396. Đây là bằng chứng ủng hộ giữ backbone, không phải bằng chứng Hybrid thắng mọi truy vấn. Khoảng tin cậy ghép cặp 95% của chênh lệch MRR trên hai tập đều trên 0 theo tài liệu nhóm; cận dưới của chênh lệch Hit@1 D2 bằng 0.

Ba Điều cao điểm trực tiếp chứa Điều đúng ở 83/86 câu và đoạn đại diện đúng Khoản ở 77/86 câu. Ba Điều dẫn đầu của ba chủ đề khác nhau đạt 85/86 và 75/86 tương ứng. Đây là so sánh ngoại tuyến trước lọc khóa và các bước hiển thị; chưa chứng minh cách nào tốt hơn về trải nghiệm người dùng. Trước deadline giữ ba chủ đề, không đổi top-k.

Ngưỡng hiện tại từng đánh dấu tin cậy 3/20 câu ngoài phạm vi. Giao diện không được gọi kết quả là câu trả lời đã xác minh chỉ vì cosine cao. Mục tiêu 10/10 là chất lượng trình bày trong phạm vi đã kiểm thử, không phải cam kết thuật toán chính xác tuyệt đối.

### Cách sử dụng tài liệu

Mỗi ô vuông là một công việc. Đọc phần hướng dẫn ngay dưới ô vuông, thực hiện và kiểm tra điều kiện hoàn thành rồi mới đánh dấu. Nếu một mục chưa làm được, giữ ô trống và ghi nguyên nhân. Công việc chưa có bằng chứng không được tính là hoàn thành.

Các mục ghi rõ "nếu có thời gian" là cải thiện bổ sung; nếu chưa làm phải ghi lý do và được nhóm chấp nhận. Những yêu cầu liên quan đến đúng nguồn, đúng nội dung, đúng phạm vi, không lẫn kết quả và bảo toàn backbone là bắt buộc. Không hạ tiêu chuẩn nghiệm thu để kịp deadline.

Dùng tài liệu này làm checklist duy nhất. Mục 2 và 7 quy định thiết kế đích; mục 3–6 hướng dẫn sửa mã nguồn; mục 8–11 quy định nghiệm thu. `retrieval-display.md` và các bản trước chỉ dùng để đối chiếu lý do và bằng chứng lịch sử. Nếu có khác biệt về thiết kế, dùng quyết định trong bản này; không được bỏ yêu cầu bảo toàn dữ liệu và kết quả nghiên cứu. Bố cục một cột là phương án bắt buộc an toàn; bố cục hai vùng chỉ thử nếu đủ điều kiện ở mục 2.1.

## 2. Giao diện cần đạt được

Sau khi bấm Tra cứu, sinh viên phải nhận biết được mình đang xem nguồn nào, khóa nào, Điều nào, Khoản nào, nội dung nào do phương pháp tìm kiếm chọn và nội dung nào chỉ được mở thêm để đọc.

Một thẻ kết quả HCMUS nên có thứ tự sau:

1. Số thứ hạng, tên Điều, phiên bản quy chế và số Khoản của đoạn tìm được.
2. Đoạn trích từ văn bản, được trình bày đúng danh sách, bảng hoặc công thức nếu có.
3. Nguồn văn bản gốc, số quyết định, ngày ban hành, vị trí nguồn nếu đã xác minh; ghi chú hiệu lực và sửa đổi liên quan.
4. Nút "Xem các Khoản của Điều X" để mở mục lục của chính Điều đó. Nếu không có Khoản đánh số, dùng "Đọc toàn Điều".
5. Mục "Điều cùng chủ đề" để đọc các Điều liên quan hoặc đối chiếu phiên bản khác.
6. Mục "Vì sao có kết quả này?" để xem phương pháp, điểm xếp hạng và giải thích.

Phạm vi đang tra cứu và cảnh báo phải nằm ở vị trí dễ nhận biết. Điểm số không cần chiếm vị trí nổi bật hơn nội dung quy chế. Không mở sẵn toàn bộ các Điều hoặc tất cả Khoản; chỉ mở thẻ đầu theo quy tắc cảnh báo hiện có và cho người dùng mở bất kỳ thẻ nào, kể cả khi độ khớp thấp.

### 2.1. Bố cục chung và hành trình người dùng

Thiết kế UniSearch như một không gian tra cứu văn bản học thuật, không phải chatbot, dashboard hay công cụ quản trị. Người dùng chính là sinh viên chưa biết thuật toán; giảng viên có thể mở chi tiết kỹ thuật khi cần. Ưu tiên desktop nhưng ứng dụng web vẫn phải đọc được khi thu hẹp cửa sổ hoặc phóng to.

- [x] Tổ chức trang trước khi tra cứu theo một hành trình duy nhất. [Bằng chứng kỹ thuật](../experiments/application/results/retrieval-display.md#audit-độc-lập-cuối-cùng-sau-folio-split-v3-10122026)

  Ghi chú giới hạn (`D-43`, 10/12/2026): toàn bộ tiêu chí kỹ thuật trước tra cứu (thanh đầu trang gọn, `Văn bản Trường` chỉ hiện ở HCMUS, kiểm tra chọn phạm vi không làm mất hero/câu hỏi gợi ý, Enter/Tra cứu tương đương và an toàn IME trên cả ba nguồn) đã xác minh trên Chrome; phần quan sát người dùng mới không hướng dẫn bỏ qua theo quyết định sát deadline và được ghi nhận như giới hạn.

  Thanh đầu trang gọn: tên UniSearch, mô tả "Tra cứu quy chế học vụ" và các tab nguồn đang khả dụng. Dùng nhãn HCMUS, "Quy chế UIT (ViRHE4QA)" và "Tài liệu của tôi"; giữ khả năng nhận diện D1 trong mô tả. Không hiển thị tab như đang sẵn sàng nếu nguồn chưa được cấu hình. Dưới thanh điều hướng là tiêu đề trang, một câu hướng dẫn, lựa chọn phạm vi, ô câu hỏi, nút Tra cứu và câu hỏi gợi ý. Không dùng placeholder thay nhãn trường. Không tự chọn khóa của sinh viên; giữ hành vi lựa chọn phạm vi hiện tại và giải thích "Tra cứu chung". Khi chưa chọn, chỉ dẫn ngay tại trường tương ứng.

  Trên desktop, đặt bộ chọn phạm vi và nút tra cứu cạnh ô câu hỏi nếu đủ rộng. Trên màn hình hẹp, xếp theo thứ tự phạm vi, câu hỏi, nút. Chỉ có một nút tra cứu chính trong tab đang hoạt động. Câu gợi ý phải đi qua cùng kiểm tra đầu vào và xử lý truy vấn như câu nhập tay; không âm thầm đổi khóa hoặc tài liệu. Dùng nhãn dễ hiểu, không đòi người dùng biết BM25 hay cosine.

  Nghiệm thu: người dùng mới chỉ đúng nơi chọn tài liệu/khóa và gửi câu hỏi mà không cần hướng dẫn. Bấm câu hỏi gợi ý khi chưa chọn phạm vi không làm xuất hiện kết quả nhầm nguồn. Nhấn Enter và nút Tra cứu cho hành vi tương đương theo cách nhập hiện có; không gửi khi đang dùng bộ gõ IME.

- [x] Tổ chức trang sau khi tra cứu theo thứ tự đọc tự nhiên. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Giữ ô câu hỏi và phạm vi ở trên; giảm chiều cao phần giới thiệu, không lặp tiêu đề lớn hoặc các câu gợi ý chiếm chỗ kết quả. Hiện phạm vi của lần tra cứu đã gửi, số nhóm hoặc số kết quả thực sự trả về và thông báo trạng thái. Đối với HCMUS, hai tab phương pháp có tên "Kết quả kết hợp (Hybrid)" và "Từ khóa (BM25)" khi đúng cấu hình; nếu phương pháp chính là SimCSE-VN hoặc BM25 thì đổi nhãn theo phương pháp thực, không gắn tên Hybrid cố định. D1 và thư viện chỉ hiển thị phương pháp thực tế có sẵn; không tạo tab mới giả lập.

  Mặc định trước deadline sử dụng danh sách thẻ một cột theo thứ hạng, giữ thẻ đầu mở theo quy tắc cảnh báo của mục 4 và 5, các thẻ sau thu gọn nhưng luôn có đủ tên Điều, năm, vị trí và điều khiển mở. Chỉ hiện số lượng kết quả thực có. Không thêm nút "Xem thêm kết quả" nếu backend không cung cấp kết quả ngoài giới hạn hiện có. Phạm vi, trạng thái và tiêu đề kết quả đầu phải nhận biết được ở kích thước desktop nêu tại mục 7.

  Nghiệm thu: không có khoảng trống lớn ở đầu trang sau tra cứu, không cần cuộn qua banner để đến kết quả. Người dùng nhìn thấy câu hỏi đã gửi, nguồn, phương pháp và Điều đang xem; khi đổi tab BM25, nội dung và cảnh báo khớp đúng tab.

- [x] Chỉ áp dụng bố cục hai vùng nếu có lợi ích rõ và không gây hồi quy. [Bằng chứng Folio Split v3](../experiments/application/results/retrieval-display.md#triển-khai-folio-split-v3-trên-gradio-5491-10122026)

  Quyết định chính thức ngày 10/12/2026 (`D-42`, Huy phê duyệt **Folio Split v3**): áp dụng bố cục hai vùng Master–Detail dùng chung một cây DOM cho cả HCMUS, UIT và Thư viện tài liệu từ `1080 CSS px` trở lên (cột danh sách trái cố định `356 px`, vùng đọc phải phần còn lại), thu về một cột xếp gọn dưới `1080 CSS px` mà không nhân bản ID. Đã xác minh trên Chrome thật (1440, 1280, 1080, 1079, 440, 390, 320 px, WCAG 1.4.12 text spacing và phóng chữ 200%) không tràn ngang, không chồng lấp thanh đầu trang, không cắt tiêu đề trên cột trái, không nhảy cuộn khi chuyển kết quả hay Khoản, phục hồi focus khi vượt mốc `1080 px`, thông báo chuyển Điều cho công nghệ hỗ trợ, đạt 917/917 test, đạt `tools/check_search_ui.py --d1` và giữ 0 sai khác đầu ra truy hồi thô.

### 2.2. Thành phần của một kết quả và vùng đọc

Thứ tự ưu tiên của thông tin là: nhận diện Điều và phiên bản, đoạn tìm được, nguồn và lưu ý ảnh hưởng đến đoạn, đọc các Khoản của chính Điều, Điều cùng chủ đề, chi tiết kỹ thuật. Phần nguồn và cảnh báo không được nằm độc quyền trong mục chi tiết kỹ thuật. Nếu một ghi chú sửa đổi hoặc điều kiện hiệu lực ảnh hưởng trực tiếp đến nội dung thì đặt trước hoặc ngay cạnh đoạn liên quan.

- [x] Tạo thẻ kết quả có cấu trúc dùng chung. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Dòng nhận diện: "Hạng 1 · Quy chế 2026 · Điều 19 · Khoản 5" chỉ là ví dụ, các giá trị phải lấy từ kết quả thực tế. Dưới đó là tên Điều. Hạng là hạng nhóm đang hiển thị; nếu hạng Điều trong xếp hạng thô khác, giải thích riêng ở phần kỹ thuật, không đánh đồng hai loại hạng. Nội dung chính có nhãn "Đoạn được tìm thấy"; nếu người dùng đang xem một Khoản khác, nhãn riêng là "Nội dung đọc thêm". Hiển thị nguyên văn, không tạo đoạn tóm tắt như một đáp án đã xác minh. Nguồn ghi đúng tên văn bản/tệp, Điều, Khoản và vị trí xác minh được, kèm liên kết có nhãn rõ. Nếu thiếu vị trí hoặc không mở được nguồn, nêu giới hạn; không dựng liên kết giả.

  Ví dụ thao tác: chọn kết quả Điều 19, đọc đoạn Khoản 5, bấm "Xem các Khoản của Điều 19", chọn Khoản 1 và đọc toàn văn Khoản 1; hạng nhóm, đoạn đại diện và điểm truy xuất ban đầu vẫn giữ nguyên. Nút hoặc tiêu đề "Về đoạn được tìm thấy" (hoặc chọn lại mục có nhãn "Đoạn được truy xuất") cho trở lại mà không chạy tìm kiếm mới. Mục lục sau khi mở phải thấy được toàn bộ mục theo thứ tự nguồn; mỗi Khoản có số in và phần mở đầu nguyên văn ngắn nếu có, không tự đặt tiêu đề diễn giải. Nếu phần mở đầu dài, rút gọn chỉ trong danh sách điều hướng, không rút gọn nội dung khi đọc Khoản. Khi không có Khoản, dùng "Đọc toàn Điều" hoặc "Đọc thêm ngữ cảnh" tùy nguồn. Không có danh sách trống hoặc nút không tác dụng.

  Nghiệm thu: từ thẻ Điều đã mở, người dùng tiếp cận Khoản bất kỳ bằng tối đa hai thao tác chọn (mở mục lục và chọn Khoản), không tính cuộn trang; mọi Khoản thực có đều xuất hiện. Thẻ đóng phải mở được bằng một thao tác bổ sung. Không bắt mở chi tiết kỹ thuật hoặc Điều cùng chủ đề trước. Kiểm đường quay lại, các Khoản trùng số, không có số Khoản, tiêu đề dài và khi nguồn có nhiều Điểm.

- [x] Thống nhất ba loại nguồn nhưng không áp cấu trúc HCMUS lên tài liệu khác. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  HCMUS: hiển thị số hiệu quyết định, năm, Điều/Khoản/Điểm khi xác định được, hiệu lực và ghi chú sửa đổi; mục lục cùng Điều và Điều cùng chủ đề theo ánh xạ hiện có. D1: tên nguồn UIT, hệ đào tạo đã chọn, vị trí đoạn nguồn, liên kết trang PDF nếu đã đối chiếu; dùng "Xem toàn bộ đoạn nguồn", không giả định mọi đoạn là Điều/Khoản. Thư viện: tên tệp, PDF hoặc TXT, trang vật lý hoặc dòng tương ứng, cấu trúc Điều/Khoản nếu nhận diện chắc chắn, "Đọc thêm ngữ cảnh" theo dữ liệu sẵn có. Với tài liệu cùng tên, giữ phân biệt tài liệu bằng định danh hiện có; không dùng tên tệp làm khóa duy nhất.

  Nghiệm thu: cùng một kiểu nhãn, thứ tự nguồn và cách mở/đóng ở cả ba nguồn, nhưng không xuất hiện các trường metadata không có hoặc không áp dụng. Người dùng biết đang đọc nội dung từ tệp/trường nào mà không phải suy ra từ màu sắc. Các thao tác mở thêm không làm thay đổi truy vấn, phạm vi hay thứ hạng.

### 2.3. Quy tắc thiết kế trực quan

- [x] Dùng một hệ thống thiết kế nhỏ, nhất quán với Gradio. [Bằng chứng](../experiments/application/results/retrieval-display.md#triển-khai-folio-split-v3-trên-gradio-5491-10122026)

  Tái sử dụng biến CSS của Gradio 5.49.1 đồng bộ qua token thiết kế **Folio Split v3** (quyết định `D-42`, Huy phê duyệt ngày 10/12/2026): Light Mode Archival Stone (`#F6F5F0` / `#FFFFFF`), Dark Mode Neutral Obsidian (`#0D1117` / `#151B23`), màu nhấn Academic Navy (`#1B3B6F` / `#7FB7FA`), font sans-serif thống nhất (`Segoe UI Variable` / font hệ thống, không CDN) và nút chuyển Sáng/Tối ở Header mặc định theo `prefers-color-scheme` kèm ghi nhớ `localStorage`. Đã đo tương phản trực tiếp trên Chrome cho cả hai theme (văn bản `>= 5,51:1`, viền điều khiển `>= 3,27:1`). Không phụ thuộc font, icon hoặc CSS tải từ CDN.

  Bảng màu đề xuất: xanh navy #193F70 cho hành động chính và lựa chọn; nền #F8FAFC; vùng đọc #FFFFFF; chữ chính #17212F; chữ phụ #526174; đường phân cách #DCE3EB. Màu đường phân cách nhẹ chỉ dùng trang trí, không dùng làm dấu hiệu duy nhất nhận biết input hoặc điều khiển. Màu thành công #166534 dành cho thao tác đã thành công như nhập tài liệu; cảnh báo #92400E; lỗi #B42318. Dùng nền cảnh báo nhạt nếu cần và kiểm tương phản thực tế. Không dùng màu xanh lá hoặc dấu tick để chứng nhận đáp án từ cosine. Link có dấu hiệu nhận biết ngoài màu, ví dụ gạch chân. Điều đang chọn và trạng thái mở/đóng có cả nhãn hoặc dấu hiệu hình học và trạng thái lập trình được.

  Font: ưu tiên font hệ thống hỗ trợ tiếng Việt (Segoe UI, system-ui, sans-serif); Inter chỉ nếu đã có cục bộ. Nội dung đọc 16 px, chiều cao dòng khoảng 1,65; tiêu đề trang 28–32 px, tiêu đề Điều 20 px, tiêu đề Khoản 17–18 px, metadata 13–14 px. Dùng đơn vị tương đối cho chữ, hỗ trợ phóng to và khoảng cách văn bản do người dùng thiết lập. Không làm chữ nguồn quá nhỏ. Chiều rộng trang khoảng tối đa 1280 px, vùng văn bản hướng đến 65–80 ký tự mỗi dòng khi phù hợp, không ép bảng vào chiều rộng văn bản. Khoảng cách theo hệ 4, 8, 16, 24, 32 px; bo góc 8–12 px, viền nhẹ, hạn chế bóng đổ. Nút chính và các nút chọn thường dùng hướng tới chiều cao 44 CSS px. Icon nhỏ và nhất quán; nhãn chữ là chính. Không gradient, hiệu ứng phát sáng, glassmorphism, hoạt ảnh trang trí hay popup chứa văn bản dài.

  Nghiệm thu: các tab dùng chung màu, cỡ chữ, khoảng cách và trạng thái; nội dung chính có độ ưu tiên thị giác cao hơn điểm số. Kiểm ảnh chụp ở kích thước mục 7, font tiếng Việt không mất dấu, tên dài xuống dòng, cảnh báo và nguồn vẫn đọc được. Các giá trị là mục tiêu thiết kế của dự án, không phải quy định phổ quát; điều chỉnh nếu phép đo hoặc Gradio yêu cầu, ghi lý do và giữ tiêu chí tiếp cận.

### 2.4. Nội dung hiển thị và giới hạn của mô hình

Không viết lại dữ liệu để khiến kết quả trông có vẻ chính xác hơn. Nếu hệ thống tìm được đoạn liên quan nhưng không đủ đáp án, chỉ được nói đây là đoạn được tìm thấy. Một kết quả trên ngưỡng không đồng nghĩa có đủ căn cứ. Thông báo "Không tìm thấy" chỉ dùng cho trường hợp trả về rỗng thật; không suy từ độ khớp thấp rằng văn bản không chứa đáp án. Với câu hỏi nhiều ý, không đánh dấu đã trả lời đủ mọi ý chỉ vì có kết quả. Không thêm tóm tắt AI, nhãn xác minh tự động, diễn giải điều kiện áp dụng hoặc tự phát hiện dẫn chiếu ngoài phạm vi đã chốt.

Khi hiển thị bảng, công thức và danh sách, dùng cấu trúc HTML có ngữ nghĩa, giữ dấu phủ định, số, đơn vị, dấu so sánh, thời hạn, dấu thập phân, điểm và ngoại lệ. Chỉ tô đậm nội dung nguyên văn khi không thay đổi nghĩa hoặc che mất điều kiện đi kèm; không highlight tùy tiện làm người dùng tưởng một cụm từ là đáp án. Nếu chưa xác minh được cách phục dựng, ưu tiên văn bản đọc được và đường đến bản gốc. Phần định dạng không được tự biến thành một nguồn quy định mới.

### 2.5. Ví dụ cần tái hiện

Câu hỏi đã được nhóm ghi nhận: "Điều kiện xét công nhận tốt bằng tốt nghiệp".

Trong lần chạy trên quy chế 2026, Điều 19 đứng đầu với điểm Hybrid 0,802. Hai Điều tiếp theo là Điều 18 với 0,614 và Điều 12 với 0,584. Trong Điều 19, điểm Hybrid tốt nhất của từng Khoản lần lượt là 0,716 ở Khoản 5, 0,696 ở Khoản 2 và 0,645 ở Khoản 1 đối với ba Khoản được nêu trong tài liệu. Khoản 5 nói về quy trình công nhận tốt nghiệp; Khoản 1 chứa danh sách điều kiện.

Giao diện mới phải hiển thị đúng đoạn mà bộ truy hồi thực sự chọn. Nếu kết quả vẫn là Khoản 5, ghi rõ đoạn tìm được thuộc Khoản 5 và cho người dùng mở Khoản 1 để đọc đủ các điểm a đến f. Không thay Khoản 5 bằng Khoản 1 rồi giữ nguyên điểm của Khoản 5. Không cố định số Điều hay đáp án vào code. Nếu lần chạy thực tế khác số liệu lịch sử, dùng kết quả thực tế và giải thích sự khác biệt.

> *Cập nhật theo quyết định `D-44` (10/12/2026):* sau khi hoàn tất bản hiển thị thuần túy trên, Huy phê duyệt lớp hậu xử lý **Guarded A2** (`apps/evidence_selection.py`) cho phép mở trực tiếp Khoản nội dung/điều kiện trong cùng Điều (ví dụ `Điều 19 · Khoản 1` cho câu gõ nhầm trên) với điều kiện giữ nguyên điểm cấp Điều (`0,802` là điểm Hybrid MaxP của Điều 19, không phải điểm riêng của Khoản 5), ghi rõ `Cosine gốc / ưu tiên` và nhúng nguyên văn đoạn truy xuất gốc (`hcmus-qcdt-2026:dieu-19:0006`) trong khối **Xem đoạn truy xuất ban đầu**.

Điều 13 Khoản 4 xuất hiện bên dưới Điều 12 trong ví dụ cũ vì hai Điều cùng chủ đề. Nó không phải Khoản của Điều 12. Hai loại nội dung này phải được tách rõ ràng.

Lượt hoàn thiện sau `a4d7280` xác định Khoản đúng theo câu dẫn và hướng của căn cứ, đồng thời kiểm phần tiếp nối theo ranh giới trong nguồn. Thẻ ghi rõ phạm vi trích đoạn khi chưa xác minh được toàn văn Khoản. Phần giải thích giữ điểm Điều và cosine của các đoạn trong chỉ mục. [Phép kiểm ba nguồn](../experiments/application/results/retrieval-display.md#kiểm-chứng-tính-đúng-và-đầy-đủ-của-guarded-a2-10122026)

## 3. Chuẩn bị trước khi sửa

### 3.1. Lưu mốc so sánh

- [x] Ghi lại phiên bản và môi trường đang chạy. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)

  Lưu commit, nhánh, trạng thái Git, phiên bản Python/Gradio, thiết bị CPU/GPU, model revision và hash, hash corpus/nhãn, cấu hình trọng số/ngưỡng, đường dẫn thư viện. Giữ nguyên các thay đổi chưa commit của thành viên khác. Hoàn thành khi có đủ thông tin để tái lập lần chạy.

- [x] Chạy ứng dụng thật trước khi chỉnh sửa. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Dùng hướng dẫn trong README với model và corpus thật. Kiểm HCMUS K24, K26, tra cứu chung và trước K21; kiểm D1 khi có dữ liệu, PDF và TXT. Lưu log và ảnh chụp. Nếu thiếu bản chép quy chế 2026, checkpoint, D1 hoặc trình duyệt thì ghi rõ phần bị chặn, không thay bằng dữ liệu giả rồi coi là đạt.

- [x] Lưu kết quả truy hồi trước khi giao diện xử lý. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)

  Với cùng bộ câu phát triển, lưu toàn bộ thứ tự Điều, điểm, mã chunk và cosine cho BM25, Dense, Hybrid. Ghi riêng kết quả sau lọc phạm vi, sau luật ưu tiên tốt nghiệp và sau khi dựng thẻ. Đây là bằng chứng để chứng minh chỉ sửa hiển thị. Khi so sánh sau sửa, mã và thứ tự phải giống hệt; dung sai số thực nếu cần phải xác định trước.

- [x] Tái hiện các lỗi quan trọng đã biết. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Bắt đầu từ ví dụ Điều 19 ở mục 2, lỗi ưu tiên bản 2026, Khoản trùng số, kết quả chỉ khớp tiêu đề, câu ngoài phạm vi và lỗi lẫn kết quả khi đổi lựa chọn. Lưu đoạn thực sự được tìm, đoạn nhìn thấy, cảnh báo và nguồn. Ghi rõ lỗi nào còn xuất hiện ở HEAD hiện tại.

- [x] Chạy kiểm thử trước khi sửa. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Chạy `python -X utf8 tools/check_docs.py`, `python -m pytest tests -q -rs` và lệnh kiểm trình duyệt chính thức trong README. Lưu kết quả đạt, lỗi và test bị bỏ qua kèm lý do. Phân biệt lỗi có sẵn với lỗi mới do thay đổi.

- [x] Chốt kế hoạch và cách hoàn tác. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Xác định các file cần sửa, kiểm thử tương ứng và thứ tự triển khai. Chia thành thay đổi nhỏ để có thể hoàn tác đúng phần gây lỗi. Không reset hoặc xóa công việc của người khác.

## 4. Sửa phần kết quả HCMUS

### 4.1. Hiển thị đúng kết quả đã truy xuất

- [x] Hiển thị đúng Điều tạo ra thứ hạng của mỗi nhóm. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)

  Trong `apps/app.py`, kiểm tra `_group_ranked_articles`, `_cohort_groups` và `render_groups`. Chọn Điều dẫn đầu từ thứ hạng thực tế trong phạm vi đã chọn, không mặc định lấy bản 2026. Giữ ba nhóm chủ đề và thứ tự ổn định khi điểm bằng nhau; không tạo nhóm giả khi thiếu ứng viên. Hoàn thành khi cả trường hợp Điều 2021 dẫn đầu và Điều 2026 dẫn đầu đều cho đúng tiêu đề, chunk, năm và nguồn.

- [x] Giữ đúng bộ lọc khóa tuyển sinh. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)

  Giữ quy tắc hiện tại đối với K21 đến K25, K26 trở đi, trước K21 và tra cứu chung. Bản ngoài phạm vi chính chỉ được hiển thị như tài liệu đối chiếu khi có quan hệ phù hợp. Không tự khẳng định sinh viên khóa cũ được áp dụng quy định mới có lợi, vì quyết định đó thuộc Trường. Trước K21 vẫn phải báo thiếu nguồn tương ứng.

- [x] Hiển thị rõ phiên bản và phạm vi, kể cả khi câu hỏi nhắc năm khác. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)

  K24 hỏi bản 2026 vẫn phải thấy rõ đang tra bản 2021 theo lựa chọn khóa; nếu bản 2026 có trong mục đối chiếu, ghi nhãn riêng và chỉ dẫn đổi lựa chọn hiện có để tra chung. Làm tương tự khi K26 hỏi bản 2021. Không coi năm học 2025–2026 là tên phiên bản quy chế. Không thêm bộ nhận diện ý định tự động hoặc âm thầm đổi bộ lọc trong đợt này.

- [x] Bảo đảm mỗi tab dùng đúng phương pháp của mình. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)

  Tab kết quả chính dùng phương pháp đang cấu hình; tab BM25 dùng xếp hạng BM25. Không lấy Điều dẫn đầu, điểm hoặc cảnh báo từ tab khác. Giữ cách xử lý tín hiệu BM25 bằng 0 hoặc âm theo hành vi đã kiểm chứng; không tự đặt luật điểm dương mới. Đối chiếu ID và thứ tự từ bộ truy hồi đến HTML thực tế ở cả hai tab. Nếu luật tốt nghiệp được giữ, ghi rõ ngoại lệ theo mục 5.

### 4.2. Cho đọc đầy đủ các Khoản của chính Điều

- [x] Thêm mục lục "Xem các Khoản của Điều X" ngay sau đoạn và nguồn. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)

  Lấy tất cả Khoản thuộc đúng `article_id` và `doc_id`, không giới hạn ở các Khoản có điểm cao. Mục lục phải nằm trước "Điều cùng chủ đề". Kiểm tra với Điều 19 và các Điều khác, không chỉ sửa riêng ví dụ tốt nghiệp.

- [x] Sắp các Khoản đúng thứ tự văn bản gốc. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)

  Dựa trên vị trí ký tự trong nguồn và `clause_id`, không sắp theo điểm hoặc chỉ theo số Khoản. Nếu số Khoản bị lặp trong văn bản, giữ nguyên số in và phân biệt lần xuất hiện bằng nhãn rõ ràng. Ví dụ Điều 8 bản 2021 có Khoản 3 lặp, phải mở được đúng lần thứ hai. Kiểm danh sách Khoản, phần dẫn và ranh giới của toàn bộ 51 Điều bằng dữ liệu nguồn đã xác minh; kiểm thủ công các cấu trúc bất thường.

- [x] Phân biệt đoạn được tìm thấy với Khoản đang đọc thêm. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)

  Tiêu đề thẻ vẫn mô tả đúng Điều và đoạn đại diện đã truy xuất. Đánh dấu Khoản chứa đoạn đó bằng ID, không dựa vào chuỗi số hiển thị. Khi người dùng mở Khoản khác, vùng đọc thêm có tên Khoản và nguồn riêng; không đổi thứ hạng, điểm hay đoạn đại diện. Mở, đóng, chuyển Khoản rồi quay lại vẫn đúng dữ liệu. Không gọi lại model hoặc lập chỉ mục.

- [x] Khôi phục nội dung nguyên văn đầy đủ. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)

  Ưu tiên đọc nguồn đã xác minh hash và vị trí ký tự. Nếu phải ghép nhiều chunk, chỉ nối phần chồng lấn đã khớp trong cùng văn bản, Điều và Khoản; kiểm tra khoảng trống giữa các đoạn. Không nhân đôi chữ, nối nhầm Khoản hoặc che giấu phần thiếu. Khi không thể khôi phục đủ, thông báo giới hạn và cho mở văn bản gốc.

  Có thể định dạng lại ngắt dòng và bỏ dấu bố cục đã được xác nhận, nhưng không đổi chữ số, dấu phần trăm, dấu so sánh, dấu phủ định, mốc thời gian hoặc từ ngữ làm thay đổi nghĩa. Kiểm tra văn bản nguồn với nội dung khôi phục sau phép chuẩn hóa đã mô tả.

- [x] Bảo toàn phần dẫn, danh sách và ngoại lệ. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)

  Khi đọc cả Khoản, phải đọc được câu mở đầu, các điểm a, b, c, các điểm con, điều kiện và ngoại lệ theo đúng thứ tự. Không cắt vì giới hạn token của model hoặc chiều cao thẻ. Kiểm Khoản 1 Điều 19 với đủ điểm a đến f và ít nhất một Khoản dài khác.

- [x] Xử lý Điều chỉ khớp tiêu đề và Điều không chia Khoản. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)

  Nếu chunk chỉ chứa tiêu đề, ghi "Khớp tiêu đề Điều" và cho đọc phần thân. Không lấy đoạn của Khoản khác rồi gắn điểm tiêu đề lên đó. Nếu Điều không đánh số Khoản, dùng "Đọc toàn Điều"; không tạo Khoản 1 giả. Phần dẫn không đánh số vẫn phải đọc được.

- [x] Sửa cách trình bày bảng, công thức và đoạn dài. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)

  Kiểm `src/simcse_lab/regulation_excerpts.py`, đặc biệt các hàm `_blocks`, `_joined_window`, `_pdf_table`, `_markdown_table`, `render_excerpt`. Giữ đầy đủ hàng, cột, tiêu đề, chú thích, dấu, biến số và phần giải thích. Kiểm cả đoạn bắt đầu giữa bảng/công thức, hàng đầu/cuối và văn bản ngay trước/sau bảng. Không bỏ hàng không khớp mẫu hoặc dùng công thức dựng sẵn khi nguồn khác. Nếu không thể dựng chính xác, hiển thị văn bản nguồn đọc được hoặc thông báo mở PDF. Không thay parser hay cách chia chunk.

- [x] Giữ mục lục dễ tìm và không gây quá tải. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)

  Mục lục thu gọn mặc định, cho mở trực tiếp Khoản cần đọc bằng chuột và bàn phím. Không bắt người dùng cuộn qua toàn bộ Điều để chọn Khoản, không tự bung toàn bộ các Điều. Nội dung có thể dài nhưng không bị che hoặc cắt mất; cho đóng/mở rõ ràng.

### 4.3. Nguồn, phiên bản và Điều liên quan

- [x] Hiển thị nguồn chính xác cho từng nội dung. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)

  Ghi tên/số quyết định, năm, ngày ban hành, Điều, Khoản, Điểm khi xác định được và trang PDF đã xác minh nếu có. Mỗi đoạn đọc thêm và Điều đối chiếu phải dùng nguồn của chính nó. Không tự suy số trang từ số Điều hoặc số trang in trên giấy. Link phải mở đúng văn bản; nếu chưa xác định được vị trí, nói rõ thay vì đoán.

- [x] Giữ ghi chú hiệu lực và văn bản sửa đổi. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)

  Dùng metadata hiện có của đúng văn bản và Điều đang đọc. Kiểm trường hợp bảng xếp loại 2021 bị sửa đổi theo QĐ 91/QĐ-KHTN; không trình bày nội dung cũ như đang hiện hành. Khi chưa có nguyên văn sửa đổi đầy đủ, ghi rõ đang xem bản gốc đã bị sửa ở phần liên quan, dẫn quyết định và không tự dựng bản hợp nhất. Ghi chú vẫn đúng khi chuyển Khoản hoặc phiên bản.

- [x] Tách các Điều cùng chủ đề thành một mục riêng ở cuối thẻ. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)

  Dùng quan hệ từ `data/d2/article_map.tsv`. Mỗi mục ghi số Điều, năm và tiêu đề rõ ràng. Điều 13 không được xuất hiện như một Khoản của Điều 12. Kiểm nhóm T02 có nhiều Điều, kể cả các Điều cùng năm; không ngụ ý quan hệ tương đương hoặc thay thế khi chỉ biết chúng cùng chủ đề.

### 4.4. Điểm số và cảnh báo

- [x] Giải thích điểm đúng đối tượng. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)

  Đặt các thông tin kỹ thuật trong "Vì sao có kết quả này?". Hiển thị phương pháp, Điều tạo thứ hạng, điểm xếp hạng Điều và cosine của đoạn đại diện. Nếu hiển thị thêm điểm Hybrid của chunk, ghi rõ đó là điểm của chunk. Điểm Điều có thể được tổng hợp từ cực đại BM25 và Dense ở hai chunk khác nhau, còn chunk đại diện dùng hai điểm trên cùng chunk. Không gọi cosine là điểm BM25, không gán điểm cho Khoản đọc thêm và không chuyển các điểm thành phần trăm tin cậy. Kiểm các cấu hình trọng số bằng 0, 1, không cấu hình và các trường hợp Hybrid hợp lệ.

- [x] Hiển thị cảnh báo đúng tab và lần tra cứu. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)

  Giữ ngưỡng đã đánh giá, không thay để làm demo đẹp. Nếu cảnh báo dựa vào cosine của đoạn BM25 chọn thì giải thích đúng tín hiệu đó, không dùng cosine của đoạn Hybrid. Với hai tab có đoạn dẫn đầu ở hai phía ngưỡng, cảnh báo phải khác nhau đúng theo tín hiệu của từng tab. Không có ngưỡng thì ghi chưa cấu hình; không có tín hiệu BM25 thì báo không tìm được từ khóa phù hợp. Cảnh báo chung về phạm vi được phép dùng chung. Kiểm CSS không ẩn cảnh báo khi đổi tab, đổi câu hỏi hoặc mở Khoản.

- [x] Không trình bày kết quả gần nghĩa như một đáp án đã xác minh. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)

  Dùng nhãn trung tính như "Đoạn được tìm thấy" hoặc "Các chủ đề gần nhất" và hướng dẫn đối chiếu nguồn. Khi độ khớp thấp, vẫn cho người dùng mở nội dung. Khi thiếu nguồn theo logic hiện có, hiển thị thông báo tương ứng. Không tự tạo câu trả lời, không dùng dấu xác nhận "chính xác" hoặc màu xanh dựa riêng vào điểm số. Các câu hỏi học phí, vé xe buýt, lịch đăng ký hoặc tuyển dụng không được gắn kết luận chắc chắn nếu dữ liệu không đủ. Không tuyên bố đã sửa tỷ lệ tự tin sai 3/20 ở cấp thuật toán.

## 5. Quyết định về luật ưu tiên tốt nghiệp

Mục tiêu là trả thứ tự kết quả mặc định về đúng phương pháp được chọn. Tuy nhiên, luật hiện tại từng giúp sáu lượt tra cứu mở đúng danh sách điều kiện, từ 0/6 lên 6/6. Không xóa luật ngay khi chưa có đường đọc Khoản và bằng chứng so sánh.

- [x] Chạy lại sáu lượt đã có trong `experiments/application/results/graduation-excerpts/before.json` và `after.json`. [Bằng chứng](../experiments/application/results/retrieval-display.md#ưu-tiên-tốt-nghiệp)

  Ghi câu hỏi, khóa, Điều/chunk theo bộ truy hồi, luật có kích hoạt không, đoạn nhìn thấy và số thao tác. Giữ nguyên hai tệp lịch sử; tạo kết quả mới riêng.

- [x] Hoàn thiện giao diện mới với luật hiện tại trước. [Bằng chứng](../experiments/application/results/retrieval-display.md#ưu-tiên-tốt-nghiệp)

  Đây là phương án A. So sánh với giao diện cũ trên cùng câu hỏi, corpus, điểm, bộ lọc và trạng thái cảnh báo. Nếu phải điều chỉnh cách diễn đạt cảnh báo theo đoạn của từng tab, ghi riêng thay đổi đó. Không đổi ngưỡng.

- [x] Thử phương án B trên cùng giao diện mới nếu có đủ điều kiện. [Bằng chứng](../experiments/application/results/retrieval-display.md#ưu-tiên-tốt-nghiệp)

  Phương án B bỏ tự ưu tiên tốt nghiệp ở cả tab kết quả chính và BM25. Kiểm `_asks_graduation_conditions`, `_graduation_citations`, `_prefer_citations` và nhánh `direct` trong `apps/app.py`. Không thay bộ truy hồi, bộ lọc khóa hoặc quy định chuyển tiếp. Dùng sáu lượt cũ và câu mới đã gán nhãn, gồm câu có từ "bằng", lỗi gõ, diễn đạt khác, hỏi thủ tục, hạng tốt nghiệp và câu không có đáp án. Không thêm mẫu từ hoặc mã Điều từ D2-test.

- [x] Chốt phương án dựa trên kết quả. [Bằng chứng](../experiments/application/results/retrieval-display.md#ưu-tiên-tốt-nghiệp)

  Đo số câu thấy đúng căn cứ ngay, số tìm được sau khi mở Khoản, số lần bấm, phiên bản đúng, cảnh báo và các ca Điều đầu vốn sai. Chỉ chọn B nếu đủ bằng chứng cho thấy đường đọc hữu ích, không mất khả năng tiếp cận căn cứ quan trọng và không có lỗi hồi quy nghiêm trọng. Nếu chưa đủ thời gian hoặc dữ liệu, giữ A và ghi rõ thử nghiệm B chưa hoàn thành. Không đánh dấu phép thử chưa chạy.

- [x] Thể hiện đúng ngoại lệ nếu giữ A, hoặc loại bỏ nhất quán nếu chọn B. [Bằng chứng](../experiments/application/results/retrieval-display.md#ưu-tiên-tốt-nghiệp)

  Nếu giữ A, chỉ hiện nhãn "Chọn theo khóa" hoặc "Chọn theo điều kiện tốt nghiệp" khi ưu tiên thực sự xảy ra. Phân biệt thứ hạng/điểm gốc với đoạn được thay thế và giải thích ngoại lệ mở thẻ/cảnh báo. Không tuyên bố hai tab là thứ hạng thuần khi còn luật. Nếu chọn B, bỏ đúng ưu tiên và ngoại lệ liên quan ở cả hai tab, giữ các chức năng khóa tuyển sinh và đối chiếu. Nếu muốn thêm truy cập nhanh do người dùng chủ động chọn, để sau hoặc xin nhóm duyệt riêng.

- [x] Chứng minh benchmark không thay đổi và cập nhật báo cáo. [Bằng chứng](../experiments/application/results/retrieval-display.md#ưu-tiên-tốt-nghiệp)

  Kiểm tra kết quả thô trước và sau phương án được chọn. Sửa mô tả Method và Application về hậu xử lý, nhãn giao diện, cách mở thẻ và ngoại lệ cảnh báo. Ghi 0/6 lên 6/6 là kết quả lịch sử của bản có luật; không thay số cũ bằng số mới.

## 6. Sửa phần ViRHE4QA và thư viện tài liệu

Áp dụng cùng nguyên tắc: đoạn tìm được, ngữ cảnh, nguồn. Không đem ánh xạ chủ đề, khóa tuyển sinh, luật tốt nghiệp hay bảng GPA đặc thù HCMUS sang tài liệu trường khác.

- [x] Giữ đúng nguồn và nội dung của D1. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Giữ thứ tự truy xuất, bộ lọc hệ đào tạo, tên văn bản, dòng dữ liệu gốc và "Xem toàn bộ đoạn nguồn". Chỉ mở trang PDF khi dữ liệu đã đối chiếu đúng trang; nếu thiếu thì ghi chưa xác định. Không gọi mọi tài liệu UIT trong ViRHE4QA là quy định hiện hành. Đồng nhất bố cục tiêu đề, đoạn, ngữ cảnh và nguồn; xử lý trường hợp chỉ khớp tiêu đề. Kiểm ghép đoạn chồng lấn và khoảng trống, không nối bừa.

- [x] Hiển thị đúng tài liệu PDF/TXT được chọn. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Trong `apps/document_library.py`, tận dụng tên tệp, tiêu đề Điều nếu có metadata, Điều, Khoản và vị trí trang hoặc dòng. Trang PDF phải là trang vật lý của tệp; dòng TXT phải khớp trình soạn thảo, kể cả kiểu xuống dòng CRLF. Tệp trùng tên vẫn phải phân biệt bằng doc ID. Không tự tạo cấu trúc Điều/Khoản cho văn bản thuần.

- [x] Cho mở ngữ cảnh có thể kiểm chứng của tài liệu nhập. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Dựa vào chunk, vị trí trong trang/dòng, `article_id` và dữ liệu sẵn có. Chỉ ghép các đoạn thuộc đúng doc ID và cùng cấu trúc xác minh được. Nếu chưa có mã Khoản duy nhất hoặc không biết ranh giới qua trang, chỉ hiển thị phần có thể xác minh và dẫn nguồn gốc. Không nối nhầm hai Khoản có cùng số. Nguồn từng phần phải khớp trang/dòng và file hash. Nếu mở nguồn thất bại, báo lỗi riêng.

- [x] Thông báo rõ giới hạn đọc PDF. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Giữ thông báo đối với tệp không có lớp chữ, bị khóa, lỗi hoặc quá giới hạn. Nếu có trang không đọc được hoặc text thiếu, ghi kết quả chỉ dựa trên phần đã lập chỉ mục; nếu không biết mức bao phủ, nói "Chỉ tra cứu lớp chữ đã lập chỉ mục". Không tự tạo số trang đã đọc, không thêm OCR. Kiểm PDF xen trang scan, trang trống, trang xoay, nhiều cột và bảng bị vỡ. Chỉ trình bày bảng chính xác khi có thể xác minh từ nguồn.

- [x] Không coi ba đoạn gần nhất là ba câu trả lời đúng. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Giữ phương pháp truy xuất và số lượng kết quả hiện có. Ghi rõ đây là các đoạn tìm được trong tài liệu đã chọn; không đặt ngưỡng mới chưa đánh giá hoặc tự kết luận văn bản không có đáp án. Phân biệt lỗi nhập tài liệu với lỗi tra cứu.

- [x] Bảo toàn trạng thái tài liệu trong quá trình tìm kiếm. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Giữ request ID, doc ID, cơ chế nhập, lập lại chỉ mục và đổi tài liệu. Khi đổi tài liệu, kể cả câu hỏi giống nhau, phản hồi của tài liệu cũ phải bị ẩn. Kiểm việc nhập hoặc lập lại chỉ mục trong lúc có truy vấn đang chạy. Không thay lifecycle hay cấu trúc index để sửa lỗi giao diện.

- [x] Kiểm thử với tài liệu thật ngoài HCMUS. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Dùng ít nhất một PDF có lớp chữ của trường khác, một TXT quy chế có cấu trúc và một văn bản thuần không có Điều. Lưu nguồn, hash, câu hỏi và kết quả đối chiếu thủ công. Không kết luận hỗ trợ mọi trường chỉ từ một vài tệp. Nếu thiếu tài liệu thật, ghi phần chưa kiểm chứng.

## 7. Hoàn thiện trải nghiệm và độ ổn định

- [x] Làm rõ thứ tự thông tin bằng bố cục và chữ. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Ưu tiên tiêu đề Điều, phiên bản, đoạn trích và nguồn. Font tiếng Việt dễ đọc, khoảng cách nhất quán, giảm trang trí và nhãn lặp. Ở desktop 1280 x 720 và 1440 x 900, người dùng nhận biết phạm vi và tiêu đề kết quả đầu mà không phải cuộn quá mức. Không để điểm số hay header chiếm hết vùng đọc.

- [x] Dùng cùng ngôn ngữ và kiểu tương tác trên mọi tab. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Các nút có tên hành động rõ: "Xem các Khoản của Điều X", "Đọc toàn Điều", "Điều cùng chủ đề", "Văn bản gốc", "Vì sao có kết quả này?". Biểu tượng chỉ hỗ trợ, không thay thế nhãn. Phân biệt rõ vùng mở thẻ, mục lục, Điều liên quan và giải thích. Trạng thái đang chọn không chỉ dựa vào màu.

- [x] Xử lý đúng tất cả trạng thái ứng dụng. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Phân biệt chưa nhập câu hỏi, chưa chọn phạm vi, câu hỏi quá dài, đang tra cứu, người dùng vừa sửa câu hỏi, không có tín hiệu, thiếu nguồn, độ khớp thấp, lỗi model/API và lỗi mạng. Thông báo bằng tiếng Việt, có hành động thử lại phù hợp. Không để kết quả cũ trông như câu trả lời mới. Không thêm trạng thái "đủ căn cứ" khi hệ thống chưa kiểm chứng được điều đó.

- [x] Ngăn phản hồi đến muộn làm thay đổi kết quả mới. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Rà `apps/search.js`, `apps/library.js`, CSS và callback Gradio. Kiểm A rồi B, A rồi B rồi A, gửi hai lần cùng câu hỏi, đổi khóa hoặc tài liệu trong lúc chờ, lỗi cũ về sau thành công mới, đổi tab và lập lại chỉ mục. Không chỉ so nội dung câu hỏi vì hai request có thể giống nhau. Dùng định danh lần tra cứu mới nhất, áp dụng cho kết quả, cảnh báo, trạng thái tải và lỗi; tách theo nguồn/tab. Ưu tiên giải pháp cục bộ thay vì sửa queue toàn cục. Hoàn thành khi thử cố tình đảo thứ tự phản hồi không làm xuất hiện dữ liệu cũ và nút thử lại hoạt động.

- [x] Không để CSS hoặc vùng thu gọn làm mất thông tin. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Kiểm tên tệp dài, câu hỏi dài, bảng rộng, ghi chú sửa đổi và Khoản dài ở desktop 1280/1440 px, màn hình hẹp 390/440 px và zoom 200%. Nội dung phải đọc được, không chồng nút, không cắt chữ quan trọng, không tràn ngang toàn trang. Bảng rộng có vùng cuộn riêng. Kiểm trạng thái mặc định, mở thêm và không có kết quả.

- [x] Bảo đảm người dùng có thể điều khiển bằng bàn phím. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Dùng HTML có ngữ nghĩa, thứ tự tiêu đề hợp lý, trạng thái mở/đóng và thông báo phù hợp cho công nghệ hỗ trợ. Kiểm Tab, Enter, Space, chuyển tab, chọn Khoản, mở nguồn, focus sau cập nhật và không mắc kẹt focus. Có viền focus rõ và vùng bấm đủ dễ thao tác. Mục tiêu tương phản chữ thường 4,5:1, chữ lớn và điều khiển quan trọng 3:1. Không tuyên bố đạt toàn bộ WCAG nếu chưa audit đầy đủ.

- [x] Giữ an toàn cho dữ liệu hiển thị. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Escape câu hỏi, tên tệp, văn bản, metadata và giá trị HTML attribute; không cho thực thi HTML/script trong tài liệu nhập. Kiểm link nguồn, route PDF, hash và giới hạn upload. Giữ localhost, `share=False`, không gửi dữ liệu ra ngoài hoặc mở rộng quyền. Thử chuỗi có dấu nháy, HTML và URL độc hại như dữ liệu văn bản, không thực thi chúng.

- [x] Giữ hiệu năng khi đọc thêm. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Mở hoặc đóng thẻ, chọn Khoản, xem điểm và đối chiếu không được encode lại câu hỏi hoặc lập lại chỉ mục. Dùng dữ liệu đã có hoặc đọc nguồn local. Kiểm số lần gọi model và đo thời gian từ tìm kiếm đến DOM, thời gian mở Khoản trước/sau trên cùng môi trường; nếu tăng đáng kể thì giải thích và xử lý trong phạm vi.

- [ ] Kiểm trải nghiệm đọc bằng mắt người nếu có điều kiện. *(Bỏ qua theo quyết định `D-43` ngày 10/12/2026 do sát deadline; ghi nhận giới hạn chưa có đánh giá bởi người dùng thật.)*

  Một người chưa biết chi tiết thuật toán phải nhận ra đoạn tìm được, đoạn đọc thêm, nguồn và cảnh báo từ giao diện. Nếu chưa có người thử, chỉ báo cáo kết quả kiểm tra kỹ thuật; không tự nhận đã chứng minh trải nghiệm người dùng.

### 7.1. Thông báo và hành vi theo trạng thái

- [x] Dùng thông báo ngắn, nhất quán và có hướng xử lý. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Dùng các mẫu sau theo trạng thái có thật; có thể chỉnh câu chữ nhưng không thay ý nghĩa. Chỉ hiển thị thông báo tương ứng với lần tra cứu hoặc thao tác nhập tài liệu hiện tại.

  - Chưa tra cứu: "Chọn phạm vi và nhập câu hỏi để bắt đầu." Giữ ô câu hỏi và gợi ý sử dụng.
  - Thiếu phạm vi: "Chọn khóa tuyển sinh trước khi tra cứu." D1 thay bằng hệ đào tạo; thư viện thay bằng tài liệu. Không gọi model với đầu vào không hợp lệ.
  - Câu hỏi rỗng hoặc vượt giới hạn: hướng dẫn nhập hoặc rút gọn; không xóa nội dung đang nhập.
  - Đang tra cứu: "Đang tìm các đoạn trong tài liệu…" Phản hồi ngay khi gửi, không hiển thị phần trăm giả. Chỉ cho kết quả mới khi phản hồi hợp lệ hoàn tất.
  - Có kết quả: "Các đoạn văn bản được tìm thấy" và số lượng thực tế, không có nhãn "đã trả lời chính xác".
  - Độ khớp thấp: "Kết quả có thể chưa sát câu hỏi. Bạn vẫn có thể đọc đoạn tìm được và đối chiếu văn bản gốc." Giữ quyền mở kết quả.
  - Chưa cấu hình ngưỡng: ghi rõ chưa có ngưỡng cảnh báo; không thay bằng trạng thái đáng tin.
  - Không có tín hiệu BM25 hoặc kết quả rỗng thực sự: thông báo đúng phương pháp/phạm vi và gợi ý thử từ khóa hoặc đổi lựa chọn. Không tự chuyển sang phương pháp khác.
  - Thiếu nguồn: "Chưa có văn bản cho phạm vi này." Cho biết lựa chọn khác nếu có, không tự đổi nguồn.
  - Sửa câu hỏi/phạm vi: "Bạn đã thay đổi nội dung tra cứu. Nhấn Tra cứu để xem kết quả mới." Ẩn kết quả và cảnh báo cũ khỏi vùng kết quả hiện hành.
  - Lỗi tra cứu hoặc kết nối: "Không thể hoàn tất tra cứu. Hãy thử lại." Giữ câu hỏi, phạm vi và tài liệu; nút thử lại không tạo nhập trùng.
  - Thư viện chưa có tệp: hướng dẫn thêm PDF có lớp chữ hoặc TXT UTF-8. Khi đọc tệp, lập chỉ mục, hoàn thành, thất bại hoặc lập lại chỉ mục, ghi đúng trạng thái thực; nếu lỗi giữ dữ liệu hợp lệ trước đó và cho thử lại.
  - Nguồn thiếu vị trí: "Chưa xác định được vị trí trong PDF" hoặc nhãn phù hợp. Không hiển thị số trang tự suy đoán.

  Nghiệm thu: kiểm từng trạng thái bằng dữ liệu thật hoặc lỗi được mô phỏng có kiểm soát. Thông báo tiến trình phải kết thúc bằng thành công hoặc lỗi quan sát được; không có trạng thái tải vô hạn sau lỗi đã biết. Trình đọc màn hình nhận thông báo phù hợp nhưng không đọc lặp mọi thay đổi DOM. Không chỉ dùng màu, biểu tượng hoặc tooltip để báo lỗi.

### 7.2. Giữ kết quả, nội dung và trạng thái nhất quán

- [x] Dùng một dữ liệu trình bày nhất quán cho mỗi lần tra cứu. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Tách dữ liệu kết quả truy hồi bất biến khỏi trạng thái tương tác như Điều đang mở, Khoản đang đọc và mục chi tiết. Dùng đối tượng/record đơn giản ở tầng hiển thị nếu cần, không đổi API, corpus hoặc index để tạo một kiến trúc mới. Một kết quả cần truy được tới lần gửi, nguồn, phạm vi, phương pháp, hạng nhóm, Điều tạo thứ hạng, chunk đại diện, văn bản và nguồn trích. Giữ riêng điểm xếp hạng Điều, cosine và điểm chunk nếu có. Khoản đọc thêm có định danh và vị trí nguồn riêng, không có hạng hoặc điểm truy xuất tự tạo. Khi giữ luật tốt nghiệp, lưu rõ đoạn gốc và đoạn được ưu tiên; thông tin hiển thị phải mô tả đúng cả hai.

  Chỉ cập nhật kết quả, cảnh báo, số nhóm và trạng thái theo cùng lần tra cứu hợp lệ. Dùng một định danh gửi mới mỗi lần (kể cả A rồi B rồi A hoặc gửi cùng câu hai lần). Kiểm phía client và callback tương ứng để phản hồi cũ không thay thế kết quả mới, kể cả lỗi, trạng thái tải hoặc sự kiện của tab khác. Việc sửa câu hỏi/đổi phạm vi làm mất hiệu lực lần đang chờ. Đổi phương pháp trong cùng lần tìm chỉ chuyển kết quả tương ứng; không chạy model mới nếu dữ liệu đã có. Đổi Khoản, Điều đối chiếu và thu gọn không làm mới request. Giữ cơ chế thư viện hiện có, không sửa queue toàn cục nếu giải pháp cục bộ đủ.

  Nghiệm thu: tái hiện phản hồi cũ về sau phản hồi mới, phản hồi lỗi cũ về sau thành công mới, thay tài liệu khi cùng câu hỏi, thay khóa hoặc nhập/reindex trong lúc tìm. So cả DOM nhìn thấy, nội dung ẩn khi thích hợp, cảnh báo, số kết quả và trạng thái nút. Không có dữ liệu sai lần gửi được trình bày như hiện tại. Đây là các bất biến cần kiểm, không phải tuyên bố đã chứng minh tính đúng đắn trong mọi lịch thực thi.

### 7.3. Khả năng tiếp cận và kích thước màn hình

- [x] Kiểm tra khả năng tiếp cận theo các tiêu chí WCAG 2.2 AA áp dụng. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Dùng heading theo thứ tự, nút và liên kết có tên rõ, label gắn input, disclosure bằng phần tử HTML có ngữ nghĩa hoặc tương đương; trạng thái chọn/mở phải được công nghệ hỗ trợ nhận biết. Kiểm bàn phím không mắc kẹt, focus dễ nhìn và không bị thanh cố định che. Khi mở Khoản, giữ focus ở nút hợp lý hoặc chuyển có chủ đích tới nội dung; đóng vùng đọc phải trả focus về nơi kích hoạt nếu cần. Không dùng tự động cuộn/focus gây mất vị trí khi phản hồi cập nhật. Với bảng, giữ tiêu đề bảng và hàng/cột; công thức có cách đọc bằng văn bản khi có thể cung cấp từ nguồn. Hỗ trợ giảm chuyển động nếu có hiệu ứng.

  Kiểm độ tương phản chữ thường tối thiểu 4,5:1, chữ lớn theo định nghĩa WCAG tối thiểu 3:1, các phần nhận diện điều khiển và trạng thái cần thiết tối thiểu 3:1 với màu kề theo tiêu chí áp dụng. Kiểm vùng bấm theo 2.5.8 (24 x 24 CSS px hoặc ngoại lệ hợp lệ); mục tiêu riêng cho nút thường dùng là 44 px. Kiểm phóng chữ 200%, reflow ở 320 CSS px, khoảng cách chữ tùy chỉnh, thông báo trạng thái và thứ tự focus. Bảng thực sự cần bố cục hai chiều được cuộn riêng, không buộc toàn trang cuộn ngang. Đối chiếu tiêu chí 1.3.1, 1.4.1, 1.4.3, 1.4.4, 1.4.10, 1.4.11, 1.4.12, 2.1.1, 2.1.2, 2.4.3, 2.4.7, 2.4.11, 2.5.8, 3.3.1, 3.3.2, 4.1.2 và 4.1.3 với [WCAG 2.2](https://www.w3.org/TR/WCAG22/). Đây là tập kiểm trọng điểm, không phải danh sách đầy đủ mọi tiêu chí AA.

  Nghiệm thu: kiểm thật bằng Tab, Enter, Space, điều hướng tab, mở Khoản, mở nguồn và thử lại sau lỗi. Kiểm tên/role/trạng thái qua accessibility tree; thử trình đọc màn hình nếu có môi trường. Kiểm 1440 x 900, 1280 x 720, 390/440 CSS px và 320 CSS px, zoom 200%, văn bản dài và bảng rộng. Không chỉ dựa vào ảnh chụp hoặc công cụ scan tự động; ghi tiêu chí chưa kiểm và không tuyên bố đạt toàn bộ WCAG AA khi chưa đánh giá đầy đủ.

## 8. Danh sách tình huống kiểm thử bắt buộc

Dùng các ca sau để kiểm tra sau khi sửa, ngoài các unit test hiện có. Mỗi dòng chỉ đánh dấu khi có kết quả thật. Với ca liên quan thử nghiệm tùy chọn chưa thực hiện, giữ ô trống và ghi rõ lý do; không coi đó là PASS. Không cố định đáp án vào code để vượt qua test.

- [x] Điều 19 bản 2026 với nguyên văn câu hỏi lỗi gõ ở mục 2: hiển thị đúng đoạn truy xuất, mở được Khoản 1 đủ điểm a đến f, đo số thao tác. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)
- [x] Sáu lượt tốt nghiệp lịch sử và các câu mới: kiểm ảnh hưởng của việc giữ/bỏ ưu tiên, ghi riêng kết quả hai tab. [Bằng chứng](../experiments/application/results/retrieval-display.md#ưu-tiên-tốt-nghiệp)
- [x] Điều 12 và Điều 13 Khoản 4: phân biệt Khoản của Điều chính với Điều cùng chủ đề. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)
- [x] Nhóm 9 câu đúng Điều nhưng sai Khoản: phát lại khi có đủ run/nhãn; kiểm đường mở tới Khoản đúng, không tự tính là sinh viên đã tìm thấy. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)
- [x] `pilot-13` hỏi ý kiến nơi tuyển dụng: ghi lỗi rank nếu vẫn sai Điều; không tuyên bố mục lục sửa được lỗi này. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)
- [x] `pilot-05`, `pilot-01`, `pilot-03` hỏi bản 2021: nếu 2021 dẫn đầu trong tra chung, hiển thị đúng bản đó. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)
- [x] K24, K26, tra cứu chung, trước K21: đúng phạm vi, thông báo chuyển tiếp và thiếu nguồn. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)
- [x] Điều 8 năm 2021 có Khoản 3 lặp: mở đúng lần xuất hiện theo ID và vị trí. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)
- [x] Chunk chỉ khớp tiêu đề: nhãn đúng, đọc được phần thân và không gán nhầm điểm. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)
- [x] Điều không có Khoản đánh số: đọc toàn Điều, không tạo Khoản giả. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)
- [x] Bảng GPA 2021/2026, công thức, QĐ 91 sửa đổi: đủ hàng/cột, dấu, biến, chú thích và nguồn. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)
- [x] `d2-huy-review-047` về thời hạn hoãn thi: giữ đoạn dẫn chiếu thật; nếu Điều 14 đã có trong kết quả hiện tại thì mở được Khoản 2/3, không tự gán thời hạn từ Điều khác. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)
- [x] Ba ca E5 ngoài phạm vi về học phí, vé xe buýt và ngày hội tuyển dụng, cùng `pilot-06` đăng ký bù: không gắn nhãn đáp án xác minh, không bịa dữ kiện, giữ cảnh báo thực tế. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)
- [x] BM25 không có tín hiệu: trạng thái rỗng đúng phương pháp, không mượn kết quả Hybrid. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)
- [x] Câu hỏi rỗng, quá dài hoặc chưa chọn khóa/hệ: thông báo đúng, không còn kết quả cũ gây hiểu nhầm. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)
- [x] D1 có nguồn đã xác minh trang PDF và nguồn chưa có trang: đúng hệ, đúng nguồn, không suy đoán trang. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)
- [x] PDF trường khác: tên tệp, Điều/Khoản nếu nhận diện được, trang vật lý, ngữ cảnh qua trang và phạm vi đúng. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)
- [x] TXT quy chế và TXT thuần, kể cả CRLF: đúng dòng, không tạo cấu trúc giả. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)
- [x] Đổi query, khóa, tài liệu, tab trong lúc tìm và thử lại sau lỗi: không lẫn kết quả/cảnh báo. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)
- [x] Điều hướng bàn phím, màn hình hẹp, bảng rộng: đọc được toàn bộ và không mắc kẹt focus. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)
- [x] HTML, dấu nháy, URL trong tên tệp hoặc nội dung: hiển thị an toàn; link thật đúng nguồn. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)
- [x] Cosine dưới, bằng và trên ngưỡng; trọng số 0, 1, không cấu hình và threshold không cấu hình: đúng phương pháp, điểm và cảnh báo, kể cả hai tab chọn khác Điều. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)
- [x] Đọc Khoản khác rồi quay lại đoạn đại diện, mở Điều liên quan: giữ ID, điểm, nguồn và không encode/reindex. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)
- [x] Chunk chồng lấn đúng/sai, khoảng trống, cuối Điều, danh sách dài, bảng/công thức khó nhận diện và PDF xen trang scan: không mất nội dung hoặc dựng dữ liệu giả. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)
- [x] Đảo thứ tự phản hồi A, B, A; hai query giống nhau; lỗi cũ sau thành công mới; nhập/lập lại chỉ mục khi đang tìm: chỉ phản hồi mới nhất hợp lệ được hiển thị. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)
- [x] K24 hỏi quy chế 2026, K26 hỏi quy chế 2021, câu nhắc năm học: phạm vi rõ và không tự đổi phiên bản. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)
- [x] Tên tài liệu và nội dung dài, zoom 200%, các vùng mở rộng lồng nhau: không che chữ, nguồn hoặc cảnh báo. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

- [x] Trang ban đầu và sau tra cứu trên cả ba nguồn: nhãn phạm vi, câu hỏi gợi ý, thứ tự điều khiển, số nhóm thực tế, kết quả rỗng và tên phương pháp theo cấu hình; không có nút giả hoặc phần giới thiệu che kết quả. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)
- [x] Mở mục lục từ thẻ đã mở rồi chọn bất kỳ Khoản nào trong tối đa hai thao tác; kiểm nút quay lại, phần mở đầu nguyên văn và hạng/nguồn không đổi. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)
- [x] Kiểm 320 CSS px, phóng chữ 200%, text spacing, focus không bị che, trạng thái có nhãn và tương phản trên giao diện render; ghi riêng kết quả kiểm bàn phím và công nghệ hỗ trợ. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)
- [x] Nếu thử hai vùng: so với một cột trên cùng câu hỏi; kiểm chuyển thẻ, trạng thái cảnh báo, vị trí đọc và bố cục hẹp; chỉ đánh dấu khi có phép thử và quyết định. [Bằng chứng Folio Split v3](../experiments/application/results/retrieval-display.md#triển-khai-folio-split-v3-trên-gradio-5491-10122026)
- [x] Kiểm trạng thái nhập PDF/TXT, retry, không tín hiệu, thiếu nguồn, lỗi model, lỗi mạng, phản hồi thành công và phản hồi cũ; nội dung, trạng thái và cảnh báo phải cùng lần gửi, không báo thành công giả. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

## 9. Kiểm thử trước và sau khi thay đổi

- [x] So sánh kết quả truy hồi thô với mốc ban đầu. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)

  Kiểm diff mã nguồn, model, dữ liệu, nhãn, metadata và cấu hình. So toàn bộ thứ tự Điều, mã chunk, điểm và cosine trên cùng đầu vào. Nếu khác ID hoặc thứ tự, tìm nguyên nhân hoặc hoàn tác. Nếu điểm thực khác ngoài dung sai đã chốt, không coi thay đổi là UI-only. Chỉ giữ số benchmark công bố khi chứng minh được điều kiện bất biến.

- [x] Thêm kiểm thử hồi quy cho các lỗi đã xác nhận. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Bao phủ đúng leader 2021/2026, quan hệ nhiều Điều, Khoản lặp số, heading-only, Điều không Khoản, ghép đoạn, bảng, công thức, điểm, cảnh báo và phản hồi cũ. Khi khả thi chứng minh test thất bại trước khi sửa và đạt sau sửa. Không xóa test hoặc nới điều kiện chỉ để đạt. Với test cũ cố định hành vi giao diện sai đã được duyệt thay đổi, cập nhật kỳ vọng có lý do và giữ fixture/bằng chứng cũ.

- [x] Kiểm bằng ứng dụng thật trong Chrome hoặc Playwright. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Chạy Gradio với model/corpus thật. Kiểm phần chữ thực sự nhìn thấy, không chỉ chuỗi HTML. Đọc và đối chiếu nguồn, click nút, mở Khoản, kiểm bàn phím, trạng thái lỗi, tab và tài liệu. Lưu log, assertion và ảnh chụp trước/sau; ảnh đẹp không thay cho kiểm chứng nội dung.

- [x] Đánh giá trên câu hỏi phát triển mới, không chỉnh theo D2-test. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Dùng các ca lịch sử để chẩn đoán, sau đó tạo bộ câu mới nhỏ phù hợp deadline. Chốt nhãn, phạm vi, Điều/Khoản và nguồn trước khi so sánh. Có ca sai Khoản, nhầm phiên bản, bảng dài, câu ngoài phạm vi. Ghi số lượng, cách gán nhãn và hạn chế. Không yêu cầu bộ 270 câu của roadmap dài hạn cho bản UI này.

- [x] Đo mức cải thiện của cách hiển thị. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Với cùng query và phạm vi, ghi kết quả trước/sau: Điều/chunk gốc; đoạn nhìn thấy ngay; căn cứ có thể tiếp cận khi mở thêm; số lần bấm; thời gian đến căn cứ; phiên bản; cảnh báo; độ trễ và nguồn. Ghi cả ca tốt hơn và ca tệ hơn, mẫu số và bằng chứng. Độ đúng của nguồn và tính đầy đủ của nội dung đã xác minh phải đạt 100% trên các ca kiểm thuộc phạm vi. Không đánh đồng việc mở được Khoản với việc đã tăng Hit@1 hoặc giảm lỗi ngoài phạm vi.

- [ ] Đo khả năng tìm căn cứ với sinh viên nếu có điều kiện. *(Bỏ qua theo quyết định `D-43` ngày 10/12/2026 do sát deadline; ghi nhận giới hạn chưa đo với sinh viên thật.)*

  Yêu cầu người thử chỉ ra đúng văn bản, phiên bản và đoạn làm căn cứ. Đổi thứ tự hai giao diện giữa người thử để giảm hiệu ứng học thuộc. Ghi thời gian, thao tác, ca chọn nhầm, ca mất căn cứ và số người tham gia. Nếu không thể thực hiện, ghi chưa kiểm chứng với người dùng; walkthrough tự động không thay thế phép đo này.

- [x] Chạy toàn bộ kiểm thử cuối cùng. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Chạy `python -X utf8 tools/check_docs.py`, `python -m pytest tests -q -rs` và lệnh tích hợp/trình duyệt trong README. Ghi kết quả thực tế, skip có lý do và điều kiện môi trường. Không bỏ qua test để tạo báo cáo xanh. Mọi lỗi nghiêm trọng hoặc lỗi hồi quy đã xác nhận trong phạm vi phải được xử lý và kiểm lại.

### 9.1. Cách tổ chức bằng chứng kiểm thử

- [x] Kiểm theo lớp và kiểm hành vi, không chỉ đếm test. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Dùng unit test cho chọn Điều dẫn đầu, ID, ghép đoạn, escape và quy tắc định dạng; test tích hợp cho hợp đồng dữ liệu từ retrieval đến renderer và metadata nguồn; test trình duyệt cho các hành trình quan trọng với model, corpus và callback thật. Dùng fixture nhỏ để gây lỗi có kiểm soát, nhưng không lấy fixture thay cho chứng cứ về văn bản thật. Mỗi test quan trọng phải có đầu vào không rỗng, số lượng đối tượng thực sự được kiểm và assertion về hành vi. Ví dụ kiểm mọi Khoản phải kiểm số mục dự kiến từ nguồn, không chỉ lặp qua danh sách rỗng rồi PASS. Cô lập thư viện test, không sửa/xóa dữ liệu thật của người dùng. Test thời điểm phản hồi bằng cơ chế điều khiển được thay vì ngủ ngẫu nhiên hoặc retry để che flaky test.

  Thử ít nhất một kiểm tra ngược có chủ đích khi khả thi: thay nguồn của đoạn, đổi ID Khoản hoặc cho phản hồi cũ được chấp nhận trong bản test tạm và xác nhận assertion tương ứng bắt được sai sót; hoàn tác thay đổi thử nghiệm ngay. Không yêu cầu framework mutation testing mới. Ghi rõ lệnh, fixture, kết quả và phạm vi. Smoke test khởi động không thay thế nghiệm thu end-to-end.

- [ ] Đo khả năng sử dụng bằng nhiệm vụ cụ thể, tách khỏi độ chính xác retrieval. *(Bỏ qua theo quyết định `D-43` ngày 10/12/2026 do sát deadline; nhóm bỏ thử nghiệm 3–5 sinh viên và ghi nhận trung thực chỉ có bằng chứng kiểm thử kỹ thuật.)*

  Ưu tiên một đợt thử nhỏ trước deadline nếu có sinh viên tình nguyện; đề xuất 3–5 người mới, không coi đó là mẫu đại diện. Chuẩn bị câu hỏi và căn cứ độc lập trước khi xem kết quả. Nhiệm vụ gồm: đọc đúng đoạn được truy xuất; tìm Khoản khác trong chính Điều; nhận biết hai phiên bản; mở nguồn; hiểu cảnh báo; tra cứu PDF/TXT và thử lại sau lỗi. Không hướng dẫn vị trí nút trước khi đo. Với câu ngoài phạm vi, kiểm người thử có nhầm đoạn gần nghĩa thành đáp án chắc chắn hay không, không chấm như bài toán hệ thống đã xác minh câu trả lời.

  Ghi riêng cho từng nhiệm vụ: số người thực hiện, số lần thành công, thời gian đến căn cứ, số thao tác mở/chuyển, lần chọn nhầm Điều/Khoản/phiên bản, lần quay lại, nhận xét và ca không hoàn thành. Đổi thứ tự hai giao diện giữa các người thử khi so sánh. Mục tiêu thiết kế là không có lỗi nhầm nguồn do UI trong các ca bắt buộc; đường đến Khoản cùng Điều tối đa hai thao tác từ thẻ mở; giảm thao tác hoặc thời gian nếu dữ liệu thử cho thấy, không bịa số cải thiện. Nếu mẫu nhỏ hoặc chưa thử được người thật, ghi rõ chỉ có bằng chứng kỹ thuật và không tuyên bố đã chứng minh UX tốt hơn. Không dùng thử nghiệm người dùng để thay thế kiểm đúng nguồn hoặc làm lại benchmark.

## 10. File cần kiểm tra khi triển khai

Các đường dẫn dưới đây giúp AI Agent tìm đúng phần cần sửa. Kiểm tra cấu trúc thực tế của repo trước khi chỉnh; không mặc định phải thay đổi mọi file trong danh sách.

- `apps/app.py`: nhóm kết quả, Điều dẫn đầu, lựa chọn phiên bản, mục lục Khoản, giải thích điểm, cảnh báo, luật tốt nghiệp và D1.
- `src/simcse_lab/regulation_excerpts.py`: phục hồi và trình bày đoạn nguồn, bảng, công thức.
- `src/simcse_lab/retrieval/hcmus.py`, `src/simcse_lab/retrieval/ingest.py`: đọc metadata, mã Khoản và vị trí nguồn; giữ nguyên parser/chunking.
- `src/simcse_lab/retrieval/search.py`: ranh giới kiểm tra bất biến của bộ truy hồi; không sửa thuật toán trong đợt này.
- `apps/search.css`, `apps/search.js`, `apps/selectors.css`, `apps/d1.css`: bố cục, tương tác, cảnh báo, trạng thái và khả năng tiếp cận.
- `apps/document_library.py`, `apps/library.css`, `apps/library.js`: giao diện tài liệu nhập, nguồn, ngữ cảnh và định danh request.
- `src/simcse_lab/retrieval/library.py`: đọc metadata có sẵn, giữ parser, index và lifecycle.
- `tests/test_retrieval_app.py`, `tests/test_document_library.py`, `tests/test_edition_display.py`, `tests/test_clause_scope_pilot.py`, `tools/check_search_ui.py`: kiểm thử và hồi quy; bổ sung test có mục đích khi cần.
- `README.md`, `apps/README.md`, `docs/application/PROJECT.md`, `docs/report/sections/method.tex`, `docs/report/sections/application.tex`: đồng bộ hành vi thực tế, tài liệu demo và báo cáo.

## 11. Nghiệm thu và bàn giao

Phần Pipeline Studio dùng cho vấn đáp có [tiêu chí](reviews/premium-visualization.md) và [kiểm toán phát hành độc lập](reviews/final-independent-release-audit.md). Các mục dưới đây áp dụng cho giao diện tra cứu và mốc phát hành trong hồ sơ quay.

- [x] Kiểm lại tất cả yêu cầu bắt buộc về đúng nội dung, nguồn và phạm vi. [Bằng chứng audit cuối](../experiments/application/results/retrieval-display.md#audit-độc-lập-cuối-cùng-sau-folio-split-v3-10122026)

  Kiểm mục lục chính Điều, thứ hạng, đoạn đại diện, Khoản đang đọc, phiên bản, Điều cùng chủ đề, điểm và cảnh báo. Không còn lỗi nghiêm trọng đã phát hiện trong phạm vi; tất cả trường hợp bắt buộc có bằng chứng. Phần không thể xác minh phải được ghi rõ và có đường kiểm nguồn nếu khả thi.

- [x] Xác nhận không thay đổi backbone và kết quả nghiên cứu. [Bằng chứng](../experiments/application/results/retrieval-display.md#bất-biến-truy-hồi-và-nguồn)

  Dùng bằng chứng ở mục 9, không chỉ dựa vào tên file không đổi. Ghi riêng quyết định về luật tốt nghiệp và ảnh hưởng đến giao diện. Không phát hành dưới danh nghĩa UI-only nếu đã làm thay đổi truy hồi thô.

- [x] Đồng bộ tài liệu, báo cáo và demo. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Cập nhật phần Method/Application chịu ảnh hưởng, README, tài liệu ứng dụng, ví dụ và ảnh demo mô tả hành vi cũ. Giữ nguyên dữ liệu lịch sử, bổ sung kết quả mới có phiên bản, cấu hình và mẫu số. Build báo cáo theo hướng dẫn repo và kiểm PDF/ảnh khi môi trường cho phép; nếu thiếu công cụ, ghi rõ phần chưa build được. Đối chiếu rubric với đề Lab gốc trước khi ghi vào báo cáo chính thức.

- [x] Tự kiểm tra lại mã nguồn và diff. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Rà thay đổi ngoài phạm vi, secret, dữ liệu sinh tự động, artifact và git status. Kiểm lỗi tương tác giữa các phần; sửa và chạy lại test liên quan. Cập nhật Project State local-only, không đưa vào Git. Không commit hoặc push khi chưa được yêu cầu.

- [x] Có một lần audit độc lập. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Một người hoặc AI Agent ở session khác đọc diff và bằng chứng, chạy lại các ca rủi ro cao với dữ liệu thật và đối chiếu nội dung/nguồn. Không chỉ đọc lời khẳng định của agent triển khai. Ghi phát hiện, lệnh chạy, input, kết quả, phần bị chặn; sửa lỗi trong phạm vi và kiểm lại. Không đánh dấu hoàn thành mục này nếu chưa có reviewer độc lập.

- [x] Chốt trạng thái bàn giao bằng bằng chứng. [Bằng chứng](../experiments/application/results/retrieval-display.md#kiểm-trình-duyệt-và-báo-cáo)

  Chỉ ghi READY trong phạm vi UI khi các yêu cầu bắt buộc đều đạt. Có thể ghi READY WITH DOCUMENTED LIMITATIONS nếu các yêu cầu bắt buộc đạt và nhóm chấp nhận rõ các hạn chế còn lại. Nếu còn lỗi nghiêm trọng, thiếu bằng chứng hoặc chưa chạy kiểm bắt buộc, ghi INCOMPLETE hoặc BLOCKED. Các thử nghiệm tùy chọn chưa chạy vẫn phải để trống; nếu chưa đủ bằng chứng bỏ luật tốt nghiệp thì giữ A, không nhận đã nghiệm thu B. Không tự cấp điểm 10/10 để thay cho kết quả kiểm thử.

Báo cáo cuối cần nói ngắn gọn: commit/môi trường, phạm vi đã sửa, việc nào hoàn thành và bằng chứng, việc nào chưa hoàn thành và lý do, kết quả test, so sánh trước/sau, quyết định luật tốt nghiệp, hạn chế truy hồi còn lại, tài liệu đã đồng bộ và trạng thái bàn giao. Mỗi ô đã đánh dấu phải truy được tới test, log, ảnh hoặc kết quả đối chiếu cụ thể. Có mục "Đề xuất nên làm tiếp theo" với prompt sao chép được.

## 12. Công việc để sau deadline

Không thực hiện các nội dung sau trong bản UI trước deadline: cải thiện xếp hạng cấp Khoản, reranking, thay fusion/top-k, thay preprocessing/chunking, tự động giải dẫn chiếu, kiểm chứng đủ căn cứ và từ chối ở cấp thuật toán, điều chỉnh ngưỡng, nhận diện ý định/năm tự động, Extractive QA, LLM/RAG, OCR, parser/index mới, tìm nhiều tài liệu, refactor lớn, framework hoặc dependency mới, chế độ chạy thư viện độc lập và bộ kiểm thử mở rộng 270 câu.

Chỉ cân nhắc chúng sau deadline khi phép đo độc lập cho thấy người dùng vẫn thường xuyên gặp sai Điều, phải dò nhiều Khoản hoặc thiếu căn cứ. Giữ Master Checklist 180 mục ban đầu làm tài liệu tham khảo dài hạn; không đánh dấu những hạng mục đó đã xong vì chỉ sửa giao diện.

## 13. Thứ tự thực hiện

1. Lưu baseline và tái hiện lỗi ở mục 3.
2. Sửa thẻ chính, mục lục, nội dung và nguồn HCMUS ở mục 4.
3. Hoàn thiện điểm số, cảnh báo, trạng thái, D1, thư viện và UI/UX theo mục 2, 6–7; trước hết là các lỗi đúng/sai thông tin. Áp dụng một cột và design tokens trước, chỉ thử hai vùng sau khi các luồng chính ổn định.
4. So sánh giao diện mới với bản cũ khi giữ nguyên luật tốt nghiệp, sau đó thử riêng phương án bỏ luật nếu đủ điều kiện ở mục 5.
5. Chạy tình huống kiểm thử, so kết quả trước/sau, đồng bộ tài liệu và audit độc lập ở mục 8–11.

Nếu thời gian rất hạn chế, ưu tiên các lỗi sai Điều/phiên bản do giao diện, mục lục và nguyên văn, nguồn, cảnh báo và kết quả cũ. Không bỏ qua kiểm tra bắt buộc của các tab còn trong phạm vi. Ghi rõ phần chưa nghiệm thu thay vì tuyên bố đã hoàn thiện toàn ứng dụng.

## 14. Tài liệu đối chiếu

Nguồn đối chiếu lịch sử gồm [phân tích hiển thị](retrieval-display.md) và `UniSearch-SimCSE-Master-Checklist-Pre-Deadline-v2.md`. Dùng bản Final để triển khai và theo dõi tiến độ.

Các báo cáo trong repo đã được dùng làm bằng chứng lịch sử (đường dẫn tính từ thư mục gốc):

- `experiments/external_dataset/results/E1/d1-test.md`
- `experiments/application/results/D2/d2-test.md` và `summary.json` trong cùng thư mục
- `experiments/application/results/E5/d2-test.md`
- `experiments/application/results/clause-scope-pilot/comparison.md`
- `experiments/application/results/edition-display-pilot/comparison.md`
- `experiments/application/results/cohort-walkthrough/comparison.md`
- `experiments/application/results/graduation-excerpts/before.json` và `after.json`

### Kho kiến thức tham khảo

Đã đọc trực tiếp bốn Applied Practice Guide (Version 3.0) trong [kho kiến thức Google Drive](https://drive.google.com/drive/folders/11jQMfSOv_dSxWVhWoWZUi4f_NRCClwN_):

- [Interaction Design & UX](https://docs.google.com/document/d/1X8WyoRmyQgRP1jvGtDkfp8Wur-tnkWSK/edit): Cognitive Load, Information Scent, Discoverability, Progressive Disclosure, Error Prevention, Error Recovery, Feedback Loop, Fitts's Law, Perceived Latency. Áp dụng vào thứ tự thông tin, nhãn nút, mục lục dễ tìm, phản hồi thật và khôi phục sau lỗi ở mục 2 và 7.
- [Visual Design & UI](https://docs.google.com/document/d/1yGtivlKgzAKJXQjIUYY-uj1Ky5uSvIfw/edit): Visual Hierarchy, Visual Consistency, Design Tokens, Type Scale, Whitespace, Law of Proximity, Semantic Colors, Contrast Ratio, Restraint, Responsive Design và Accessibility. Áp dụng vào bố cục, chữ, màu, khoảng cách, trạng thái và kiểm tra tiếp cận ở mục 2 và 7.
- [System Correctness](https://docs.google.com/document/d/10zw_n6xO2yVPj8MkEvJnr3aLt26cnC3n/edit): Determinism, Race Condition, Safety Property, Atomicity và Vacuously True. Áp dụng vào phát lại đầu ra, định danh request, đồng bộ trạng thái và kiểm test không rỗng ở mục 3, 7 và 9. Không yêu cầu chứng minh hình thức hoặc đưa công cụ model checking vào repo.
- [Software Testing & Quality Assurance](https://docs.google.com/document/d/1_WHHXa_9lt-nVXkB32db-fwnj6A7jM1R/edit): Regression Testing, Boundary Value Analysis, Negative Testing, Contract Testing, Integration Testing, End-to-End Testing, Test Isolation, Coverage vs. Correctness và Mutation Testing. Áp dụng có chọn lọc ở mục 8–11, không áp tỷ lệ test cứng hoặc yêu cầu công cụ mới.

Tài liệu tham khảo thêm về tiêu chí tiếp cận: [WCAG 2.2 của W3C](https://www.w3.org/TR/WCAG22/) và [Understanding WCAG 2.2](https://www.w3.org/WAI/WCAG22/Understanding/). Các thông số bố cục, màu, kích thước và mục tiêu số thao tác trong tài liệu này là quyết định thiết kế đề xuất cho UniSearch, không phải kết quả nghiên cứu của kho kiến thức hay quy luật áp dụng cho mọi website. Các Applied Practice Guide là tài liệu thực hành minh họa; không dùng chúng để khẳng định UI đã tốt hoặc thay thế kiểm thử thực tế.

Khi triển khai, phải kiểm tra dữ liệu thực tế, văn bản gốc và HEAD hiện tại. Những số liệu trích ở đây không phải phép đo mới.

## 15. Prompt giao việc cho AI Agent

Đọc toàn bộ `UniSearch-SimCSE-Implementation-Checklist-Final.md` và `retrieval-display.md`. Dùng checklist Final làm phạm vi triển khai chính thức trước deadline.

Giữ nguyên backbone và kết quả nghiên cứu. Thực hiện các công việc theo thứ tự đã hướng dẫn; ưu tiên sửa tính đúng đắn của nội dung và nguồn, sau đó hoàn thiện UI/UX theo đặc tả mục 2 và 7. Giữ một cột làm phương án an toàn; chỉ áp dụng hai vùng khi có bằng chứng và đủ điều kiện. Không tạo thêm tính năng ngoài phạm vi. Chỉ thử bỏ luật tốt nghiệp riêng theo điều kiện trong tài liệu. Đọc mã nguồn thực tế, không hardcode, không mở rộng sang công việc sau deadline. Chỉ đánh dấu checkbox khi có bằng chứng, ghi rõ phần còn thiếu hoặc bị chặn.

Chạy kiểm thử hồi quy, kiểm ứng dụng với model/corpus và trình duyệt thật, chứng minh đầu ra truy hồi không đổi. Tự audit lại, đồng bộ các tài liệu chịu ảnh hưởng và Project State local-only. Báo cáo bằng tiếng Việt, xưng hô Tôi - Bạn, kèm đề xuất nên làm tiếp theo. Không commit hoặc push khi chưa được yêu cầu.
