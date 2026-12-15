# Bước 2: dựng video dọc 9:16 đăng được ngay, theo kế hoạch agent viết + preset của kiểu video.
# Chạy: python3 scripts/dung.py <ke-hoach.json> [--chi-thoi-gian]
#   --chi-thoi-gian: chỉ tính dòng thời gian, in giờ từng cụm phụ đề trên video mới (để đặt chữ/ảnh cho khớp), không dựng.
# Kế hoạch (đường dẫn tương đối tính từ thư mục chứa ke-hoach.json):
# {
#   "dau_ra": "thanh-pham/video.mp4",
#   "doan": [{"file": "clip1.mp4", "tu": 0, "den": 12.5}],            giây trên video gốc, theo thứ tự xuất hiện
#   "chu":  [{"tu": 0, "den": 2.5, "noi_dung": "NỒI CHIÊN 890K", "kieu": "mo_dau"}],   giây trên video MỚI; "den": "het" = tới cuối thân
#   "giong_doc": {"van_ban": "...", "giong": "vi-VN-HoaiMyNeural"} hoặc {"file": "loi.mp3"},   tuỳ chọn
#   "nhac": "nhac.mp3",  "sua_chu": {"chữ sai": "chữ đúng"},  "tu_khoa": ["giảm giá"],  "the_ket": true,
#   "thuong_hieu": "đường/dẫn/thuong-hieu.json"   (bỏ trống = ~/.agent-boss/thuong-hieu.json)
#   "vi_tri_phu_de": 0.75   (tuỳ chọn, 0–1 theo chiều cao: dời phụ đề khi che miệng/mặt)
#   Đoạn là ẢNH: {"file": "anh.jpg", "giay": 3} (jpg/png/webp) → cảnh có chuyển động chậm; có ảnh thì in cảnh báo + ghi thanh-pham/canh-bao.txt
#   Tuỳ chọn thêm: "hien_dan": false trên chữ mo_dau (tắt hiện từng chữ) · "khung_tv": true trên doan (trích trước trong khung TV cũ) ·
#   "phat_sang": ["ĐẶT TRƯỚC"] (tối đa 2 cụm: phụ đề chứa cụm đó có quầng sáng + sao) ·
#   "bo_cuc": "podcast" + "tieu_de_co_dinh": ["DÒNG 1", "DÒNG 2"] + "the_ten": "Tên" (video ngang, hoặc preset "khung": "podcast")
# }
import asyncio, glob, json, math, os, random, re, shutil, sys
from chung import W, H, FPS, ENC, AENC, NHA, run, duong_ff, doc_json, ghi_json, thong_tin, preset, thuong_hieu, mau, tim_font, log  # nạp trước: tự đổi sang Python riêng
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from phan_tich import cho_lang
from mau_tieng import bo_can, to_sau_can
from tim_mat import khung_mat
from tao_nhac import tao_nhac

KH_PATH = os.path.abspath(sys.argv[1])
GOC = os.path.dirname(KH_PATH)
if '--chi-thoi-gian' not in sys.argv:   # máy kiểm trước khi dựng: nắn chỗ nắn được, còn lỗi chặn thì dừng (khỏi dựng rồi dựng lại)
    from kiem_ke_hoach import kiem_ke_hoach, in_tom_tat
    from quet_loi_cam import quet, dinh_dang, doc_ho_so
    _kq = kiem_ke_hoach(KH_PATH)
    in_tom_tat(_kq)
    _kh = doc_json(KH_PATH)
    _th = doc_ho_so(_kh, GOC)
    _lc = quet(_kh, GOC, _th.get('nganh'), _th.get('cau_cam_rieng'), _th)
    _cb = os.path.join(GOC, os.path.dirname(_kh.get('dau_ra', 'thanh-pham/video.mp4')), 'canh-bao.txt')
    if os.path.exists(_cb):
        os.remove(_cb)   # mỗi lần dựng ghi cảnh báo mới, không giữ cảnh báo của bản đã sửa
    if _lc:
        print(dinh_dang(_lc))
        os.makedirs(os.path.dirname(_cb), exist_ok=True)
        with open(_cb, 'a', encoding='utf-8') as fh:
            fh.write('=== Quét lời cấm ===\n' + dinh_dang(_lc) + '\n\n')
    if _kq['loi'] or any(x['muc'] == 'chan' for x in _lc):
        sys.exit('CHƯA DỰNG: sửa các mục ở trên trong ke-hoach.json rồi chạy lại.')
KH = doc_json(KH_PATH)
P = preset()
TH = thuong_hieu(KH.get('thuong_hieu') and os.path.join(GOC, KH['thuong_hieu']))
FONT = tim_font(TH.get('font') or P.get('font'))
PD = P.get('phu_de', {})
OUT = os.path.join(GOC, KH.get('dau_ra', 'thanh-pham/video.mp4'))
TMP = os.path.join(os.path.dirname(OUT), '.tam')
os.makedirs(TMP, exist_ok=True)
NHAN, CHINH, CHU = mau(TH['mau_nhan']), mau(TH['mau_chinh']), mau(TH['mau_chu'])


NGUONG_TOI, DICH_SANG, GAMMA_TOI_DA = 0.30, 0.40, 1.8   # làm sáng: dưới 0,30 mới nâng; đích 0,40; gamma tối đa 1,8
APCM = ['-c:a', 'pcm_s16le', '-ar', '48000', '-ac', '2']   # khúc trung gian để PCM: ghép bằng AAC dễ có tiếng "bụp" ở chỗ nối (AAC có độ trễ đầu/cuối)
FADE_NOI = 0.02   # vuốt tiếng 20 ms đầu/cuối mỗi khúc cắt


def duong(p):
    p = os.path.expanduser(p)
    return p if os.path.isabs(p) else os.path.join(GOC, p)


def fr(x):
    return round(x * FPS) / FPS


ANH_DUOI = ('.jpg', '.jpeg', '.png', '.webp')


def la_anh(f):
    return f.lower().endswith(ANH_DUOI)


def thong_tin_anh(f, giay):
    """Ảnh coi như clip không tiếng dài 'giay' giây."""
    from PIL import ImageOps
    with Image.open(f) as im:
        rong, cao = ImageOps.exif_transpose(im).size
    return {'dai': giay, 'rong': rong, 'cao': cao, 'co_tieng': False}


def ghi_canh_bao(dong):
    """Ghi nối thêm 1 dòng vào thanh-pham/canh-bao.txt (tạo nếu chưa có; dòng đã có thì không ghi lại)."""
    p = os.path.join(os.path.dirname(OUT), 'canh-bao.txt')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    cu = open(p, encoding='utf-8').read().splitlines() if os.path.exists(p) else []
    if dong not in cu:
        with open(p, 'a', encoding='utf-8', newline='\n') as fh:
            fh.write(dong + '\n')


def do_sang(f, a, b):
    """Độ sáng trung bình 0–1 của clip (hoặc ảnh) trong khoảng a–b giây; không đo được thì None."""
    if la_anh(f):
        x = np.asarray(Image.open(f).convert('L').resize((64, 64)), dtype=np.float32)
    else:
        raw = run(['ffmpeg', '-v', 'error', '-ss', f'{a:.3f}', '-t', f'{max(0.1, b - a):.3f}', '-i', f, '-vf', 'fps=2,scale=48:48,format=gray',
                   '-f', 'rawvideo', '-'], nhi_phan=True).stdout
        x = np.frombuffer(raw, np.uint8).astype(np.float32)
    return float(x.mean() / 255) if x.size else None


def phan_tich_cua(f):
    """Lấy kết quả phan_tich.py của file này (nếu đã chạy), để dùng lại chỗ lặng + lời nói."""
    ten = os.path.splitext(os.path.basename(f))[0]
    return doc_json(os.path.join(GOC, 'phan-tich', ten + '.json'))


# ---------- 1. dòng thời gian ----------
def cat_lang(f, a, b, lang):
    pad = P.get('dem_cat', 0.08)
    out, cur = [], a
    for s, e in lang:
        s2, e2 = s + pad, e - pad
        if e2 <= cur or s2 >= b or e2 - s2 < 0.1:
            continue
        if s2 > cur:
            out.append((cur, s2))
        cur = max(cur, e2)
    if b > cur:
        out.append((cur, b))
    return [(fr(x), fr(y)) for x, y in out if y - x > 0.1]


