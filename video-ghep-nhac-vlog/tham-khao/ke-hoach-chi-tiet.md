# Khuôn `ke-hoach.json` đầy đủ

Mở tệp này khi viết kế hoạch lần đầu, hoặc khi cần khoá ít dùng.

```json
{
  "dau_ra": "thanh-pham/video.mp4",
  "doan": [{"file": "../clip1.mp4", "tu": 2.0, "den": 9.5}, {"file": "../anh1.jpg", "giay": 3}],
  "chu": [{"tu": 0, "den": 2.6, "noi_dung": "ĐỪNG MUA NỒI CHIÊN NẾU CHƯA XEM", "kieu": "mo_dau"}],
  "giong_doc": null,
  "sua_chu": {"cờ lốt": "Claude", "dịch ứng": "dị ứng"},
  "tu_khoa": ["giảm giá", "miễn phí"],
  "chen_anh": [{"tu": 8, "den": 12, "anh": "anh/1.jpg"}],
  "the_ket": true
}
```

## Khoá

- `doan`: giây trên video gốc, theo đúng thứ tự muốn xuất hiện. Đường dẫn tính từ thư mục chứa `ke-hoach.json`. Bỏ `tu`/`den` = từ đầu / tới hết clip. Máy kiểm kế hoạch tự dời `tu`/`den` ra mép chữ nếu cắt vào giữa một chữ (bản gốc giữ ở `ke-hoach.goc.json`).
- Đoạn là **ảnh** (`.jpg`, `.png`, `.webp`) kèm `"giay"`: thành cảnh có chuyển động chậm. Video toàn ảnh tĩnh dễ bị TikTok hạn chế phân phối: máy in cảnh báo và ghi vào `thanh-pham/canh-bao.txt`; báo người dùng và khuyên xen clip quay thật.
- `chu`: giây trên **video mới**. `"den": "het"` là tới cuối phần thân. `kieu` lấy theo bảng kiểu chữ của skill. Số trên chữ `gia` phải khớp số trong lời đọc (máy đọc được cả "tám trăm chín mươi nghìn").
- `giong_doc`: `{"van_ban": "...", "giong": "vi-VN-HoaiMyNeural"}` (nữ) hoặc `vi-VN-NamMinhNeural` (nam), hoặc `{"file": "loi.mp3"}`. Câu ngắn, văn nói, khoảng 3,5 chữ mỗi giây.
- `nhac`: nhạc người dùng đưa. Bỏ trống thì lấy nhạc trong hồ sơ thương hiệu, không có nữa thì lấy kho riêng `~/.agent-boss/nhac/` (tệp `noi-…`, `vlog-…`, `ban-hang-…`), kho trống thì tự tạo nhạc bằng code. `"nhac": false` = không nhạc. Nhạc nền giữ nhỏ đều dưới giọng (preset `"ha_khi_co_giong": true` thì nhạc to lên ở quãng không lời, mặc định tắt vì nghe kém tự nhiên). **Chỉ dùng nhạc người dùng có quyền dùng.**
- `sua_chu`: chữ máy nghe sai → chữ đúng. Ghi cả cụm (`"dịch ứng"`) thay vì 1 chữ để không sửa nhầm. Chữ có hoa giữa (`OKRs`, `iPhone`) giữ nguyên kiểu viết. Tên shop / sản phẩm hay sai thì thêm vào `ten_rieng` của hồ sơ thương hiệu để máy nghe đúng ngay từ đầu.
- `tu_khoa`: 5–10 từ/cụm đắt, phụ đề tô màu nhấn.
- `chen_anh`: ảnh minh hoạ phủ khung trong lúc lời vẫn chạy, 3–7 giây mỗi ảnh, `"chuyen_dong"`: `zoom_in`, `zoom_out`, `lia`. Giờ trên video mới (xem bằng `--chi-thoi-gian`). **Chỉ dùng ảnh người dùng có quyền dùng.**
- `vi_tri_phu_de`: 0–1 theo chiều cao, không quá `0.78`. Thường không cần (đã cài OpenCV thì phụ đề tự né mặt).
- `co_chung_nhan`: danh sách cụm như `["tốt nhất"]` mà người dùng CÓ giấy tờ chứng minh (luật cho phép khi có tài liệu). Máy hạ từ CHẶN xuống CẢNH BÁO cho đúng cụm đó. Chỉ thêm khi người dùng xác nhận có giấy tờ.
- `thuong_hieu`: đường dẫn hồ sơ thương hiệu khác (bỏ trống = `~/.agent-boss/thuong-hieu.json`).

## Hồ sơ thương hiệu `~/.agent-boss/thuong-hieu.json`

```json
{"ten": "Tiệm Nhà Mây", "cau_ket": "Bấm giỏ hàng để đặt ngay", "mau_chinh": "#1B1B1B", "mau_nhan": "#FFD21F",
 "mau_chu": "#FFFFFF", "logo": "~/Pictures/logo.png", "font": null, "nhac": "~/Music/nen.mp3",
 "nganh": "my-pham", "ten_rieng": ["Nhà Mây", "Serum B5"], "cau_cam_rieng": []}
```

- `nganh`: `my-pham`, `thuc-pham-chuc-nang`, `thuc-pham`, `giao-duc`, `y-te` hoặc `khac`. Máy quét lời cấm dùng để áp luật riêng của ngành (vd thực phẩm chức năng bắt buộc có câu "Thực phẩm này không phải là thuốc…").
- `ten_rieng`: tên shop, sản phẩm, thương hiệu: máy nghe lời viết đúng.
- `cau_cam_rieng`: cụm người dùng tự không muốn xuất hiện trong video.

## Lệnh lẻ (dung.py đã tự gọi, chỉ chạy riêng khi cần)

- `python3 <SKILL>/scripts/kiem_ke_hoach.py ke-hoach.json`: kiểm + nắn kế hoạch.
- `python3 <SKILL>/scripts/quet_loi_cam.py ke-hoach.json [--nganh my-pham]`: quét lời cấm theo luật quảng cáo Việt Nam.
- `python3 <SKILL>/scripts/kiem_sau_dung.py thanh-pham/video.mp4`: đo độ to, đoạn câm, khung đen, đứng hình, chớp sáng + ảnh 6 khung.
- `python3 <SKILL>/scripts/dung.py ke-hoach.json --chi-thoi-gian`: giờ từng cụm phụ đề trên video mới.
