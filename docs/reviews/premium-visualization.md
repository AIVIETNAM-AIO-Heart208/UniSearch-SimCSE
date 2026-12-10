# Pipeline Studio và hồ sơ nghiệm thu

Mốc A/B là working tree đã nghiệm thu 959 test trên HEAD `f7ffa5f7a6a6fdb87e6d3b07f61055af7015c926`. Bản sao phục hồi cục bộ giữ 27 tệp đã sửa hoặc chưa được Git theo dõi cùng diff và SHA-256. Kiểm tra PNG trước khi sửa xác nhận bản cũ có playback theo bước. Canvas nối nhánh và thanh tua là cải tiến mới. [Nghiệm thu bản trước](academic-experience-checklist.md)

## Quyết định thiết kế

Dùng canvas SVG chia nhánh, inspector bên cạnh ở desktop, panel dữ liệu ngay dưới canvas. Khi vùng phát lại rộng tối đa 1.000 CSS px, inspector xuống dưới để dành chiều ngang cho canvas. Khi zoom lớn hơn, cuộn ngang nằm trong canvas và bảng. Khi vào nút bằng bàn phím, vùng canvas cuộn đủ để thấy vòng focus. Giao diện dùng lại typography, token và điều hướng của Folio Split. BM25 dùng xanh lam, SimCSE-VN dùng tím, điểm Hybrid dùng xanh ngọc. Sơ đồ luôn có nhãn.

Một đồng hồ vị trí phát điều khiển từng frame, bước, thanh tua và dữ liệu. Thẻ dữ liệu lấy tọa độ từ đường SVG. Ở bước Hybrid, thanh điểm chuyển trục; giá trị ghi bên cạnh là điểm ở hai đầu phép biến đổi. Khi đổi phương pháp, các hàng ứng viên dịch từ vị trí cũ sang hạng đã ghi thông qua mã Điều. Mức phát từ 0,5× đến 2× thuộc phần trình diễn. Reduced motion giữ bảng, số, giải thích, nguồn và trạng thái bước. Trình chiếu dùng bố cục tập trung, tăng chiều cao canvas và cỡ chữ. Esc đưa focus về nút mở.

Đã cân nhắc sơ đồ tĩnh và timeline độc lập. Phương án canvas dùng chung vị trí phát giữ được mối liên hệ giữa dữ liệu trung gian và bước đang đọc. Studio dùng Gradio, SVG, CSS, JavaScript và cùng HTML ngoại tuyến. Khu vực học thuật sử dụng hai bản ghi HCMUS công khai và số liệu kết quả đã đóng băng.

## Storyboard

| Bước | Dữ liệu | Chuyển động và điểm dừng |
|---|---|---|
| Chỉ mục | Đoạn mẫu, offset, số Điều | Đường nối đưa chỉ mục từ khóa và vector đoạn tới nhánh tương ứng. Chỉ mục có sẵn trước khi bắt đầu câu hỏi |
| Câu hỏi | Câu hỏi đã ghi và khóa | Phạm vi đi từ nút đầu vào tới chuẩn hóa. Dừng để đọc nguyên câu hỏi và phạm vi |
| Chuẩn hóa | Từ PyVi và subword PhoBERT | Hai thẻ số lượng chạy song song đến nhánh. Dừng để đọc token thật và từ khớp đoạn mẫu |
| Chấm điểm | Cực đại theo Điều, mã đoạn | Thẻ BM25 và cosine chuyển tới nút xếp hạng. Đường nét đứt chỉ tín hiệu phụ khi dùng một nhánh để xếp hạng |
| Xếp hạng | Miền của 51 Điều, điểm và hạng | Chuyển thanh raw sang thang 0–1, hội tụ điểm Hybrid. Đổi phương pháp để theo dõi dịch chuyển hàng theo mã Điều. Bảng là tập con do bản ghi lưu |
| Chọn căn cứ | Phạm vi, đoạn truy xuất, đoạn để đọc và quyết định | Thẻ phạm vi chuyển tới quy tắc. Hai trích đoạn hiện cạnh nhau cùng giải thích D-37, Guarded A2 hoặc giữ đoạn |
| Đọc nguồn | Điều/Khoản, tọa độ, cảnh báo | Thẻ căn cứ đi tới node cuối. Giữ văn bản trích, liên kết nguồn và cảnh báo |

