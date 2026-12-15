---
name: video-mo-hop-san-pham
description: Biến video quay sản phẩm (mở hộp, cận cảnh, dùng thử — có hoặc không có lời) thành video bán hàng TikTok Shop/Shopee Video/Reels dọc đăng được ngay — chọn cảnh đẹp nhất, nhịp nhanh, giọng đọc AI tiếng Việt, phụ đề kiểu karaoke, chữ giá to, lời kêu gọi bấm giỏ hàng, thẻ kết thương hiệu. Dùng khi người dùng có clip sản phẩm và muốn "làm video bán hàng", "video affiliate", "video giỏ hàng".
metadata:
  author: Mai Xuân Đạt — Agent Boss
  version: "1.4.0"
---

# Video mở hộp / sản phẩm

**Hợp với:** clip quay sản phẩm, mở hộp, dùng thử, quay hàng ở shop. Không cần người nói — skill tự viết lời và đọc bằng giọng AI.
**Không hợp với:** video người nói chuyện dài (dùng `video-phu-de-to`).

## Công thức (15–30 giây, bán hàng)

1. **Hỏi người dùng (một tin nhắn, nếu chưa nói):** tên sản phẩm, giá (và giá gốc nếu đang giảm), 2–3 điểm mạnh, ai nên mua, lời kêu gọi (giỏ hàng / inbox / link bio).
2. **Chọn cảnh:** xem ảnh lưới phân tích, chọn 5–9 đoạn 1,5–3 giây: cảnh đẹp nhất lên đầu, sau đó chi tiết, dùng thử, kết quả. Bỏ cảnh mờ, rung, tay che. Tổng thân video khớp với độ dài lời đọc.
3. **Lời đọc (`giong_doc`) theo khung 4 nhịp:**
   - *Móc (0–3 giây)* chạm nỗi đau / gây tò mò ("Nhà chật mà vẫn muốn chiên không dầu?") → *giới thiệu* 1 câu → *2–3 lợi ích* có số ("5 lít", "chỉ 15 phút") → *chốt* giá + lời kêu gọi ("Giá chỉ 890 nghìn, bấm giỏ hàng góc trái ngay nhé").
   - 50–90 chữ cho 15–25 giây, văn nói tự nhiên. Video dài hơn, câu kêu gọi theo lý do mua: `tham-khao/moc-cta-dan-y.md`.
4. **Chữ trên hình:** `mo_dau` 0–2,8 giây (≤ 7 chữ); `gia` khi lời đọc nhắc giá (ví dụ "890K"); `cta` 3 giây cuối thân ("BẤM GIỎ HÀNG 🛒" — không dùng emoji nếu font không hỗ trợ).
5. **Video vào là khung ngang:** tự đặt lên nền mờ, không cắt mất sản phẩm.
   Clip quay tối tự được làm sáng nhẹ. Không có clip, chỉ có ảnh sản phẩm: dùng đoạn ảnh (`{"file": "anh.jpg", "giay": 3}`) + giọng AI + chữ giá được, nhưng **báo người dùng trước**: video toàn ảnh tĩnh dễ bị TikTok hạn chế phân phối, nên quay thêm vài clip thật.
6. **Tiếng gốc:** tắt (giọng AI thay). Nếu tiếng gốc có giá trị (tiếng xèo xèo, tiếng mở hộp) thì vẫn tắt ở bản đầu, hỏi người dùng sau.
7. **Không có edge-tts / không có mạng:** bỏ `giong_doc`, chỉ dùng chữ trên hình + nhạc (thêm nhiều chữ `nhan` cho từng lợi ích).

## Kiểu chữ có trong skill này

| kieu | Dùng cho | Vị trí |
|---|---|---|
| `mo_dau` | Câu móc 3 giây đầu | Trên cao, chữ trắng viền đậm, hơi nghiêng |
| `gia` | Giá, % giảm | Giữa khung, nền màu nhấn, chữ rất to |
| `nhan` | Lợi ích ngắn ("5 LÍT", "CHỐNG DÍNH") | Trên cao, nền màu chính |
| `cta` | Lời kêu gọi cuối | Dưới giữa, nền màu nhấn |


## Khoá tuỳ chọn trong kế hoạch
- Chữ `mo_dau` tự hiện từng chữ một (chữ trong `tu_khoa` tô màu nhấn và bật nảy); `"hien_dan": false` để tắt. `"phat_sang": ["ĐẶT TRƯỚC"]`: phụ đề chứa cụm đó có quầng sáng + sao (tối đa 2 cụm).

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
