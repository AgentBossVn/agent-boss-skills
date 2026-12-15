# Thử máy quét lời cấm (không cần mạng, không cần ffmpeg): python3 nguon/video/kiem-thu/thu_quet_loi_cam.py
# In OK/SAI từng ca, thoát 1 nếu có ca sai.
import json, os, subprocess, sys, tempfile

sys.stdout.reconfigure(encoding='utf-8')
GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # nguon/video
SCRIPTS = os.path.join(GOC, 'core', 'scripts')
sys.path.insert(0, SCRIPTS)
import quet_loi_cam as q

TMP = tempfile.mkdtemp()
sai = []


def ca(ten, dung, chi_tiet=''):
    print(f"  {'OK ' if dung else 'SAI'} {ten}{'' if dung else '  -> ' + str(chi_tiet)}")
    if not dung:
        sai.append(ten)


def kh_chu(*cau):
    return {'chu': [{'tu': 0, 'den': 2, 'noi_dung': c} for c in cau], 'the_ket': False}


def muc(kq, id_):
    return [x['muc'] for x in kq if x['id'] == id_]


def quet_chu(cau, nganh=None, rieng=None):
    return q.quet(kh_chu(cau), TMP, nganh, rieng, {})


# --- chặn đúng ---
for cau, id_ in [('Kem dưỡng tốt nhất thị trường', 'chung-nhat'), ('Sản phẩm duy nhất có công thức này', 'chung-nhat'),
                 ('RẺ NHẤT HÀ NỘI', 'chung-nhat'), ('Giá rẻ nhất', 'chung-nhat'), ('Đứng số một về doanh số', 'chung-so-mot'),
                 ('Cam kết 100% hiệu quả', 'chung-100-phan-tram'), ('Đảm bảo 100% có kết quả', 'chung-100-phan-tram'),
                 ('toi tot nhat thi truong', 'chung-nhat')]:
    kq = quet_chu(cau)
    ca(f'chặn: {cau}', 'chan' in muc(kq, id_), kq)

# --- không báo nhầm ---
for cau in ['Nhất là mùa đông da hay khô', 'Cả nhà thống nhất chọn màu này', 'Nhất định phải thử', 'Thứ nhất là chất vải',
            'Dùng ít nhất 2 lần mỗi tuần', 'Chất liệu rất nhất quán', 'Nhật ký làm đẹp của mình', 'Hàng nhật bãi', '100% cotton tự nhiên',
            'Mình nhặt được quần này']:
    kq = quet_chu(cau)
    ca(f'không báo nhầm: {cau}', not kq, [x['id'] for x in kq])
ca('"tốt nhất là" vẫn bị bắt', 'chan' in muc(quet_chu('Cách tốt nhất là dùng mỗi ngày'), 'chung-nhat'))
ca('"mới nhất" chỉ cảnh báo', muc(quet_chu('Mẫu mới nhất vừa về'), 'chung-tu-tuong-duong-nhat') == ['canh_bao']
   and not muc(quet_chu('Mẫu mới nhất vừa về'), 'chung-nhat'))

# --- SĐT / Zalo / link chỉ cảnh báo ---
for cau, id_ in [('Gọi 0912 345 678 để đặt', 'lien-he-sdt'), ('SĐT 091.234.5678', 'lien-he-sdt'), ('+84 912345678', 'lien-he-sdt'),
                 ('Hotline 1900 1234', 'lien-he-sdt'), ('Nhắn Zalo shop nhé', 'lien-he-zalo-kenh-khac'),
                 ('Xem tại www.tiemnhamay.vn', 'lien-he-link'), ('Đặt tại https://shop.vn/abc', 'lien-he-link'),
                 ('Theo dõi @tiemnhamay', 'lien-he-link'), ('Mail shop@tiemnhamay.com', 'lien-he-link')]:
    kq = quet_chu(cau)
    ca(f'cảnh báo: {cau}', bool(muc(kq, id_)) and set(muc(kq, id_)) == {'canh_bao'}, kq)
    ca(f'  và không chặn: {cau}', not any(x['muc'] == 'chan' for x in kq))
