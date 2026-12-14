# Kiểm video SAU khi dựng: độ to, đoạn câm, khung đen, đứng hình, chớp sáng + ảnh ghép 6 khung để Agent nhìn 1 ảnh.
# Chạy: python3 scripts/kiem_sau_dung.py <video.mp4> [--anh <đường dẫn ảnh>]     (hoặc import: kiem_sau_dung(video) → dict)
# Ra: in báo cáo lời thường + 1 dòng JSON cuối; ảnh <tên>-6-khung.jpg cạnh video. Mã thoát 2 nếu có lỗi nặng (độ to/đỉnh vượt ngưỡng).
import json, os, re, subprocess, sys
from chung import thong_tin, tim_font, run  # nạp trước: tự đổi sang Python riêng
from PIL import Image, ImageDraw, ImageFont

# ---- ngưỡng (đổi ở đây) ----
LUFS_DICH = -14.0        # độ to đích (LUFS tích hợp)
LUFS_LECH = 2.0          # lệch quá ngần này (LU) là lỗi nặng; lệch quá 1 LU là nhắc
PEAK_TOI_DA = -1.0       # true peak tối đa (dBTP)
CAM_NGUONG_DB = -50      # dưới mức này coi là câm
CAM_TOI_DA = 2.0         # câm liên tục lâu hơn ngần này (giây) là bất thường
DEN_TOI_THIEU = 0.5      # khung đen kéo dài từ ngần này (giây) mới báo
DUNG_TOI_THIEU = 1.5     # hình đứng yên từ ngần này (giây) mới báo
CHOP_LECH = 50           # độ sáng (0–255) nhảy lên/xuống ≥ ngần này giữa 2 khung rồi quay về = chớp gắt
CHOP_FPS = 15
CHOP_DAI = 0.2           # chớp kéo dài tối đa ngần này (giây); lâu hơn là đổi cảnh chứ không phải chớp
RONG_MAU = 160


def _ff(video, *tuy_chon):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', video, *tuy_chon, '-f', 'null', '-'],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    return r.stderr


def do_to(video):
    """(LUFS tích hợp, true peak dBTP) từ bộ đo ebur128 của ffmpeg; None nếu không đo được (không có tiếng)."""
    err = _ff(video, '-vn', '-af', 'ebur128=peak=true')
    tom = err[err.rfind('Summary:'):] if 'Summary:' in err else ''
    i = re.search(r'\n\s*I:\s*(-?[\d.]+)\s*LUFS', tom)
    p = re.search(r'True peak:\s*Peak:\s*(-?[\d.]+)\s*dBFS', tom)
    return (float(i.group(1)) if i else None, float(p.group(1)) if p else None)


def doan_cam(video, dai):
    err = _ff(video, '-vn', '-af', f'silencedetect=noise={CAM_NGUONG_DB}dB:d={CAM_TOI_DA}')
    st = [float(x) for x in re.findall(r'silence_start: (-?[\d.]+)', err)]
    en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', err)]
    if len(en) < len(st):
        en.append(dai)
    return [[round(max(0, s), 2), round(e, 2)] for s, e in zip(st, en)]


def den_va_dung(video, dai):
    """(khung đen, đứng hình) bằng blackdetect + freezedetect trong 1 lượt đọc."""
    err = _ff(video, '-an', '-vf', f'blackdetect=d={DEN_TOI_THIEU}:pic_th=0.98,freezedetect=n=0.003:d={DUNG_TOI_THIEU}')
    den = [[round(float(a), 2), round(float(b), 2)] for a, b in re.findall(r'black_start:([\d.]+)\s+black_end:([\d.]+)', err)]
    bd = [float(x) for x in re.findall(r'freeze_start: (-?[\d.]+)', err)]
    kt = [float(x) for x in re.findall(r'freeze_end: ([\d.]+)', err)]
    if len(kt) < len(bd):
        kt.append(dai)
    return den, [[round(max(0, a), 2), round(b, 2)] for a, b in zip(bd, kt)]


