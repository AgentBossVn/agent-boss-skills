---
name: video-phu-de-to
description: Dựng video nói chuyện/chia sẻ (người nói trước camera, podcast, livestream) thành video TikTok/Reels/Shorts dọc đăng được ngay — cắt hết chỗ lặng và ấp úng, phụ đề tiếng Việt chữ to giữa khung tô màu từ khoá, đổi khung phóng to/thu nhỏ giữ nhịp, câu đắt nhất đưa lên đầu, nhạc nền nhỏ, thẻ kết thương hiệu. Dùng khi người dùng có video tự quay đang nói và muốn "edit lại đăng TikTok", "làm phụ đề", "cắt cho gọn".
metadata:
  author: Mai Xuân Đạt — Agent Boss
  version: "1.4.0"
---

# Video phụ đề to (nói chuyện, chia sẻ)

**Hợp với:** người nói trước camera, chia sẻ kinh nghiệm, bài giảng ngắn, cắt từ podcast hoặc livestream.
**Không hợp với:** video không có lời (dùng `video-ghep-nhac-vlog`), video sản phẩm cận cảnh (dùng `video-mo-hop-san-pham`).

## Công thức

1. **Độ dài:** 30–90 giây. Video gốc dài hơn thì chọn **một ý trọn vẹn** đắt nhất (đọc `van_ban` trong phân tích), không cắt vụn nhiều ý.
2. **Câu mở đầu (3 giây đầu):** tìm câu gây tò mò hoặc gây sốc nhất trong lời nói. Đặt nó làm đoạn **đầu tiên** trong `doan` (trích trước), rồi mới đến thân bài theo thứ tự. Đồng thời thêm chữ `mo_dau` 0–2,6 giây: câu hỏi hoặc lời hứa ngắn ≤ 8 chữ, viết hoa.
3. **Cắt lặng:** tự động (bỏ khoảng lặng > 0,3 giây). Thêm vào `sua_chu` mọi chữ máy nghe sai, đặc biệt tên riêng và từ tiếng Anh.
4. **Từ khoá:** chọn 5–10 từ/cụm đắt (con số, kết quả, nỗi đau) cho `tu_khoa`: phụ đề sẽ tô màu nhấn; cụm ≤ 2 chữ có từ khoá hiện to và nghiêng.
5. **Chữ nhấn giữa video (tuỳ chọn):** kiểu `nhan` cho tiêu đề phụ khi chuyển ý ("BƯỚC 2", "SAI LẦM SỐ 1").
6. **Ảnh minh hoạ chèn xen:** video chỉ có mặt người nói từ đầu tới cuối rất dễ bị lướt qua. Mỗi 10–20 giây chèn 1 ảnh (`chen_anh`) minh hoạ đúng chuyện đang kể, 3–7 giây mỗi ảnh. Không có ảnh thì hỏi người dùng có muốn tạo không, đừng tự bịa ảnh không khớp lời.
7. **Nhạc:** nhẹ, lót suốt video dưới giọng nói. Nên có: video chỉ có giọng nói nghe trống. Người dùng không đưa nhạc thì skill tự tạo nhạc nền (không bản quyền); không muốn nhạc thì `"nhac": false`.
8. **Thẻ kết:** bật (`"the_ket": true`) — tên kênh + câu kêu gọi từ hồ sơ thương hiệu.

## Kiểu chữ có trong skill này

| kieu | Dùng cho | Vị trí |
|---|---|---|
| `mo_dau` | Câu mở đầu 3 giây đầu | Trên cao, chữ trắng viền đen |
| `nhan` | Tiêu đề chuyển ý | Trên cao, nền màu nhấn |


## Khoá tuỳ chọn trong kế hoạch (làm video bớt "nhạt")
- Chữ `mo_dau` tự hiện từng chữ một (chữ trong `tu_khoa` tô màu nhấn và bật nảy); `"hien_dan": false` để tắt.
- `"khung_tv": true` trên một `doan` (thường đoạn trích trước): đoạn đó nằm trong khung TV cũ, viền dày, vạch quét.
- `"phat_sang": ["ĐẶT TRƯỚC", "15%"]` (tối đa 2 cụm): phụ đề chứa cụm đó có quầng sáng + sao lấp lánh.
- Video NGANG (podcast/Zoom): `"bo_cuc": "podcast"`, `"tieu_de_co_dinh": ["DÒNG 1 (trắng)", "DÒNG 2 (màu nhấn)"]`, `"the_ten": "Tên người nói"` (thẻ tên 3 giây đầu). Phụ đề nhỏ nằm dưới khung video. Khung mặc định cắt giữa cho mặt to; video 2 người ngồi hai bên thì thêm `"giu_ngang": true` để giữ nguyên khung ngang. Câu mở đầu nằm ở dải tiêu đề, tiêu đề cố định hiện sau khi câu mở đầu hết.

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
