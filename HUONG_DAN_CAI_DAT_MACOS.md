# HƯỚNG DẪN CÀI ĐẶT VÀ SỬ DỤNG TRÊN MACBOOK APPLE SILICON (M1/M2/M3)
**Phần mềm: English Teaching Center**  
**Phiên bản: 1.0.0 (macOS Apple Silicon ARM64)**  
**Bản quyền © 2026 - English Teaching Center**

---

## 1. TỔNG QUAN VỀ PHIÊN BẢN MACOS APPLE SILICON

Phiên bản này được biên dịch và tối ưu hóa chuyên biệt dành riêng cho dòng vi xử lý **Apple Silicon kiến trúc ARM64** (MacBook Air M1, MacBook Pro M1/M2/M3, Mac mini, Mac Studio, iMac M-series):
- Chạy trực tiếp native ARM64, tốc độ mở và xử lý cực nhanh, tiết kiệm pin tối đa.
- Không cần dịch mã qua lớp giả lập Rosetta 2.
- **Hoạt động 100% Offline**: Không đòi hỏi máy Mac phải kết nối mạng hay cài đặt thêm Python.
- Tích hợp phát âm tiếng Anh chuẩn bản ngữ qua tiện ích native của Apple (`/usr/bin/say`).

---

## 2. HƯỚNG DẪN CÀI ĐẶT TỪ FILE DMG

1. **Tải về tệp cài đặt**:
   `EnglishTeachingCenter-v1.0.0-macOS-AppleSilicon.dmg`
2. **Mở bộ cài đặt**:
   Nhấp đúp chuột vào file `.dmg`. Một cửa sổ cài đặt sẽ mở ra.
3. **Kéo và thả**:
   Kéo biểu tượng **EnglishTeachingCenter.app** vào thư mục **Applications (Ứng dụng)** hiển thị ngay bên cạnh.
4. Quá trình sao chép hoàn tất sau vài giây. Sau đó, bạn có thể ngắt kết nối (Eject) đĩa ảo DMG.

---

## 3. LƯU Ý VỀ BẢO MẬT APPLE GATEKEEPER KHI MỞ LẦN ĐẦU

### ⚠️ Thông tin minh bạch về cơ chế Ký số (Code Signing):
- Ứng dụng đã được ký số cục bộ theo chuẩn **Ad-hoc Code Signing** (`codesign`) để đáp ứng quy định bắt buộc của nhân macOS Apple Silicon khi chạy mã nhị phân ARM64.
- Ứng dụng **chưa mua chứng chỉ thương mại Apple Developer Program trả phí (99 USD/năm)** và chưa thực hiện công đoạn công chứng đám mây (Notarization) từ máy chủ Apple.
- Do đó, trong lần đầu tiên mở ứng dụng, tính năng bảo mật **macOS Gatekeeper** sẽ hiển thị cảnh báo:  
  *“EnglishTeachingCenter không thể mở được vì Apple không thể kiểm tra phần mềm độc hại”* hoặc *“Ứng dụng từ nhà phát triển không xác định”*.

### 🛡️ Cách mở ứng dụng an toàn và nhanh chóng:

#### Cách 1: Mở qua Menu chuột phải (Khuyến nghị - Chỉ làm 1 lần duy nhất)
1. Mở **Finder** -> Nhấn vào mục **Applications (Ứng dụng)**.
2. Tìm ứng dụng **EnglishTeachingCenter**.
3. **Nhấp chuột phải** (hoặc giữ phím `Control` và bấm chuột) vào ứng dụng -> Chọn **Open (Mở)**.
4. Một hộp thoại xuất hiện, bạn chọn nút **Open (Mở)**.
5. Kể từ lần thứ hai trở đi, bạn có thể nhấp đúp chuột mở trực tiếp hoặc mở từ Launchpad/Dock bình thường!

#### Cách 2: Xác nhận trong Cài đặt hệ thống (System Settings)
1. Nếu nhấp đúp mà bị chặn, vào **System Settings (Cài đặt hệ thống)** -> Chọn **Privacy & Security (Quyền riêng tư & Bảo mật)**.
2. Cuộn xuống phần *Security (Bảo mật)*. Bạn sẽ thấy dòng chữ:  
   *“EnglishTeachingCenter was blocked from use because it is not from an identified developer”*.
3. Bấm nút **Open Anyway (Vẫn mở)** và nhập mật khẩu máy Mac để mở.

#### Cách 3: Mở nhanh qua Terminal (Dành cho giáo viên quen dùng lệnh)
Mở ứng dụng **Terminal** trên Mac và dán dòng lệnh sau rồi nhấn Enter:
```bash
xattr -cr /Applications/EnglishTeachingCenter.app
```
*(Lệnh này gỡ bỏ thuộc tính cách ly quarantine do trình duyệt gán vào khi tải file từ Internet. Ứng dụng sẽ mở ngay lập tức).*

---

## 4. VỊ TRÍ LƯU TRỮ VÀ BẢO VỆ DỮ LIỆU TRÊN MACOS

Tuân thủ nghiêm ngặt chuẩn kiến trúc của Apple macOS (Human Interface Guidelines), ứng dụng **tuyệt đối không lưu dữ liệu bên trong file `.app`** (vốn nằm trong thư mục chỉ đọc `/Applications`).

Toàn bộ dữ liệu của giáo viên được lưu trữ độc lập tại:
```
~/Library/Application Support/EnglishTeachingCenter
```

### Cấu trúc thư mục dữ liệu trên Mac:
- `english_teaching.db`: Cơ sở dữ liệu SQLite chứa toàn bộ học sinh, lớp học, giáo án, ngân hàng câu hỏi, đề thi và điểm số.
- `materials/`: Thư mục chứa các tệp âm thanh nghe MP3/WAV, bài tập đọc, ngữ pháp, tài liệu PDF/Word.
- `lesson_attachments/`: Tệp đa phương tiện đính kèm các tiết giảng dạy.
- `backups/`: Thư mục lưu trữ các bản sao lưu ZIP tự động và thủ công.
- `exports/`: Bảng điểm Excel, đề thi Word, học bạ PDF xuất ra.

### 🌟 Lợi ích khi nâng cấp phiên bản phần mềm:
Khi có bản cập nhật mới, giáo viên chỉ cần kéo file `EnglishTeachingCenter.app` mới vào `/Applications` để thay thế. **Toàn bộ học sinh, điểm số và bài giảng trong thư mục `Application Support` được bảo toàn nguyên vẹn 100%, không bị ảnh hưởng.**

---

## 5. PHÍM TẮT ĐIỀU KHIỂN KHI GIẢNG DẠY TRÊN MACBOOK

Trong phân hệ **Chế độ Giảng dạy & Trình chiếu (Presentation)**:
- **Tiến câu/slide**: Phím `Space` (Cách), `Mũi tên phải` hoặc `Enter`.
- **Lùi slide**: `Mũi tên trái` hoặc `Delete / Backspace`.
- **Ẩn/Hiện đáp án**: Phím `A`.
- **Phát âm từ vựng tiếng Anh**: Phím `P` hoặc `S` (Sử dụng giọng phát âm native offline của Apple).
- **Bật/Tắt đồng hồ đếm ngược**: Phím `T`.
- **Bật/Thoát toàn màn hình máy chiếu**: Phím `F` hoặc `F11`.
