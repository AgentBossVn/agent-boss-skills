# Thử riêng phần tiếng + hình mới của dung.py: độ to (-14 LUFS), đỉnh thật, nhạc tự hạ khi có giọng, làm sáng clip tối,
# đoạn ảnh + cảnh báo, vlog không loé trắng. Chạy: python3 nguon/video/kiem-thu/thu_dung_am_thanh.py
# Không cần đóng gói: tự ghép "skill tạm" từ core/scripts + preset của kiểu vào kiem-thu/.tam-am-thanh/.
import json, os, re, shutil, subprocess, sys

import numpy as np

sys.stdout.reconfigure(encoding='utf-8', line_buffering=True)
GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # nguon/video
T = os.path.join(GOC, 'kiem-thu', '.tam-am-thanh')
shutil.rmtree(T, ignore_errors=True)
os.makedirs(T)
KET_QUA = []


def kiem(ten, ok):
    KET_QUA.append(ok)
    print(f"  {'OK ' if ok else 'SAI'} {ten}")


def ff(*a):
    subprocess.run(['ffmpeg', '-y', '-v', 'error', *a], check=True)


def skill(kieu):
    """Skill tạm cho 1 kiểu: scripts/ (bản core đang sửa) + preset.json của kiểu."""
    d = os.path.join(T, 'sk-' + kieu)
    shutil.copytree(os.path.join(GOC, 'core', 'scripts'), os.path.join(d, 'scripts'), ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copy(os.path.join(GOC, 'kieu', kieu, 'preset.json'), d)
    if kieu == 'mo-hop-san-pham':   # hạ nhạc khi có giọng mặc định TẮT (Đạt nghe 15/12: nhạc phồng giữa câu, kém tự nhiên) → bật riêng để thử
        p = os.path.join(d, 'preset.json')
        pr = json.load(open(p, encoding='utf-8'))
        pr['nhac']['ha_khi_co_giong'] = True
        json.dump(pr, open(p, 'w', encoding='utf-8'), ensure_ascii=False)
    return d


def dung(kieu, w, kh):
    os.makedirs(w, exist_ok=True)
    json.dump(kh, open(os.path.join(w, 'ke-hoach.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    env = dict(os.environ, AGENT_BOSS_HOME=os.path.join(T, 'nha'))
    r = subprocess.run([sys.executable, os.path.join(skill(kieu), 'scripts', 'dung.py'), os.path.join(w, 'ke-hoach.json'), '--giu-tam'],
                       capture_output=True, text=True, encoding='utf-8', errors='replace', env=env)
    if r.returncode:
        raise SystemExit(f'dung.py ({kieu}) LỖI:\n{r.stdout}\n{r.stderr}')
    return r.stderr


def do_loudnorm(p):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', p, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    return {k: float(v) for k, v in json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}', r.stderr, re.S).group(0)).items() if k != 'normalization_type'}


def dai(p):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout)


def hinh_sang(p, t=None):
    """Độ sáng trung bình 0–1 của khung hình tại giây t (t=None: mọi khung → mảng)."""
    cmd = ['ffmpeg', '-v', 'error'] + (['-ss', str(t), '-i', p, '-frames:v', '1', '-vf', 'scale=54:96,format=gray'] if t is not None
                                       else ['-i', p, '-vf', 'scale=54:96,format=gray'])
    x = np.frombuffer(subprocess.run(cmd + ['-f', 'rawvideo', '-'], capture_output=True).stdout, np.uint8).astype(np.float32) / 255
    return x.mean() if t is not None else x.reshape(-1, 54 * 96).mean(axis=1)


def rms_db(wav, t1, t2):
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t1), '-t', str(t2 - t1), '-i', wav, '-ac', '1', '-f', 'f32le', '-'],
                                     capture_output=True).stdout, np.float32)
    return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)


def kiem_to(ten, mp4):
    d = do_loudnorm(mp4)
    kiem(f'{ten}: độ to {d["input_i"]:.1f} LUFS (đích -14 ±1)', abs(d['input_i'] + 14) <= 1)
    kiem(f'{ten}: đỉnh thật {d["input_tp"]:.2f} dBTP (≤ -1)', d['input_tp'] <= -1.0)


