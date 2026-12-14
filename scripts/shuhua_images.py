#!/usr/bin/env python3
"""書畫圖片清單與下載（Wikimedia Commons 公有領域／CC0 圖檔）。

IMAGES: 條目 id -> (Commons 檔名, 取用方式, 授權, 原始出處說明)
取用方式：'orig' 下載原圖；'wNNNN' 下載寬 NNNN 的縮圖；'pN' PDF 第 N 頁（1280px）。
下載後統一壓成網頁尺寸存 img/shuhua/<id>.jpg：
  長卷（寬高比 > 2.2）高 560px、寬上限 9000px；其餘最長邊 1600px。
執行：python3 scripts/shuhua_images.py  （已有的檔案略過；Wikimedia 限流時自動等待重試）
2026-12-14 雲端主機被 Wikimedia 限流，實際是在瀏覽器以同樣規則縮圖後匯入。
"""
import hashlib, io, json, os, subprocess, sys, time, urllib.parse
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'img', 'shuhua')
CACHE = os.path.join(ROOT, 'raw', 'commons')

NPM_OD = '國立故宮博物院 Open Data（Commons 轉載）'
IMAGES = {
  'sf-001': ('寒食帖.jpg', 'orig', 'Public domain', '國立故宮博物院展覽圖檔拼接'),
  'sf-002': ('Su Shi-Former Ode on the Red Cliff.jpg', 'orig', 'Public domain', '國立故宮博物院'),
  'sf-003': ('宋蘇軾尺牘 軸.jpg', 'orig', 'CC0', NPM_OD),
  'sf-004': ('宋四家法書 卷 宋蘇軾書次韻三舍人省上詩.jpg', 'orig', 'CC0', NPM_OD),
  'sf-012': ('宋眉山蘇氏三世遺翰 冊 宋蘇軾尺牘.jpg', 'orig', 'CC0', NPM_OD + '；此開右幅、左幅各一札'),
  'sf-013': ('宋眉山蘇氏三世遺翰 冊 宋蘇軾尺牘.jpg', 'orig', 'CC0', NPM_OD + '；此開右幅、左幅各一札'),
  'sf-016': ('宋四家真蹟 冊 宋蘇軾致知縣朝奉尺牘.jpg', 'orig', 'CC0', NPM_OD),
  'sf-017': ('次辯才韻詩.jpg', 'orig', 'Public domain', '國立故宮博物院'),
  'sf-024': ('Letter to Filial Gentleman Guo Tingping, by Su Shi.jpg', 'orig', 'Public domain', '國立故宮博物院'),
  'sf-029': ('NPM-故書000067 宋蘇軾書歸去來辭 卷.pdf', 'p5', 'Public domain', NPM_OD),
  'sf-030': ('NPM-故書000384 宋蘇軾自書後杞菊賦 卷.pdf', 'p5', 'Public domain', NPM_OD),
  'sf-031': ('NPM-故書000385 宋蘇軾自書漁父詞 卷.pdf', 'p1', 'Public domain', NPM_OD),
  'sf-032': ('NPM-故書000386 宋蘇軾獨樂園詩 卷.pdf', 'p1', 'Public domain', NPM_OD),
  'sf-033': ('NPM-故書000600 宋蘇軾書養生論真蹟 冊.pdf', 'p2', 'Public domain', NPM_OD),
  'sf-034': ('NPM-故書000601 宋蘇軾凌虛臺記 冊.pdf', 'p1', 'Public domain', NPM_OD),
  'sf-036': ('NPM-中書000033 宋蘇軾書畫記 卷.pdf', 'p4', 'Public domain', NPM_OD),
  'sf-037': ('NPM-中書000019 宋蘇軾西湖詩 卷.pdf', 'p3', 'Public domain', NPM_OD),
  'sf-038': ('NPM-中書000045 宋蘇軾中山松醪賦 卷.pdf', 'p2', 'Public domain', NPM_OD),
  'sf-042': ('苏轼行书治平帖卷.png', 'w3840', 'Public domain', '故宮博物院（北京）數字文物庫'),
  'sf-043': ('苏轼新岁展庆，人来得书卷.png', 'w3840', 'Public domain', '故宮博物院（北京）數字文物庫'),
  'sf-048': ('苏轼行书三马图赞残卷.png', 'w3840', 'Public domain', '故宮博物院（北京）數字文物庫'),
  'sf-052': ('苏轼 楷书祭黄幾道文卷.jpg', 'orig', 'Public domain', '上海博物館'),
  'sf-053': ('苏轼 行书答谢民师论文帖卷.jpg', 'orig', 'Public domain', '上海博物館'),
  'sf-055': ("Su Shi - Li Bai's Poem - Google Art Project.jpg", 'w3840', 'Public domain', 'Google Arts & Culture；此圖只是卷後金代蔡松年等人的題跋，不是蘇軾所書正文'),
  'sf-060': ('苏轼醉翁亭记.jpg', 'orig', 'Public domain', '上傳者提供（局部，解析度低）'),
  'sf-065': ('苏轼《颍州祈雨帖》.jpg', 'orig', 'Public domain', '上傳者提供'),
  'hh-03': ('蘇軾 木石圖.jpg', 'orig', 'Public domain', '佳士得 2018 年拍賣圖錄'),
}

