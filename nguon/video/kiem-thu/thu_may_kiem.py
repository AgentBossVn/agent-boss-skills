# Thử các máy kiểm của lõi video (chấm cảnh, nói lại, kiểm kế hoạch, kiểm sau dựng) bằng dữ liệu giả. Không cần mạng, không cần nghe lời nói thật.
# Chạy: python3 nguon/video/kiem-thu/thu_may_kiem.py     In OK/SAI từng ý, thoát 1 nếu có ý sai.
import json, os, shutil, subprocess, sys

sys.stdout.reconfigure(encoding='utf-8', line_buffering=True)
GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # nguon/video
SCRIPTS = os.path.join(GOC, 'core', 'scripts')
sys.path.insert(0, SCRIPTS)
from chung import doc_json, ghi_json  # noqa: E402  (nạp trước: tự đổi sang Python riêng nếu có)
from phan_tich import cham_canh, tim_noi_lai  # noqa: E402
from kiem_ke_hoach import kiem_ke_hoach, so_tu_chu  # noqa: E402
from kiem_sau_dung import kiem_sau_dung  # noqa: E402

T = os.path.join(GOC, 'kiem-thu', '.tam-may-kiem')
shutil.rmtree(T, ignore_errors=True)
os.makedirs(T)
SAI = []


def kiem(ten, dung, chi_tiet=''):
    print(('OK   ' if dung else 'SAI  ') + ten + ('' if dung else f'  → {chi_tiet}'))
    if not dung:
        SAI.append(ten)


def ff(*a):
    subprocess.run(['ffmpeg', '-y', '-v', 'error', *a], check=True)


def clip(ten, vf, dai=8, tieng=None):
    p = os.path.join(T, ten + '.mp4')
    am = ['-f', 'lavfi', '-i', f'sine=frequency=440:duration={dai}'] if tieng else []
    af = ['-af', tieng, '-c:a', 'aac'] if tieng else ['-an']
    ff('-f', 'lavfi', '-i', f'testsrc=size=540x960:rate=30:duration={dai}', *am, '-vf', vf, *af, '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-shortest', p)
    return p


def info(p):
    d = json.loads(subprocess.run(['ffprobe', '-v', 'quiet', '-print_format', 'json', '-show_format', '-show_streams', p], capture_output=True, text=True).stdout)
    v = next(s for s in d['streams'] if s['codec_type'] == 'video')
    return float(d['format']['duration']), int(v['width']), int(v['height'])


def co_co(diem, co, a=0, b=1e9):
    return any(x.get(co) for x in diem if x['tu'] >= a and x['den'] <= b)


# ---------- 1. chấm cảnh ----------
print('# chấm cảnh')
cases = {'tot': 'null', 'toi': 'eq=brightness=-0.75', 'mo': 'gblur=sigma=25', 'rung': "crop=w=iw-80:h=ih-80:x='40+35*sin(t*40)':y='40+35*cos(t*53)'"}
kq = {}
for ten, vf in cases.items():
    p = clip(ten, vf)
    dai, w, h = info(p)
    kq[ten] = cham_canh(p, dai, w, h)