# --- clip giả ---
ff('-f', 'lavfi', '-i', 'color=c=0x181818:s=1280x720:r=30:d=4,noise=alls=12:allf=t', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', f'{T}/toi.mp4')   # quay tối
ff('-f', 'lavfi', '-i', 'testsrc2=s=1600x900', '-frames:v', '1', f'{T}/anh.jpg')    # ảnh ngang
ff('-f', 'lavfi', '-i', 'testsrc2=s=1024x1536', '-frames:v', '1', f'{T}/anh.png')   # ảnh dọc
ff('-f', 'lavfi', '-i', "aevalsrc='if(lt(mod(t,1.2),0.9),0.4*sin(2*PI*180*t)+0.2*sin(2*PI*540*t),0)':s=48000:d=6", f'{T}/giong.mp3')   # giọng giả 6 giây
ff('-f', 'lavfi', '-i', 'sine=f=330:r=48000:d=30', '-af', 'volume=0.5', f'{T}/nhac.mp3')   # nhạc đều, để đo mức hạ
ff('-f', 'lavfi', '-i', 'color=c=0x303030:s=1920x1080:r=30:d=4', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', f'{T}/xam.mp4')
ff('-f', 'lavfi', '-i', 'testsrc2=s=720x1280:r=30:d=6', '-f', 'lavfi', '-i', "aevalsrc='if(lt(mod(t,1.5),1.0),0.02*sin(2*PI*200*t),0)':s=48000:d=6",
   '-shortest', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', f'{T}/noi-nho.mp4')   # giọng gốc quay nhỏ
json.dump({'ten': 'Tiệm Thử', 'cau_ket': 'Bấm giỏ hàng', 'mau_chinh': '#1B1B1B', 'mau_nhan': '#FFD21F'}, open(f'{T}/thuong-hieu.json', 'w', encoding='utf-8'), ensure_ascii=False)

# --- 1. mở hộp: clip tối + ảnh ghép + giọng AI + nhạc ---
print('mo-hop-san-pham: clip tối + ảnh + giọng + nhạc')
w = os.path.join(T, 'w1')
log = dung('mo-hop-san-pham', w, {
    'dau_ra': 'thanh-pham/video.mp4', 'thuong_hieu': '../thuong-hieu.json', 'nhac': '../nhac.mp3',
    'doan': [{'file': '../toi.mp4', 'tu': 0, 'den': 3}, {'file': '../anh.jpg', 'giay': 2}, {'file': '../toi.mp4', 'tu': 0, 'den': 2.5},
             {'file': '../anh.png', 'giay': 1.5}],
    'giong_doc': {'file': '../giong.mp3'}})
v = os.path.join(w, 'thanh-pham', 'video.mp4')
tam = os.path.join(w, 'thanh-pham', '.tam')
kiem_to('mở hộp', v)
d = dai(v)
kiem(f'mở hộp: độ dài {d:.2f}s (3 + 2 ảnh + 2,5 + 1,5 ảnh + 2,5 thẻ kết = 11,5)', abs(d - 11.5) < 0.2)
cb = os.path.join(w, 'thanh-pham', 'canh-bao.txt')
kiem('mở hộp: có canh-bao.txt + dòng cảnh báo trên màn hình', os.path.exists(cb) and 'ảnh tĩnh' in open(cb, encoding='utf-8').read() and 'CẢNH BÁO' in log)
goc_toi, ra_toi = hinh_sang(f'{T}/toi.mp4', 1.0), hinh_sang(v, 1.0)
kiem(f'mở hộp: clip tối được làm sáng ({goc_toi:.2f} → {ra_toi:.2f})', goc_toi * 1.5 < ra_toi < 0.7)
kiem('mở hộp: đoạn ảnh có hình (giây 4)', hinh_sang(v, 4.0) > 0.2)
ha = os.path.join(tam, 'nhac-sau-ha.wav')
if os.path.exists(ha):
    co, khong = rms_db(ha, 1.0, 5.0), rms_db(ha, 7.0, 9.5)
    kiem(f'mở hộp: nhạc tự hạ khi có giọng ({co:.1f} dB có giọng vs {khong:.1f} dB hết giọng, hạ ≥ 6 dB)', khong - co >= 6)
else:
    kiem('mở hộp: có tệp nhạc sau hạ', False)

# --- 2. vlog: không loé trắng ---
print('ghep-nhac-vlog: không loé trắng')
w = os.path.join(T, 'w2')
dung('ghep-nhac-vlog', w, {'dau_ra': 'thanh-pham/video.mp4', 'thuong_hieu': '../thuong-hieu.json', 'nhac': '../nhac.mp3',
                           'doan': [{'file': '../xam.mp4', 'tu': 0.2, 'den': 3.2} for _ in range(5)]})
v = os.path.join(w, 'thanh-pham', 'video.mp4')
kiem_to('vlog', v)
sang = hinh_sang(v)
kiem(f'vlog: khung sáng nhất {sang.max():.2f} (< 0.5 = không có khung trắng)', sang.max() < 0.5)

# --- 3. giọng gốc quay nhỏ → phải được đẩy lên đủ to ---
print('phu-de-to: giọng gốc quay nhỏ')
w = os.path.join(T, 'w3')
dung('phu-de-to', w, {'dau_ra': 'thanh-pham/video.mp4', 'thuong_hieu': '../thuong-hieu.json', 'nhac': False,
                      'doan': [{'file': '../noi-nho.mp4', 'tu': 0, 'den': 6, 'cat_lang': False}]})
kiem_to('giọng gốc', os.path.join(w, 'thanh-pham', 'video.mp4'))

print('TẤT CẢ OK' if all(KET_QUA) else 'CÓ LỖI')
sys.exit(0 if all(KET_QUA) else 1)