## Checklist triển khai

| Mục | Ưu tiên và phụ thuộc | Rủi ro và tiêu chí nghiệm thu | Trạng thái |
|---|---|---|---|
| Xác lập mốc | P1. Working tree, môi trường demo và trình duyệt | Bảo toàn tệp đang làm, ghi hành vi, ảnh và cơ sở đối chiếu truy hồi | PASS |
| Canvas và phân nhánh | P1. Schema replay v1 | Dữ liệu đi trên đường nối qua nhiều frame. Đường phân biệt tín hiệu phục vụ xếp hạng và tín hiệu phụ | PASS |
| Fusion và ranking | P1. Điểm, cực đại theo Điều, miền toàn chỉ mục | Nhãn ở hai đầu thanh khớp bản ghi. Hàng giữ đúng ID, hạng và phương pháp khi chuyển | PASS |
| Player và trình chiếu | P1. Canvas, focus và native slider | Phát, dừng, tiếp tục, tua, tốc độ, phát lại, về đầu, đổi trace, điều hướng, Esc và reduced motion | PASS |
| Playground | P2. Ví dụ công khai và công thức | BM25, cosine, InfoNCE kiểm được bằng giá trị tính độc lập. Token khớp replay. Chia đoạn tương ứng văn bản. Đổi loại cặp và vị trí trong mô phỏng học tương phản | PASS |
| Thực nghiệm, Về dự án | P3. Các JSON nghiên cứu và Lab 03 | Bảng kiểm độc lập tám panel. Giải thích riêng STS, R4, D1, D2, cảnh báo và ca phát triển D-37. Nêu checkpoint có sẵn và giới hạn nguồn | PASS |
| Layout, theme, accessibility | P4. Chrome thật | Các mẫu desktop và điểm gãy, tương phản, keyboard/focus, native zoom, reduced motion. Không có trang tràn ngang | PASS |
| Hồi quy và parity | P4. Cùng CPU, checkpoint, corpus và tham số | Suite đầy đủ, HTML/cảnh báo/nguồn trên hai bản, điểm float và tuple truy hồi bằng tuyệt đối | PASS |
| Ngoại tuyến, clip và ZIP | P4. Trình duyệt và FFmpeg cục bộ | Offline không gọi mạng trong ca kiểm, sáu WebM giải mã được, manifest và giải nén khớp | PASS |
| Live trace và embedding space thật | P5. Opt-in, bias, riêng tư, overhead và vector có provenance | Chỉ triển khai sau khi có dữ liệu/điều kiện phù hợp | DEFERRED |

## Tự rà theo vai trò

- **Sinh viên.** Giữ trang tra cứu, phiên bản, phạm vi và cách kiểm nguồn. Quay về Tra cứu giữ câu hỏi và kết quả. Nhãn ngắn trên canvas được mở rộng trong inspector.
- **Giảng viên.** Dừng ở giữa bước và đọc giá trị; chọn node hoặc đổi phương pháp để thảo luận. Bảng thí nghiệm, so sánh và nguồn giữ riêng. Ở màn hình thấp hoặc zoom lớn, cuộn đến dữ liệu chi tiết hoặc dùng bố cục trình chiếu.
- **Bảo trì.** Code trình diễn chạy tại trình duyệt. Kiểm schema phía Python và kiểm dữ liệu trước khi render. Cấu hình học thuật gắn với bản ghi. Các kiểm thử trình duyệt và ZIP có đầu ra kiểm lại được.

