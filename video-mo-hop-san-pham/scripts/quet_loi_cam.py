# Quét lời cấm / lời rủi ro trong kế hoạch dựng TRƯỚC khi dựng: lời đọc, chữ trên hình, phụ đề, câu kết.
# Chạy: python3 scripts/quet_loi_cam.py <ke-hoach.json> [--nganh my-pham]
# Hoặc import: quet(ke_hoach_dict, thu_muc, nganh, cau_cam_rieng) -> danh sách phát hiện.
# Hai mức: CHẶN (cụm vi phạm luật quảng cáo VN, mã thoát 2) và CẢNH BÁO (link, Zalo, số điện thoại, cụm rủi ro; không chặn).
# Dữ liệu: loi-cam.json cạnh script này (mỗi nhóm có can_cu = điều luật + link). Chỉ dùng thư viện chuẩn.
# Ngành và cụm tự cấm lấy từ hồ sơ ~/.agent-boss/thuong-hieu.json (khoá "nganh", "cau_cam_rieng").
import json, os, re, sys, unicodedata
from datetime import datetime

for _s in (sys.stdout, sys.stderr):   # Windows: in tiếng Việt không bị vỡ chữ
    try:
        _s.reconfigure(encoding='utf-8')
    except Exception:
        pass

QUA = os.path.dirname(os.path.abspath(__file__))
NHA = os.path.expanduser(os.environ.get('AGENT_BOSS_HOME', '~/.agent-boss'))
TEN_MUC = {'chan': 'CHẶN', 'canh_bao': 'CẢNH BÁO'}