d, bao, gy = kq['tot']
kiem('clip tốt: không cờ tối/mờ/rung', not any(co_co(d, c) for c in ('toi', 'mo', 'rung')), f'{[x for x in d if x.get("toi") or x.get("mo") or x.get("rung")][:2]}')
kiem('clip tốt: có gợi ý đoạn, không cảnh báo', bool(gy) and not bao, f'gợi ý={gy} báo={bao}')
kiem('clip tối: cờ tối + cảnh báo "tối"', co_co(kq['toi'][0], 'toi') and any('tối' in b for b in kq['toi'][1]), f'{kq["toi"][1]}')
kiem('clip mờ: cờ mờ + cảnh báo "mờ"', co_co(kq['mo'][0], 'mo') and any('mờ' in b for b in kq['mo'][1]), f'{[x["net"] for x in kq["mo"][0]]} {kq["mo"][1]}')
kiem('clip rung: cờ rung + cảnh báo "rung"', co_co(kq['rung'][0], 'rung') and any('rung' in b for b in kq['rung'][1]), str([x['lech'] for x in kq['rung'][0]]))
kiem('clip tối: không gợi ý đoạn nào', not kq['toi'][2], f'{kq["toi"][2]}')
# clip nửa sáng nửa tối: cảnh báo đúng khoảng giây, gợi ý nằm ở nửa sáng
nua = os.path.join(T, 'nua.mp4')
ff('-i', os.path.join(T, 'tot.mp4'), '-i', os.path.join(T, 'toi.mp4'), '-filter_complex', '[0:v]trim=0:4,setpts=PTS-STARTPTS[a];[1:v]trim=4:8,setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1[v]',
   '-map', '[v]', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', nua)
d, bao, gy = cham_canh(nua, *info(nua))
kiem('clip nửa tối: báo "Giây 4–8: tối"', any('4' in b and '8' in b and 'tối' in b for b in bao), f'{bao}')
kiem('clip nửa tối: gợi ý đoạn nằm trong 0–4s', bool(gy) and all(g['den'] <= 4.01 for g in gy), f'{gy}')

# ---------- 2. nói lại ----------
print('# nói lại')


def loi(cau, bd=0.0, buoc=0.4, nghi=None):
    """Dựng loi_noi giả: mỗi chữ 0,3 giây, cách nhau `buoc`; nghi = {chỉ số chữ: số giây ngắt thêm trước chữ đó}."""
    r, t = [], bd
    for i, w in enumerate(cau.split()):
        t += (nghi or {}).get(i, 0)
        r.append([round(t, 3), round(t + 0.3, 3), w])
        t += buoc
    return r


l1 = loi('xin chào các bạn hôm nay mình giới thiệu hôm nay mình giới thiệu nồi chiên không dầu', nghi={9: 0.8})
nl = tim_noi_lai(l1)
kiem('nói lại: bắt đúng 1 cụm, bỏ bản trước giữ bản sau',
     len(nl) == 1 and nl[0]['cau'] == 'hôm nay mình giới thiệu' and nl[0]['bo_tu'] < l1[4][0] + 0.2 and nl[0]['giu_tu'] <= l1[9][0] and nl[0]['bo_den'] == nl[0]['giu_tu'] and nl[0]['bo_tu'] >= l1[3][1], f'{nl}')
kiem('nói lại: giữ bản sau kéo tới cuối cụm', nl and abs(nl[0]['giu_den'] - l1[13][1]) < 1e-6, f'{nl}')
kiem('nói lại: bỏ đúng từ chữ "hôm" bản trước', nl and abs(nl[0]['bo_tu'] - (l1[4][0] - 0.05)) < 1e-6, f'{nl} {l1[4]}')
kiem('không nói lại: câu thường không bị báo', tim_noi_lai(loi('nồi này là một nồi tốt và cái kia cũng là một nồi tốt nữa')) == [], f'{tim_noi_lai(loi("nồi này là một nồi tốt và cái kia cũng là một nồi tốt nữa"))}')
l3 = loi('giá chỉ ờ giá chỉ có tám trăm nghìn')
kiem('nói lại: có chữ ngập ngừng "ờ" ở giữa', len(tim_noi_lai(l3, n_min=2)) == 1 or len(tim_noi_lai(loi('mình rất thích ờ mình rất thích cái nồi này'))) == 1)

# ---------- 3. kiểm kế hoạch ----------
print('# kiểm kế hoạch')
KH = os.path.join(T, 'kh')
os.makedirs(os.path.join(KH, 'phan-tich'))
goc = os.path.join(KH, 'clip.mp4')
shutil.copy(os.path.join(T, 'tot.mp4'), goc)   # 8 giây
chu_goc = [[1.0, 1.4, 'Hôm'], [1.5, 1.9, 'nay'], [2.0, 2.4, 'nồi'], [2.5, 2.9, 'chiên'], [3.0, 3.4, 'giá'], [3.5, 3.9, 'tám'], [4.0, 4.5, 'trăm']]
ghi_json(os.path.join(KH, 'phan-tich', 'clip.json'), {'file': os.path.abspath(goc), 'dai': 8.0, 'loi_noi': chu_goc})
kh_p = os.path.join(KH, 'ke-hoach.json')
ghi_json(kh_p, {
    'dau_ra': 'thanh-pham/video.mp4',
    'doan': [{'file': 'clip.mp4', 'tu': 1.2, 'den': 4.2}, {'file': 'khong-co.mp4', 'tu': 0, 'den': 3}, {'file': 'clip.mp4', 'tu': 5.0, 'den': 12.0}],
    'giong_doc': {'van_ban': 'Nồi chiên này giá tám trăm chín mươi nghìn thôi', 'giong': 'vi-VN-HoaiMyNeural'},
    'chu': [{'tu': 0, 'den': 3, 'noi_dung': 'MỞ ĐẦU 1', 'kieu': 'mo_dau'}, {'tu': 2, 'den': 4, 'noi_dung': 'MỞ ĐẦU 2', 'kieu': 'mo_dau'},
            {'tu': 3, 'den': 5, 'noi_dung': '980K', 'kieu': 'gia'}, {'tu': 6, 'den': 7, 'noi_dung': '890K', 'kieu': 'gia'}],
    'chen_anh': [{'tu': 1, 'den': 3, 'anh': 'anh/khong-co.jpg'}]})
nguyen = open(kh_p, encoding='utf-8').read()
r = subprocess.run([sys.executable, os.path.join(SCRIPTS, 'kiem_ke_hoach.py'), kh_p], capture_output=True, text=True, encoding='utf-8')
kiem('kế hoạch lỗi: mã thoát 2', r.returncode == 2, f'{r.returncode}\n{r.stdout}{r.stderr}')
kiem('in "Đã nắn X chỗ, còn Y lỗi"', 'Đã nắn 3 chỗ, còn 4 lỗi' in r.stdout, r.stdout)
kh2 = doc_json(kh_p)
d0, d2 = kh2['doan'][0], kh2['doan'][2]
kiem('nắn tu cắt giữa chữ "Hôm" → lùi trước chữ (0,95)', abs(d0['tu'] - 0.95) < 0.011, f'{d0}')
kiem('nắn den cắt giữa chữ "trăm" → ra sau chữ (4,55)', abs(d0['den'] - 4.55) < 0.011, f'{d0}')
kiem('nắn đoạn quá độ dài video: den kẹp về 8', abs(d2['den'] - 8.0) < 1e-6, f'{d2}')
kiem('giữ bản gốc ke-hoach.goc.json', os.path.exists(os.path.join(KH, 'ke-hoach.goc.json')) and open(os.path.join(KH, 'ke-hoach.goc.json'), encoding='utf-8').read() == nguyen)
txt = r.stdout
kiem('báo lỗi tệp không tồn tại (đoạn + ảnh)', 'khong-co.mp4' in txt and 'khong-co.jpg' in txt, txt)
kiem('báo chữ giá 980K ≠ lời đọc 890 nghìn', '980K' in txt and 'khác lời đọc' in txt, txt)
kiem('không báo nhầm giá 890K (khớp lời đọc)', '"890K"' not in txt, txt)
kiem('báo hai chữ mo_dau đè nhau', 'MỞ ĐẦU 1' in txt and 'đè lên' in txt, txt)
r2 = subprocess.run([sys.executable, os.path.join(SCRIPTS, 'kiem_ke_hoach.py'), kh_p], capture_output=True, text=True, encoding='utf-8')
kiem('chạy lần 2: không nắn thêm (đã ổn định)', 'Đã nắn 0 chỗ' in r2.stdout, r2.stdout)
# kế hoạch sạch → mã thoát 0
sach = os.path.join(KH, 'sach.json')
ghi_json(sach, {'doan': [{'file': 'clip.mp4', 'tu': 0.95, 'den': 4.0}], 'giong_doc': {'van_ban': 'giá 890.000 đồng'}, 'chu': [{'tu': 0, 'den': 2, 'noi_dung': '890K', 'kieu': 'gia'}]})
r3 = subprocess.run([sys.executable, os.path.join(SCRIPTS, 'kiem_ke_hoach.py'), sach], capture_output=True, text=True, encoding='utf-8')
kiem('kế hoạch sạch: mã thoát 0, "còn 0 lỗi"', r3.returncode == 0 and 'còn 0 lỗi' in r3.stdout, f'{r3.returncode} {r3.stdout}')
# đọc số
so = {'tám trăm chín mươi nghìn': 890000, 'một triệu hai trăm nghìn': 1200000, 'mười lăm nghìn': 15000, '890K': 890000, '890.000đ': 890000, '1,2 triệu': 1200000,
      'hai triệu rưỡi': 2500000, 'chín trăm linh năm nghìn': 905000, '1.250.000 đồng': 1250000}
for cau, v in so.items():
    kiem(f'đọc số "{cau}" = {v:,}', v in so_tu_chu(cau), f'{so_tu_chu(cau)}')

# ---------- 4. kiểm sau dựng ----------
print('# kiểm sau dựng')
# video tốt: tiếng sine đo ra gần −14 LUFS (chỉnh volume), có chớp sáng, khung đen, đứng hình, câm
tot = clip('sd-tot', 'null', 6, tieng='volume=2.45')
r = kiem_sau_dung(tot)
kiem('đo độ to ra số, tạo ảnh 6 khung', r['lufs'] is not None and r['true_peak'] is not None and os.path.exists(r['anh']), f'{r}')
kiem('tiếng vừa (~−14): đạt, không lỗi nặng', r['dat'], f'{r["lufs"]} {r["loi"]}')
to = clip('sd-to', 'null', 6, tieng='volume=7')
rt = kiem_sau_dung(to)
kiem('tiếng quá to: báo lỗi nặng, dat=False', not rt['dat'] and any('to quá' in x or 'Đỉnh' in x for x in rt['loi']), f'{rt["lufs"]} {rt["true_peak"]} {rt["loi"]}')
nho = clip('sd-nho', 'null', 6, tieng='volume=0.02')
rn = kiem_sau_dung(nho)
kiem('tiếng quá nhỏ: báo lỗi nặng', not rn['dat'] and any('nhỏ quá' in x for x in rn['loi']), f'{rn["lufs"]} {rn["loi"]}')
# video có các tật: 0-2s hình thường, 2-4 đen, 4-6 đứng hình, chớp trắng ở 7,0s; tiếng chỉ 0-2s (sau câm)
tat = os.path.join(T, 'tat.mp4')
ff('-f', 'lavfi', '-i', 'testsrc=size=270x480:rate=30:duration=2', '-f', 'lavfi', '-i', 'color=c=black:s=270x480:r=30:d=2', '-f', 'lavfi', '-i', 'testsrc=size=270x480:rate=30:duration=2,trim=end_frame=1,loop=loop=-1:size=1,trim=duration=2',
   '-f', 'lavfi', '-i', 'testsrc=size=270x480:rate=30:duration=1', '-f', 'lavfi', '-i', 'color=c=white:s=270x480:r=30:d=0.07', '-f', 'lavfi', '-i', 'testsrc=size=270x480:rate=30:duration=1',
   '-f', 'lavfi', '-i', 'sine=frequency=440:duration=8', '-filter_complex', '[0:v][1:v][2:v][3:v][4:v][5:v]concat=n=6:v=1[v];[6:a]volume=0.3,volume=enable=\'gte(t,2)\':volume=0[a]',
   '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', tat)
rr = kiem_sau_dung(tat)
kiem('bắt khung đen ~2–4s', any(abs(s - 2) < 0.3 for s, e in rr['den']), f'{rr["den"]}')
kiem('bắt đứng hình ~4–6s', any(abs(s - 4) < 0.5 for s, e in rr['dung_hinh']), f'{rr["dung_hinh"]}')
kiem('bắt chớp sáng ~7,0s', any(abs(t - 7.0) < 0.3 for t in rr['chop']), f'{rr["chop"]}')
kiem('bắt đoạn câm (từ giây 2 trở đi)', any(abs(s - 2) < 0.3 for s, e in rr['cam']), f'{rr["cam"]}')
kiem('cảnh báo là lời thường', any('Khung đen' in b for b in rr['canh_bao']) and any('Chớp sáng' in b for b in rr['canh_bao']), f'{rr["canh_bao"]}')
kiem('video tốt không chớp / đen / đứng hình', not (r['chop'] or r['den'] or r['dung_hinh']), f'{r["chop"]} {r["den"]} {r["dung_hinh"]}')

print()
if SAI:
    print(f'{len(SAI)} ý SAI: ' + '; '.join(SAI))
    sys.exit(1)
shutil.rmtree(T, ignore_errors=True)
print('Tất cả OK')
