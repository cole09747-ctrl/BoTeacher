# HƯỚNG DẪN CHUYỂN TOÀN BỘ DỮ LIỆU TỪ WINDOWS SANG MACBOOK
**Dự án: English Teaching Center**  
**Áp dụng: Chuyển dữ liệu từ Windows 10/11 sang MacBook Air M1 / macOS Apple Silicon**

---

## 1. NGUYÊN TẮC BẢO VỆ DỮ LIỆU KHI CHUYỂN ĐỔI

Khi chuyển từ máy tính Windows sang MacBook:
1. **Toàn vẹn 100%**: Bao gồm cơ sở dữ liệu SQLite (`english_teaching.db`), toàn bộ tệp âm thanh nghe (`materials/audio`), hình ảnh (`materials/images`), tài liệu giáo án (`materials/docs`) và tệp đính kèm (`lesson_attachments`).
2. **Không ghi đè ngoài ý muốn**: Nếu máy Mac đã có dữ liệu trước đó, hệ thống sẽ tự động chụp một bản snapshot dự phòng an toàn trước khi khôi phục dữ liệu từ Windows.
3. **Tương thích chéo hệ điều hành**: Cơ sở dữ liệu SQLite và cấu trúc thư mục được thiết kế chuẩn POSIX, hoạt động liền mạch giữa Windows và macOS mà không cần chuyển đổi định dạng.

---

## 2. PHƯƠNG PHÁP 1: SỬ DỤNG TÍNH NĂNG SAO LƯU & KHÔI PHỤC (KHUYẾN NGHỊ)

Đây là cách dễ dàng, nhanh chóng và an toàn nhất, được thực hiện trực tiếp trên giao diện phần mềm.

### Bước 1: Tạo bản sao lưu trên máy tính Windows
1. Mở phần mềm **English Teaching Center** trên máy tính Windows.
2. Tại thanh menu bên trái, nhấp vào mục **Cài đặt**.
3. Tại tab **1. Sao lưu Dữ liệu**:
   - Tích chọn ô: **"Đính kèm toàn bộ tài liệu số, tệp âm thanh nghe & hình ảnh"**.
   - (Tùy chọn) Nhập ghi chú: `Chuyển dữ liệu sang MacBook Air M1`.
   - Nhấn nút **"Bắt đầu sao lưu ngay"**.
4. Sau khi hoàn tất, phần mềm sẽ hiển thị đường dẫn tệp sao lưu dạng:  
   `ETC_Backup_YYYYMMDD_HHMMSS.zip`
5. Nhấp nút **"📂 Mở thư mục chứa sao lưu"** để lấy tệp `.zip` này.
6. Sao chép file `.zip` vào USB, thẻ nhớ hoặc gửi qua Zalo / Google Drive / AirDrop.

### Bước 2: Khôi phục dữ liệu trên MacBook
1. Khởi động phần mềm **English Teaching Center** trên MacBook.
2. Vào mục **Cài đặt** -> Chuyển sang tab **2. Khôi phục Dữ liệu**.
3. Bấm nút **"Chọn tệp sao lưu..."** và trỏ đến tệp `.zip` đã chuyển từ Windows sang.
4. Bấm **"Kiểm tra & Phân tích tệp sao lưu"**:
   - Hệ thống sẽ kiểm tra mã kiểm tra toàn vẹn CRC của file ZIP.
   - Kiểm tra tính hợp lệ của cơ sở dữ liệu SQLite bên trong.
   - Hiển thị chi tiết số lượng học sinh, lớp học, giáo án, câu hỏi và số file media.
5. Bấm nút **"Tiến hành khôi phục dữ liệu"**.
   - *Cơ chế an toàn*: Hệ thống sẽ tự động chụp snapshot dự phòng dữ liệu hiện tại trên Mac vào thư mục `backups/` trước khi tiến hành khôi phục.
6. Sau vài giây, thông báo thành công xuất hiện! Toàn bộ học sinh, lớp học, giáo án, ngân hàng câu hỏi, đề thi và file âm thanh từ máy Windows đã sẵn sàng 100% trên MacBook của bạn.

---

## 3. PHƯƠNG PHÁP 2: SAO CHÉP THỦ CÔNG QUA THƯ MỤC HỆ THỐNG

Nếu bạn muốn sao chép trực tiếp file dữ liệu giữa 2 máy tính mà không thông qua giao diện:

### Vị trí thư mục nguồn trên Windows:
```text
%APPDATA%\EnglishTeachingCenter
(Đường dẫn thực tế: C:\Users\<Tên_User>\AppData\Roaming\EnglishTeachingCenter)
```
*Cách mở trên Windows*: Nhấn tổ hợp phím `Windows + R` -> Gõ `%appdata%\EnglishTeachingCenter` -> Nhấn `Enter`.

### Vị trí thư mục đích trên macOS:
```text
~/Library/Application Support/EnglishTeachingCenter
(Đường dẫn thực tế: /Users/<Tên_User>/Library/Application Support/EnglishTeachingCenter)
```
*Cách mở trên macOS*:
1. Mở **Finder** trên Mac.
2. Trên thanh menu trên cùng, chọn **Go (Đi tới)** -> Chọn **Go to Folder (Đi tới Thư mục...)** (hoặc bấm tổ hợp phím `Shift + Command + G`).
3. Dán dòng sau vào ô tìm kiếm:
   `~/Library/Application Support/`
4. Tìm hoặc tạo mới thư mục có tên `EnglishTeachingCenter`.

### Các bước sao chép:
1. Đảm bảo đã đóng phần mềm trên cả 2 máy tính trước khi copy.
2. Sao chép các tệp và thư mục sau từ Windows sang thư mục `EnglishTeachingCenter` trên Mac:
   - `english_teaching.db` (Tệp cơ sở dữ liệu)
   - Thư mục `materials/` (Kho học liệu: audio, docs, images)
   - Thư mục `lesson_attachments/` (Tệp đính kèm giáo án)
   - Thư mục `backups/` (Các bản sao lưu lịch sử)
3. Mở phần mềm trên MacBook: Toàn bộ dữ liệu sẽ được nhận diện ngay lập tức mà không cần bất kỳ bước cấu hình nào khác.

---

## 4. BẢO TOÀN DỮ LIỆU KHI CẬP NHẬT PHIÊN BẢN ỨNG DỤNG TRÊN MAC

- Thư mục `~/Library/Application Support/EnglishTeachingCenter` nằm độc lập hoàn toàn với file ứng dụng `/Applications/EnglishTeachingCenter.app`.
- Khi bạn cập nhật phiên bản mới của phần mềm (ví dụ từ v1.0.0 lên v1.1.0):
  - Bạn chỉ cần kéo file `.app` mới vào thư mục `Applications` và chọn ghi đè ứng dụng cũ.
  - **Dữ liệu điểm số, học sinh, câu hỏi và học liệu trong thư mục `Application Support` KHÔNG BAO GIỜ BỊ ẢNH HƯỞNG**.
- Trước mỗi lần ứng dụng khởi động và cập nhật cấu trúc database mới, phần mềm sẽ tự động kiểm tra và chụp bản snapshot lưu trữ dự phòng `PreUpgrade_Snapshot_*.zip` trong thư mục `backups/` để đảm bảo an toàn tuyệt đối.