ca('mã đơn dài không bị coi là SĐT', not muc(quet_chu('Mã đơn 1234567890123'), 'lien-he-sdt'))
ca('chữ "Tiktok Shop" không báo link', not muc(quet_chu('Bấm giỏ hàng ở TikTok Shop'), 'lien-he-link'))

# --- theo ngành ---
ca('mỹ phẩm: "điều trị mụn" chặn', 'chan' in muc(quet_chu('Kem điều trị mụn sau 3 ngày', 'my-pham'), 'suc-khoe-nhu-thuoc'))
ca('mỹ phẩm: "trị nám" chặn', 'chan' in muc(quet_chu('Serum trị nám tận gốc', 'my-pham'), 'suc-khoe-nhu-thuoc'))
ca('nghề khác không áp luật mỹ phẩm', not muc(quet_chu('Trị liệu tâm lý tại nhà', 'khac'), 'suc-khoe-nhu-thuoc'))
ca('thực phẩm chức năng: thiếu câu bắt buộc thì chặn', 'chan' in muc(quet_chu('Viên uống bổ sung vitamin C', 'thuc-pham-chuc-nang'), 'tpcn-thieu-khuyen-cao'))
du = q.quet(kh_chu('Viên uống bổ sung vitamin C', 'Thực phẩm bảo vệ sức khỏe C+. Thực phẩm này không phải là thuốc và không có tác dụng thay thế thuốc chữa bệnh'),
            TMP, 'thuc-pham-chuc-nang', None, {})
ca('thực phẩm chức năng: có đủ câu thì không chặn', not any(x['muc'] == 'chan' for x in du), du)
ca('câu khuyến cáo không bị coi là "thay thế thuốc"', not muc(du, 'suc-khoe-nhu-thuoc'), du)
ca('ngành không phải TPCN không đòi câu bắt buộc', not muc(quet_chu('Viên uống vitamin', 'khac'), 'tpcn-thieu-khuyen-cao'))
ca('giáo dục: "cam kết đầu ra" cảnh báo', muc(quet_chu('Cam kết đầu ra, đỗ 100%', 'giao-duc'), 'giao-duc-hua-dau-ra') != [])
ca('giáo dục: không chặn', not any(x['muc'] == 'chan' for x in quet_chu('Cam kết việc làm ngay', 'giao-duc')))

# --- cụm tự cấm ---
kq = quet_chu('Combo hời nhất tuần, xả kho', None, ['xả kho'])
ca('cau_cam_rieng chặn', 'chan' in muc(kq, 'cau-tu-cam'), kq)
ca('cau_cam_rieng không phân biệt hoa thường / dấu', 'chan' in muc(quet_chu('XA KHO', None, ['xả kho']), 'cau-tu-cam'))
ca('cau_cam_rieng rỗng không lỗi', not quet_chu('Xin chào', None, ['', '  ']))

# --- phụ đề (phan-tich) có áp sua_chu, không quét khi có giọng đọc ---
os.makedirs(os.path.join(TMP, 'phan-tich'))
json.dump({'loi_noi': [[0.0, 0.5, 'sản'], [0.5, 1.0, 'phẩm'], [1.0, 1.5, 'tốt'], [1.5, 2.0, 'nhất'], [30, 31, 'duy'], [31, 32, 'nhất']]},
          open(os.path.join(TMP, 'phan-tich', 'clip1.json'), 'w', encoding='utf-8'), ensure_ascii=False)
kh = {'doan': [{'file': 'clip1.mp4', 'tu': 0, 'den': 3}], 'the_ket': False}
kq = q.quet(kh, TMP, None, None, {})
ca('phụ đề: bắt "tốt nhất" trong khoảng đã chọn', len([x for x in kq if x['nguon'] == 'phụ đề']) == 1, kq)
ca('phụ đề: bỏ phần ngoài khoảng "tu-den"', not any('duy' in x['trich'] for x in kq))
kh2 = {'doan': kh['doan'], 'giong_doc': {'van_ban': 'Xin chào'}, 'the_ket': False}
ca('có giọng đọc thì không quét lời nói gốc', not q.quet(kh2, TMP, None, None, {}))
kh3 = dict(kh, sua_chu={'tốt nhất': 'rất tốt'})
ca('phụ đề: sau sua_chu', not q.quet(kh3, TMP, None, None, {}))
kq = q.quet({'giong_doc': {'van_ban': 'Rẻ nhất Việt Nam'}, 'the_ket': True}, TMP, None, None, {'cau_ket': 'Nhắn Zalo 0912345678'})
ca('lời đọc + câu kết đều quét', {x['nguon'] for x in kq} == {'lời đọc', 'câu kết'}, kq)