def tim_nhip(nhac):
    """Tìm phách nhạc (đơn giản: đỉnh năng lượng âm trầm) -> danh sách giây."""
    import subprocess
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', nhac, '-ac', '1', '-ar', '11025', '-af', 'lowpass=f=200',
                          '-f', 's16le', '-'], capture_output=True).stdout
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32)
    hop = 512
    e = np.array([np.sum(x[i:i + hop] ** 2) for i in range(0, len(x) - hop, hop)])
    if len(e) < 10:
        return []
    d = np.maximum(0, np.diff(e, prepend=e[0]))
    nguong = d.mean() + d.std()
    nhip, cuoi = [], -1
    for i in range(1, len(d) - 1):
        t = i * hop / 11025
        if d[i] > nguong and d[i] >= d[i - 1] and d[i] >= d[i + 1] and t - cuoi > 0.3:
            nhip.append(round(t, 3))
            cuoi = t
    return nhip


segs, t = [], 0.0   # (file, a, b, ra_a)
SEG_DOAN = []   # khúc thứ i thuộc đoạn nào trong kế hoạch (phụ đề không ghép chữ của hai đoạn khác nhau)
SEG_VUNG = []   # khúc thứ i thuộc vùng tiếng nào (video gốc đổi micro giữa chừng) → (file, số vùng) hoặc None
for so_doan, d in enumerate(KH['doan']):
    f = duong(d['file'])
    if la_anh(f):
        tt = thong_tin_anh(f, float(d.get('giay', 3)))
        a, b = 0.0, tt['dai']
    else:
        tt = thong_tin(f)
        a, b = float(d.get('tu', 0)), min(float(d.get('den', tt['dai'])), tt['dai'])
    pt = phan_tich_cua(f)
    pt = pt if pt.get('file') == os.path.abspath(f) else {}
    if P.get('cat_lang') and tt['co_tieng'] and d.get('cat_lang', True):
        khuc = cat_lang(f, a, b, pt['cho_lang'] if 'cho_lang' in pt else cho_lang(f))
    else:
        khuc = [(fr(a), fr(b))]
    vung = pt.get('vung_tieng') or []
    for x, y in khuc:
        # khúc vắt qua chỗ đổi tiếng thì chẻ đôi, mỗi nửa cân theo vùng của nó
        moc = [x] + [fr(v[0]) for v in vung[1:] if x + 0.3 < v[0] < y - 0.3] + [y]
        for x2, y2 in zip(moc, moc[1:]):
            segs.append([f, x2, y2, t])
            SEG_DOAN.append(so_doan)
            SEG_VUNG.append((f, max(j for j, v in enumerate(vung) if v[0] <= (x2 + y2) / 2)) if vung else None)
            t += y2 - x2

# cân tiếng: các vùng tiếng được dùng kéo về mức trung bình (theo thời lượng) để giọng không đổi đột ngột
CAN = [''] * len(segs)
dung_vung = {}
for (f, x, y, _), v in zip(segs, SEG_VUNG):
    if v:
        dung_vung[v] = dung_vung.get(v, 0) + y - x
if len(dung_vung) > 1 and P.get('giu_tieng_goc', True):
    vg = {v: phan_tich_cua(v[0])['vung_tieng'][v[1]] for v in dung_vung}
    tong = sum(dung_vung.values())
    dich = sum(np.array(vg[v][2]) * s for v, s in dung_vung.items()) / tong
    to = {v: to_sau_can(vg[v][2], vg[v][3], dich) for v in dung_vung}
    to_dich = sum(to[v] * s for v, s in dung_vung.items()) / tong
    CAN = [bo_can(vg[v][2], dich, to_dich - to[v]) if v else '' for v in SEG_VUNG]
    log(f'Cân tiếng {len(dung_vung)} vùng (video gốc đổi micro/lọc ồn giữa chừng)')

NHAC = None if KH.get('nhac') is False else (duong(KH['nhac']) if KH.get('nhac') else (TH.get('nhac') and os.path.expanduser(TH['nhac'])))
if NHAC and not os.path.exists(NHAC):
    log(f'Không thấy file nhạc {NHAC} → dựng không nhạc')
    NHAC = None
LOAI_NHAC = P.get('nhac', {}).get('loai')
KHO_NHAC = sorted(glob.glob(os.path.join(NHA, 'nhac', f'{LOAI_NHAC}-*.*'))) if LOAI_NHAC else []
if not NHAC and KH.get('nhac') is not False and KHO_NHAC:
    # kho nhạc riêng của người dùng (~/.agent-boss/nhac/<loại>-*.mp3): mỗi video chọn 1 bản theo tên, bỏ khoảng lặng 2 đầu cho vòng lặp liền
    chon = random.Random(os.path.basename(GOC)).choice(KHO_NHAC)
    NHAC = os.path.join(TMP, 'nhac-kho.wav')
    cat = 'silenceremove=start_periods=1:start_threshold=-45dB'
    run(['ffmpeg', '-y', '-v', 'error', '-i', chon, '-af', f'{cat},areverse,{cat},areverse', NHAC])
    log(f'Nhạc nền từ kho riêng: {os.path.basename(chon)}')
if not NHAC and KH.get('nhac') is not False and P.get('nhac', {}).get('tu_tao'):
    # không có nhạc riêng → tự tạo nhạc nền (không bản quyền); "nhac": false trong kế hoạch = không lót nhạc
    NHAC = tao_nhac(300, os.path.join(TMP, 'nhac-tu-tao.wav'), os.path.basename(GOC))
    log('Tự tạo nhạc nền (không bản quyền)')
if P.get('khop_nhip') and NHAC:  # cắt mỗi cảnh đúng vào phách nhạc
    nhip = tim_nhip(NHAC)
    if len(nhip) > 4:
        moi, t = [], 0.0
        ngan, dai_nhat = P.get('canh_ngan_nhat', 0.8), P.get('canh_dai_nhat', 3.5)
        for f, a, b, _ in segs:
            if la_anh(f):   # ảnh giữ đúng số giây kế hoạch đã ghi
                moi.append([f, a, b, t])
                t += b - a
                continue
            dai = min(b - a, dai_nhat)
            ok = [n - t for n in nhip if ngan <= n - t <= dai]
            if ok:
                dai = ok[-1]   # cảnh kết thúc đúng phách xa nhất còn vừa
            moi.append([f, a, fr(a + dai), t])
            t += fr(a + dai) - a
        segs = moi
THAN = t
END = fr(P.get('the_ket_giay', 2.5)) if KH.get('the_ket', True) and P.get('the_ket_giay', 2.5) > 0 else 0
TONG = THAN + END

# ---------- 2. lời nói -> chữ trên dòng thời gian mới ----------
SUA = {re.sub(r'[^\w]', '', k.lower()): v for k, v in KH.get('sua_chu', {}).items()}


def norm(x):
    return re.sub(r'[^\w]', '', x.lower())


def tts(gd):
    """Giọng đọc AI: edge-tts (miễn phí, cần mạng). Trả về (file mp3, danh sách chữ có giờ)."""
    if gd.get('file'):
        return duong(gd['file']), []
    try:
        import edge_tts
    except ImportError:
        raise SystemExit('Cần giọng đọc AI: python3 scripts/kiem_tra.py --cai edge-tts')
    mp3 = os.path.join(TMP, 'giong-doc.mp3')
    chu = []

    async def go():
        try:
            c = edge_tts.Communicate(gd['van_ban'], gd.get('giong', 'vi-VN-HoaiMyNeural'), rate=gd.get('toc_do', '+8%'),
                                     boundary='WordBoundary')
        except TypeError:  # edge-tts bản cũ
            c = edge_tts.Communicate(gd['van_ban'], gd.get('giong', 'vi-VN-HoaiMyNeural'), rate=gd.get('toc_do', '+8%'))
        with open(mp3, 'wb') as fh:
            async for m in c.stream():
                if m['type'] == 'audio':
                    fh.write(m['data'])
                elif m['type'] == 'WordBoundary':
                    s = m['offset'] / 1e7
                    chu.append([s, s + m['duration'] / 1e7, m['text']])
    asyncio.run(go())
    return mp3, chu


GIONG, TRE_GIONG = None, 0.3
words = []   # [giây mới, chữ, số đoạn trong kế hoạch]
if KH.get('giong_doc'):
    GIONG, wv = tts(KH['giong_doc'])
    words = [[TRE_GIONG + s, tu, 0] for s, e, cum in wv for tu in cum.split()]