def doc_json(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def chuan(s):
    """(chữ thường có dấu, chữ thường bỏ dấu), hai chuỗi cùng độ dài để vị trí khớp nhau."""
    co, khong = [], []
    for c in unicodedata.normalize('NFC', s):
        t = c.lower()
        t = t if len(t) == 1 else c
        co.append(t)
        if t == 'đ':
            khong.append('d')
        else:
            d = unicodedata.normalize('NFD', t)
            khong.append(d[0] if d and not unicodedata.combining(d[0]) else t)
    return ''.join(co), ''.join(khong)


def sua_chu_tren(van_ban, sua_chu):
    for k, v in (sua_chu or {}).items():
        van_ban = re.sub(re.escape(k), v, van_ban, flags=re.I)
    return van_ban


def doan_trich(s, a, b, rong=22):
    t = s[max(0, a - rong):min(len(s), b + rong)].replace('\n', ' ')
    return ('…' if a - rong > 0 else '') + t + ('…' if b + rong < len(s) else '')


def can_cu_chu(m):
    return '; '.join(f"{c['van_ban']} ({c['link']})" for c in m.get('can_cu', []))


def thu_van_ban(kh, thu_muc, thuong_hieu):
    """Mọi chữ khách sẽ thấy/nghe: [(nguồn, vị trí, văn bản)]."""
    kq = []
    gd = kh.get('giong_doc')
    if isinstance(gd, dict) and gd.get('van_ban'):
        kq.append(('lời đọc', 'lời đọc', gd['van_ban']))
    for i, c in enumerate(kh.get('chu') or [], 1):
        if c.get('noi_dung'):
            gio = f"giây {c.get('tu', '?')}–{c.get('den', '?')} trên video mới"
            kq.append(('chữ trên hình', f'chữ trên hình số {i} ({gio})', c['noi_dung']))
    for x in (kh.get('tieu_de_co_dinh') or [])[:2]:
        kq.append(('chữ trên hình', 'tiêu đề cố định', x))
    if kh.get('the_ten'):
        kq.append(('chữ trên hình', 'thẻ tên', kh['the_ten']))
    if kh.get('the_ket', True) and thuong_hieu.get('cau_ket'):
        kq.append(('câu kết', 'câu kết cuối video (từ hồ sơ thương hiệu)', thuong_hieu['cau_ket']))
    if not (isinstance(gd, dict) and gd.get('van_ban')):   # có giọng đọc AI thì phụ đề là chính lời đọc, không lấy lời nói trong video gốc
        for so, d in enumerate(kh.get('doan') or [], 1):
            f = d.get('file')
            if not f or str(f).lower().endswith(('.jpg', '.jpeg', '.png', '.webp')):
                continue
            pt = os.path.join(thu_muc, 'phan-tich', os.path.splitext(os.path.basename(f))[0] + '.json')
            if not os.path.exists(pt):
                continue
            a, b = d.get('tu', 0), d.get('den', 1e9)
            tu = [x for ws, we, x in (doc_json(pt).get('loi_noi') or []) if a - 0.05 <= ws < b]
            if tu:
                kq.append(('phụ đề', f'phụ đề đoạn {so} (giây {a}–{b} trên video gốc)',
                           sua_chu_tren(' '.join(tu), kh.get('sua_chu'))))
    return kq


def tim_o_ban(m, co, khong):
    """Các chỗ khớp của một nhóm trong 1 văn bản: [(bắt đầu, kết thúc)] sau khi bỏ ngoại lệ."""
    hit = set()
    for p in m.get('mau', []):
        hit.update(x.span() for x in re.finditer(p, co))
    for p in m.get('mau_khong_dau', []):
        hit.update(x.span() for x in re.finditer(p, khong))
    le = [x.span() for p in m.get('ngoai_le', []) for x in re.finditer(p, co)]
    return sorted(h for h in hit if h[1] > h[0] and not any(a <= h[0] and h[1] <= b for a, b in le))


def quet(ke_hoach, thu_muc, nganh=None, cau_cam_rieng=None, thuong_hieu=None, du_lieu=None):
    """Trả về danh sách {muc, id, nguon, vi_tri, trich, ly_do, goi_y, can_cu}. Chặn xếp trước."""
    d = du_lieu or doc_json(os.path.join(QUA, 'loi-cam.json'))
    nganh_dang = {'chung'} | ({nganh} if nganh else set())
    van_ban = thu_van_ban(ke_hoach, thu_muc, thuong_hieu or {})
    kq = []
    # tên riêng của shop/sản phẩm ("Nhất Phát", "Đệ Nhất") không bị coi là lời cấm
    ten = [re.escape(chuan(t.strip())[0]) for t in [(thuong_hieu or {}).get('ten')] + list((thuong_hieu or {}).get('ten_rieng') or []) if t and t.strip()]
    nhom = [dict(m, ngoai_le=list(m.get('ngoai_le', [])) + ten) for m in d['muc'] if nganh_dang & set(m['nganh'])]
    for c in (cau_cam_rieng or []):
        if c and c.strip():
            nhom.append({'id': 'cau-tu-cam', 'muc': 'chan', 'mau': [re.escape(chuan(c.strip())[0])],
                         'mau_khong_dau': [re.escape(chuan(c.strip())[1])],
                         'ly_do': f'Cụm "{c.strip()}" do chính bạn đặt cấm trong hồ sơ thương hiệu.',
                         'goi_y_thay': 'Đổi sang cách nói khác.',
                         'can_cu': [{'van_ban': 'Hồ sơ thương hiệu (cau_cam_rieng)', 'link': os.path.join(NHA, 'thuong-hieu.json')}]})
    # "co_chung_nhan": cụm người dùng CÓ giấy tờ chứng minh (luật cho phép "nhất"… khi có tài liệu) → hạ CHẶN xuống CẢNH BÁO
    duoc = [chuan(c.strip())[0] for c in ke_hoach.get('co_chung_nhan', []) if c and c.strip()]
    for nguon, vi_tri, vb in van_ban:
        co, khong = chuan(vb)
        vung_duoc = [(x.start(), x.end()) for c in duoc for x in re.finditer(re.escape(c), co)]
        for m in nhom:
            for a, b in tim_o_ban(m, co, khong):
                x = {'muc': m['muc'], 'id': m['id'], 'nguon': nguon, 'vi_tri': vi_tri, 'trich': doan_trich(vb, a, b), 'cuoi': (vb, b),
                     'ly_do': m['ly_do'], 'goi_y': m['goi_y_thay'], 'can_cu': can_cu_chu(m)}
                if x['muc'] == 'chan' and m['id'] != 'cau-tu-cam' and any(p < b and a < q for p, q in vung_duoc):
                    x['muc'], x['ly_do'] = 'canh_bao', x['ly_do'] + ' (Bạn ghi là có giấy tờ chứng minh: giữ sẵn để đưa khi bị hỏi.)'
                kq.append(x)
    # luật "phải có": gom mọi chữ lại, thiếu thì báo
    tat_ca = chuan(' '.join(v for _, _, v in van_ban))[0]
    for m in d.get('bat_buoc', []):
        if nganh_dang & set(m['nganh']) and not any(re.search(p, tat_ca) for p in m['phai_co']):
            kq.append({'muc': m['muc'], 'id': m['id'], 'nguon': 'toàn video', 'vi_tri': 'toàn video', 'trich': '(không thấy câu này)',
                       'ly_do': m['ly_do'], 'goi_y': m['goi_y_thay'], 'can_cu': can_cu_chu(m)})
    # cùng nhóm, cùng chỗ (cùng điểm kết thúc: "nhất" và "tốt nhất" là một) thì chỉ báo một lần
    thay, gon = set(), []
    for x in kq:
        k = (x['id'], x['vi_tri'], x.pop('cuoi', x['trich']))
        if k not in thay:
            thay.add(k)
            gon.append(x)
    return sorted(gon, key=lambda x: x['muc'] != 'chan')


def dinh_dang(kq):
    if not kq:
        return 'Không thấy lời cấm hay lời rủi ro nào.'
    dong = []
    for x in kq:
        dong += [f"[{TEN_MUC[x['muc']]}] {x['vi_tri']}: \"{x['trich']}\"",
                 f"    Vì sao: {x['ly_do']}", f"    Nên thay: {x['goi_y']}", f"    Căn cứ: {x['can_cu']}", '']
    n_chan = sum(x['muc'] == 'chan' for x in kq)
    dong.append(f'Tổng: {n_chan} mục CHẶN (phải sửa mới dựng), {len(kq) - n_chan} mục CẢNH BÁO (xem rồi tự quyết).')
    return '\n'.join(dong)


def doc_ho_so(kh, thu_muc):
    p = os.path.join(thu_muc, kh['thuong_hieu']) if kh.get('thuong_hieu') else os.path.join(NHA, 'thuong-hieu.json')
    return doc_json(p) if os.path.exists(p) else {}


def main():
    args = sys.argv[1:]
    nganh = None
    if '--nganh' in args:
        i = args.index('--nganh')
        nganh = args[i + 1] if i + 1 < len(args) else None
        del args[i:i + 2]
    if len(args) != 1 or not os.path.exists(args[0]):
        raise SystemExit('Cách dùng: python3 quet_loi_cam.py <ke-hoach.json> [--nganh my-pham]')
    kh_path = os.path.abspath(args[0])
    thu_muc = os.path.dirname(kh_path)
    kh = doc_json(kh_path)
    th = doc_ho_so(kh, thu_muc)
    kq = quet(kh, thu_muc, nganh or th.get('nganh'), th.get('cau_cam_rieng'), th)
    chu = dinh_dang(kq)
    print(chu)
    if kq:   # ghi nối cạnh thành phẩm để Agent và người dùng đọc lại
        ra = os.path.join(thu_muc, os.path.dirname(kh.get('dau_ra', 'thanh-pham/video.mp4')), 'canh-bao.txt')
        os.makedirs(os.path.dirname(ra), exist_ok=True)
        with open(ra, 'a', encoding='utf-8') as f:
            f.write(f"=== Quét lời cấm {datetime.now():%d/%m/%Y %H:%M} ===\n{chu}\n\n")
    sys.exit(2 if any(x['muc'] == 'chan' for x in kq) else 0)


if __name__ == '__main__':
    main()
