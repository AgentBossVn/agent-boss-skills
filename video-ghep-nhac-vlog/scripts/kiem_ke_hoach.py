# Kiểm kế hoạch TRƯỚC khi dựng, tự nắn chỗ nắn được (máy làm phần đã rõ, Agent đỡ tốn lượt).
# Chạy: python3 scripts/kiem_ke_hoach.py <ke-hoach.json>     (hoặc import: kiem_ke_hoach(đường_dẫn) → dict)
# Tự nắn: tu/den của doan cắt vào giữa một chữ → dời ra mép chữ · tu < 0 hoặc den quá độ dài video → kẹp lại.
# Báo lỗi phải sửa tay (mã thoát 2): tệp không tồn tại · den ≤ tu · chữ "gia" ghi số khác lời đọc · hai chữ cùng vị trí đè nhau.
# Có nắn thì ghi lại ke-hoach.json, bản gốc giữ ở ke-hoach.goc.json (chỉ lưu lần nắn đầu).
import os, re, shutil, sys
from chung import doc_json, ghi_json, thong_tin, preset  # nạp trước: tự đổi sang Python riêng

LUI_DAU = 0.05      # tu dời về trước chữ đầu bấy nhiêu giây
THEM_CUOI = 0.05    # den dời ra sau chữ cuối bấy nhiêu giây
DUNG_SAI = 0.02     # lệch ≤ ngần này so với mép chữ thì coi là đã đúng mép
GAN_VI_TRI = 0.08   # hai chữ có vi_tri (theo chiều cao) cách nhau dưới ngần này coi là chung chỗ

# ---- đọc số: chữ số + số viết bằng chữ tiếng Việt ----
CHU_SO = {'không': 0, 'một': 1, 'mốt': 1, 'hai': 2, 'ba': 3, 'bốn': 4, 'tư': 4, 'năm': 5, 'lăm': 5, 'sáu': 6, 'bảy': 7, 'bẩy': 7, 'tám': 8, 'chín': 9}
BAC = {'nghìn': 1000, 'ngàn': 1000, 'triệu': 10 ** 6, 'tỷ': 10 ** 9, 'tỉ': 10 ** 9}
DON_VI = {'k': 1000, 'nghìn': 1000, 'ngàn': 1000, 'tr': 10 ** 6, 'triệu': 10 ** 6}
RE_SO = re.compile(r'(\d+(?:[.,]\d+)*)(?:\s*(nghìn|ngàn|triệu|tr|k)(?!\w))?', re.I)


def so_tu_chu(van_ban, ban_nghin=False):
    """Mọi số tiền gặp trong văn bản: '890K', '890.000đ', '1,2 triệu', 'tám trăm chín mươi nghìn'. ban_nghin: số trần dưới 1000 hiểu là nghìn."""
    kq = set()
    t = van_ban.lower()
    for m in RE_SO.finditer(t):
        s, dv = m.group(1), (m.group(2) or '').lower()
        if re.fullmatch(r'\d{1,3}([.,]\d{3})+', s):   # dấu chấm/phẩy ngăn nhóm nghìn
            v = float(re.sub(r'[.,]', '', s))
        else:
            v = float(s.replace(',', '.')) if s.count(',') + s.count('.') <= 1 else float(re.sub(r'[.,]', '', s))
        if dv:
            v *= DON_VI[dv]
        elif ban_nghin and v < 1000:
            v *= 1000
        kq.add(int(round(v)))
    ket, tong, nhom, cho, bac_cuoi = False, 0, 0, None, 0   # đọc chuỗi từ-số liền nhau
    for w in re.findall(r'[^\W\d_]+', t) + ['.']:
        if w in CHU_SO:
            cho, ket = CHU_SO[w], True
        elif w == 'mười':
            nhom, cho, ket = nhom + 10, None, True
        elif w == 'mươi' and cho is not None:
            nhom, cho = nhom + cho * 10, None
        elif w == 'trăm' and cho is not None:
            nhom, cho = nhom + cho * 100, None
        elif w in BAC and ket:
            tong, nhom, cho, bac_cuoi = tong + (nhom + (cho or 0)) * BAC[w], 0, None, BAC[w]
        elif w == 'rưỡi' and bac_cuoi:
            tong += bac_cuoi // 2
        elif w in ('linh', 'lẻ') and ket:
            pass
        else:
            if ket:
                kq.add(tong + nhom + (cho or 0))
            tong = nhom = 0
            cho, ket, bac_cuoi = None, False, 0
    return kq