elif PD.get('bat', True) and P.get('giu_tieng_goc', True):
    da_lay = set()
    for k, (f, a, b, ra) in enumerate(segs):
        # chỗ lặng vừa cắt ngay trước khúc này (cùng đoạn): máy nghe có khi ghi giờ cả chữ lọt vào đó, tiếng thật nằm ở khúc này
        lap = segs[k - 1][2] if k and SEG_DOAN[k - 1] == SEG_DOAN[k] and segs[k - 1][0] == f else \
            min(a, float(KH['doan'][SEG_DOAN[k]].get('tu', 0)))   # khúc đầu của đoạn: từ "tu" của đoạn
        for ws, we, x in (phan_tich_cua(f).get('loi_noi') or []):
            # máy nghe hay ghi giờ đầu chữ sớm hơn thật → chữ bắt đầu trong chỗ lặng đã cắt mà còn ≥ 0,1 giây tiếng trong khúc vẫn giữ
            if (SEG_DOAN[k], ws) not in da_lay and (a - 0.05 <= ws < b or (ws < a and min(we, b) - a >= 0.1) or lap <= ws < a):
                da_lay.add((SEG_DOAN[k], ws))
                words.append([ra + max(0, ws - a), x, SEG_DOAN[k]])
words.sort(key=lambda w: w[0])
# sửa chữ máy nghe sai, khoá được nhiều chữ ("dịch ứng" → "dị ứng"); khoá dài khớp trước
CUM_SUA = sorted(([norm(k) for k in k_.split()], v) for k_, v in KH.get('sua_chu', {}).items() if k_.split())
CUM_SUA.sort(key=lambda kv: -len(kv[0]))
moi, i = [], 0
while i < len(words):
    for ks, v in CUM_SUA:
        if [norm(w[1]) for w in words[i:i + len(ks)]] == ks:
            dau = re.sub(r'^.*?([,.?!]*)$', r'\1', words[i + len(ks) - 1][1])   # giữ dấu câu cuối cụm
            moi += [[words[min(i + j, i + len(ks) - 1)][0], x, words[i][2]] for j, x in enumerate(v.split())]
            if moi and v.split():
                moi[-1][1] += dau
            i += len(ks)
            break
    else:
        moi.append(words[i])
        i += 1
words = moi
for i in range(1, len(words)):
    words[i][0] = max(words[i][0], words[i - 1][0] + 0.12)
# chữ có hoa thường lẫn lộn (OKRs, iPhone) giữ nguyên kiểu viết, không viết hoa toàn bộ
DA_SUA = {norm(x) for v in SUA.values() for x in v.split() if any(c.isupper() for c in x[1:]) and not x.isupper()}
TEN_SUA = {norm(x) for v in SUA.values() for x in v.split() if x[:1].isupper()}   # chữ từ sua_chu (tên riêng) không coi là đầu câu
words = [w for w in words if w[0] < THAN - 0.1]

TU_GHEP = ['các bạn', 'chúng ta', 'mọi người', 'sử dụng', 'quan trọng', 'cực kỳ', 'ví dụ', 'sau đó', 'bây giờ', 'hôm nay',
           'chia sẻ', 'sản phẩm', 'giảm giá', 'miễn phí', 'chất lượng', 'giỏ hàng', 'đặt hàng', 'khách hàng', 'công việc',
           'bắt đầu', 'làm việc', 'tại sao', 'là gì', 'như thế', 'thế nào', 'vì vậy', 'cho nên', 'trở thành', 'nghìn đồng',
           'xã hội', 'nhân viên', 'phát triển', 'năng lực', 'giá trị', 'quản lý']
TU_GHEP += [v.lower() for v in SUA.values() if ' ' in v.strip()]
low = [norm(w[1]) for w in words]
hl, bind = [False] * len(low), [False] * len(low)
for lst, danh_dau in ((KH.get('tu_khoa', []) + P.get('tu_khoa', []), True), (TU_GHEP, False)):
    for p in lst:
        ps = [norm(x) for x in p.split()]
        for i in range(len(low) - len(ps) + 1):
            if low[i:i + len(ps)] == ps:
                for j in range(i, i + len(ps)):
                    hl[j] = hl[j] or danh_dau
                    if j < i + len(ps) - 1:
                        bind[j] = True
for i, w in enumerate(words):   # số tiền, phần trăm luôn nổi bật
    if re.search(r'\d', w[1]):
        hl[i] = True

toi_da = PD.get('toi_da_chu', 4)
# 1) cắt lời thành câu: ngắt ở đầu câu, dấu câu, ngừng > 1 giây, và LUÔN ngắt ở chỗ nối hai đoạn khác nhau của kế hoạch
cau, cur = [], []
for i, (ts, x, k) in enumerate(words):
    viet_tat = sum(ch.isupper() for ch in x) >= 2   # CEO, OKRs, KPI: không coi là đầu câu
    # tên riêng nhiều chữ (Việt Nam) và chữ lấy từ sua_chu (Claude) không coi là đầu câu
    cau_moi = x[:1].isupper() and not viet_tat and norm(x) not in TEN_SUA and not (i > 0 and words[i - 1][1][:1].isupper())
    if cur and (k != words[i - 1][2] or not bind[i - 1] and (cau_moi or ts - words[i - 1][0] > 1.0 or words[i - 1][1][-1] in '?,.!')):
        cau.append(cur)
        cur = []
    cur.append(i)
if cur:
    cau.append(cur)
