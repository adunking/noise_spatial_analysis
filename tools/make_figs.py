# -*- coding: utf-8 -*-
"""生成可视化结果图（PIL 绘制，无 matplotlib 依赖）→ 结果/"""
import csv, math, os, struct
from PIL import Image, ImageDraw, ImageFont

Image.MAX_IMAGE_PIXELS = None
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # 仓库根目录
OUT = os.path.join(ROOT, '结果')
# 正射影像不在仓库里（96 MB），用环境变量 CAMPUS_TIF 指定其绝对路径
TIF = os.environ.get('CAMPUS_TIF', os.path.join(ROOT, 'data', '石湖校区0.24.tif'))
RES = 0.24
os.makedirs(OUT, exist_ok=True)

# ---------- 字体 ----------
FONT_CAND = [r'C:\Windows\Fonts\simhei.ttf', r'C:\Windows\Fonts\msyh.ttc', r'C:\Windows\Fonts\simsun.ttc']
FONT_PATH = next((f for f in FONT_CAND if os.path.exists(f)), None)


def font(sz):
    return ImageFont.truetype(FONT_PATH, sz) if FONT_PATH else ImageFont.load_default()


# ---------- shapefile ----------
def read_shp(path):
    b = open(path, 'rb').read()
    off, out = 100, []
    while off + 8 <= len(b):
        clen = struct.unpack('>i', b[off + 4:off + 8])[0] * 2
        off += 8
        c = b[off:off + clen]
        off += clen
        if len(c) < 44 or struct.unpack('<i', c[0:4])[0] == 0:
            continue
        nparts, npts = struct.unpack('<ii', c[36:44])
        parts = struct.unpack('<%di' % nparts, c[44:44 + 4 * nparts])
        po = 44 + 4 * nparts
        pts = [struct.unpack('<2d', c[po + 16 * i:po + 16 * i + 16]) for i in range(npts)]
        rings = []
        for i, s in enumerate(parts):
            e = parts[i + 1] if i + 1 < nparts else npts
            rings.append(pts[s:e])
        out.append(rings)
    return out


roads = read_shp(os.path.join(ROOT, 'data', 'shihu_road.shp'))
blds = read_shp(os.path.join(ROOT, 'data', 'shihu_building.shp'))
dorms = read_shp(os.path.join(ROOT, 'data', 'shihu_Dorm.shp'))
pts = list(csv.DictReader(open(os.path.join(ROOT, 'data', '01_spatial_base_points.csv'), encoding='utf-8-sig')))
env = {int(r['point_id']): r for r in csv.DictReader(open(os.path.join(ROOT, 'outputs/tables/env_covariates.csv'), encoding='utf-8-sig'))}
gi = {}
for r in csv.DictReader(open(os.path.join(ROOT, 'outputs/tables/gi_results.csv'), encoding='utf-8-sig')):
    gi[(r['period'], int(r['point_id']))] = r
mor = list(csv.DictReader(open(os.path.join(ROOT, 'outputs/tables/moran_results.csv'), encoding='utf-8-sig')))

X0, Y0 = 267617.0, 3460864.011
xs = [float(p['utm_e']) for p in pts]
ys = [float(p['utm_n']) for p in pts]
PAD = 220.0
EX0, EX1 = min(xs) - PAD, max(xs) + PAD
EY0, EY1 = min(ys) - PAD, max(ys) + PAD

im_full = Image.open(TIF).convert('RGB')


def basemap(width_px, gamma=0.55, bright=105):
    c0 = int((EX0 - X0) / RES); c1 = int((EX1 - X0) / RES)
    r0 = int((Y0 - EY1) / RES); r1 = int((Y0 - EY0) / RES)
    crop = im_full.crop((c0, r0, c1, r1))
    sc = width_px / crop.size[0]
    small = crop.resize((width_px, int(crop.size[1] * sc)), Image.LANCZOS)
    # 压暗 + 去饱和，让专题符号跳出来
    gray = small.convert('L').point(lambda v: int(v * gamma + bright))
    return gray.convert('RGB'), sc, (c0 * RES + X0, Y0 - r0 * RES)


