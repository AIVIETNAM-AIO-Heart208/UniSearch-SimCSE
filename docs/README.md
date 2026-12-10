# Tài liệu đồ án

- [Checklist triển khai chính thức trước deadline](UniSearch-SimCSE-Implementation-Checklist-Final.md)
- [Phân công Huy – Minh theo yêu cầu Lab 03](PLAN.md)
- [Tổng quan ứng dụng](application/README.md) và [thiết kế chi tiết](application/PROJECT.md)
- [Lịch sử rà soát workspace và phép kiểm](reviews/workspace.md)

## Báo cáo và video

- **Báo cáo** viết theo [IEEE Conference Template trên Overleaf](https://www.overleaf.com/latex/templates/ieee-conference-template/grfzhhncsfqn) và build trên máy bằng pdfLaTeX. Trình bày Abstract, Introduction, Related Work, Proposed Model/Method, Experimental Setup, Results and Discussion/Application, Conclusion và References. Nguồn, lệnh build và người viết từng mục: [report/](report/README.md).
- **Minh quay video chính thức** trên cấu hình demo đã đánh giá. Trước khi quay, cập nhật nhánh `main` từ GitHub để nhận các sửa đổi đã rà soát ngày 01/12; corpus và checkpoint cục bộ tiếp tục dùng theo hướng dẫn chạy app. Link Google Drive trong tin nhắn bàn giao mở bộ PowerPoint 13 trang có ghi chú thuyết trình, PDF cùng nội dung và ZIP giữ sáu slide gốc cùng 67 khung hình thao tác. Bản lưu trên máy dựng nằm ở `outputs/video-minh/`. Phần demo có câu chuyển trường để so Hybrid với BM25, công thức và bảng điểm, phạm vi theo khóa, một cảnh báo và một câu ngoài phạm vi lọt cảnh báo. [Cấu hình demo](../apps/README.md#chạy-cục-bộ)
- **Hồ sơ chờ video** ở `outputs/submission/Ho-so-cho-video.zip` gồm PDF báo cáo, mã nguồn, hướng dẫn, corpus và bảng SHA-256. `source/BASE_COMMIT.txt` ghi commit nền. Gói cuối mang tên `[Group14].zip` sau khi thêm bản ghi của Minh. Phụ đề WebVTT là tùy chọn và phải khớp bản ghi được chọn. [Quyết định bàn giao dữ liệu](../data/d2/README.md#file)
- **Báo cáo trên nhánh thư viện** có thêm phần tra cứu PDF/TXT. PDF dựng từ nhánh này nằm trong `docs/report/build/main.pdf`. Hồ sơ chờ video hiện hành vẫn chứa phiên bản `5958a3a`. Lệnh `build --video` đọc mã và báo cáo từ thư mục đang làm việc, vì vậy hãy chạy trên phiên bản đã chọn cho video. [Phần Application](report/sections/application.tex)
- **Chạy từ ZIP.** Sau khi giải nén, vào `source/`, cài môi trường demo, tải checkpoint đúng phiên bản rồi mở app với corpus đi kèm. Muốn dựng lại corpus từ hai nguồn để đối chiếu, dùng một thư mục mới như `data/processed/rebuilt`. [Cài đặt và chạy demo](../apps/README.md#chạy-cục-bộ) · [Lệnh dựng corpus](../experiments/external_dataset/README.md#lệnh-chuẩn-bị-hcmus-và-đánh-giá-d2)
- **Đóng gói.** Hai lệnh đầu tạo và kiểm hồ sơ chờ video. Khi có bản ghi của Minh, cài `pymediainfo==7.0.1` vào Python chạy hai lệnh cuối. Lệnh `build` kiểm bản MP4 trong ZIP trước khi thay gói đích. Lệnh `verify` đối chiếu từng SHA-256, kiểm luồng hình trong MP4 và thời lượng trên 0 đến 30 phút. Minh xem và nghe lại nội dung trước khi bàn giao. Phụ đề WebVTT có thể thêm bằng `--captions`. [Quy cách nộp và phân công](PLAN.md#phase-4--hoàn-thiện-và-nộp-bài) · [Thư viện đọc thông tin video](https://pymediainfo.readthedocs.io/en/stable/pymediainfo.html)

```powershell
python -X utf8 tools/package_submission.py prepare
python -X utf8 tools/package_submission.py verify --prepared "outputs/submission/Ho-so-cho-video.zip"
python -m pip install pymediainfo==7.0.1
python -X utf8 tools/package_submission.py build --video "duong-dan/Video-cua-Minh.mp4"
python -X utf8 tools/package_submission.py verify "outputs/submission/[Group14].zip"
```