# --- chạy dòng lệnh: mã thoát + canh-bao.txt ---
def chay(kh_dict, ten):
    d = os.path.join(TMP, ten)
    os.makedirs(d)
    p = os.path.join(d, 'ke-hoach.json')
    json.dump(kh_dict, open(p, 'w', encoding='utf-8'), ensure_ascii=False)
    env = dict(os.environ, AGENT_BOSS_HOME=os.path.join(TMP, 'nha-trong'))
    r = subprocess.run([sys.executable, os.path.join(SCRIPTS, 'quet_loi_cam.py'), p], capture_output=True, text=True, encoding='utf-8', env=env)
    return r, os.path.join(d, 'thanh-pham', 'canh-bao.txt')


r, f = chay(dict(kh_chu('Tốt nhất thị trường')), 'a')
ca('dòng lệnh: có CHẶN thì thoát 2', r.returncode == 2 and 'CHẶN' in r.stdout, (r.returncode, r.stdout, r.stderr))
ca('dòng lệnh: ghi canh-bao.txt', os.path.exists(f) and 'tốt nhất' in open(f, encoding='utf-8').read())
r, f = chay(dict(kh_chu('Nhắn Zalo 0912345678')), 'b')
ca('dòng lệnh: chỉ cảnh báo thì thoát 0', r.returncode == 0 and 'CẢNH BÁO' in r.stdout, (r.returncode, r.stdout, r.stderr))
r, f = chay(dict(kh_chu('Áo thun mềm, mặc là thích')), 'c')
ca('dòng lệnh: sạch thì thoát 0 và không ghi tệp', r.returncode == 0 and not os.path.exists(f), (r.returncode, r.stdout))

# --- dữ liệu: mọi nhóm phải có căn cứ + regex hợp lệ ---
d = q.doc_json(os.path.join(SCRIPTS, 'loi-cam.json'))
for m in d['muc'] + d['bat_buoc']:
    ok = m.get('can_cu') and all(c.get('van_ban') and c.get('link', '').startswith('http') for c in m['can_cu']) and m['muc'] in ('chan', 'canh_bao') and m.get('ly_do') and m.get('goi_y_thay')
    ca(f"dữ liệu {m['id']} đủ can_cu/lý do/gợi ý", bool(ok))
# ca bắt được khi soát code 15/12
_kh = lambda t, **k: {'chu': [{'tu': 0, 'den': 2, 'noi_dung': t, 'kieu': 'mo_dau'}], **k}
_r = q.quet(_kh('Hàng tốt nhất. rẻ nhất hôm nay', co_chung_nhan=['tốt nhất']), '.', None, None, {})
ca('co_chung_nhan chỉ hạ đúng cụm có giấy tờ, "rẻ nhất" vẫn chặn', sorted(x['muc'] for x in _r) == ['canh_bao', 'chan'], str(_r))
_r = q.quet(_kh('Giày tốt nhất cho bạn, rẻ nhất hôm nay'), '.', None, None, {})
ca('2 cụm "nhất" báo đúng 2 lần', len(_r) == 2, str(len(_r)))
ca('tên shop có chữ "Nhất" không bị chặn', not q.quet(_kh('Nhất Phát shop xin chào'), '.', None, None, {'ten': 'Nhất Phát shop'}))
ca('"không chứa kháng sinh" không bị chặn', not q.quet(_kh('Kem không chứa kháng sinh'), '.', 'my-pham', None, {}))

print('\nCó ca SAI.' if sai else '\nTất cả OK.')
sys.exit(1 if sai else 0)