SAME = {'sf-013': 'sf-012'}  # 同一開冊頁

UA = 'SuDongpoSite/1.0 (static site build)'

def commons_url(name, how):
    n = name.replace(' ', '_')
    h = hashlib.md5(n.encode()).hexdigest()
    q = urllib.parse.quote(n)
    if how == 'orig':
        return 'https://upload.wikimedia.org/wikipedia/commons/%s/%s/%s' % (h[0], h[:2], q)
    if how.startswith('w'):
        return 'https://upload.wikimedia.org/wikipedia/commons/thumb/%s/%s/%s/%spx-%s' % (h[0], h[:2], q, how[1:], q)
    if how.startswith('p'):
        return 'https://upload.wikimedia.org/wikipedia/commons/thumb/%s/%s/%s/page%s-1280px-%s.jpg' % (h[0], h[:2], q, how[1:], q)

def page_url(name):
    return 'https://commons.wikimedia.org/wiki/File:' + urllib.parse.quote(name.replace(' ', '_'))

def fetch(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return True
    for i in range(8):
        r = subprocess.run(['curl', '-s', '-A', UA, '-o', dest + '.part', '-w', '%{http_code}', url], capture_output=True, text=True)
        if r.stdout == '200':
            os.replace(dest + '.part', dest); time.sleep(3); return True
        if os.path.exists(dest + '.part'): os.remove(dest + '.part')
        wait = 600 if r.stdout == '429' else 20
        print('  %s -> %s, wait %ds' % (os.path.basename(dest), r.stdout, wait), flush=True)
        if r.stdout not in ('429', '000', '503'): return False
        time.sleep(wait)
    return False

def resize(src, dest):
    im = Image.open(src); im.load()
    if im.mode not in ('RGB', 'L'): im = im.convert('RGB')
    w, h = im.size
    if w / h > 2.2:
        nh = min(560, h); nw = round(w * nh / h)
        if nw > 9000: nw = 9000; nh = round(h * nw / w)
    else:
        s = min(1.0, 1600 / max(w, h)); nw, nh = round(w * s), round(h * s)
    if (nw, nh) != (w, h): im = im.resize((nw, nh), Image.LANCZOS)
    im.save(dest, 'JPEG', quality=82, optimize=True, progressive=True)
    return nw, nh

def meta():
    """供 build_shuhua.py 使用：id -> image 欄位"""
    out = {}
    for k, (name, how, lic, via) in IMAGES.items():
        fk = SAME.get(k, k)
        f = os.path.join(OUT, fk + '.jpg')
        if not os.path.exists(f): continue
        w, h = Image.open(f).size
        out[k] = {'file': 'img/shuhua/%s.jpg' % fk, 'w': w, 'h': h, 'license': lic,
                  'source': page_url(name), 'source_name': 'Wikimedia Commons：' + name + ('（PDF 第 %s 頁）' % how[1:] if how.startswith('p') else ''), 'via': via + ('；已裁去拍攝色卡' if how.startswith('p') else '')}
    return out

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); os.makedirs(CACHE, exist_ok=True)
    only = sys.argv[1:]
    for k, (name, how, lic, via) in IMAGES.items():
        if only and k not in only: continue
        dest = os.path.join(OUT, k + '.jpg')
        if os.path.exists(dest) or k in SAME: continue
        raw = os.path.join(CACHE, hashlib.md5((name + how).encode()).hexdigest() + os.path.splitext(name)[1].replace('.pdf', '.jpg'))
        if fetch(commons_url(name, how), raw):
            print('ok', k, resize(raw, dest), flush=True)
        else:
            print('FAIL', k, flush=True)