def chop_sang(video, dai, rong, cao):
    """Giây xuất hiện chớp sáng gắt: độ sáng nhảy mạnh rồi quay về ngay (khác với cắt cảnh: sáng đổi rồi ở lại)."""
    import numpy as np
    h = max(2, int(round(RONG_MAU * cao / rong / 2)) * 2)
    r = run(['ffmpeg', '-v', 'error', '-i', video, '-an', '-vf', f'fps={CHOP_FPS},scale={RONG_MAU}:{h},format=gray', '-f', 'rawvideo', '-'], nhi_phan=True)
    ar = np.frombuffer(r.stdout, np.uint8)
    ar = ar[: len(ar) // (RONG_MAU * h) * RONG_MAU * h].reshape(-1, RONG_MAU * h)
    if len(ar) < 3:
        return []
    s = ar.mean(axis=1, dtype=np.float32)   # không chép cả video sang float (video dài hết RAM)
    ra = []
    k_max = max(1, int(CHOP_DAI * CHOP_FPS + 0.99))
    for i in range(1, len(s) - 1):
        if abs(s[i] - s[i - 1]) >= CHOP_LECH and any(abs(s[i + k] - s[i - 1]) < CHOP_LECH / 2 for k in range(1, min(k_max, len(s) - 1 - i) + 1)):
            t = round(i / CHOP_FPS, 2)
            if not ra or t - ra[-1] > 0.5:
                ra.append(t)
    return ra


def anh_6_khung(video, dai, ra):
    """Ảnh ghép 3 cột × 2 hàng, mỗi ô ghi giây ở góc."""
    tw = 360
    font = ImageFont.truetype(tim_font(), 28)
    o = []
    for i in range(6):
        t = dai * (i + 0.5) / 6
        tmp = f'{ra}.o{i}.jpg'
        run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{t:.2f}', '-i', video, '-frames:v', '1', '-vf', f'scale={tw}:-2', tmp])
        im = Image.open(tmp).convert('RGB')
        os.remove(tmp)
        ImageDraw.Draw(im).text((8, 6), f'{t:.1f}s', font=font, fill=(255, 230, 0), stroke_width=3, stroke_fill=(0, 0, 0))
        o.append(im)
    th = max(im.height for im in o)
    luoi = Image.new('RGB', (3 * tw, 2 * th), (20, 20, 20))
    for i, im in enumerate(o):
        luoi.paste(im, ((i % 3) * tw, (i // 3) * th))
    luoi.save(ra, quality=85)


def kiem_sau_dung(video, ra_anh=None):
    """Trả về dict: lufs, true_peak, cam, den, dung_hinh, chop, anh, loi (nặng, phải dựng lại), canh_bao (nhắc), dat."""
    tt = thong_tin(video)
    dai = tt['dai']
    kq = {'file': os.path.abspath(video), 'dai': round(dai, 2), 'lufs': None, 'true_peak': None, 'cam': [], 'den': [], 'dung_hinh': [], 'chop': [], 'anh': None}
    loi, bao = [], []
    if tt['co_tieng']:
        kq['lufs'], kq['true_peak'] = do_to(video)
        kq['cam'] = doan_cam(video, dai)
        if kq['lufs'] is None:
            bao.append('Không đo được độ to')
        elif kq['lufs'] <= -60:   # cả video không có tiếng (chỉ ảnh/clip câm, không nhạc): không phải lỗi dựng
            bao.append('Video không có tiếng (không nhạc, không giọng)')
        elif abs(kq['lufs'] - LUFS_DICH) > LUFS_LECH:
            loi.append(f'Tiếng {"nhỏ" if kq["lufs"] < LUFS_DICH else "to"} quá: {kq["lufs"]:.1f} LUFS (đích {LUFS_DICH:g})')
        elif abs(kq['lufs'] - LUFS_DICH) > 1:
            bao.append(f'Độ to {kq["lufs"]:.1f} LUFS hơi lệch đích {LUFS_DICH:g}')
        if kq['true_peak'] is not None and kq['true_peak'] > PEAK_TOI_DA:
            loi.append(f'Đỉnh tiếng {kq["true_peak"]:.1f} dBTP vượt {PEAK_TOI_DA:g} (dễ méo khi đăng lên nền tảng)')
        bao += [f'Câm {e - s:.1f}s ở giây {s:.1f}–{e:.1f}' for s, e in kq['cam']]
    else:
        bao.append('Video không có tiếng')
    kq['den'], kq['dung_hinh'] = den_va_dung(video, dai)
    kq['dung_hinh'] = [x for x in kq['dung_hinh'] if not any(d[0] - 0.3 <= x[0] and x[1] <= d[1] + 0.3 for d in kq['den'])]   # khung đen cũng đứng yên: chỉ báo 1 lần
    bao += [f'Khung đen {e - s:.1f}s ở giây {s:.1f}' for s, e in kq['den']]
    bao += [f'Hình đứng yên {e - s:.1f}s ở giây {s:.1f}' for s, e in kq['dung_hinh']]
    kq['chop'] = chop_sang(video, dai, tt['rong'], tt['cao'])
    bao += [f'Chớp sáng gắt ở giây {t:.1f}' for t in kq['chop']]
    ra = ra_anh or os.path.splitext(video)[0] + '-6-khung.jpg'
    anh_6_khung(video, dai, ra)
    kq['anh'] = os.path.abspath(ra)
    kq['loi'], kq['canh_bao'], kq['dat'] = loi, bao, not loi
    return kq


def in_bao_cao(kq):
    print(f'Kiểm video {os.path.basename(kq["file"])} ({kq["dai"]}s)')
    if kq['lufs'] is not None:
        print(f'  Độ to: {kq["lufs"]:.1f} LUFS (đích {LUFS_DICH:g}), đỉnh {kq["true_peak"]:.1f} dBTP (tối đa {PEAK_TOI_DA:g})' if kq['true_peak'] is not None else f'  Độ to: {kq["lufs"]:.1f} LUFS')
    for v in kq['loi']:
        print('  LỖI:', v)
    for v in kq['canh_bao']:
        print('  Nhắc:', v)
    if not kq['loi'] and not kq['canh_bao']:
        print('  Không thấy vấn đề.')
    print(f'  Ảnh 6 khung để xem: {kq["anh"]}')
    print(json.dumps(kq, ensure_ascii=False))


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or (len(a) == 3 and a[1] != '--anh') or len(a) not in (1, 3):
        raise SystemExit('Dùng: python3 kiem_sau_dung.py <video.mp4> [--anh <ảnh.jpg>]')
    kq = kiem_sau_dung(a[0], a[2] if len(a) == 3 else None)
    in_bao_cao(kq)
    sys.exit(0 if kq['dat'] else 2)