# ---- nắn đoạn cắt theo giờ từng chữ ----
def nan_doan(d, loi, dai):
    """Trả về (đoạn đã nắn, danh sách việc đã làm). loi = [[bắt đầu, kết thúc, chữ], ...] của video gốc."""
    viec = []
    a, b = float(d.get('tu', 0)), min(float(d.get('den', dai)), dai)
    if float(d.get('den', dai)) > dai + 0.01:
        viec.append(f'đoạn {os.path.basename(d["file"])}: den {d["den"]} quá độ dài video ({dai:.2f}s) → kẹp lại')
    if a < 0:
        a = 0.0
        viec.append(f'đoạn {os.path.basename(d["file"])}: tu âm → 0')
    for i, (ws, we, x) in enumerate(loi or []):
        truoc = loi[i - 1][1] if i else 0.0
        sau = loi[i + 1][0] if i + 1 < len(loi) else dai
        if ws + DUNG_SAI < a < we - DUNG_SAI:    # tu cắt vào giữa chữ → lùi trước chữ đầu
            moi = max(ws - LUI_DAU, (truoc + ws) / 2)
            viec.append(f'tu {a:.2f} cắt vào chữ "{x}" → {moi:.2f}')
            a = moi
        if ws + DUNG_SAI < b < we - DUNG_SAI:    # den cắt vào giữa chữ → ra sau chữ cuối
            moi = min(we + THEM_CUOI, (we + sau) / 2, dai)
            viec.append(f'den {b:.2f} cắt vào chữ "{x}" → {moi:.2f}')
            b = moi
    ra = dict(d)
    if 'tu' in d or viec:
        ra['tu'] = round(a, 3)
    if 'den' in d or viec:
        ra['den'] = round(b, 3)
    return ra, viec


