# HƯỚNG DẪN CÀI ĐẶT VÀ SỬ DỤNG PHẦN MỀM ENGLISH TEACHING CENTER
**Phiên bản: 1.0.0 (Windows 64-bit)**  
**Bản quyền © 2026 - English Teaching Center**

---

## 1. GIỚI THIỆU PHẦN MỀM
**English Teaching Center** là giải pháp phần mềm chuyên nghiệp, trọn gói dành riêng cho giáo viên và trung tâm dạy Tiếng Anh từ khối lớp 6 đến khối lớp 12. Phần mềm tích hợp đầy đủ 11 phân hệ nghiệp vụ hoàn chỉnh, hoạt động độc lập **100% Offline**, không phụ thuộc internet và không đòi hỏi máy tính cài đặt Python hay bất kỳ công cụ lập trình nào.

### 🌟 11 Phân hệ Chức năng Tích hợp:
1. **Tổng quan (Dashboard)**: Thống kê nhanh toàn bộ học sinh, lớp học, giáo án, câu hỏi, đề thi và các phím tắt truy cập nhanh.
2. **Quản lý Học sinh (Students)**: Hồ sơ chi tiết (Mã HS, Họ tên, Ngày sinh, Trường, Khối 6-12, Phụ huynh, SĐT, Địa chỉ, Trạng thái), Tìm kiếm, Bộ lọc, Nhập & Xuất Excel danh sách.
3. **Quản lý Lớp học (Classes)**: Lập thời khóa biểu, lịch học, chuyển lớp bảo toàn lịch sử học tập, Điểm danh chuyên cần theo buổi (Có mặt, Đi muộn, Nghỉ phép, Nghỉ không phép).
4. **Quản lý Giáo án (Lessons)**: Soạn bài trực quan theo khối 6-12, bộ sách, Unit, Lesson; mục tiêu, từ vựng, ngữ pháp, bài tập; đính kèm hình ảnh/âm thanh; xuất giáo án sang Word (.docx) và PDF.
5. **Kho Học liệu (Materials)**: Kho từ vựng có phiên âm IPA & audio phát âm offline; Kho ngữ pháp; Kho bài đọc hiểu; Kho bài nghe MP3 kèm Transcript; Kho tài liệu số (PDF, Word, Ảnh); Kiểm tra toàn vẹn tệp tin.
6. **Tạo Bài tập (Exercises)**: Công cụ trực quan tạo 10 dạng bài tập phổ biến (Trắc nghiệm, Điền từ, Nối câu, Sắp xếp từ, Chia động từ, Tìm lỗi sai, Đọc hiểu, Nghe hiểu, Viết lại câu, Luận); Chế độ trình chiếu giải thích đáp án trên lớp.
7. **Ngân hàng Câu hỏi (Question Bank)**: Kho câu hỏi dùng chung định danh mã, phân loại theo lớp, bộ sách, Unit, kỹ năng, dạng bài và 5 mức độ nhận thức; Nhập hàng loạt câu hỏi từ Excel theo mẫu có sẵn; Xem trước và liên kết đề thi.
8. **Tạo Đề Kiểm tra (Exams)**: Tạo đề 15 phút, 45 phút, Giữa kỳ, Cuối kỳ; Tự động phân bổ theo Ma trận đề; Tạo nhiều mã đề con (trộn câu hỏi, xáo phương án mà vẫn bảo toàn 100% đáp án đúng); Chấm tự động trắc nghiệm & chấm thủ công tự luận; Xuất đề thi, đáp án và Rubric sang Word/PDF.
9. **Chế độ Giảng dạy & Trình chiếu (Presentation)**: Toàn màn hình hỗ trợ máy chiếu / màn hình phụ; Chữ to rõ ràng; Điều khiển chuyển câu hỏi, ẩn/hiện đáp án, phát âm thanh offline, đồng hồ đếm ngược; Mini-game ôn tập từ vựng & trắc nghiệm lớp học.
10. **Báo cáo & Phân tích Kết quả (Reports)**: Phổ điểm từng bài thi; Thống kê chuyên cần; Biểu đồ tiến bộ theo thời gian; Phân tích 5 kỹ năng (Từ vựng, Ngữ pháp, Đọc, Nghe, Viết); Tự động phát hiện điểm yếu kiến thức hay làm sai; Xuất bảng điểm Excel và Học bạ điện tử PDF.
11. **Cài đặt & Quản lý Dữ liệu (Settings)**: Sao lưu toàn diện (Cơ sở dữ liệu SQLite + Tệp media âm thanh/ảnh/tài liệu đính kèm); Lịch tự động sao lưu; Khôi phục dữ liệu an toàn với cơ chế Snapshot dự phòng tự động; Hướng dẫn chuyển dữ liệu sang máy tính khác; Kiểm tra tính toàn vẹn cấu trúc SQLite.

---

## 2. YÊU CẦU HỆ THỐNG
- **Hệ điều hành**: Windows 10 hoặc Windows 11 (64-bit).
- **RAM**: Tối thiểu 2 GB (khuyến nghị 4 GB trở lên).
- **Ổ đĩa trống**: Tối thiểu 500 MB cho phần mềm và dữ liệu học liệu.
- **Phụ thuộc**: **KHÔNG CẦN CÀI PYTHON**. Tất cả thư viện Qt (PySide6), cơ sở dữ liệu SQLite, bộ chuyển đổi tài liệu Word/Excel đã được tích hợp sẵn bên trong gói phần mềm.