Hồ sơ cục bộ trong `outputs/premium-visualization-20261210/UniSearch-SimCSE-Premium-Visualization-Review.zip` gồm chứng cứ gốc, số đo, giới hạn và hướng dẫn. Định dạng media được kiểm bằng Chrome. Tỷ lệ tương phản và native zoom là phép kiểm theo mẫu. Chưa kiểm thực địa trên máy chiếu, với sinh viên, hội đồng hoặc screen reader.

## Vòng chỉnh cuối cho trình chiếu

Mốc đối chiếu của D-48 là bản Premium 963 PASS trong working tree. Bản sao phục hồi cục bộ có SHA-256 của 30 tệp đang làm trước vòng sửa. Chạy hai phiên Gradio với cùng checkpoint, hai corpus, trọng số và ngưỡng. Hai bản dùng thư viện tạm riêng.

- **Canvas.** Sơ đồ chiếm hết chiều ngang vùng phát, ở trên dữ liệu và inspector. Ở 1366 × 768, chiều ngang trong Trình chiếu tăng từ 890 lên 1,200 CSS px. Điểm vẫn chạy trên cạnh. Nhãn điểm, từ và token có vùng riêng, đặt cạnh hướng truyền. Các nhánh dùng nhãn và nét gạch để thể hiện tín hiệu phụ. Qua cùng phép tua, số frame có hình chữ nhật nhãn giao nút trên 2 px giảm từ 152/160 xuống 0/160.
- **Trình chiếu.** Giữ một thanh tua và một vị trí phát. Kiểm Fullscreen API ở bốn viewport desktop, hai theme, Esc, chuyển trang và chính sách chặn Fullscreen của Chrome. Bố cục tập trung vẫn có khi Fullscreen bị từ chối. Cảnh báo, trích đoạn và nguồn nằm trong vùng cuộn.
- **Playground và các trang đọc.** Thêm phần đóng góp từng từ cho điểm BM25, chuỗi bước embedding, hình chiếu cosine và hai đường từ câu neo tới cặp dương/âm. Hiển thị ma trận cosine theo cường độ và cập nhật thanh softmax cùng số thực khi đổi nhiệt độ. Chỉ rõ phần chồng lấn trong ví dụ chia đoạn. Dữ liệu truy hồi, số liệu benchmark, phần tra cứu Folio Split và nội dung Về dự án tiếp tục theo bản Premium.
- **Chuyển động.** Giữ thời lượng bước và tốc độ để dễ so sánh. Tách phép đọc hình học SVG khỏi bố cục đang vẽ, chỉ ghi thanh tua khi thumb đổi và đo vị trí hàng khi đổi phương pháp. Trong mẫu chẩn đoán 6,5 giây ở 1,5×, tổng thời gian đọc hình học đi từ 260.9 xuống 83.3 ms và số lượt ghi thanh tua từ 1300 xuống 348. Đây là chi phí thao tác đã đo trên Chrome, dùng riêng với số đo frame.
- **Điều tra frame dài.** Log Premium ghi hai khoảng trên 33 ms, đỉnh 75 ms. Phép chạy lại có frame dài ở bước token hóa. Các hàng được đo tại ranh giới bước và khi xếp lại. Long Animation Frames ghi một số khoảng dài với danh sách script trống, nên chưa đủ bằng chứng nối các đột biến lịch sử với mã JavaScript cụ thể. Hồ sơ giữ các bảng frame thô của trước, bản thử và bản cuối.
- **Ngoài môi trường kiểm.** Chưa có quan sát máy chiếu thật, người dùng tại phòng, screen reader, hay số đo trên thiết bị khác.

Hồ sơ D-48 trước kiểm toán độc lập nằm tại `outputs/final-presentation-20261210/UniSearch-SimCSE-Final-Presentation-Review.zip`. Xem [kiểm toán phát hành](final-independent-release-audit.md) để lấy HTML đã xuất sau sửa lỗi và bằng chứng hồi quy hiện hành.