def kiem_ke_hoach(kh_path, ghi=True):
    """Kiểm + nắn. Trả {'nan': [...], 'loi': [...], 'canh_bao': [...], 'da_ghi': bool}. loi rỗng = dựng được."""
    kh_path = os.path.abspath(kh_path)
    goc = os.path.dirname(kh_path)
    kh = doc_json(kh_path)
    duong = lambda p: p if os.path.isabs(p) else os.path.join(goc, p)
    nan, loi, bao = [], [], []

    # 1. đoạn cắt: tệp, độ dài, giờ chữ
    tong = 0.0
    doan_moi = []
    for i, d in enumerate(kh.get('doan') or [], 1):
        f = duong(os.path.expanduser(d.get('file', '')))
        if not d.get('file') or not os.path.exists(f):
            loi.append(f'doan {i}: không thấy tệp "{d.get("file")}"')
            doan_moi.append(d)
            continue
        if os.path.splitext(f)[1].lower() in ('.jpg', '.jpeg', '.png', '.webp'):   # đoạn ảnh: chỉ có "giay", không có giờ cắt
            tong += float(d.get('giay', 3))
            doan_moi.append(d)
            continue
        dai = thong_tin(f)['dai']
        pt = doc_json(os.path.join(goc, 'phan-tich', os.path.splitext(os.path.basename(f))[0] + '.json'))
        loi_noi = pt.get('loi_noi') if pt.get('file') == os.path.abspath(f) else None
        d2, viec = nan_doan(d, loi_noi, dai)
        nan += [f'doan {i}: {v}' for v in viec]
        tu_, den_ = float(d2.get('tu', 0)), float(d2.get('den', dai))   # bỏ trống = từ đầu / tới hết clip
        if den_ - tu_ <= 0.05:
            loi.append(f'doan {i}: den ({den_}) không lớn hơn tu ({tu_})')
        tong += max(0.0, den_ - tu_)
        doan_moi.append(d2)
    if kh.get('doan'):
        kh['doan'] = doan_moi

    # 2. tệp phụ
    phu = [('chen_anh', c.get('anh')) for c in kh.get('chen_anh') or []]
    if isinstance(kh.get('nhac'), str):
        phu.append(('nhac', kh['nhac']))
    if isinstance(kh.get('giong_doc'), dict) and kh['giong_doc'].get('file'):
        phu.append(('giong_doc', kh['giong_doc']['file']))
    for loai, p in phu:
        if not p or not os.path.exists(duong(os.path.expanduser(p))):
            loi.append(f'{loai}: không thấy tệp "{p}"')

    # 3. giá trên chữ phải khớp lời đọc
    van_ban = (kh.get('giong_doc') or {}).get('van_ban') if isinstance(kh.get('giong_doc'), dict) else None
    if van_ban:
        noi = {v for v in so_tu_chu(van_ban) if v >= 1000}
        for c in kh.get('chu') or []:
            if c.get('kieu') != 'gia' or not noi:   # lời đọc không nói số tiền nào thì không có gì để so
                continue
            ghi_ = {v for v in so_tu_chu(str(c.get('noi_dung', '')), ban_nghin=True) if v >= 1000}
            if ghi_ and not ghi_ & noi:
                (loi if re.search(r'nghìn|ngàn|triệu|đồng|\d\s*(k|đ)\b', van_ban, re.I) else bao).append(f'chữ giá "{c.get("noi_dung")}" ({", ".join(f"{v:,}" for v in sorted(ghi_))}) khác lời đọc nói ({", ".join(f"{v:,}" for v in sorted(noi))}): sửa cho một bên đúng')

    # 4. chữ đè nhau cùng vị trí
    chu = kh.get('chu') or []
    vt = (preset().get('chu') or {})
    van = lambda c: vt.get(c.get('kieu', 'nhan'), {}).get('vi_tri')
    kc = lambda c: float('inf') if c.get('den', 'het') == 'het' else float(c['den'])
    for i, x in enumerate(chu):
        for y in chu[i + 1:]:
            vx, vy = van(x), van(y)
            chung_cho = (x.get('kieu') == y.get('kieu')) if vx is None or vy is None else abs(vx - vy) < GAN_VI_TRI
            if chung_cho and float(x.get('tu', 0)) < kc(y) and float(y.get('tu', 0)) < kc(x):
                loi.append(f'chữ "{x.get("noi_dung")}" ({x.get("tu")}–{x.get("den", "het")}s) đè lên "{y.get("noi_dung")}" ({y.get("tu")}–{y.get("den", "het")}s) cùng vị trí: dời giờ hoặc đổi kiểu')

    da_ghi = False
    if nan and ghi:
        bak = os.path.join(goc, 'ke-hoach.goc.json')
        if not os.path.exists(bak):
            shutil.copyfile(kh_path, bak)
        ghi_json(kh_path, kh)
        da_ghi = True
    return {'nan': nan, 'loi': loi, 'canh_bao': bao, 'da_ghi': da_ghi}


def in_tom_tat(kq):
    print(f'Đã nắn {len(kq["nan"])} chỗ, còn {len(kq["loi"])} lỗi phải sửa tay' + (': ' if kq['loi'] else '.'))
    for v in kq['nan']:
        print('  nắn:', v)
    for v in kq['loi']:
        print('  LỖI:', v)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Dùng: python3 kiem_ke_hoach.py <ke-hoach.json>')
    kq = kiem_ke_hoach(sys.argv[1])
    in_tom_tat(kq)
    sys.exit(2 if kq['loi'] else 0)