---

## 3. VỊ TRÍ TỆP THỰC THI VÀ GÓI CÀI ĐẶT
1. **Thư mục ứng dụng đã đóng gói**:
   `D:\EnglishTeachingApp\dist\EnglishTeachingCenter\`
2. **Tệp thực thi chính**:
   `D:\EnglishTeachingApp\dist\EnglishTeachingCenter\EnglishTeachingCenter.exe`
3. **Tệp nén phát hành Portable (Đóng gói phân phối)**:
   `D:\EnglishTeachingApp\dist\EnglishTeachingCenter-v1.0.0-Windows-x64.zip`

---

## 4. HƯỚNG DẪN CÀI ĐẶT & KHỞI CHẠY
1. **Tải về hoặc sao chép thư mục** `EnglishTeachingCenter` hoặc giải nén tệp `EnglishTeachingCenter-v1.0.0-Windows-x64.zip` vào bất kỳ vị trí nào trên máy tính (ví dụ: `C:\EnglishTeachingCenter` hoặc `D:\PhanMemDayHoc`).
2. **Tạo biểu tượng ngoài màn hình Desktop (Tùy chọn)**:
   - Nhấn đúp chuột vào tệp `Tao_Phim_Tat_Desktop.bat`.
   - Hệ thống sẽ tự động tạo biểu tượng **"English Teaching Center"** trên màn hình chính với logo chuẩn của trung tâm.
3. **Khởi chạy ứng dụng**:
   - Nhấn đúp chuột vào biểu tượng trên Desktop hoặc tệp `EnglishTeachingCenter.exe`.
   - Lần đầu khởi động, ứng dụng sẽ tự động khởi tạo cơ sở dữ liệu và tải sẵn các tài liệu mẫu.

---

## 5. CƠ CHẾ LƯU TRỮ VÀ BẢO VỆ DỮ LIỆU NGƯỜI DÙNG

### 🔒 Vị trí lưu trữ dữ liệu an toàn:
Tuân thủ nghiêm ngặt chuẩn hệ điều hành Windows, toàn bộ cơ sở dữ liệu, các tệp âm thanh nghe, tài liệu giáo án và bản sao lưu của giáo viên được lưu trữ độc lập tại thư mục người dùng:
`%APPDATA%\EnglishTeachingCenter`  
*(Đường dẫn thực tế: `C:\Users\<Tên_Người_Dùng>\AppData\Roaming\EnglishTeachingCenter`)*

**Lợi ích vượt trội**:
- **Không bao giờ bị mất dữ liệu khi cập nhật/nâng cấp phần mềm**: Quý thầy cô có thể xóa hoặc giải nén phiên bản mới của phần mềm mà toàn bộ điểm số, danh sách học sinh, câu hỏi đề thi trong AppData vẫn được bảo toàn nguyên vẹn 100%.
- **Không yêu cầu quyền Quản trị viên (Admin)**: Không gặp lỗi bị Windows chặn ghi dữ liệu như khi lưu trong `Program Files`.

### 🛡️ Cơ chế Sao lưu & Khôi phục thông minh:
- **Tự động Snapshot dự phòng**: Khi giáo viên thực hiện thao tác *Khôi phục dữ liệu*, phần mềm sẽ tự động chụp một bản lưu dự phòng `PreRestore_Snapshot_*.zip` của dữ liệu hiện tại trước khi thay thế. Do đó, giáo viên không bao giờ lo lắng về việc vô tình chọn nhầm file sao lưu cũ.
- **Kiểm tra tính toàn vẹn (Integrity Check)**: Trước khi chấp nhận khôi phục, phần mềm kiểm tra cấu trúc ZIP và chạy kiểm thử SQLite để đảm bảo tệp tin hoàn toàn khỏe mạnh, không bị virus hay đứt đoạn.

---

## 6. HƯỚNG DẪN CHUYỂN DỮ LIỆU SANG MÁY TÍNH KHÁC
Khi giáo viên đổi máy tính mới hoặc muốn mang dữ liệu về máy ở nhà:
1. **Trên máy tính cũ**:
   - Mở phần mềm -> Chọn mục **Cài đặt** ở menu bên trái.
   - Tại tab **1. Sao lưu Dữ liệu**, tích chọn *Đính kèm toàn bộ hình ảnh, âm thanh nghe và tài liệu*.
   - Bấm **"Bắt đầu sao lưu ngay"**. Một file `.zip` sẽ được tạo trong thư mục sao lưu.
   - Sao chép file `.zip` này vào USB hoặc tải lên Google Drive / Zalo.
2. **Trên máy tính mới**:
   - Tải và mở phần mềm `EnglishTeachingCenter.exe` trên máy tính mới.
   - Vào mục **Cài đặt** -> Chuyển sang tab **2. Khôi phục Dữ liệu**.
   - Bấm nút **"Chọn tệp sao lưu..."** và chọn tệp `.zip` từ USB.
   - Bấm **"Kiểm tra & Phân tích tệp sao lưu"** -> Bấm **"Tiến hành khôi phục dữ liệu"**.
   - Sau vài giây, toàn bộ danh sách học sinh, lớp học, giáo án, ngân hàng câu hỏi và điểm số sẽ xuất hiện đầy đủ trên máy mới!
