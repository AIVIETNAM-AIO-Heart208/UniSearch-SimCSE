# Tài liệu đồ án

- [Checklist triển khai chính thức trước deadline](UniSearch-SimCSE-Implementation-Checklist-Final.md)
- [Phân công Huy – Minh theo yêu cầu Lab 03](PLAN.md)
- [Tổng quan ứng dụng](application/README.md) và [thiết kế chi tiết](application/PROJECT.md)
- [Lịch sử rà soát workspace và phép kiểm](reviews/workspace.md)

## Báo cáo và video

- **Báo cáo** viết theo [IEEE Conference Template trên Overleaf](https://www.overleaf.com/latex/templates/ieee-conference-template/grfzhhncsfqn) và build trên máy bằng pdfLaTeX. Trình bày Abstract, Introduction, Related Work, Proposed Model/Method, Experimental Setup, Results and Discussion/Application, Conclusion và References. Nguồn, lệnh build và người viết từng mục: [report/](report/README.md).
- **Minh quay video chính thức** theo [kịch bản quay bản phát hành](#kịch-bản-quay-bản-phát-hành). Bộ PowerPoint 13 trang, PDF xem trước và ảnh gốc trong thư mục Drive bàn giao ngày 26/11 vẫn dùng cho phần phương pháp và thực nghiệm. Dùng ghi chú kịch bản và các cảnh quay ứng dụng trực tiếp để thay phần minh họa giao diện cũ.
- **Hồ sơ chờ video và gói nộp cuối.** `outputs/submission/Ho-so-cho-video.zip` giữ hồ sơ quay đã ghim theo `source/BASE_COMMIT.txt`. Gói nộp cuối mang tên `outputs/submission/[Group14].zip`, kèm `Bao-cao.pdf`, `README.md`, `SHA256SUMS.txt`, thư mục `source/` (có sẵn bản chép hiệu đính QĐ 3087 và `corpus.jsonl`), và video minh họa dưới dạng `Demo.mp4` (`--video`) hoặc tệp liên kết `Demo-video-link.txt` (`--video-url`, dùng khi nộp qua [liên kết Google Drive của video Lab 03](https://drive.google.com/file/d/1Fh-TkFURXXgWWJ4wFQjMnbCG-aP4X5t0/view?usp=drive_link)). Phụ đề WebVTT là tùy chọn và chỉ đi cùng `Demo.mp4`. [Quyết định bàn giao dữ liệu](../data/d2/README.md#file)
- **Báo cáo và hồ sơ bàn giao.** Nếu quay từ bản Git, đối chiếu `git rev-parse HEAD` với `source/BASE_COMMIT.txt` trong hồ sơ. `Bao-cao.pdf` trong hồ sơ được dựng từ `docs/report/build/main.pdf` của commit ghi trong hồ sơ. Lệnh `build --video` đọc mã và PDF từ thư mục đang làm việc, vì vậy dùng đúng phiên bản đã quay. [Phần Application](report/sections/application.tex)
- **Chạy từ ZIP.** Sau khi giải nén, vào `source/`, cài môi trường demo, tải checkpoint đúng phiên bản rồi mở app với corpus đi kèm. Muốn dựng lại corpus từ hai nguồn để đối chiếu, dùng một thư mục mới như `data/processed/rebuilt`. [Cài đặt và chạy demo](../apps/README.md#chạy-cục-bộ) · [Lệnh dựng corpus](../experiments/external_dataset/README.md#lệnh-chuẩn-bị-hcmus-và-đánh-giá-d2)
- **Đóng gói.** Khi tạo lại hoặc hoàn tất gói nộp, chạy `prepare` hoặc `build` từ thư mục làm việc có đúng mã nguồn, corpus và PDF muốn bàn giao. Với bản MP4 cục bộ (`--video`), cài `pymediainfo==7.0.1` để `build` và `verify` kiểm luồng hình, luồng tiếng và thời lượng hợp lệ trên 0 đến 30 phút (ở container và từng luồng). Với bản nộp qua liên kết công khai (`--video-url`), `build` ghi `Demo-video-link.txt` và `verify` kiểm định dạng `https://` cùng toàn bộ SHA-256 trong gói. [Quy cách nộp và phân công](PLAN.md#phase-4--hoàn-thiện-và-nộp-bài) · [Thư viện đọc thông tin video](https://pymediainfo.readthedocs.io/en/stable/pymediainfo.html)

```powershell
python -X utf8 tools/package_submission.py prepare
python -X utf8 tools/package_submission.py verify --prepared "outputs/submission/Ho-so-cho-video.zip"
python -X utf8 tools/package_submission.py build --video-url "https://drive.google.com/file/d/1Fh-TkFURXXgWWJ4wFQjMnbCG-aP4X5t0/view?usp=drive_link"
# Hoặc nếu đóng gói trực tiếp file MP4 cục bộ (cần pymediainfo==7.0.1):
python -X utf8 tools/package_submission.py build --video "duong-dan/Video-cua-Minh.mp4"
python -X utf8 tools/package_submission.py verify "outputs/submission/[Group14].zip"
```

### Kịch bản quay bản phát hành

Buổi vấn đáp dùng bản cục bộ với Pipeline Studio hoặc HTML ngoại tuyến theo [mạch trình diễn học thuật](../apps/README.md#trình-diễn-học-thuật). Dùng đường dẫn HTML ghi trong [kiểm toán phát hành cho vấn đáp](reviews/final-independent-release-audit.md). Video nộp theo mốc ghi trong hồ sơ chờ video.

Kịch bản này dùng hồ sơ chờ video của bản hoàn thiện Guarded A2. Lấy SHA cần quay từ `source/BASE_COMMIT.txt` trong hồ sơ. [Bằng chứng trước và sau](../experiments/application/results/retrieval-display.md#kiểm-chứng-tính-đúng-và-đầy-đủ-của-guarded-a2-10122026)

[Audit ngữ nghĩa K24](../experiments/application/results/semantic-display-audit.md) ghi kết quả kiểm lại, gồm khối căn cứ luồng xử lý hồ sơ. Các thao tác quay bên dưới dùng bản Guarded A2 trong hồ sơ đã bàn giao.

1. Giải nén `Ho-so-cho-video.zip`, vào thư mục `source/` và ghi lại SHA trong `BASE_COMMIT.txt`. Cài môi trường và gói cục bộ theo [lệnh chạy demo](../apps/README.md#chạy-cục-bộ). Dùng checkpoint và corpus đã ghim, nạp [D1](../apps/README.md#tra-cứu-virhe4qa) và lập chỉ mục PDF/TXT QĐ 1175 trước khi ghi hình. Thử một lượt ở mỗi tab để làm ấm chỉ mục CPU.
2. **HCMUS.** Mở ứng dụng ở desktop từ 1080 px để thấy danh sách bên trái và vùng đọc bên phải của Folio Split v3. Nhập đúng câu gõ nhầm `Điều kiện xét công nhận tốt bằng tốt nghiệp`. Chọn K24 để xem Quy chế 2021, Điều 17 Khoản 3, rồi đổi sang K26 trở đi và gửi lại để xem Quy chế 2026, Điều 19 Khoản 1 với sáu điểm a–f. Mở **Vì sao có kết quả này?** và **Xem đoạn truy xuất ban đầu**. Giải thích điểm Hybrid `0,802` ở lượt K26 là điểm cấp Điều, còn **Cosine gốc / ưu tiên** so hai đoạn. Chỉ nguồn QĐ 3087, ghi chú bản ChatGPT chép từ scan đã hiệu đính và Khoản 5 gốc. Mở mục lục Khoản để minh họa chuyển đoạn tại chỗ. Giữ cảnh đối chiếu Hybrid với tab **Từ khóa (BM25)** từ slide thực nghiệm.
3. **UIT (ViRHE4QA).** Gửi `Điều kiện xét công nhận tốt nghiệp là gì` ở cả hai hệ. **Chính quy** mở Điều 33 Khoản 1 và dẫn trang PDF 25–26 của đoạn nguồn. **Từ xa** mở Điều 19 Khoản 1 với ba điều kiện ghi trong dòng 1273 ViRHE4QA. Chỉ đoạn tiêu đề gốc và trạng thái chưa đối chiếu được đúng trang PDF của hệ Từ xa. Nếu minh họa câu hỏi về người ký quyết định, gửi câu đó riêng để đọc Khoản 2.
4. **Tài liệu của tôi.** Chọn PDF QĐ 1175, gửi lại câu gõ nhầm và mở Điều 17 Khoản 3, trang PDF 14. Mở nguồn PDF và **Vì sao mở đoạn này?** để xem đoạn gốc. Đổi sang TXT QĐ 1175 và gửi lại để cho thấy vị trí theo dòng. Thử một câu ngoài phạm vi, chẳng hạn `Nhà trường có cho mang thú cưng vào thư viện vào các ngày nghỉ không?`, và chỉ dòng nhắc độ khớp thấp. Gọi đây là cảnh báo tham khảo của thư viện.
5. Nêu rõ Guarded A2 chọn đoạn trong cùng Điều sau xếp hạng và giữ nguyên benchmark. Khi nói về K24, gọi kết quả là trích đoạn từ Quy chế 2021. Các câu về cảnh báo, buộc thôi học hoặc bảo lưu cần đối chiếu hướng dẫn chuyển tiếp của Trường. CV 1856 là nguồn tham chiếu ngoài chỉ mục. Giữ phần giới hạn đã ghi trong báo cáo, gồm các trường hợp truy hồi nhầm Điều và câu ngoài phạm vi vẫn có thể qua ngưỡng. Xuất MP4 đủ hình và tiếng, tối đa 30 phút. Xem lại toàn bộ bản xuất và bàn giao MP4 kèm SHA đã quay cho Huy.
