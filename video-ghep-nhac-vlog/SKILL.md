---
name: video-ghep-nhac-vlog
description: Ghép các clip đời sống, du lịch, ăn uống, một ngày làm việc (không cần lời nói) thành video TikTok/Reels dọc cắt khớp nhịp nhạc, đăng được ngay — tự chọn cảnh đẹp, mỗi cảnh đổi đúng phách nhạc, chữ dẫn chuyện ngắn. Dùng khi người dùng có nhiều clip quay cảnh và muốn "ghép thành video", "làm vlog", "video theo nhạc".
metadata:
  author: Mai Xuân Đạt — Agent Boss
  version: "1.4.0"
---

# Video ghép nhạc / vlog

**Hợp với:** clip cảnh đời sống, du lịch, đồ ăn, không gian quán, hậu trường, "một ngày của tôi".
**Không hợp với:** video có người nói quan trọng (dùng `video-phu-de-to`).

## Công thức (10–30 giây)

1. **Nhạc là bắt buộc:** cần file nhạc người dùng có quyền dùng (hồ sơ thương hiệu hoặc hỏi). Nhạc có nhịp rõ thì cắt khớp đẹp hơn. Không có nhạc → báo người dùng, gợi ý họ lấy nhạc từ thư viện miễn phí bản quyền hoặc thêm nhạc trong app TikTok sau khi đăng (khi đó dựng không nhạc, cảnh dài 1,5–2 giây đều nhau).
2. **Chọn cảnh:** 8–15 đoạn, mỗi đoạn lấy phần đẹp nhất dài ~3 giây (skill tự cắt cho khớp phách, cảnh từ 0,8 đến 2,6 giây). Cảnh đẹp/ấn tượng nhất lên đầu; xen cảnh rộng – cận; cảnh cuối là cảnh "kết" (hoàng hôn, nụ cười, món ăn hoàn chỉnh).
3. **Chữ:** `mo_dau` 0–2,5 giây là tiêu đề ngắn ("1 NGÀY Ở ĐÀ LẠT", "QUÁN NHỎ GIỮA PHỐ"). `dan_chuyen` cho 2–4 câu dẫn chuyện nhỏ, mỗi câu 2–3 giây, chữ thường cảm xúc. Ít chữ thôi, để hình nói.
4. **Tiếng gốc:** tắt. Thẻ kết: tắt (vlog kết bằng cảnh đẹp hơn thẻ).

## Kiểu chữ có trong skill này

| kieu | Dùng cho | Vị trí |
|---|---|---|
| `mo_dau` | Tiêu đề | Giữa khung, chữ to |
| `dan_chuyen` | Câu dẫn chuyện | Dưới, chữ nhỏ |


## Tự động theo preset
- Mỗi cảnh mở đầu bằng cú phóng nhẹ, cắt đúng phách nhạc; `"mau_sac": "am"` trong preset = tông màu ấm nhẹ (bỏ dòng đó nếu muốn màu gốc).

## Quy trình chung (mọi kiểu video)

Lệnh chạy từ thư mục skill (gọi là `<SKILL>`). macOS gõ `python3`, **Windows gõ `py -3`** (không gõ `python` trần). Tệp con trong `<SKILL>/tham-khao/` chỉ mở khi cần.

### Bước 0. Kiểm tra (mỗi lần dùng): `python3 <SKILL>/scripts/kiem_tra.py`

- `thieu_bat_buoc` không rỗng → cho người dùng xem danh sách, hỏi **một câu** "Bạn đồng ý cài những thứ này không?", đồng ý mới chạy. Windows cài ffmpeg xong phải mở lại cửa sổ lệnh.
- Thư viện Python chỉ cài bằng `kiem_tra.py --cai <gói>` (tự tạo Python riêng ở `~/.agent-boss/python`, cần Python 3.10–3.13; thiếu thì nó in lệnh cài). Không dùng `pip install --user`.
- `thieu_tuy_chon` → chỉ cài khi cần: `faster-whisper` (phụ đề từ lời nói; lần đầu tải ~1,5 GB, im lặng vài phút là bình thường), `"opencv-python-headless<5"` (phụ đề né mặt), `edge-tts` (giọng AI), `--cai-font` (font đẹp, nên cài).
- `cap_nhat.co_ban_moi` true → hỏi **một câu** "Có bản mới {moi_nhat} của skill này. Cập nhật không?", đồng ý mới làm theo `cau_cap_nhat`. Không tự cập nhật. `skill_khac_chua_cai` có tên → nhắc một dòng cuối câu trả lời, một lần trong phiên.

### Bước 1. Hồ sơ thương hiệu (chỉ lần đầu)