def mk_xy(sc, org):
    ox, oy = org
    return lambda x, y: ((x - ox) / RES * sc, (oy - y) / RES * sc)


def draw_vectors(dr, T, road_col=(255, 214, 0), bld_fill=(205, 205, 205), bld_line=(120, 120, 120), rw=2):
    for rings in blds + dorms:
        for ring in rings:
            p = [T(x, y) for x, y in ring]
            if len(p) > 2:
                dr.polygon(p, fill=bld_fill, outline=bld_line)
    for rings in roads:
        for part in rings:
            p = [T(x, y) for x, y in part]
            if len(p) > 1:
                dr.line(p, fill=road_col, width=rw)


def scalebar(dr, T, x_right, y_bottom, length_m=200):
    x1, y1 = T(EX1 - 40, EY0 + 60)
    x2, _ = T(EX1 - 40 - length_m, EY0 + 60)
    dr.line([(x2, y1), (x1, y1)], fill=(0, 0, 0), width=6)
    dr.line([(x2, y1 - 8), (x2, y1 + 8)], fill=(0, 0, 0), width=3)
    dr.line([(x1, y1 - 8), (x1, y1 + 8)], fill=(0, 0, 0), width=3)
    dr.text((x2, y1 + 10), '0', fill=(0, 0, 0), font=font(18))
    dr.text(((x1 + x2) / 2 - 20, y1 + 10), '%d m' % (length_m // 2), fill=(0, 0, 0), font=font(18))
    dr.text((x1 - 45, y1 + 10), '%d m' % length_m, fill=(0, 0, 0), font=font(18))


def north_arrow(dr, x, y, sz=46):
    dr.polygon([(x, y - sz), (x - sz * 0.35, y + sz * 0.35), (x, y + sz * 0.1), (x + sz * 0.35, y + sz * 0.35)],
               fill=(20, 20, 20))
    dr.text((x - 8, y + sz * 0.45), 'N', fill=(20, 20, 20), font=font(22))


def title_bar(img, text, sub=None):
    dr = ImageDraw.Draw(img)
    dr.rectangle([0, 0, img.size[0], 74], fill=(255, 255, 255))
    dr.text((24, 12), text, fill=(20, 20, 20), font=font(34))
    if sub:
        dr.text((24, 48), sub, fill=(90, 90, 90), font=font(17))


# =====================================================================
# 图 1：研究区与采样点
# =====================================================================
W1 = 2000
bm, sc, org = basemap(W1)
T = mk_xy(sc, org)
img = bm.copy()
dr = ImageDraw.Draw(img)
draw_vectors(dr, T)
zone_col = {'宿舍生活区': (0, 120, 255), '教学科研区': (220, 40, 40),
            '食堂与校门': (255, 140, 0), '运动与东侧绿地': (20, 160, 80)}
# 按实地核对结果覆盖个别点的功能区归属（图1 用；数据表未改）
ZONE_OVERRIDE = {5: '教学科研区', 6: '教学科研区', 7: '教学科研区',
                 27: '教学科研区', 28: '教学科研区', 29: '教学科研区',
                 19: '运动与东侧绿地'}
for p in pts:
    pid = int(p['point_id'])
    zone = ZONE_OVERRIDE.get(pid, p['functional_zone'])
    c = zone_col.get(zone, (0, 0, 0))
    x, y = T(float(p['utm_e']), float(p['utm_n']))
    dr.ellipse([x - 9, y - 9, x + 9, y + 9], fill=c, outline=(255, 255, 255), width=2)
    if p['point_type'] == 'gradient':   # 梯度点：同色外加白环
        dr.ellipse([x - 15, y - 15, x + 15, y + 15], outline=(255, 255, 255), width=3)
title_bar(img, '图1  石湖校区采样点分布与道路、建筑矢量', '32 个采样点（23 网格点 + 9 梯度点，梯度点外圈加环）｜底图 0.24 m 正射影像｜EPSG:32651')
dr = ImageDraw.Draw(img)
# 图例底板（半透明白底，避免压在建筑/道路上读不清）
ov = Image.new('RGBA', img.size, (0, 0, 0, 0))
ImageDraw.Draw(ov).rectangle([14, 86, 330, 404], fill=(255, 255, 255, 216), outline=(150, 150, 150, 255))
img.paste(Image.alpha_composite(img.convert('RGBA'), ov).convert('RGB'), (0, 0))
dr = ImageDraw.Draw(img)
lx = 24
ly = 96
dr.text((lx, ly), '采样点功能区', fill=(30, 30, 30), font=font(19))
ly += 30
for k, c in zone_col.items():
    dr.ellipse([lx + 2, ly + 3, lx + 18, ly + 19], fill=c, outline=(255, 255, 255), width=2)
    dr.text((lx + 28, ly), k, fill=(30, 30, 30), font=font(19))
    ly += 30
ly += 4
dr.ellipse([lx + 2, ly + 3, lx + 18, ly + 19], fill=(150, 150, 150), outline=(255, 255, 255), width=2)
dr.ellipse([lx - 4, ly - 3, lx + 24, ly + 25], outline=(120, 120, 120), width=2)
dr.text((lx + 34, ly), '梯度点（外环）', fill=(30, 30, 30), font=font(19))
ly += 40
dr.rectangle([lx, ly + 8, lx + 40, ly + 12], fill=(255, 214, 0))
dr.text((lx + 48, ly), '道路', fill=(30, 30, 30), font=font(19))
ly += 30
dr.rectangle([lx, ly + 8, lx + 40, ly + 12], fill=(205, 205, 205))
dr.text((lx + 48, ly), '建筑', fill=(30, 30, 30), font=font(19))
scalebar(dr, T, 0, 0)
north_arrow(dr, img.size[0] - 70, 130)
img.save(os.path.join(OUT, '图1_研究区与采样点.png'), dpi=(300, 300))
print('图1 ok', img.size)

# =====================================================================
# 图 2：环境协变量（距道路距离 / 建筑密度）
# =====================================================================
def seq_color(t, stops):
    t = max(0.0, min(1.0, t))
    pos = t * (len(stops) - 1)
    i = min(int(pos), len(stops) - 2)
    f = pos - i
    a, b = stops[i], stops[i + 1]
    return tuple(int(a[k] + (b[k] - a[k]) * f) for k in range(3))


YlOrRd = [(255, 255, 204), (255, 237, 160), (254, 217, 118), (254, 178, 76), (253, 141, 60), (240, 59, 32), (189, 0, 38)]
Blues = [(247, 251, 255), (198, 219, 239), (158, 202, 225), (107, 174, 214), (49, 130, 189), (8, 81, 156)]

W2 = 1500
bm2, sc2, org2 = basemap(W2)
T2 = mk_xy(sc2, org2)

fig2 = [('a', 'dist_road_m', '距最近道路距离', Blues, 80.0, 'm', '图2a_距最近道路距离.png'),
        ('b', 'bldg_density_50m', '50 m 缓冲区建筑密度', YlOrRd, 0.5, '', '图2b_50m建筑密度.png')]
for tag, key, label, stops, vmax, unit, fname in fig2:
    img = bm2.copy()
    dr = ImageDraw.Draw(img)
    for rings in roads:
        for part in rings:
            p = [T2(x, y) for x, y in part]
            if len(p) > 1:
                dr.line(p, fill=(200, 200, 200), width=1)
    for p in pts:
        pid = int(p['point_id'])
        v = float(env[pid][key])
        x, y = T2(float(p['utm_e']), float(p['utm_n']))
        c = seq_color(v / vmax, stops)
        dr.ellipse([x - 15, y - 15, x + 15, y + 15], fill=c, outline=(40, 40, 40), width=2)
        dr.text((x + 18, y - 9), p['point_id'], fill=(25, 25, 25), font=font(14))
    title_bar(img, '图2%s  环境协变量：%s' % (tag, label),
              '分级符号：%s｜底图已压暗｜EPSG:32651' % (('0–%g m' % vmax) if unit else ('0–%g' % vmax)))
    dr = ImageDraw.Draw(img)
    lx, ly = img.size[0] - 300, 100
    ov2 = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(ov2).rectangle([lx - 16, ly - 14, lx + 250, ly + 250], fill=(255, 255, 255, 225), outline=(150, 150, 150, 255))
    img.paste(Image.alpha_composite(img.convert('RGBA'), ov2).convert('RGB'), (0, 0))
    dr = ImageDraw.Draw(img)
    dr.text((lx, ly - 4), label + ('（m）' if unit else ''), fill=(20, 20, 20), font=font(19))
    for i in range(5):
        v = vmax * (i + 0.5) / 5
        c = seq_color((i + 0.5) / 5, stops)
        yy = ly + 32 + i * 38
        dr.ellipse([lx, yy, lx + 26, yy + 26], fill=c, outline=(40, 40, 40))
        dr.text((lx + 36, yy + 2), ('%.2f' if vmax <= 1 else '%.0f') % v, fill=(30, 30, 30), font=font(18))
    scalebar(dr, T2, 0, 0)
    north_arrow(dr, img.size[0] - 70, 130)
    img.save(os.path.join(OUT, fname), dpi=(300, 300))
    print('  ->', fname, img.size)

# =====================================================================
# 图 3：Gi* 冷热点（三个时段各出一张）
# =====================================================================
BIN_COL = {3: (189, 0, 38), 2: (240, 59, 32), 1: (252, 141, 89), 0: (200, 200, 200),
           -1: (146, 197, 222), -2: (49, 130, 189), -3: (8, 48, 107)}
BIN_TXT = {3: '热点 99%', 2: '热点 95%', 1: '热点 90%', 0: '不显著', -1: '冷点 90%', -2: '冷点 95%', -3: '冷点 99%'}
period_cn = {'morning': '早 08:00–09:00', 'noon': '中 11:30–12:30', 'night': '晚 19:00–20:00'}
period_tag = {'morning': 'a', 'noon': 'b', 'night': 'c'}
period_file = {'morning': '图3a_冷热点_早间.png', 'noon': '图3b_冷热点_午间.png', 'night': '图3c_冷热点_晚间.png'}

W3 = 1500
bm3, sc3, org3 = basemap(W3, gamma=0.5, bright=115)
T3 = mk_xy(sc3, org3)
for per in ['morning', 'noon', 'night']:
    img = bm3.copy()
    dr = ImageDraw.Draw(img)
    draw_vectors(dr, T3, road_col=(150, 150, 150), bld_fill=None, bld_line=(170, 170, 170), rw=1)
    for p in pts:
        pid = int(p['point_id'])
        rec = gi.get((per, pid))
        if not rec:
            continue
        b = int(rec['gi_bin'])
        x, y = T3(float(p['utm_e']), float(p['utm_n']))
        c = BIN_COL[b]
        r = 22 if b != 0 else 16
        if b != 0:
            dr.ellipse([x - r - 6, y - r - 6, x + r + 6, y + r + 6], outline=(60, 60, 60), width=2)
        dr.ellipse([x - r, y - r, x + r, y + r], fill=c, outline=(30, 30, 30), width=2)
        dr.text((x + r + 4, y - 10), p['point_id'], fill=(25, 25, 25), font=font(15))
    m = next(x for x in mor if x['period'] == per and x['subset'] == 'all_points')
    title_bar(img, '图3%s  %s 噪声冷热点（Getis-Ord Gi*）' % (period_tag[per], period_cn.get(per, per)),
              "d = 250 m｜Moran's I = %s（Z = %s，p = %s）｜RdBu 反向色带" % (m['moran_i'], m['z_score'], m['p_value']))
    # 图底图例
    dr = ImageDraw.Draw(img)
    W, H = img.size
    ov3 = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(ov3).rectangle([18, H - 78, 18 + 7 * 150 + 12, H - 16], fill=(255, 255, 255, 228), outline=(150, 150, 150, 255))
    img.paste(Image.alpha_composite(img.convert('RGBA'), ov3).convert('RGB'), (0, 0))
    dr = ImageDraw.Draw(img)
    for i, b in enumerate([3, 2, 1, 0, -1, -2, -3]):
        x = 36 + i * 150
        dr.ellipse([x, H - 62, x + 26, H - 36], fill=BIN_COL[b], outline=(30, 30, 30), width=2)
        dr.text((x + 34, H - 60), BIN_TXT[b], fill=(25, 25, 25), font=font(17))
    scalebar(dr, T3, 0, 0)
    north_arrow(dr, W - 70, 130)
    img.save(os.path.join(OUT, period_file[per]), dpi=(300, 300))
    print('  ->', period_file[per], img.size)

# =====================================================================
# 图 4：Moran's I 柱状图
# =====================================================================
W4, H4 = 1600, 900
img = Image.new('RGB', (W4, H4), (255, 255, 255))
dr = ImageDraw.Draw(img)
dr.text((40, 30), "图4  全局 Moran's I 随时段变化（d = 250 m，999 次置换）", fill=(20, 20, 20), font=font(30))
L, R, TOP, BOT = 140, W4 - 60, 190, H4 - 140
ymin, ymax = -0.2, 0.35
dr.line([(L, BOT), (R, BOT)], fill=(60, 60, 60), width=2)
dr.line([(L, TOP), (L, BOT)], fill=(60, 60, 60), width=2)


def Y(v):
    return BOT - (v - ymin) / (ymax - ymin) * (BOT - TOP)


for tick in [-0.2, -0.1, 0.0, 0.1, 0.2, 0.3]:
    y = Y(tick)
    dr.line([(L - 8, y), (L, y)], fill=(60, 60, 60), width=2)
    dr.text((L - 62, y - 9), '%.1f' % tick, fill=(40, 40, 40), font=font(17))
    dr.line([(L, y), (R, y)], fill=(230, 230, 230), width=1)
dr.text((18, TOP - 34), "Moran's I", fill=(40, 40, 40), font=font(18))

groups = ['morning', 'noon', 'night']
gw = (R - L) / 3.0
for gi_, per in enumerate(groups):
    xc = L + gw * (gi_ + 0.5)
    for si, (subset, col) in enumerate([('all_points', (66, 133, 244)), ('grid_only', (234, 67, 53))]):
        rec = next(x for x in mor if x['period'] == per and x['subset'] == subset)
        v = float(rec['moran_i'])
        bw = 56
        x = xc + (si - 0.5) * (bw + 12) - bw / 2
        y0, y1 = Y(0), Y(v)
        dr.rectangle([x, min(y0, y1), x + bw, max(y0, y1)], fill=col, outline=(40, 40, 40))
        lab = '%.3f' % v
        dr.text((x + 4, y1 - 26 if v > 0 else y1 + 6), lab, fill=(30, 30, 30), font=font(17))
        dr.text((x - 4, BOT + 44), 'p=%s' % rec['p_value'], fill=(90, 90, 90), font=font(14))
    dr.text((xc - 40, BOT + 14), period_cn[per][:2], fill=(30, 30, 30), font=font(20))
# 图例
lx, ly = R - 330, TOP - 40
dr.rectangle([lx, ly, lx + 24, ly + 20], fill=(66, 133, 244))
dr.text((lx + 34, ly + 1), '32 点全集', fill=(30, 30, 30), font=font(18))
dr.rectangle([lx + 150, ly, lx + 174, ly + 20], fill=(234, 67, 53))
dr.text((lx + 184, ly + 1), '23 网格点（敏感性）', fill=(30, 30, 30), font=font(18))
dr.text((40, H4 - 60), '注：p 为置换检验双侧 p 值；仅夜间（19:00–20:00）呈显著正相关。', fill=(80, 80, 80), font=font(17))
img.save(os.path.join(OUT, '图4_Moran指数.png'), dpi=(300, 300))
print('图4 ok')

# =====================================================================
# 图 5：噪声与环境协变量相关性散点
# =====================================================================
leq = {}
for r in csv.DictReader(open(os.path.join(ROOT, 'data', '02_spatiotemporal_interp.csv'), encoding='utf-8-sig')):
    leq[(r['period'], int(r['point_id']))] = float(r['leq_energy'])


def _betacf(a, b, x):
    MAXIT, EPS, FPMIN = 200, 3e-12, 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    if abs(d) < FPMIN: d = FPMIN
    d = 1.0 / d
    h = d
    for m in range(1, MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN: d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN: c = FPMIN
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN: d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN: c = FPMIN
        d = 1.0 / d
        de = d * c
        h *= de
        if abs(de - 1.0) < EPS: break
    return h


def _betai(a, b, x):
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    lbeta = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
    bt = math.exp(lbeta + a * math.log(x) + b * math.log(1 - x))
    if x < (a + 1) / (a + b + 2):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1 - x) / b


def t_pvalue(t, df):
    return _betai(df / 2.0, 0.5, df / (df + t * t))


def pearson(xs_, ys_):
    n = len(xs_)
    mx, my = sum(xs_) / n, sum(ys_) / n
    sx = math.sqrt(sum((v - mx) ** 2 for v in xs_))
    sy = math.sqrt(sum((v - my) ** 2 for v in ys_))
    r = sum((xs_[i] - mx) * (ys_[i] - my) for i in range(n)) / (sx * sy)
    t = r * math.sqrt((n - 2) / max(1e-12, 1 - r * r))
    p = t_pvalue(t, n - 2)
    return r, p


plots_meta = [('a', 'morning', '早 08:00–09:00', (156, 39, 176), '图5a_相关_早间.png'),
              ('b', 'noon', '中 11:30–12:30', (0, 150, 136), '图5b_相关_午间.png'),
              ('c', 'night', '晚 19:00–20:00', (66, 133, 244), '图5c_相关_晚间.png')]
covs = [('dist_road_m', '距最近道路距离 (m)'), ('bldg_density_50m', '50 m 缓冲区建筑密度')]
PW, PH = 740, 660
summary = []


def draw_panel(dr, ox, oy, xv, yv, xlabel, col, title):
    L, R, TOP, BOT = ox + 96, ox + PW - 46, oy + 78, oy + PH - 92
    xmin, xmax = min(xv), max(xv)
    if xmax - xmin < 1e-9:
        xmax = xmin + 1
    ymin2, ymax2 = math.floor(min(yv)) - 1, math.ceil(max(yv)) + 1
    dr.rectangle([L, TOP, R, BOT], outline=(200, 200, 200))
    for i in range(1, 5):
        xx = L + (R - L) * i / 5
        yy = BOT - (BOT - TOP) * i / 5
        dr.line([(xx, TOP), (xx, BOT)], fill=(238, 238, 238))
        dr.line([(L, yy), (R, yy)], fill=(238, 238, 238))
    XX = lambda v: L + (v - xmin) / (xmax - xmin) * (R - L)
    YY = lambda v: BOT - (v - ymin2) / (ymax2 - ymin2) * (BOT - TOP)
    r, p = pearson(xv, yv)
    mx, my = sum(xv) / len(xv), sum(yv) / len(yv)
    b = sum((xv[i] - mx) * (yv[i] - my) for i in range(len(xv))) / max(1e-12, sum((v - mx) ** 2 for v in xv))
    a = my - b * mx
    dr.line([(XX(xmin), YY(a + b * xmin)), (XX(xmax), YY(a + b * xmax))], fill=col, width=3)
    for i in range(len(xv)):
        dr.ellipse([XX(xv[i]) - 7, YY(yv[i]) - 7, XX(xv[i]) + 7, YY(yv[i]) + 7],
                   fill=col, outline=(40, 40, 40), width=1)
    dr.text((ox + 20, oy + 8), title, fill=(25, 25, 25), font=font(21))
    dr.text((ox + 20, oy + 42), 'r = %.3f,  p = %.3f,  n = %d' % (r, p, len(xv)), fill=(70, 70, 70), font=font(18))
    dr.text(((L + R) / 2 - 80, BOT + 30), xlabel, fill=(40, 40, 40), font=font(18))
    dr.text((ox + 6, (TOP + BOT) / 2 - 22), 'L', fill=(40, 40, 40), font=font(18))
    dr.text((ox + 6, (TOP + BOT) / 2), 'Aeq', fill=(40, 40, 40), font=font(16))
    dr.text((ox + 6, (TOP + BOT) / 2 + 22), 'dB(A)', fill=(120, 120, 120), font=font(13))
    for t in range(5):
        v = ymin2 + (ymax2 - ymin2) * t / 4
        dr.text((L - 52, BOT - (BOT - TOP) * t / 4 - 9), '%.0f' % v, fill=(60, 60, 60), font=font(16))
        xv2 = xmin + (xmax - xmin) * t / 4
        dr.text((L + (R - L) * t / 4 - 18, BOT + 6), ('%.2f' if xmax <= 1 else '%.0f') % xv2,
                fill=(60, 60, 60), font=font(16))
    return r, p


for tag, per, percn, col, fname in plots_meta:
    canvas = Image.new('RGB', (PW * 2 + 60, PH + 150), (255, 255, 255))
    dr = ImageDraw.Draw(canvas)
    dr.text((30, 22), '图5%s  %s 噪声声级与环境协变量的相关性（Pearson）' % (tag, percn),
            fill=(20, 20, 20), font=font(27))
    dr.text((30, 62), 'n = 32 个采样点｜实线为最小二乘拟合，p 为 t 检验双侧值', fill=(110, 110, 110), font=font(17))
    yv = [leq[(per, int(p['point_id']))] for p in pts]
    for k, (key, xlabel) in enumerate(covs):
        xv = [float(env[int(p['point_id'])][key]) for p in pts]
        r, p = draw_panel(dr, 30 + k * (PW + 10), 100, xv, yv, xlabel, col, 'L_Aeq ~ %s' % xlabel)
        summary.append((key, per, r, p))
    canvas.save(os.path.join(OUT, fname), dpi=(300, 300))
    print('  ->', fname, canvas.size)

with open(os.path.join(OUT, '统计摘要.txt'), 'w', encoding='utf-8') as f:
    f.write('可视化结果统计摘要\n====================\n\n')
    f.write("[全局 Moran's I] d=250 m, 999 次置换\n")
    for r in mor:
        f.write('  %-8s %-11s n=%-3s I=%s  Z=%s  p=%s\n' % (r['period'], r['subset'], r['n'], r['moran_i'], r['z_score'], r['p_value']))
    f.write('\n[Gi* 分级计数]\n')
    for per in ['morning', 'noon', 'night']:
        cnt = {}
        for (pp, pid), r in gi.items():
            if pp == per:
                cnt[int(r['gi_bin'])] = cnt.get(int(r['gi_bin']), 0) + 1
        f.write('  %-8s ' % per + '  '.join('%s=%d' % (BIN_TXT[b], cnt.get(b, 0)) for b in [3, 2, 1, 0, -1, -2, -3]) + '\n')
    f.write('\n[Pearson 相关]\n')
    for key, per, r, p in summary:
        f.write('  %-8s %-18s r=%.3f  p=%.3f\n' % (per, key, r, p))
    f.write('\n[环境协变量范围]\n')
    dv = [float(env[int(p['point_id'])]['dist_road_m']) for p in pts]
    bv = [float(env[int(p['point_id'])]['bldg_density_50m']) for p in pts]
    f.write('  dist_road_m: %.1f–%.1f m（均值 %.1f）\n' % (min(dv), max(dv), sum(dv) / len(dv)))
    f.write('  bldg_density_50m: %.3f–%.3f（均值 %.3f）\n' % (min(bv), max(bv), sum(bv) / len(bv)))
print('done')