# 2) chia đều mỗi câu thành cụm ≤ (toi_da - 1) đơn vị (từ ghép tính 1): 4 chữ → 2+2 thay vì 3+1, không để 1 chữ mồ côi
chunks = []
for c in cau:
    dv = []
    for i in c:
        if dv and i > 0 and bind[i - 1] and dv[-1][-1] == i - 1:
            dv[-1].append(i)
        else:
            dv.append([i])
    n = -(-len(dv) // max(1, toi_da - 1))
    j = 0
    for m in range(n):
        co = len(dv) // n + (1 if m < len(dv) % n else 0)
        chunks.append([i for u in dv[j:j + co] for i in u])
        j += co


def hien(x):
    x = x.rstrip(',.') if not x.endswith('?') else x
    return x.upper() if PD.get('in_hoa', True) and norm(x) not in DA_SUA else x


if '--chi-thoi-gian' in sys.argv:
    print(f'Thân video {THAN:.1f}s + thẻ kết {END:.1f}s = {TONG:.1f}s | {len(segs)} khúc')
    for c in chunks:
        print(f'{words[c[0]][0]:6.2f}  ' + ' '.join(hien(words[i][1]) for i in c))
    sys.exit()

N_ANH = sum(1 for s_ in segs if la_anh(s_[0]))
if N_ANH:
    CANH_BAO_ANH = (f'Video có {N_ANH}/{len(segs)} đoạn là ảnh tĩnh: video toàn ảnh tĩnh dễ bị TikTok coi là nội dung chất lượng thấp '
                    f'và hạn chế phân phối; nên xen thêm clip quay thật.')
    log('CẢNH BÁO: ' + CANH_BAO_ANH)
    ghi_canh_bao(CANH_BAO_ANH)


# ---------- 3. vẽ chữ ----------
def ve_chu(dr, x0, y, x, c, f, vien, mau_vien, bong):
    if bong:
        dr.text((x0 + 4, y + 7), x, font=f, fill=(0, 0, 0, 160), stroke_width=vien, stroke_fill=(0, 0, 0, 160))
    dr.text((x0, y), x, font=f, fill=c, stroke_width=vien, stroke_fill=mau_vien)


def ve_dong(dr, dong, f, y, vien, mau_vien, bong, rieng=None, viec=None):
    """rieng = {id(chữ): 'an' | tỉ lệ phóng}: chữ ẩn vẫn chiếm chỗ (bố cục đứng yên); chữ phóng được gom vào viec để vẽ sau."""
    sp = f.getlength(' ')
    rong = sum(f.getlength(tk[0]) for tk in dong) + sp * (len(dong) - 1)
    x0 = (W - rong) / 2
    for tk in dong:
        x, c = tk
        r = (rieng or {}).get(id(tk))
        if r is None:
            ve_chu(dr, x0, y, x, c, f, vien, mau_vien, bong)
        elif r != 'an':
            viec.append((x0, y, x, c, r))
        x0 += f.getlength(x) + sp


def chia_dong(toks, f, toi_da_rong):
    """Xuống dòng cho cân: giữ số dòng ít nhất nhưng các dòng dài gần bằng nhau (tránh 1 chữ mồ côi ở dòng cuối)."""
    dong = _tham(toks, f, toi_da_rong)
    if len(dong) > 1:
        sp = f.getlength(' ')
        rong = toi_da_rong
        while rong > 100:
            thu = _tham(toks, f, rong - 20)
            if len(thu) > len(dong):
                break
            rong -= 20
            dong = thu
    return dong


def _tham(toks, f, toi_da_rong):
    sp = f.getlength(' ')
    dong, cur = [], []
    for tk in toks:
        thu = cur + [tk]
        if cur and sum(f.getlength(x) for x, _ in thu) + sp * (len(thu) - 1) > toi_da_rong:
            dong.append(cur)
            cur = [tk]
        else:
            cur = thu
    return dong + [cur] if cur else dong


def ve_khoi(toks, co, y_tam, vien, mau_vien, bong=True, nen=None, xoay=0, mat=None, rieng=None):
    """Vẽ 1 khối chữ (nhiều màu) vào ảnh trong suốt cỡ khung, tự xuống dòng và thu nhỏ cho vừa vùng an toàn.
    mat = (đỉnh mặt, đáy cằm): chữ không được đè lên khoảng này → thử dưới cằm, rồi trên đầu, chật thì thu nhỏ chữ.
    Trả về (ảnh, vị trí: 'giua' | 'duoi' | 'tren' | 'de')."""
    rong_toi_da = W - 2 * P.get('le', 90)
    tren_cung, day = H * 0.09, H * 0.8   # trên 9%: thanh "Đang theo dõi | Dành cho bạn"; dưới 80%: tên kênh, chú thích TikTok
    while True:
        f = ImageFont.truetype(FONT, co)
        dong = chia_dong(toks, f, rong_toi_da)
        lh = int(co * 1.2)
        cao = lh * len(dong)
        if co > 40 and len(dong) > 3:
            co = int(co * 0.88)
            continue
        y0, vt = int(y_tam - cao / 2), 'giua'
        if mat:
            ft, fb = mat
            if not (y0 + cao < ft - 16 or y0 > fb + 16):          # chỗ mặc định đè lên mặt
                if fb + 24 + cao <= day:
                    y0, vt = int(fb + 24), 'duoi'
                elif ft - 24 - cao >= tren_cung:
                    y0, vt = int(ft - 24 - cao), 'tren'
                elif co > 56:
                    co = int(co * 0.9)
                    continue
                else:
                    y0, vt = int(day - cao), 'de'
        break
    y0 = int(min(max(y0, tren_cung), day - cao))
    y_tam = y0 + cao / 2
    lop = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(lop)
    if nen:
        sp = f.getlength(' ')
        rong = max(sum(f.getlength(x) for x, _ in d) + sp * (len(d) - 1) for d in dong)
        dr.rounded_rectangle(((W - rong) / 2 - 36, y0 - 22, (W + rong) / 2 + 36, y0 + lh * len(dong) + 14), radius=28, fill=nen)
    viec = []
    for i, d in enumerate(dong):
        ve_dong(dr, d, f, y0 + i * lh, vien, mau_vien, bong and not nen, rieng, viec)
    for x0, y, x, c, tl in viec:   # chữ "bật nảy": vẽ riêng rồi phóng quanh tâm chữ
        rg, pad = int(f.getlength(x)), 40
        o = Image.new('RGBA', (rg + 2 * pad, lh + 2 * pad), (0, 0, 0, 0))
        ve_chu(ImageDraw.Draw(o), pad, pad, x, c, f, vien, mau_vien, bong and not nen)
        o = o.resize((int(o.width * tl), int(o.height * tl)), Image.LANCZOS)
        lop.alpha_composite(o, (int(x0 + rg / 2 - o.width / 2), int(y + lh / 2 - o.height / 2)))
    if xoay:
        lop = lop.rotate(xoay, resample=Image.BICUBIC, center=(W / 2, y_tam))
    return lop, vt


os.makedirs(os.path.join(TMP, 'cap'), exist_ok=True)
trong = os.path.join(TMP, 'cap', 'trong.png')
Image.new('RGBA', (W, H), (0, 0, 0, 0)).save(trong)
mau_chu_pd = mau(PD['mau']) if PD.get('mau') else CHU
mau_vien_pd = mau(PD['mau_vien']) if PD.get('mau_vien') else (0, 0, 0, 255)
nen_pd = mau(PD['nen'][:7], int(PD['nen'][7:9] or 'ff', 16)) if PD.get('nen') else None
y_pd = int(H * float(KH.get('vi_tri_phu_de') or PD.get('vi_tri', 0.69)))   # kế hoạch dời được khi phụ đề che mặt
muc = []   # (tên ảnh, giây hiện)

# phóng to / thu nhỏ xen kẽ: tính trước để biết mặt nằm đâu khi đặt phụ đề
khung = P.get('khung', 'cat')
PODCAST = khung == 'podcast' or KH.get('bo_cuc') == 'podcast'   # video ngang: khung to giữa, tiêu đề cố định trên, phụ đề dưới khung
TV = [bool(KH['doan'][k].get('khung_tv')) and not PODCAST for k in SEG_DOAN]   # khúc nào nằm trong khung TV cũ
doi = P.get('doi_khung_giay', 0)
ZS, z, moc = [], 1.0, 0.0
for f, a, b, ra in segs:
    if doi and ra - moc >= doi:
        z = P.get('zoom', 1.2) if z == 1.0 else 1.0
        moc = ra
    ZS.append(z)
_TT = {}


def giay_hien_dan(bd, kt):
    return min(0.6 * (kt - bd), 2.0)


def hop_pod(f):
    """Khung video của bố cục podcast -> (rộng, cao, x, y). Mặc định cắt giữa thành 1080x900 để mặt người nói to, lấp kín màn;
    "giu_ngang": true thì giữ nguyên khung ngang (video 2 người ngồi hai bên, cắt giữa sẽ mất người)."""
    if not KH.get('giu_ngang'):
        return W, 900, 0, int(H * 0.22)   # trên khung chừa dải 9%–22% cho tiêu đề (9% đầu là thanh TikTok)
    tt = thong_tin_anh(f, 3) if la_anh(f) else thong_tin(f)
    sc = min(W / tt['rong'], 1000 / tt['cao'])
    bw, bh = int(tt['rong'] * sc) // 2 * 2, int(tt['cao'] * sc) // 2 * 2
    return bw, bh, (W - bw) // 2, int(H * 0.40 - bh / 2)


if PODCAST:   # phụ đề nằm ngay dưới khung video, nhỏ hơn; không né mặt
    y_pd = min(max(hop_pod(f)[3] + hop_pod(f)[1] for f, _, _, _ in segs) + 100, int(H * 0.78))


def mat_luc(t1, t2):
    """(đỉnh mặt cao nhất, đáy cằm thấp nhất) trong khoảng t1–t2 của video mới; không thấy mặt thì None."""
    if PODCAST:
        return None
    if any(float(c['tu']) < t2 and float(c['den']) > t1 for c in KH.get('chen_anh', [])):
        return None   # đang chiếu ảnh minh hoạ phủ kín khung: mặt người nói bị che, phụ đề về chỗ mặc định
    ds = []
    for i, (f, a, b, ra) in enumerate(segs):
        if ra < t2 and ra + (b - a) > t1 and not TV[i]:
            pt = phan_tich_cua(f)
            mat = pt.get('mat') if pt.get('file') == os.path.abspath(f) else None
            if mat:
                tt = _TT.setdefault(f, thong_tin(f))
                k = khung_mat(mat, a + max(t1, ra) - ra, tt['rong'], tt['cao'], khung, ZS[i])
                if k:
                    ds.append(k)
    return (min(k[0] for k in ds), max(k[1] for k in ds)) if ds else None


def chu_tren_luc(t1, t2):
    """Có chữ đặt sẵn ở nửa trên khung (câu mở đầu, tiêu đề) đang hiện trong t1–t2 không."""
    return any(float(c.get('tu', 0)) < t2 and (THAN if c.get('den', 'het') == 'het' else float(c['den'])) > t1
               and P.get('chu', {}).get(c.get('kieu', 'nhan'), {}).get('vi_tri', 0.2) < 0.45 for c in KH.get('chu', []))


def them(ten, du):
    if du > 0.001:
        muc.append((ten, du))


PS = [[norm(x) for x in p.split()] for p in KH.get('phat_sang', [])[:2]]


def co_sang(c):
    """Cụm phụ đề c (danh sách chỉ số chữ) có chứa nguyên cụm trong phat_sang không."""
    ws = [low[i] for i in c]
    return any(p and ws[i:i + len(p)] == p for p in PS for i in range(len(ws)))


def phat_sang(lop, k):
    """Quầng sáng màu nhấn (bản nhoè của chữ) nằm sau chữ + vài ngôi sao lấp lánh quanh khối chữ."""
    a = lop.getchannel('A')
    box = a.getbbox()
    if not box:
        return lop
    g = Image.new('RGBA', lop.size, NHAN[:3] + (0,))
    g.putalpha(a.filter(ImageFilter.GaussianBlur(24)).point(lambda v: min(255, int(v * 2.4))))
    out = Image.alpha_composite(g, lop)
    dr, rnd = ImageDraw.Draw(out), random.Random(k)
    x1, y1, x2, y2 = box
    vi_tri = [(rnd.randint(x1, x2), y1 - rnd.randint(30, 70)) for _ in range(3)] + \
             [(rnd.randint(x1, x2), y2 + rnd.randint(25, 60)) for _ in range(2)] + [(x2 + 40, (y1 + y2) // 2), (x1 - 40, (y1 + y2) // 2)]
    for q, (cx, cy) in enumerate(vi_tri):
        r, cm = rnd.randint(16, 36), q % 2 and NHAN or (255, 255, 255, 255)
        d = r * 0.2
        dr.polygon([(cx, cy - r), (cx + d, cy - d), (cx + r, cy), (cx + d, cy + d), (cx, cy + r), (cx - d, cy + d), (cx - r, cy), (cx - d, cy - d)], fill=cm)
    return out


truoc = 0.0
for k, c in enumerate(chunks):
    bd = words[c[0]][0]
    sau = words[chunks[k + 1][0]][0] if k + 1 < len(chunks) else THAN
    kt = min(sau, bd + 2.4, THAN)
    if kt - bd < 0.05:
        continue
    them('trong.png', bd - truoc)
    to = any(hl[i] for i in c) and PD.get('co_to') and len(c) <= 2
    co = PD.get('co_to', 118) if to else PD.get('co', 84)
    co = int(co * 0.7) if PODCAST else co
    if PD.get('kieu') == 'karaoke':   # tô màu từng chữ đang đọc
        for j, i in enumerate(c):
            t1 = bd if j == 0 else words[i][0]
            t2 = words[c[j + 1]][0] if j + 1 < len(c) else kt
            toks = [(hien(words[m][1]), NHAN if m == i else mau_chu_pd) for m in c]
            p = f'k{k:03d}_{j}.png'
            lop, vt = ve_khoi(toks, co, y_pd, PD.get('vien', 8), mau_vien_pd, PD.get('bong', True), nen_pd, mat=mat_luc(t1, t2))
            if vt == 'tren' and chu_tren_luc(t1, t2):   # lên trên đầu mà đang có câu mở đầu ở đó → nhường câu mở đầu
                p = 'trong.png'
            else:
                (phat_sang(lop, k * 10 + j) if co_sang(c) else lop).save(os.path.join(TMP, 'cap', p))
            them(p, t2 - t1)
    else:
        toks = [(hien(words[i][1]), NHAN if (hl[i] or to) else mau_chu_pd) for i in c]
        p = f'c{k:03d}.png'
        lop, vt = ve_khoi(toks, co, y_pd, PD.get('vien', 9), mau_vien_pd, PD.get('bong', True), nen_pd,
                          xoay=3 if to and PD.get('nghieng_chu_to', True) else 0, mat=mat_luc(bd, kt))
        if vt == 'tren' and chu_tren_luc(bd, kt):   # lên trên đầu mà đang có câu mở đầu ở đó → nhường câu mở đầu
            p = 'trong.png'
        else:
            (phat_sang(lop, k) if co_sang(c) else lop).save(os.path.join(TMP, 'cap', p))
        them(p, kt - bd)
    truoc = kt
them('trong.png', TONG - truoc + 1)
with open(os.path.join(TMP, 'cap', 'list.txt'), 'w', encoding='utf-8') as fh:
    fh.write('ffconcat version 1.0\n')
    for p, du in muc:
        fh.write(f"file '{p}'\nduration {du:.3f}\n")
    fh.write("file 'trong.png'\n")

# chữ đặt sẵn (tiêu đề mở đầu, giá, lời kêu gọi...)
lop_chu = []
for k, c in enumerate(KH.get('chu', [])):
    kieu = P.get('chu', {}).get(c.get('kieu', 'nhan'), {})
    bd = float(c.get('tu', 0))
    kt = THAN if c.get('den', 'het') == 'het' else min(float(c['den']), THAN)
    nen = {'nhan': NHAN, 'chinh': CHINH}.get(kieu.get('nen')) if kieu.get('nen') else None
    mc = {'nhan': NHAN, 'chinh': CHINH}.get(kieu.get('mau'), CHU)
    tk_nhan = {norm(x) for q in KH.get('tu_khoa', []) + P.get('tu_khoa', []) for x in q.split()}
    dan = c.get('kieu') == 'mo_dau' and c.get('hien_dan', True) is not False   # câu mở đầu hiện dần từng chữ
    kw = [dan and norm(x) in tk_nhan for x in c['noi_dung'].split()]
    toks = [(x, NHAN if k_ else mc) for x, k_ in zip(c['noi_dung'].split(), kw)]
    p = os.path.join(TMP, f'chu{k}.png')
    co_c, vt_c = kieu.get('co', 92), kieu.get('vi_tri', 0.2)
    if PODCAST and c.get('kieu') == 'mo_dau':   # podcast: câu mở đầu nằm ở dải tiêu đề phía trên khung, không đè mặt
        co_c, vt_c = min(co_c, 76), 0.16
    m = None if PODCAST or not 0.3 <= vt_c <= 0.6 else mat_luc(bd, kt)
    de = lambda v: m and m[0] - 16 < H * v + co_c * 0.7 and m[1] + 16 > H * v - co_c * 0.7
    if de(vt_c):   # chữ giữa khung (giá, câu lớn) đè mặt → thử dưới cằm (còn trên phụ đề), không được thì lên trên:
        vt_c = 0.6 if not de(0.6) else 0.17   # mặt kín khung thì đè trán còn hơn đè mắt mũi miệng
    ve = lambda rieng=None: ve_khoi(toks, co_c, int(H * vt_c), kieu.get('vien', 0 if nen else 8),
                                    (0, 0, 0, 255), nen=nen, xoay=kieu.get('xoay', 0), rieng=rieng)[0]
    if not dan:
        ve().save(p)
        lop_chu.append((p, bd, kt, None))
        continue
    # các chữ hiện lần lượt đều nhau trong min(60% thời lượng, 2 giây); chữ từ khoá màu nhấn và "bật nảy" 1,25 → 1,0 trong 0,2 giây
    n, win, sk = len(toks), giay_hien_dan(bd, kt), []
    for i, tk in enumerate(toks):
        ti = bd + i * win / n
        if kw[i]:
            sk += [(ti + q * 0.067, i, tl) for q, tl in enumerate((1.25, 1.17, 1.08))] + [(ti + 0.2, i, 1.0)]
        else:
            sk.append((ti, i, 1.0))
    ds_h = [('cap/trong.png', bd)] if bd > 0.001 else []
    for q, (ti, i, tl) in enumerate(sk):
        rieng = {id(t): 'an' for t in toks[i + 1:]}
        if tl != 1.0:
            rieng[id(toks[i])] = tl
        ve(rieng).save(os.path.join(TMP, f'hd{k}_{q}.png'))
        ds_h.append((f'hd{k}_{q}.png', (sk[q + 1][0] if q + 1 < len(sk) else TONG + 1) - ti))
    with open(os.path.join(TMP, f'hd{k}.txt'), 'w', encoding='utf-8') as fh:
        fh.write('ffconcat version 1.0\n' + ''.join(f"file '{x}'\nduration {du:.3f}\n" for x, du in ds_h) + f"file '{ds_h[-1][0]}'\n")
    lop_chu.append((p, bd, kt, os.path.join(TMP, f'hd{k}.txt')))

if PODCAST:
    if KH.get('tieu_de_co_dinh'):   # 2 dòng cố định suốt thân video: dòng 1 trắng, dòng 2 màu nhấn; tự thu nhỏ/xuống dòng cho vừa 90% bề rộng
        for co in range(96, 36, -4):
            f = ImageFont.truetype(FONT, co)
            khoi = [(d, mc) for x, mc in zip(KH['tieu_de_co_dinh'][:2], ((255, 255, 255, 255), NHAN)) for d in chia_dong([(w, mc) for w in x.split()], f, W * 0.9)]
            if int(co * 1.2) * len(khoi) <= H * 0.12:
                break
        lop = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        y0 = max(int(H * 0.16 - int(co * 1.2) * len(khoi) / 2), int(H * 0.09))
        for i, (d, _) in enumerate(khoi):
            ve_dong(ImageDraw.Draw(lop), d, f, y0 + i * int(co * 1.2), 7, (0, 0, 0, 255), True)
        lop.save(os.path.join(TMP, 'tieu-de.png'))
        # câu mở đầu chiếm chỗ tiêu đề trong vài giây đầu: tiêu đề cố định hiện sau đó, không chồng chữ
        bd_td = max([(THAN if c.get('den', 'het') == 'het' else min(float(c['den']), THAN)) for c in KH.get('chu', []) if c.get('kieu') == 'mo_dau' and float(c.get('tu', 0)) < 0.5] or [0])
        lop_chu.append((os.path.join(TMP, 'tieu-de.png'), bd_td, THAN, None))
    if KH.get('the_ten'):   # thẻ tên người nói: góc dưới trái khung video, 3 giây đầu
        bw, bh, bx, by = hop_pod(segs[0][0])
        f = ImageFont.truetype(FONT, 40)
        rg = int(f.getlength(KH['the_ten'].upper()))
        lop = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(lop)
        dr.rounded_rectangle((bx + 28, by + bh - 100, bx + 28 + rg + 44, by + bh - 28), radius=18, fill=NHAN)
        dr.text((bx + 50, by + bh - 91), KH['the_ten'].upper(), font=f, fill=CHINH)
        lop.save(os.path.join(TMP, 'the-ten.png'))
        lop_chu.append((os.path.join(TMP, 'the-ten.png'), 0, min(3.0, THAN), None))

# ---------- 4. dựng từng khúc hình ----------
os.makedirs(os.path.join(TMP, 'khuc'), exist_ok=True)
ds = []
for i, (f, a, b, ra) in enumerate(segs):
    tt = thong_tin_anh(f, b - a) if la_anh(f) else thong_tin(f)
    z = ZS[i]
    zoom = f',crop=iw/{z}:ih/{z}:(iw-ow)/2:(ih-oh)*0.35,scale={W}:{H}' if z != 1.0 else ''
    hau = ''   # vlog: mỗi cảnh mở đầu bằng cú phóng 1,08 → 1,0 trong 0,25 giây (cắt cứng đúng phách, không loé trắng); "mau_sac": "am" = tông ấm nhẹ
    if P.get('lam_sang'):   # clip quay tối: nâng gamma (không đẩy vùng sáng nên không cháy) đưa độ sáng trung bình về ~0,40
        sang = do_sang(f, a, b)
        if sang is not None and 0.01 < sang < NGUONG_TOI:
            g = min(GAMMA_TOI_DA, math.log(sang) / math.log(DICH_SANG))
            hau += f',eq=gamma={g:.2f}'
            log(f'Làm sáng {os.path.basename(f)} (độ sáng {sang:.2f} → gamma {g:.2f})')
    if P.get('nhan_canh'):
        gt = '(1+0.08*max(0,1-t/0.25))'
        hau += f",scale=w='trunc({W}*{gt}/2)*2':h='trunc({H}*{gt}/2)*2':eval=frame,crop={W}:{H}"
    if P.get('mau_sac') == 'am':
        hau += ',eq=saturation=1.08:contrast=1.04,colorbalance=rs=0.05:bs=-0.06:rm=0.04:bm=-0.05'
    nen_hex = '0x%02x%02x%02x' % CHINH[:3]
    tv_png = None
    if TV[i]:   # khung TV cũ: video ~86% bề rộng, viền dày bo góc, vạch quét + tối góc, nền tối
        bw, bh = tt['rong'], tt['cao']
        sc = min(930 / bw, 1500 / bh)
        bw, bh = int(bw * sc) // 2 * 2, int(bh * sc) // 2 * 2
        x0, y0 = (W - bw) // 2, (H - bh) // 2
        tv_png = os.path.join(TMP, f'tv{bw}x{bh}.png')
        if not os.path.exists(tv_png):
            tv = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(tv)
            d.rounded_rectangle((x0 - 52, y0 - 52, x0 + bw + 52, y0 + bh + 52), radius=96, fill=(38, 34, 31, 255), outline=(92, 84, 76, 255), width=6)
            d.rounded_rectangle((x0 - 14, y0 - 14, x0 + bw + 14, y0 + bh + 14), radius=52, fill=(8, 8, 8, 255))
            man = Image.new('RGBA', (bw, bh), (0, 0, 0, 0))   # kính màn hình: vạch quét nhẹ + tối dần ra góc
            ys, xs = np.mgrid[0:bh, 0:bw]
            r2 = ((xs - bw / 2) / (bw / 2)) ** 2 + ((ys - bh / 2) / (bh / 2)) ** 2
            al = np.clip(r2 - 0.45, 0, 1) * 170 + (ys % 4 < 2) * 34
            man.putalpha(Image.fromarray(np.clip(al, 0, 255).astype(np.uint8)))
            lo = Image.new('L', (bw, bh), 0)
            ImageDraw.Draw(lo).rounded_rectangle((0, 0, bw - 1, bh - 1), radius=40, fill=255)
            hole = Image.new('L', (W, H), 255)
            hole.paste(0, (x0, y0), lo)
            tv.putalpha(Image.fromarray(np.minimum(np.array(tv.getchannel('A')), np.array(hole))))
            kinh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            kinh.paste(man, (x0, y0))
            kinh.putalpha(Image.fromarray(np.minimum(np.array(kinh.getchannel('A')), 255 - np.array(hole))))
            Image.alpha_composite(tv, kinh).save(tv_png)
        vf = (f'[0:v]scale={bw}:{bh},setsar=1,fps={FPS}[fg];color=c=0x0b0b0d:s={W}x{H}:r={FPS}[bg];[bg][fg]overlay={x0}:{y0}:shortest=1[m];'
              f'[m][NT:v]overlay=0:0:shortest=1,setsar=1[v]')
    elif PODCAST:   # khung video to giữa trên nền màu chính; zoom chỉ cắt trong khung video
        bw, bh, x0, y0 = hop_pod(f)
        zc = f',crop=iw/{z}:ih/{z}:(iw-ow)/2:(ih-oh)*0.35,scale={bw}:{bh}' if z != 1.0 else ''
        vf = (f'[0:v]scale={bw}:{bh}:force_original_aspect_ratio=increase,crop={bw}:{bh}{zc},setsar=1,fps={FPS}[fg];color=c={nen_hex}:s={W}x{H}:r={FPS}[bg];[bg][fg]overlay={x0}:{y0}:shortest=1,setsar=1[v]')
    elif khung == 'nen-mo' and abs(tt['rong'] / tt['cao'] - W / H) > 0.05:
        vf = (f'[0:v]split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=40:4,eq=brightness=-0.1[bg];'
              f'[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2{zoom}{hau},setsar=1,fps={FPS}[v]')
    else:
        vf = f'[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}{zoom}{hau},setsar=1,fps={FPS}[v]'
    n = max(1, round((b - a) * FPS))
    dur = n / FPS
    anh = la_anh(f)
    if anh:   # ảnh → cảnh chuyển động chậm (zoom vào / zoom ra / lia ngang, xen kẽ); khung "nen-mo" thì ảnh lệch tỉ lệ nằm giữa nền mờ
        so_anh = sum(1 for k_ in range(i) if la_anh(segs[k_][0]))
        cd = ('zoom_in', 'zoom_out', 'lia')[so_anh % 3]
        zz = {'zoom_out': f'1.15-0.15*on/{n}', 'lia': '1.15'}.get(cd, f'1+0.15*on/{n}')
        xx = f'(iw-iw/zoom)*on/{n}' if cd == 'lia' else 'iw/2-(iw/zoom/2)'
        if khung == 'nen-mo' and abs(tt['rong'] / tt['cao'] - W / H) > 0.05:
            goc_v = (f'[0:v]split[a][b];[a]scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2},boxblur=80:4,eq=brightness=-0.1[bg];'
                     f'[b]scale={W * 2}:{H * 2}:force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2')
        else:
            goc_v = f'[0:v]scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2}'
        vf = f"{goc_v},zoompan=z='{zz}':x='{xx}':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS}{hau},setsar=1,fps={FPS}[v]"
    if tt['co_tieng'] and P.get('giu_tieng_goc', True):
        af = f';[0:a]aresample=48000,{CAN[i]}afade=t=in:d={FADE_NOI},afade=t=out:st={max(0, dur - FADE_NOI):.3f}:d={FADE_NOI}[a]'
        vao = ['-ss', f'{a:.3f}', '-t', f'{dur:.3f}', '-i', f]
    else:
        af = ';[1:a]anull[a]'
        vao = (['-loop', '1', '-framerate', str(FPS), '-t', f'{dur:.3f}', '-i', f] if anh else ['-ss', f'{a:.3f}', '-t', f'{dur:.3f}', '-i', f]) + \
              ['-f', 'lavfi', '-t', f'{dur:.3f}', '-i', 'anullsrc=r=48000:cl=stereo']
    if tv_png:
        vao += ['-loop', '1', '-framerate', str(FPS), '-i', tv_png]
        vf = vf.replace('NT:v', f"{vao.count('-i') - 1}:v")
    p = os.path.join(TMP, 'khuc', f'k{i:03d}.mov')
    run(['ffmpeg', '-y', '-v', 'error'] + vao + ['-filter_complex', vf + af, '-map', '[v]', '-map', '[a]',
                                              '-frames:v', str(n)] + ENC + APCM + ['-t', f'{dur:.3f}', p])
    ds.append(p)

if END:   # thẻ kết từ hồ sơ thương hiệu
    the = Image.new('RGBA', (W, H), CHINH)
    y = int(H * 0.30)
    if TH.get('logo') and os.path.exists(os.path.expanduser(TH['logo'])):
        lg = Image.open(os.path.expanduser(TH['logo'])).convert('RGBA')
        lg.thumbnail((520, 520))
        the.alpha_composite(lg, ((W - lg.width) // 2, y - lg.height // 2))
        y += lg.height // 2 + 140
    if TH.get('ten'):
        the.alpha_composite(ve_khoi([(x, CHU) for x in TH['ten'].split()], 96, y, 0, (0, 0, 0, 255), bong=False)[0])
        y += 230
    the.alpha_composite(ve_khoi([(x, CHINH) for x in TH['cau_ket'].upper().split()], 64, y, 0, (0, 0, 0, 255), nen=NHAN)[0])
    pthe = os.path.join(TMP, 'the-ket.png')
    the.convert('RGB').save(pthe)
    n = round(END * FPS)
    p = os.path.join(TMP, 'khuc', 'the-ket.mov')
    run(['ffmpeg', '-y', '-v', 'error', '-loop', '1', '-i', pthe, '-f', 'lavfi', '-t', f'{END:.3f}', '-i', 'anullsrc=r=48000:cl=stereo',
         '-filter_complex', f"[0:v]scale=2160:3840,zoompan=z='1+0.03*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s={W}x{H}:fps={FPS},"
         f"fade=t=in:st=0:d=0.3,setsar=1[v]", '-map', '[v]', '-map', '1:a', '-frames:v', str(n)] + ENC + APCM + ['-t', f'{END:.3f}', p])
    ds.append(p)
with open(os.path.join(TMP, 'khuc', 'list.txt'), 'w', encoding='utf-8') as fh:
    fh.writelines(f"file '{duong_ff(x)}'\n" for x in ds)
nen_vid = os.path.join(TMP, 'nen.mov')
run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', os.path.join(TMP, 'khuc', 'list.txt'), '-c', 'copy', nen_vid])

# ---------- 5. ghép chữ + tiếng ----------
vao = ['-i', nen_vid, '-f', 'concat', '-safe', '0', '-i', os.path.join(TMP, 'cap', 'list.txt')]
fc = [f'[1:v]fps={FPS},format=rgba[cap]']
truoc_v = '[0:v]'
# ảnh minh hoạ chèn xen (nằm dưới chữ đặt sẵn và phụ đề): tiếng vẫn chạy, hình cắt sang ảnh, ảnh luôn chuyển động
ANH = [c for c in KH.get('chen_anh', []) if float(c['tu']) < THAN]
for j, c in enumerate(ANH):
    bd = float(c['tu'])
    du = min(float(c['den']), THAN) - bd
    n = max(1, round(du * FPS))
    cd = c.get('chuyen_dong') or ('zoom_in', 'zoom_out', 'lia')[j % 3]
    zz = {'zoom_out': f'1.15-0.15*on/{n}', 'lia': '1.15'}.get(cd, f'1+0.15*on/{n}')
    xx = f'(iw-iw/zoom)*on/{n}' if cd == 'lia' else 'iw/2-(iw/zoom/2)'
    fc.append(f"[{2 + len(lop_chu) + j}:v]scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2},"
              f"zoompan=z='{zz}':x='{xx}':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS},setsar=1,setpts=PTS-STARTPTS+{bd:.3f}/TB[anh{j}]")
    fc.append(f'{truoc_v}[anh{j}]overlay=0:0:eof_action=pass[va{j}]')
    truoc_v = f'[va{j}]'
for k, (p, bd, kt, ds_h) in enumerate(lop_chu):
    if ds_h:   # chữ hiện dần: chuỗi ảnh theo danh sách ffconcat
        vao += ['-f', 'concat', '-safe', '0', '-i', ds_h]
        fc.append(f'[{2 + k}:v]fps={FPS},format=rgba[hd{k}]')
        nhan_v = f'[hd{k}]'
    else:
        vao += ['-loop', '1', '-t', f'{TONG:.3f}', '-i', p]
        nhan_v = f'[{2 + k}:v]'
    fc.append(f"{truoc_v}{nhan_v}overlay=0:0:enable='between(t,{bd:.3f},{kt - 0.02:.3f})'[v{k}]")
    truoc_v = f'[v{k}]'
for c in ANH:
    du = min(float(c['den']), THAN) - float(c['tu'])
    vao += ['-loop', '1', '-framerate', str(FPS), '-t', f'{du:.3f}', '-i', duong(c['anh'])]
fc.append(f'{truoc_v}[cap]overlay=0:0:eof_action=pass,format=yuv420p[vout]')
idx = 2 + len(lop_chu) + len(ANH)
co_loi = bool(words) or bool(GIONG)

# ---- tiếng: xử lý từng lớp → đo độ to → trộn (nhạc tự hạ khi có giọng) → chuẩn hoá 2 lượt (đo rồi áp) ----
# Đích: -14 LUFS tích hợp, đỉnh thật -1,5 dBTP (sau nén AAC vẫn ≤ -1). TikTok/Meta không công bố số riêng; -14 LUFS / -1 dBTP là chuẩn ngành.
AT = P.get('am_thanh', {})
LUFS, DINH = float(AT.get('to_lufs', -14)), float(AT.get('dinh_db', -1.5))
CHUOI_GIONG = f"highpass=f={AT.get('loc_thap_hz', 80)}"   # chỉ cắt ù; KHÔNG chỉnh EQ/nén giọng (Đạt nghe 15/12: nén + tăng 3,2 kHz làm giọng mất tự nhiên)


def ff_tieng(vao_a, loc, ra):
    """ra = [(nhãn, file)]: mỗi nhãn của bộ lọc ghi ra 1 file wav float."""
    maps = [x for nhan, p in ra for x in ('-map', nhan, '-c:a', 'pcm_f32le', '-ar', '48000', p)]
    run(['ffmpeg', '-y', '-v', 'error'] + vao_a + ['-filter_complex', loc] + maps)


def do_to(wav):
    """Đo loudnorm lượt 1 → dict (input_i, input_tp, input_lra, input_thresh, target_offset); None nếu im lặng/không đo được."""
    r = run(['ffmpeg', '-hide_banner', '-nostats', '-i', wav, '-af', f'loudnorm=I={LUFS}:TP={DINH}:LRA=11:print_format=json', '-f', 'null', '-'])
    m = re.search(r'\{[^{}]*"input_i"[^{}]*\}', r.stderr, re.S)
    try:
        d = {k: float(v) for k, v in json.loads(m.group(0)).items() if k != 'normalization_type'}
    except (AttributeError, ValueError):
        return None
    return d if all(math.isfinite(d.get(k, float('nan'))) for k in ('input_i', 'input_tp', 'input_lra', 'input_thresh')) else None


def chinh_to(wav):
    """dB cần tăng/giảm để lớp tiếng này về mức đích (0 nếu không đo được)."""
    d = do_to(wav)
    return max(-30.0, min(30.0, LUFS - d['input_i'])) if d else 0.0


lop_tieng = []   # (file wav, vai: 'giong' | 'moi_truong' | 'nhac', dB chỉnh về đích)
if P.get('giu_tieng_goc', True):
    w = os.path.join(TMP, 'tieng-goc.wav')
    ff_tieng(['-i', nen_vid], f'[0:a]{CHUOI_GIONG}[o]', [('[o]', w)])
    lop_tieng.append((w, 'giong' if co_loi else 'moi_truong', chinh_to(w)))
if GIONG:
    w = os.path.join(TMP, 'tieng-giong-doc.wav')
    ms = int(TRE_GIONG * 1000)
    ff_tieng(['-i', GIONG], f'[0:a]adelay={ms}|{ms},aresample=48000,{CHUOI_GIONG}[o]', [('[o]', w)])
    lop_tieng.append((w, 'giong', chinh_to(w)))
if NHAC:
    w = os.path.join(TMP, 'tieng-nhac.wav')
    ff_tieng(['-stream_loop', '-1', '-i', NHAC], f'[0:a]atrim=duration={TONG:.3f},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,'
             f'afade=t=out:st={max(0, TONG - 1.2):.3f}:d=1.2[o]', [('[o]', w)])
    lop_tieng.append((w, 'nhac', chinh_to(w)))

TIENG_THO = os.path.join(TMP, 'tieng-tho.wav')
DO_FINAL = None
if lop_tieng:
    vao_a, fa, giong, khac, nhac_k = [], [], [], [], None
    for k, (w, vai, db) in enumerate(lop_tieng):
        vao_a += ['-i', w]
        if vai == 'nhac':
            nhac_k = k
            continue
        # giọng: chỉnh độ to kiểu mềm như bản 1.3 (Đạt nghe 15/12: tăng thẳng rồi chặn đỉnh gắt làm giọng bẹt, kém tự nhiên)
        chinh = f'loudnorm=I={LUFS}:TP={DINH}:LRA=9' if vai == 'giong' else f'volume={db:.2f}dB'
        fa.append(f'[{k}:a]{chinh}' + (',volume=0.6' if vai == 'moi_truong' else '') + f'[l{k}]')
        (giong if vai == 'giong' else khac).append(f'[l{k}]')
    ra, ha = [('[mix]', TIENG_THO)], False
    if nhac_k is not None:
        cfg = P.get('nhac', {})
        am, khi = cfg.get('am_luong', 0.18), cfg.get('khi_khong_loi', 0.7)
        ha = bool(giong) and cfg.get('ha_khi_co_giong', False) and am < khi
        nen = khi if (ha or not giong) else am   # hạ tự động: nền = mức "khi không lời", sidechain kéo xuống am_luong khi có giọng
        fa.append(f'[{nhac_k}:a]volume={lop_tieng[nhac_k][2]:.2f}dB,volume={nen}[nb]')
    if giong:
        fa.append(''.join(giong) + (f'amix=inputs={len(giong)}:normalize=0:duration=longest' if len(giong) > 1 else 'anull') +
                  (',asplit=2[gm][gs]' if ha else '[gm]'))
        khac.append('[gm]')
    if nhac_k is not None and ha:
        sau = 20 * math.log10(khi / am)   # cần hạ bao nhiêu dB khi có giọng
        nguong = max(0.001, min(1.0, 10 ** ((-9 - sau * 8 / 7) / 20)))   # nén 8:1 → hạ ≈ (mức giọng − ngưỡng) × 7/8; giọng chuẩn -14 LUFS thì lúc đang nói ≈ -9 dB
        fa.append('[gs]apad[gp]')   # giọng ngắn hơn nhạc: kéo dài bằng im lặng, không thì nhạc bị cắt cụt khi hết giọng
        fa.append(f'[nb][gp]sidechaincompress=threshold={nguong:.4f}:ratio=8:attack=15:release=800:detection=rms,asplit=2[nd][nd2]')
        if '--giu-tam' in sys.argv:   # chỉ để gỡ lỗi
            ra.append(('[nd2]', os.path.join(TMP, 'nhac-sau-ha.wav')))
        else:
            fa[-1] = fa[-1].replace(',asplit=2[nd][nd2]', '[nd]')
        khac.append('[nd]')
    elif nhac_k is not None:
        khac.append('[nb]')
    fa.append(''.join(khac) + f'amix=inputs={len(khac)}:normalize=0:duration=longest,atrim=duration={TONG:.3f},'
              'alimiter=limit=0.708:attack=5:release=250:level=0[mix]')   # chặn đỉnh -3 dBFS (thả chậm cho khỏi bẹt) để bước chuẩn hoá đạt đích
    ff_tieng(vao_a, ';'.join(fa), ra)
    DO_FINAL = do_to(TIENG_THO)
    vao += ['-i', TIENG_THO]
    if DO_FINAL:   # lượt 2: áp số đo lượt 1 (linear) → không bơm, không rè
        ln = (f"loudnorm=I={LUFS}:TP={DINH}:LRA=11:measured_I={DO_FINAL['input_i']}:measured_TP={DO_FINAL['input_tp']}:"
              f"measured_LRA={DO_FINAL['input_lra']}:measured_thresh={DO_FINAL['input_thresh']}:offset={DO_FINAL.get('target_offset', 0)}:linear=true,")
    else:
        ln = ''
    fc.append(f'[{idx}:a]{ln}aresample=48000[aout]')
else:
    fc.append('[0:a]anull[aout]')
with open(os.path.join(TMP, 'filter.txt'), 'w', encoding='utf-8') as fh:   # chỉ để xem lại khi gỡ lỗi
    fh.write(';\n'.join(fc))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
run(['ffmpeg', '-y', '-v', 'error'] + vao + ['-filter_complex', ';'.join(fc), '-map', '[vout]',
                                          '-map', '[aout]', '-frames:v', str(round(TONG * FPS)), '-c:v', 'libx264', '-preset', 'medium',
                                          '-crf', '19', '-r', str(FPS), '-pix_fmt', 'yuv420p'] + AENC + ['-movflags', '+faststart', OUT])

# ảnh bìa: khung hình giữa câu mở đầu (đã có chữ)
md = next((c for c in KH.get('chu', []) if c.get('kieu') == 'mo_dau'), None)
t_bia = 1.0   # ảnh bìa: lúc câu mở đầu đã hiện đủ chữ
if md:
    kt_md = THAN if md.get('den', 'het') == 'het' else min(float(md['den']), THAN)
    t_bia = min(kt_md - 0.1, float(md['tu']) + (giay_hien_dan(float(md['tu']), kt_md) + 0.4 if md.get('hien_dan', True) is not False else 0.8))
t_bia = min(THAN - 0.1, t_bia)
bia = os.path.splitext(OUT)[0] + '-bia.jpg'
run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{t_bia:.2f}', '-i', OUT, '-frames:v', '1', '-q:v', '2', bia])
if '--giu-tam' not in sys.argv:
    shutil.rmtree(TMP, ignore_errors=True)
from kiem_sau_dung import kiem_sau_dung, in_bao_cao   # máy kiểm sau dựng: độ to, câm, khung đen, chớp + ảnh 6 khung
try:
    KSD = kiem_sau_dung(OUT)
    in_bao_cao(KSD)
except Exception as e_:   # máy kiểm hỏng không được làm mất kết quả dựng
    KSD = {}
    print(f'Không kiểm được video sau dựng ({e_}); video vẫn đã ra, tự xem 3 khung đầu/giữa/cuối.')
print(json.dumps({'video': OUT, 'bia': bia, 'anh_6_khung': KSD.get('anh'), 'kiem_dat': KSD.get('dat'), 'dai_giay': round(TONG, 1), 'so_khuc': len(segs), 'so_cum_phu_de': len(chunks),
                  'nhac': bool(NHAC), 'giong_doc': bool(GIONG)}, ensure_ascii=False))