Đọc `~/.agent-boss/thuong-hieu.json`. Chưa có thì hỏi gọn trong **một** tin: tên shop/kênh, câu kêu gọi cuối video, màu chủ đạo, màu nhấn, logo, nhạc nền họ có quyền dùng, **ngành hàng** (mỹ phẩm, thực phẩm chức năng, thực phẩm, giáo dục, y tế, khác), **tên riêng hay bị nghe sai** (tên shop, sản phẩm). Câu bỏ qua dùng mặc định. Khuôn tệp: `tham-khao/ke-hoach-chi-tiet.md`.

### Bước 2. Xem video đầu vào

`python3 <SKILL>/scripts/phan_tich.py <video hoặc thư mục> --ra <thư-mục-làm-việc>` (thư mục làm việc: `video-<ngày>-<tên ngắn>/` cạnh video gốc; video không lời thêm `--khong-nghe`).

Đọc `phan-tich/<tên>.json` và **xem** ảnh lưới `phan-tich/<tên>.jpg`. Máy đã làm sẵn, chỉ cần duyệt:
- `goi_y_doan`: đoạn đẹp nhất, xếp theo điểm. `canh_bao`: clip tối / rung / mờ, nói lại cho người dùng; nhiều clip lỗi thì gửi họ ý chính trong `tham-khao/huong-dan-quay.md`.
- `noi_lai`: chỗ người nói vấp rồi nói lại; dùng `giu_tu`–`giu_den`, bỏ bản hỏng.
- `van_ban`, `loi_noi`: lời nói từng chữ. `mat`, `vung_tieng`: dung.py tự xử lý.

### Bước 3. Viết `ke-hoach.json` trong thư mục làm việc

```json
{"dau_ra": "thanh-pham/video.mp4", "doan": [{"file": "../clip1.mp4", "tu": 2.0, "den": 9.5}],
 "chu": [{"tu": 0, "den": 2.6, "noi_dung": "ĐỪNG MUA NỒI CHIÊN NẾU CHƯA XEM", "kieu": "mo_dau"}],
 "giong_doc": null, "sua_chu": {"dịch ứng": "dị ứng"}, "tu_khoa": ["giảm giá"], "the_ket": true}
```

`doan` là giây trên video gốc, `chu` là giây trên video mới. Mọi khoá khác (nhạc, ảnh chèn, đoạn ảnh, giọng đọc, vị trí phụ đề, `co_chung_nhan`): `tham-khao/ke-hoach-chi-tiet.md`. Viết lời đọc, câu móc, câu kêu gọi: `tham-khao/moc-cta-dan-y.md`.

### Bước 4. Dựng: `python3 <SKILL>/scripts/dung.py <thư-mục-làm-việc>/ke-hoach.json`

Trước khi dựng, máy tự kiểm kế hoạch (nắn chỗ cắt giữa chữ, bắt giá lệch lời đọc, tệp thiếu) và **quét lời cấm** theo luật quảng cáo Việt Nam. Mục CHẶN ("tốt nhất", "cam kết 100%", mỹ phẩm nói chữa bệnh…) → máy dừng; sửa kế hoạch theo gợi ý rồi chạy lại. Mục CẢNH BÁO (số điện thoại, Zalo, link trên hình…) → vẫn dựng; nói lại với người dùng (đăng sàn TMĐT thì sàn cấm dẫn khách ra ngoài). Mọi cảnh báo nằm ở `thanh-pham/canh-bao.txt`.

Ra `thanh-pham/video.mp4` (1080×1920, tiếng chuẩn −14 LUFS cho TikTok/Reels, giọng lọc ù, đỉnh tiếng an toàn khi sàn nén lại) và `video-bia.jpg`.

### Bước 5. Tự soát rồi giao

1. Sau khi dựng, máy tự đo (độ to, đoạn câm, khung đen, đứng hình, chớp sáng) và làm **một** ảnh `video-6-khung.jpg`. **Xem ảnh đó** (chữ tràn mép, che mặt, sai dấu). `kiem_dat` false hoặc ảnh có lỗi → sửa kế hoạch, dựng lại.
2. Viết `thanh-pham/chu-thich.txt`: 1 câu mở gây tò mò + 2–3 dòng nội dung + lời kêu gọi + 4–6 hashtag tiếng Việt sát chủ đề.
3. Bản khoe "trước – sau": `python3 <SKILL>/scripts/truoc_sau.py <thư-mục-làm-việc>/ke-hoach.json`.
4. Báo người dùng: video, bản trước – sau, ảnh bìa, chú thích, cảnh báo (nếu có). Hỏi có muốn sửa gì không.

### Luật chung

- Video dọc 9:16. Chữ không sát mép phải, không thấp quá 80% chiều cao. 3 giây đầu luôn có câu mở đầu rõ.
- Không hứa sai sự thật. Không dùng nhạc, hình, logo người dùng không có quyền dùng.
