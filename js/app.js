/* 一樽江月：前端讀取 data/*.json 並以 hash 路由渲染。 */
(function () {
  'use strict';

  const app = document.getElementById('app');
  const DATA = {};
  const PLACE_COLORS = {
    meishan: '#7d8f69', bianjing: '#b08d57', fengxiang: '#8c6f5a', hangzhou: '#5f8a8b',
    mizhou: '#9a7aa0', xuzhou: '#c27c4e', huzhou: '#6e8fb5', huangzhou: '#a23b2c',
    jinling: '#8d9b8a', changzhou: '#b9a37e', dengzhou: '#7b9db0', yingzhou: '#a9b47f',
    yangzhou: '#d4a5a0', dingzhou: '#8a8a8a', huizhou: '#cf9b3f', danzhou: '#3f7d6e'
  };

  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  async function load() {
    const names = ['ci', 'timeline', 'places', 'people'];
    const res = await Promise.all(names.map((n) => fetch('data/' + n + '.json').then((r) => r.json())));
    names.forEach((n, i) => { DATA[n] = res[i]; });
    DATA.placeById = Object.fromEntries(DATA.places.map((p) => [p.id, p]));
    DATA.yearMap = Object.fromEntries(DATA.timeline.map((t) => [t.year, t]));
    DATA.ciById = Object.fromEntries(DATA.ci.map((w, i) => [w.id, i]));
  }

  function placeName(id) {
    const p = DATA.placeById[id];
    return p ? p.song_name : id;
  }

  function setTitle(t) {
    document.title = (t ? t + ' · ' : '') + '一樽江月';
  }

  function setNav(key) {
    document.querySelectorAll('[data-nav]').forEach((a) => a.classList.toggle('active', a.dataset.nav === key));
  }

  function tags(w) {
    let s = '';
    if (w.fragment) s += '<span class="tag">殘篇</span>';
    if (w.variants && w.variants.length) s += '<span class="tag warn">異文 ' + w.variants.length + '</span>';
    if (w.buyi) s += '<span class="tag">補遺</span>';
    if (!w.source2) s += '<span class="tag">單源</span>';
    if (w.year) s += '<span class="tag">' + w.year + '</span>';
    return s;
  }

  /* ---------- 首頁 ---------- */
  function renderHome() {
    setTitle(''); setNav('');
    const epi = DATA.ci.find((w) => w.first_line.indexOf('大江東去') === 0);
    let epigraph = '';
    if (epi) {
      const line = epi.text.find((l) => l.indexOf('江月') >= 0) || '';
      epigraph = '<p class="epigraph"><a href="#/ci/' + epi.id + '">' + esc(line) + '</a><br><span class="small">——' + esc(epi.title) + '</span></p>';
    }
    // 每處地點第一次所在的年份
    const first = {};
    DATA.timeline.forEach((t) => t.place.forEach((p) => { if (!(p in first)) first[p] = t.year; }));
    const order = Object.keys(first).sort((a, b) => first[a] - first[b] || 0);
    const cells = DATA.timeline.map((t) => {
      const p = t.place[t.place.length - 1];
      return '<a href="#/year/' + t.year + '" title="' + t.year + ' ' + esc(t.era) + ' · ' + esc(t.place.map(placeName).join('→')) + '" style="background:' + (PLACE_COLORS[p] || '#ccc') + '">' +
        ((t.year % 10 === 0 && t.year < 1100 && t.year > 1040) || t.year === 1037 || t.year === 1101 ? '<span>' + t.year + '</span>' : '') + '</a>';
    }).join('');
    const legend = order.map((p) => '<li><i style="background:' + (PLACE_COLORS[p] || '#ccc') + '"></i><a href="#/map/' + p + '">' + esc(placeName(p)) + '</a>' +
      ' <a class="yr" href="#/year/' + first[p] + '">' + first[p] + '</a></li>').join('');
    app.innerHTML =
      '<div class="home">' +
      '<figure class="portrait"><img src="img/su-shi-zhao-mengfu.jpg" width="750" height="1766" alt="趙孟頫繪蘇軾像">' +
      '<figcaption class="src">元·趙孟頫繪蘇軾像（〈赤壁二賦〉冊前）。圖：<a href="https://commons.wikimedia.org/wiki/File:Su_shi.jpg">Wikimedia Commons</a>，公有領域。</figcaption></figure>' +
      '<section class="lifecol"><h2>一生行跡 <a class="small" href="#/map">行跡圖</a></h2><p class="muted small">每格一年（1037–1101），顏色為該年所在之地；地名按初到之年排列。點擊進入該年。</p>' +
      '<div class="vlife"><div class="vbar">' + cells + '</div><ol class="vlegend">' + legend + '</ol></div>' +
      epigraph + '</section></div>' +
      '<p class="home-foot small"><a href="#/progress">建設進度</a> · <a href="#/about">凡例</a></p>';
  }

  /* ---------- 建設進度 ---------- */
  /* ---------- 一生行跡圖（李常生製作），併入行跡頁 ---------- */
  function placeSpans() {
    const first = {}, yrs = {};
    DATA.timeline.forEach((t) => t.place.forEach((p) => {
      if (!(p in first)) first[p] = t.year;
      (yrs[p] = yrs[p] || []).push(t.year);
    }));
    const order = Object.keys(first).sort((a, b) => first[a] - first[b]);
    // 連續年份合併為「1071–1074」
    const spans = (ys) => {
      const out = [];
      ys.forEach((y) => { const l = out[out.length - 1]; if (l && y === l[1] + 1) l[1] = y; else out.push([y, y]); });
      return out.map(([a, b]) => '<a href="#/year/' + a + '">' + a + '</a>' + (b > a ? '–<a href="#/year/' + b + '">' + b + '</a>' : '')).join('、');
    };
    return { order, spans: (p) => spans(yrs[p] || []) };
  }
  function renderProgress() {
    setTitle('建設進度'); setNav('');
    const n = (k, f) => (DATA[k] || []).filter(f).length;
    const tlCount = (st) => DATA.timeline.reduce((m, t) => m + t.events.filter((e) => e.status === st).length, 0);
    const fmt = (x) => x.toLocaleString('en-US');
    app.innerHTML = '<h1>建設進度</h1><ul>' +
      '<li><b>意象與主題</b>（2026-12-14）：<a href="#/yixiang">意象</a> 53 個，按統計標準選出，每個列出詩、詞、賦中的全部用例；<a href="#/zhuti">主題</a> 10 個，只彙集古人評論與蘇軾自述的原文，逐字核對，現代學者的論述待補。</li>' +
      '<li><b>詞</b>：' + DATA.ci.length + ' 首。底本次序為朱祖謀《東坡樂府》→ 四庫本《東坡全集》→ 維基文庫《東坡全集》補遺 →《全宋詞》→《全宋詩》（主人 2026-12-13 定）：朱本 333 首，補遺 22 首，《全宋詞》14 首；標點據《全宋詞》對齊移入，缺者據同詞牌同字數之詞補。繫年 ' + n('ci', (w) => w.year) + ' 首（朱本編年、案語，以龍榆生《東坡樂府箋》參證）。</li>' +
      '<li><b>詩</b>：' + fmt(DATA.shi ? DATA.shi.length : 2825) + ' 首。四庫本《東坡全集》2,519 首，補遺 160 首，《全宋詩》146 首（其中 89 條為只存題目首句的存目）；篇題從四庫本，《全宋詩》題不同者注明。繫年 419 首。</li>' +
      '<li><b>文</b>：3,606 篇。四庫本《東坡全集》2,583 篇，補遺 1,023 篇；2,415 篇據有標點本加標點。繫年 465 篇（篇首篇末紀年、地名、王譜）。</li>' +
      '<li><b>校記</b>：詞 596 條、詩 3,309 條、文 6,168 條，一律作「《某集》又作……」，同字異體不出校。</li>' +
      '<li><b>年表</b>：1037–1101 逐年，事件 ' + DATA.timeline.reduce((m, t) => m + t.events.length, 0) + ' 條，已核 ' + tlCount('已核') + '、有出入 ' + tlCount('有出入') + '。依據《宋史》本傳與本紀、《續資治通鑑長編》、王宗稷《東坡先生年譜》及蘇軾表狀詩文的紀年與署銜；二手資料只作參照。</li>' +
      '<li><b>時人</b>（2026-12-14）：<a href="#/shiren">時人紀念、評價蘇軾之文</a>，蘇轍墓誌銘與祭文、門人祭文像贊、歐陽修等書信、黃庭堅等題跋，全文自維基文庫四庫全書本截取；另有短評一頁。</li>' +
      '<li><b>書畫</b>：<a href="#/shuhua">書畫目錄</a>列存世墨跡、傳世畫作、刻帖碑刻及《式古堂書畫彙考》著錄篇題，各條注明出處；有紀年者連到年表。</li>' +
      '<li><b>行跡與人物</b>：<a href="#/map">行跡</a>（李常生〈蘇軾一生行跡圖〉，圖上可點各地）' + DATA.places.length + ' 處地點；<a href="#/people">人物</a> ' + DATA.people.length + ' 人，簡介引維基百科（繁體版）。</li>' +
      '<li><b>待做</b>：意象與主題；依孔凡禮《蘇軾年譜》等補繫未繫年作品。</li></ul>';
  }

  /* ---------- 詞作列表 ---------- */
  function renderCiList(params) {
    setTitle('東坡詞'); setNav('ci');
    const cipais = {};
    DATA.ci.forEach((w) => { cipais[w.cipai] = (cipais[w.cipai] || 0) + 1; });
    const opts = Object.keys(cipais).sort((a, b) => cipais[b] - cipais[a])
      .map((c) => '<option value="' + esc(c) + '">' + esc(c) + '（' + cipais[c] + '）</option>').join('');
    app.innerHTML =
      '<h1>東坡詞</h1>' +
      '<div class="toolbar">' +
      '<input type="search" id="q" placeholder="搜尋詞牌、首句、小序、正文" value="' + esc(params.get('q') || '') + '">' +
      '<select id="cp"><option value="">全部詞牌</option>' + opts + '</select>' +
      '<label><input type="checkbox" id="vo"> 只看有異文</label>' +
      '<label><input type="checkbox" id="yo"> 只看已繫年</label>' +
      '<select id="so"><option value="">按編號</option><option value="year">按年份</option></select>' +
      '</div><p class="count" id="count"></p><ul class="work-list" id="list"></ul>';
    const q = document.getElementById('q'), cp = document.getElementById('cp');
    const vo = document.getElementById('vo'), yo = document.getElementById('yo'), so = document.getElementById('so');
    so.value = params.get('sort') || '';
    cp.value = params.get('cipai') || '';
    vo.checked = params.get('v') === '1';
    yo.checked = params.get('y') === '1';

    function update() {
      const term = q.value.trim();
      const items = DATA.ci.filter((w) => {
        if (cp.value && w.cipai !== cp.value) return false;
        if (vo.checked && !(w.variants && w.variants.length)) return false;
        if (yo.checked && !w.year) return false;
        if (!term) return true;
        return (w.title + (w.preface || '') + w.text.join('')).indexOf(term) >= 0;
      });
      if (so.value === 'year') items.sort((a, b) => (a.year || 9999) - (b.year || 9999));
      document.getElementById('count').textContent = '共 ' + items.length + ' 首';
      document.getElementById('list').innerHTML = items.map((w) =>
        '<li><span class="wid">' + w.id + '</span><span class="wt"><a href="#/ci/' + w.id + '">' + esc(w.title) + '</a>' + tags(w) +
        (w.preface ? '<span class="wp">' + esc(w.preface.length > 40 ? w.preface.slice(0, 40) + '……' : w.preface) + '</span>' : '') +
        '</span></li>').join('');
      const sp = new URLSearchParams();
      if (term) sp.set('q', term);
      if (cp.value) sp.set('cipai', cp.value);
      if (vo.checked) sp.set('v', '1');
      if (yo.checked) sp.set('y', '1');
      if (so.value) sp.set('sort', so.value);
      const h = '#/ci' + (sp.toString() ? '?' + sp.toString() : '');
      if (location.hash !== h) history.replaceState(null, '', h);
    }
    [q, cp, vo, yo, so].forEach((el) => el.addEventListener('input', update));
    update();
  }

  /* ---------- 單篇 ---------- */
  function vcell(t, raw, v) {
    if (!t) return '<span class="muted">（無）</span>';
    // 簡繁轉換後字形相同者，附註底本原字形
    return esc(t) + (v.base === v.other ? ' <span class="muted small">（原作' + esc(raw) + '）</span>' : '');
  }

  function variantCtx(v) {
    // context 形如「前文〔異文〕後文」
    return esc(v.context).replace('〔', '<b>').replace('〕', '</b>');
  }

  function renderCi(id) {
    const idx = DATA.ciById[id];
    if (idx == null) return renderNotFound();
    const w = DATA.ci[idx];
    setTitle(w.title); setNav('ci');
    const prev = DATA.ci[idx - 1], next = DATA.ci[idx + 1];
    const yearInfo = (w.year
      ? '<a href="#/year/' + w.year + '">' + w.year + '（' + esc(DATA.yearMap[w.year].era) + '）</a>' + (w.year_disputed ? '<span class="tag warn">存疑</span>' : '') +
        '<br><span class="src">' + linkYears(esc(w.year_note || '')) + '</span>'
      : '<span class="muted">待繫年</span>' + (w.year_note ? '<br><span class="src">' + linkYears(esc(w.year_note)) + '</span>' : '')) +
      (w.year_alt && w.year_alt.length ? '<br><span class="muted small">另說：' + w.year_alt.map((a) => '<a href="#/year/' + a.year + '">' + a.year + '</a>（' + esc(a.note) + '）').join('；') + '</span>' : '');
    const placeInfo = w.place
      ? esc(placeName(w.place)) + ' <span class="muted">' + esc(w.place_note || '') + '</span>'
      : '<span class="muted">待考</span>';
    let variants = '';
    if (w.variants && w.variants.length) {
      variants = '<h2>異文 <span class="muted small">（' + esc(w.variants_status) + '）</span></h2><div class="table-wrap"><table><tr><th>底本</th><th>校本（已採）</th><th>上下文（底本）</th></tr>' +
        w.variants.map((v) => '<tr><td>' + vcell(v.base, v.base_s, v) + '</td><td>' + vcell(v.other, v.other_s, v) + '</td><td class="var-ctx">' + variantCtx(v) + '</td></tr>').join('') +
        '</table></div><p class="muted small">異文據底本、校本原字形（簡體）比對，此處顯示繁體。</p>';
    }
    app.innerHTML =
      '<article class="poem"><h1>' + esc(w.title) + tags(w) + '</h1>' +
      (w.preface ? '<p class="preface">' + esc(w.preface) + '</p>' : '') +
      '<div class="text" id="text">' + w.text.map((l) => '<p>' + esc(l) + '</p>').join('') + '</div>' +
      (w.attribution_note ? '<p class="small"><span class="tag warn">作者存疑</span> 原頁題注：' + esc(w.attribution_note) + '</p>' : '') +
      (w.buyi ? '<p class="small muted">補遺篇目；正文與標點照錄維基文庫原頁，單源，待審。</p>' : '<p class="small views">' + [['text', '定本']].concat(w.text_qsc ? [['text_qsc', '全宋詞本']] : []).concat([['text_original', '全宋詞簡體原字形']])
        .map((v, i) => '<button class="link' + (i ? '' : ' on') + '" data-view="' + v[0] + '">' + v[1] + '</button>').join(' · ') +
      '<br><span class="src">' + (w.source_main ? '底本：' + esc(w.source_main.name) + (w.source_main.note ? '（' + esc(w.source_main.note) + '）' : '') + '。' : '') + esc(w.glyph_note || '') + '</span>' +
      (w.punct_by_cipai ? '<br><span class="src">' + esc(w.punct_by_cipai) + '。</span>' : '') +
      (w.punct_by_stanza ? '<br><span class="src">' + esc(w.punct_by_stanza) + '。</span>' : '') +
      (w.punct_note ? '<br><span class="tag warn">標點待補</span> <span class="src">' + esc(w.punct_note) + '</span>' : '') + '</p>') +
      (w.jiju ? '<p class="src">集句出處（朱本句下小字注）：' + w.jiju.map((j) => esc(j[0]) + '（' + esc(j[1]) + '）').join('；') + '。</p>' : '') +
      jiaojiHtml(w) +
      (w.zhu_jiao ? '<p class="src">朱本原校語、案語（照錄，無標點）：' + esc(w.zhu_jiao) + '</p>' : '') +
      (function () {
        const notes = (w.variants || []).filter((v) => v.note);
        return notes.length ? '<ol class="jiaoji">' + notes.map((v) => '<li>' + esc(v.note) + '</li>').join('') + '</ol>' : '';
      })() +
      '</article>' +
      '<section class="meta"><dl>' +
      '<dt>編號</dt><dd>' + w.id + '</dd>' +
      '<dt>詞牌</dt><dd><a href="#/ci?cipai=' + encodeURIComponent(w.cipai) + '">' + esc(w.cipai) + '</a></dd>' +
      '<dt>繫年</dt><dd>' + yearInfo + '</dd>' +
      '<dt>地點</dt><dd>' + placeInfo + '</dd>' +
      '<dt>底本</dt><dd>' + (w.source_main ? (w.source_main.url ? '<a href="' + esc(w.source_main.url) + '">' + esc(w.source_main.name) + '</a>' : esc(w.source_main.name)) + '；標點據 chinese-poetry · ' + esc(w.source.path) : w.buyi ? '<a href="' + esc(w.source.url) + '">' + esc(w.source.dataset) + '</a>' : 'chinese-poetry · ' + esc(w.source.path) + ' 第 ' + (w.source.index + 1) + ' 條') + '</dd>' +
      '<dt>他本</dt><dd>' + (w.buyi ? '<span class="muted">（無）</span>' : '《全宋詞》（chinese-poetry）' + (w.source2 ? '；Werneror/Poetry · ' + esc(w.source2.file) + ' 第 ' + w.source2.row + ' 行' : '')) + '</dd>' +
      (w.zhu && w.zhu.note ? '<dt>朱本案語</dt><dd class="small">' + esc(w.zhu.note) + '<br><span class="muted">朱祖謀《東坡樂府》' + esc(w.zhu.vol) + '，原書無標點</span></dd>' : '') +
      '<dt>字形</dt><dd class="muted">' + esc(w.glyph_note) + '</dd>' +
      '<dt>注釋</dt><dd class="muted">' + (w.notes ? esc(w.notes) + '（' + esc(w.notes_status) + '）' : '暫無') + '</dd>' +
      '</dl></section>' + variants +
      '<nav class="pager"><span>' + (prev ? '<a href="#/ci/' + prev.id + '">← ' + esc(prev.title) + '</a>' : '') + '</span>' +
      '<span>' + (next ? '<a href="#/ci/' + next.id + '">' + esc(next.title) + ' →</a>' : '') + '</span></nav>';
    document.querySelectorAll('[data-view]').forEach((btn) => btn.addEventListener('click', function () {
      const key = this.dataset.view;
      const box = document.getElementById('text');
      box.classList.toggle('original', key !== 'text');
      box.innerHTML = w[key].map((l) => '<p>' + esc(l) + '</p>').join('');
      document.querySelectorAll('[data-view]').forEach((b) => b.classList.toggle('on', b === this));
    }));
  }

  /* ---------- 詩、文（按需載入） ---------- */
  const KINDS = { shi: '詩', wen: '文' };
  async function need(kind) {
    if (DATA[kind]) return;
    DATA[kind] = await fetch('data/' + kind + '.json').then((r) => r.json());
    DATA[kind + 'ById'] = Object.fromEntries(DATA[kind].map((w, i) => [w.id, i]));
  }

  async function renderWorkList(kind, params) {
    setTitle(KINDS[kind]); setNav(kind);
    app.innerHTML = '<p class="loading">載入中……</p>';
    await need(kind);
    const list = DATA[kind];
    let catSel = '';
    if (kind === 'wen') {
      const cats = {};
      list.forEach((w) => { cats[w.category] = (cats[w.category] || 0) + 1; });
      catSel = '<select id="cat"><option value="">全部文體</option>' + Object.keys(cats).map((c) => '<option value="' + esc(c) + '">' + esc(c) + '（' + cats[c] + '）</option>').join('') + '</select>';
    }
    const note = kind === 'shi'
      ? '以四庫本《東坡全集》為底本（卷一至三十二），標點據全宋詩；全宋詩、Werneror/Poetry 異文列為校記。四庫本未見者，見於《東坡全集》補遺的以補遺為底本，其餘以全宋詩為底本。'
      : '照錄維基文庫《東坡全集》四庫全書本（卷三十三至一百十五），標點據有標點本逐字對齊；另收該本補遺中四庫本未收者（標「補遺」）。單源，待以第二來源校對。';
    app.innerHTML = '<h1>' + (kind === 'shi' ? '東坡詩' : '東坡文') + '</h1><p class="muted small">' + note + '</p>' +
      '<div class="toolbar"><input type="search" id="q" placeholder="搜尋題目、正文" value="' + esc(params.get('q') || '') + '">' + catSel +
      '<label><input type="checkbox" id="yo"> 只看已繫年</label>' +
      '<label><input type="checkbox" id="vo"> 只看有校記</label>' +
      '</div><p class="count" id="count"></p><ul class="work-list" id="list"></ul><p><button class="link" id="more" hidden>顯示更多</button></p>';
    const q = document.getElementById('q'), cat = document.getElementById('cat');
    const yo = document.getElementById('yo'), vo = document.getElementById('vo');
    if (cat) cat.value = params.get('cat') || '';
    let limit = 200, items = [];
    function draw() {
      document.getElementById('list').innerHTML = items.slice(0, limit).map((w) =>
        '<li><span class="wid">' + w.id + '</span><span class="wt"><a href="#/' + kind + '/' + w.id + '">' + esc(w.title) + '</a>' +
        (w.category ? '<span class="tag">' + esc(w.category) + '</span>' : '') +
        (w.buyi ? '<span class="tag">補遺</span>' : '') +
        (w.jiaoji && w.jiaoji.length ? '<span class="tag">校記 ' + w.jiaoji.length + '</span>' : '') +
        (w.year ? '<span class="tag">' + w.year + '</span>' : '') + '</span></li>').join('');
      document.getElementById('more').hidden = items.length <= limit;
    }
    function update() {
      const term = q.value.trim();
      items = list.filter((w) => {
        if (cat && cat.value && w.category !== cat.value) return false;
        if (yo.checked && !w.year) return false;
        if (vo && vo.checked && !(w.jiaoji && w.jiaoji.length)) return false;
        return !term || (w.title + w.text.join('')).indexOf(term) >= 0;
      });
      limit = 200;
      document.getElementById('count').textContent = '共 ' + items.length + (kind === 'shi' ? ' 首' : ' 篇');
      draw();
    }
    document.getElementById('more').addEventListener('click', () => { limit += 400; draw(); });
    [q, cat, yo, vo].filter(Boolean).forEach((el) => el.addEventListener('input', update));
    update();
  }

  async function renderWork(kind, id) {
    app.innerHTML = '<p class="loading">載入中……</p>';
    await need(kind);
    const idx = DATA[kind + 'ById'][id];
    if (idx == null) return renderNotFound();
    const w = DATA[kind][idx];
    setTitle(w.title); setNav(kind);
    const prev = DATA[kind][idx - 1], next = DATA[kind][idx + 1];
    const yearInfo = (w.year
      ? '<a href="#/year/' + w.year + '">' + w.year + '（' + esc(DATA.yearMap[w.year].era) + '）</a>' + (w.year_disputed ? '<span class="tag warn">存疑</span>' : '') +
        (w.year_basis ? ' <span class="src">據' + esc(w.year_basis) + '</span>' : '')
      : '<span class="muted">' + (w.year_range ? '約 ' + linkYears(w.year_range.join('–')) + ' 年間（未定）' : '待繫年') + '</span>') +
      (w.year_note ? '<br><span class="src">' + linkYears(esc(w.year_note)) + '</span>' : '') +
      (w.year_alt && w.year_alt.length ? '<br><span class="muted small">另說：' + w.year_alt.map((a) => '<a href="#/year/' + a.year + '">' + a.year + '</a>（' + esc(a.note) + '）').join('；') + '</span>' : '');
    let variants = '';
    if (false) {
      variants = '<h2>異文 <span class="muted small">（' + esc(w.variants_status) + '）</span></h2><div class="table-wrap"><table><tr><th>底本</th><th>校本</th><th>上下文（底本）</th></tr>' +
        w.variants.map((v) => '<tr><td>' + (esc(v.base) || '（無）') + '</td><td>' + (esc(v.other) || '（無）') + '</td><td class="var-ctx">' + variantCtx(v) + '</td></tr>').join('') + '</table></div>';
    }
    const src = w.buyi
      ? '<a href="' + esc(w.source.url) + '">' + esc(w.source.dataset) + '</a>'
      : w.buyi_base
      ? '<a href="' + esc(w.source_main.url) + '">' + esc(w.source_main.dataset) + '〈' + esc(w.buyi_base.page) + '〉</a>（正文、標點照錄原頁）；《全宋詩》據 chinese-poetry · ' + esc(w.source.path)
      : w.source_main
      ? '<a href="' + esc(w.source_main.url) + '">' + esc(w.source_main.dataset) + ' ' + esc(w.source_main.vol) + '</a>；標點據 chinese-poetry · ' + esc(w.source.path)
      : kind === 'shi'
      ? 'chinese-poetry · ' + esc(w.source.path) + ' 第 ' + (w.source.index + 1) + ' 條'
      : '<a href="' + esc(w.source.url) + '">' + esc(w.source.dataset) + ' ' + esc(w.source.vol) + '</a>';
    app.innerHTML = '<article class="poem"><h1>' + esc(w.title) + (w.title_inferred ? '<span class="tag warn">篇題待審</span>' : '') + '</h1>' +
      (w.subtitle ? '<p class="preface">' + esc(w.subtitle) + '</p>' : '') +
      (w.title_qss && w.title_qss !== w.title ? '<p class="src">《全宋詩》題作「' + esc(w.title_qss) + '」。篇題從四庫本。</p>' : '') +
      (w.title_note ? '<p class="src">' + esc(w.title_note.replace(/。$/, '')) + '。</p>' : '') +
      (w.title_attached ? '<details class="small title-attached"><summary>四庫本篇題處所連他篇文字</summary><p>' + esc(w.title_attached) + '</p></details>' : '') +
      (w.attribution_note ? '<p class="small"><span class="tag warn">作者存疑</span> 原頁題注：' + esc(w.attribution_note) + '</p>' : '') +
      (kind === 'wen' && w.buyi
        ? '<div class="text prose-text">' + w.text.map((l) => '<p>' + esc(l) + '</p>').join('') + '</div><p class="small muted">補遺篇目，四庫本未收；正文與標點照錄維基文庫原頁。</p>'
        : kind === 'wen'
        ? (w.text_punct
          ? '<div class="view-toggle small"><a href="#" data-v="p" class="on">標點本</a> · <a href="#" data-v="o">四庫原式（無標點）</a></div>' +
            '<div class="text prose-text" data-view="p">' + w.text_punct.map((l) => '<p>' + esc(l) + '</p>').join('') + '</div>' +
            '<div class="text prose-text" data-view="o" hidden>' + w.text.map((l) => '<p>' + esc(l) + '</p>').join('') + '</div>' +
            '<p class="small muted">標點據' + w.punct.sources.map((x) => '<a href="' + esc(x.url) + '">' + esc(x.name) + '</a>').join('、') + '逐字對齊移入，覆蓋本篇 ' + Math.round(w.punct.coverage * 100) + '% 的字；正文用字照四庫本。兩本字有出入或未覆蓋處，標點可能缺漏。</p>'
          : '<div class="text prose-text">' + w.text.map((l) => '<p>' + esc(l) + '</p>').join('') + '</div><p class="small muted"><span class="tag warn">無標點</span> 尚無可據的標點本，照四庫本原式不加標點。</p>')
        : w.siku
        ? '<div class="view-toggle small"><a href="#" data-v="p" class="on">四庫本（加標點）</a> · <a href="#" data-v="o">四庫原式</a> · <a href="#" data-v="q">全宋詩本</a></div>' +
          '<div class="text" data-view="p">' + w.text.map((l) => '<p>' + esc(l) + '</p>').join('') + '</div>' +
          '<div class="text prose-text" data-view="o" hidden><p>' + esc(w.siku.raw) + '</p></div>' +
          '<div class="text" data-view="q" hidden>' + w.text_qss.map((l) => '<p>' + esc(l) + '</p>').join('') + '</div>' +
          '<p class="src">正文照錄四庫本《東坡全集》' + esc(w.siku.vol) + '，標點、分行據全宋詩對齊移入。</p>'
        : w.buyi_base
        ? '<div class="view-toggle small"><a href="#" data-v="p" class="on">補遺本</a> · <a href="#" data-v="q">全宋詩本</a></div>' +
          '<div class="text" data-view="p">' + w.text.map((l) => '<p>' + esc(l) + '</p>').join('') + '</div>' +
          '<div class="text" data-view="q" hidden>' + w.text_qss.map((l) => '<p>' + esc(l) + '</p>').join('') + '</div>' +
          '<p class="src">四庫本《東坡全集》卷一至三十二未收；正文與標點照錄維基文庫《東坡全集》補遺〈' + esc(w.buyi_base.page) + '〉。</p>'
        : '<div class="text">' + w.text.map((l) => '<p>' + esc(l) + '</p>').join('') + '</div>' +
          (kind === 'shi' && !w.buyi ? '<p class="src">朱本、四庫本《東坡全集》、《東坡全集》補遺、《全宋詞》皆未見此詩，以《全宋詩》為底本。</p>' : '')) +
      jiaojiHtml(w) + '</article>' +
      '<section class="meta"><dl><dt>編號</dt><dd>' + w.id + '</dd>' +
      (w.category ? '<dt>文體</dt><dd><a href="#/wen?cat=' + encodeURIComponent(w.category) + '">' + esc(w.category) + '</a></dd>' : '') +
      '<dt>繫年</dt><dd>' + yearInfo + '</dd><dt>出處</dt><dd>' + src + '</dd>' +
      '<dt>他本</dt><dd>' + (kind === 'shi' && !w.buyi ? '《全宋詩》（chinese-poetry）' + (w.source2 ? '；Werneror/Poetry · ' + esc(w.source2.file) + ' 第 ' + w.source2.row + ' 行' : '') : kind === 'wen' && w.punct ? w.punct.sources.map((x) => esc(x.name)).join('、') : '<span class="muted">' + esc(w.variants_status) + '</span>') + '</dd>' +
      (w.notes ? '<dt>原注</dt><dd class="small">' + esc(w.notes) + '</dd>' : '') +
      '<dt>字形</dt><dd class="muted">' + esc(w.glyph_note) + (w.missing_chars ? '；四庫本缺字 ' + w.missing_chars + ' 處以□標示' : '') + '</dd></dl></section>' + variants +
      '<nav class="pager"><span>' + (prev ? '<a href="#/' + kind + '/' + prev.id + '">← ' + esc(prev.title) + '</a>' : '') + '</span>' +
      '<span>' + (next ? '<a href="#/' + kind + '/' + next.id + '">' + esc(next.title) + ' →</a>' : '') + '</span></nav>';
    app.querySelectorAll('.view-toggle a').forEach((a) => a.addEventListener('click', (e) => {
      e.preventDefault();
      app.querySelectorAll('.view-toggle a').forEach((b) => b.classList.toggle('on', b === a));
      app.querySelectorAll('[data-view]').forEach((d) => { d.hidden = d.dataset.view !== a.dataset.v; });
    }));
  }

  // 文字中的公元年份（1037–1101）連到年表該年頁面
  function linkYears(html) {
    return html.replace(/(^|[^\d#\/])(10[3-9]\d|110[01])(?!\d)/g, (m, pre, y) =>
      DATA.yearMap && DATA.yearMap[+y] ? pre + '<a href="#/year/' + y + '">' + y + '</a>' : m);
  }
  const JJ_NAME = { '《全宋詩》（chinese-poetry 數據）': '《全宋詩》', '《全宋詞》（chinese-poetry 數據）': '《全宋詞》',
    '《東坡全集》補遺（維基文庫）': '《東坡全集》補遺', 'Werneror/Poetry 本': 'Werneror/Poetry 本', '《東坡全集》維基文庫標點本': '維基文庫標點本《東坡全集》' };
  function jjName(s) { return JJ_NAME[s] || s.replace(/^維基文庫〈(.*)〉$/, '維基文庫本〈$1〉'); }
  function jiaojiHtml(w) {
    if (!w.jiaoji || !w.jiaoji.length) return '';
    return '<h2 class="small">校記</h2><ol class="jiaoji">' + w.jiaoji.map((j) => j.whole ? '<li>' + esc(j.context) + '：' + j.sources.map((x) => esc(jjName(x))).join('、') + '整段作「' + esc(j.other) + '」</li>' : '<li>' + esc(j.context) + '：' +
      j.sources.map((x) => esc(jjName(x))).join('、') + (j.other ? '又作「' + esc(j.other) + '」' : '無「' + esc(j.siku) + '」') + (j.siku ? '' : '（底本無此字）') + '。</li>').join('') +
      '</ol><p class="src">以底本為準；〔〕內為底本文字，他本異文列出備考（同字異體不出校）。</p>';
  }

  /* ---------- 書畫目錄 ---------- */
  async function needShuhua() {
    if (!DATA.shuhua) DATA.shuhua = await fetch('data/shuhua.json').then((r) => r.json());
  }

  function shSrc(k) {
    const s = DATA.shuhua.sources[k];
    return s ? '<a href="' + esc(s.url) + '">' + esc(s.name) + '</a>' : esc(k);
  }

  function shItem(w) {
    const yr = w.year && DATA.yearMap[w.year] ? '<a class="tag" href="#/year/' + w.year + '">' + w.year + '</a>' : '';
    const title = '<a href="#/shuhua/' + w.id + '">' + esc(w.title) + '</a>';
    let h = '<li id="' + w.id + '"><span class="wid">' + w.id + '</span><div class="sh-body"><b>' + title + '</b>' + yr +
      (w.image ? '<span class="tag">有圖</span>' : '') +
      (w.status ? '<span class="tag warn">' + esc(w.status) + '</span>' : '') +
      '<div class="small">' + esc(w.holder) + (w.no ? ' · ' + esc(w.no) : '') + (w.script ? ' · ' + esc(w.script) : '') +
      (w.formal && w.formal !== w.title ? ' · <span class="muted">館方定名：' + esc(w.formal) + '</span>' : '') + '</div>';
    if (w.date) h += '<div class="small">年代：' + linkYears(esc(w.date)) + (w.year_basis ? ' <span class="src">' + linkYears(esc(w.year_basis)) + '</span>' : '') + '</div>';
    if (w.refs && w.refs.length) h += '<div class="small muted">著錄、參考：' + w.refs.map(esc).join('；') + '</div>';
    if (w.notes && w.notes.length) h += '<ul class="small sh-notes">' + w.notes.map((n) => '<li>' + linkYears(esc(n.text)) + ' <span class="src">——' + shSrc(n.src) + '</span></li>').join('') + '</ul>';
    h += '<div class="src">所據：' + w.src.map(shSrc).join('；') + '</div></div></li>';
    return h;
  }

  function shAll() { return DATA.shuhua.calligraphy.concat(DATA.shuhua.paintings); }

  function shLicense(l) {
    const u = { 'CC0': 'https://creativecommons.org/publicdomain/zero/1.0/deed.zh-hant', 'Public domain': 'https://commons.wikimedia.org/wiki/Commons:Licensing/zh-hant' }[l];
    const n = { 'CC0': 'CC0（公眾領域貢獻）', 'Public domain': '公有領域' }[l] || l;
    return u ? '<a href="' + u + '">' + esc(n) + '</a>' : esc(n);
  }

  async function renderShuhuaItem(id) {
    app.innerHTML = '<p class="loading">載入中……</p>';
    await needShuhua();
    const all = shAll();
    const i = all.findIndex((w) => w.id === id);
    if (i < 0) return renderNotFound();
    const w = all[i];
    setTitle(w.title); setNav('shuhua');
    const yr = w.year && DATA.yearMap[w.year] ? '<a class="tag" href="#/year/' + w.year + '">' + w.year + '</a>' : '';
    let h = '<p class="small muted"><a href="#/shuhua?id=' + w.id + '">← 書畫目錄</a> · ' + w.id + ' · ' + (w.id.startsWith('hh') ? '繪畫' : '書法') + '</p>' +
      '<h1>' + esc(w.title) + '</h1>' +
      '<p class="muted">' + esc(w.holder) + (w.no ? ' · ' + esc(w.no) : '') + (w.script ? ' · ' + esc(w.script) : '') + yr +
      (w.status ? '<span class="tag warn">' + esc(w.status) + '</span>' : '') + '</p>';
    if (w.image) {
      const im = w.image, wide = im.w / im.h > 2.2;
      h += '<figure class="sh-fig' + (wide ? ' wide' : '') + '"><div class="sh-scroll"><a href="' + im.file + '"><img src="' + im.file + '" width="' + im.w + '" height="' + im.h + '" alt="' + esc(w.title) + '"></a></div>' +
        '<figcaption class="src">' + (wide ? '長卷自右向左展讀，可左右捲動；' : '') + '圖：<a href="' + esc(im.source) + '">' + esc(im.source_name) + '</a>（' + esc(im.via) + '），授權：' + shLicense(im.license) + '</figcaption></figure>';
    } else {
      h += '<p class="sh-noimg small muted">本站未存圖：未找到明確可自由使用的圖檔。請由下方館藏頁或出處連結觀看。</p>';
    }
    h += '<dl class="sh-dl small">';
    if (w.formal && w.formal !== w.title) h += '<dt>館方定名</dt><dd>' + esc(w.formal) + '</dd>';
    if (w.date) h += '<dt>年代</dt><dd>' + linkYears(esc(w.date)) + (w.year_basis ? ' <span class="src">' + linkYears(esc(w.year_basis)) + '</span>' : '') + '</dd>';
    if (w.refs && w.refs.length) h += '<dt>著錄、參考</dt><dd>' + w.refs.map(esc).join('；') + '</dd>';
    h += '</dl>';
    if (w.notes && w.notes.length) h += '<h2 class="small">說明</h2><ul class="small sh-notes">' + w.notes.map((n) => '<li>' + linkYears(esc(n.text)) + ' <span class="src">——' + shSrc(n.src) + '</span></li>').join('') + '</ul>';
    h += '<h2 class="small">外部連結</h2><ul class="small sh-links">';
    if (w.url) h += '<li>館藏頁：<a href="' + esc(w.url) + '">' + esc(w.holder) + (w.no ? ' ' + esc(w.no) : '') + '</a></li>';
    h += w.src.map((k) => '<li>所據：' + shSrc(k) + '</li>').join('');
    if (w.image) h += '<li>圖檔頁：<a href="' + esc(w.image.source) + '">' + esc(w.image.source_name) + '</a></li>';
    h += '</ul>';
    const prev = all[i - 1], next = all[i + 1];
    h += '<nav class="pager"><span>' + (prev ? '<a href="#/shuhua/' + prev.id + '">← ' + esc(prev.title) + '</a>' : '') + '</span>' +
      '<span><a href="#/shuhua">目錄</a></span><span>' + (next ? '<a href="#/shuhua/' + next.id + '">' + esc(next.title) + ' →</a>' : '') + '</span></nav>';
    app.innerHTML = h;
    const sc = app.querySelector('.sh-fig.wide .sh-scroll');
    if (sc) {
      const toStart = () => { sc.scrollLeft = sc.scrollWidth; };
      toStart(); sc.querySelector('img').addEventListener('load', toStart);
    }
  }

  async function renderShuhua(params) {
    setTitle('書畫'); setNav('shuhua');
    app.innerHTML = '<p class="loading">載入中……</p>';
    await needShuhua();
    const D = DATA.shuhua;
    const groups = [['國立故宮博物院（臺北）', (w) => w.holder === '國立故宮博物院（臺北）'],
      ['故宮博物院（北京）', (w) => w.holder === '故宮博物院（北京）'],
      ['其他公私收藏', (w) => w.holder !== '國立故宮博物院（臺北）' && w.holder !== '故宮博物院（北京）']];
    const dated = D.calligraphy.concat(D.paintings).filter((w) => w.year).length;
    let h = '<h1>書畫</h1><div class="prose small">' +
      '<p>蘇軾書法、繪畫目錄。點帖名開該件的獨立頁面：有可自由使用圖檔者（標「有圖」）顯示圖版並注明圖源與授權，其餘只列資料與館藏連結。每條注明所據：收藏機構的館藏資料為先，其次為學術文章與報導；真偽、年代有異說者照錄說者與出處，本站不下判斷。書寫年代據款署紀年或館方考訂者，連到<a href="#/timeline">年表</a>該年（' + dated + ' 件）。</p>' +
      '<p>目錄：<a href="#/shuhua?id=sec-mo">一、存世墨跡</a>（' + D.calligraphy.length + '）· <a href="#/shuhua?id=sec-hua">二、繪畫</a>（' + D.paintings.length + '）· <a href="#/shuhua?id=sec-ke">三、刻帖、碑刻</a> · <a href="#/shuhua?id=sec-zl">四、歷代著錄</a>（' + D.zhulu.length + '）</p></div>';
    h += '<h2 id="sec-mo">一、存世墨跡</h2><p class="small muted">臺北故宮部分據該院「典藏資料檢索」作者篩選「蘇軾」所得法書全部列出（含館方疑為倣作者、同文異本者）；帖名括號內為館方參考書目《故宮法書新編》所用名稱。其他收藏以張家偉、曹建〈蘇軾書法的公私收藏〉（2021）所列為綱，逐條另找館方資料或報導。</p>';
    groups.forEach(([g, f]) => {
      const ws = D.calligraphy.filter(f);
      h += '<h3>' + esc(g) + '（' + ws.length + '）</h3><ul class="sh-list">' + ws.map(shItem).join('') + '</ul>';
    });
    h += '<h2 id="sec-hua">二、繪畫</h2><p class="small muted">傳為蘇軾的畫作皆有爭議或待核。</p><ul class="sh-list">' + D.paintings.map(shItem).join('') + '</ul>';
    h += '<h2 id="sec-ke">三、刻帖、碑刻</h2><p class="small">墨跡已佚而僅存於刻帖者不少。下列宋拓與主要蘇帖據張家偉、曹建文；其後為臺北故宮所藏清代刻帖中、本目錄未收墨跡的蘇軾帖目。 <span class="src">——' + shSrc('zhang2021') + '</span></p>' +
      '<table class="small"><tr><th>帖名</th><th>刻者</th><th>今存</th></tr>' + D.ketie.map((k) => '<tr><td>' + esc(k.name) + '</td><td>' + esc(k.era) + '</td><td>' + esc(k.holder) + '</td></tr>').join('') + '</table>';
    const sets = {};
    D.ketie_npm.forEach((k) => { (sets[k.set] = sets[k.set] || []).push(k); });
    h += '<h3>臺北故宮藏刻帖所見</h3><ul class="small">' + Object.keys(sets).map((s) => '<li><b>' + esc(s) + '</b>：' +
      sets[s].map((k) => '<a href="' + esc(k.url) + '">' + esc(k.title) + '</a>').join('、') + '</li>').join('') + '</ul>' +
      '<p class="src">——' + shSrc('npm') + '（法帖類）</p>';
    h += '<h3>碑刻</h3><ul class="small">' + D.beike.map((b) => '<li>' + esc(b.name) + '：' + esc(b.note) + '</li>').join('') + '</ul><p class="src">——' + shSrc('zhang2021') + '</p>';
    h += '<h2 id="sec-zl">四、歷代著錄</h2><p class="small">清卞永譽《式古堂書畫彙考》書卷十所錄蘇軾書跡篇題，照錄原題（含同卷「蘇氏一門諸帖」「二蘇諸帖」中的蘇軾各帖）。右欄為今存對應，只在篇題與內容明確相合時標出；空白者本目錄未見墨跡，或已佚，或待查。《石渠寶笈》《珊瑚網》等著錄待補。 <span class="src">——' + shSrc('sgt') + '</span></p>' +
      '<table class="small"><tr><th>著錄篇題</th><th>今存對應</th></tr>' + D.zhulu.map((z) => '<tr><td>' + esc(z.title) + '</td><td>' +
      (z.extant ? (() => { const m = z.extant_url && shAll().find((w) => w.url === z.extant_url);
        return m ? '<a href="#/shuhua/' + m.id + '">' + esc(z.extant) + '</a>' : z.extant_url ? '<a href="' + esc(z.extant_url) + '">' + esc(z.extant) + '</a>' : esc(z.extant); })() : '') + '</td></tr>').join('') + '</table>';
    h += '<h2>參考來源</h2><ul class="small">' + Object.keys(D.sources).map((k) => '<li>' + shSrc(k) + '</li>').join('') + '</ul>';
    app.innerHTML = h;
    const id = params.get('id');
    if (id) {
      const el = document.getElementById(id);
      if (el) { el.classList.add('hl'); el.scrollIntoView(); }
    }
  }

  /* ---------- 年表 ---------- */
  function worksOfYear(y, k) {
    return (DATA[k] || []).filter((w) => w.year === y);
  }

  function yearWorksHtml(y) {
    let html = '';
    [['ci', '詞'], ['shi', '詩'], ['wen', '文']].forEach(([k, label]) => {
      const ws = worksOfYear(y, k);
      if (!ws.length) return;
      html += '<div class="refs year-works"><b>' + label + '（' + ws.length + '）</b><ul>' + ws.map((w) =>
        '<li><a href="#/' + k + '/' + w.id + '">' + esc(w.title) + '</a>' + (w.year_disputed ? '<span class="tag warn">存疑</span>' : '') +
        (w.year_basis || w.year_note ? ' <span class="src">' + esc([w.year_basis, w.year_note].filter(Boolean).join('：')) + '</span>' : '') + '</li>').join('') + '</ul></div>';
    });
    if (DATA.shuhua) {
      const sh = DATA.shuhua.calligraphy.concat(DATA.shuhua.paintings).filter((w) => w.year === y);
      if (sh.length) html += '<div class="refs year-works"><b>書畫（' + sh.length + '）</b><ul>' + sh.map((w) =>
        '<li><a href="#/shuhua/' + w.id + '">' + esc(w.title) + '</a> <span class="muted small">' + esc(w.holder) + '</span>' +
        (w.status ? '<span class="tag warn">' + esc(w.status) + '</span>' : '') +
        ' <span class="src">' + esc([w.date, w.year_basis].filter(Boolean).join('；')) + '</span></li>').join('') + '</ul></div>';
    }
    if (DATA.shiren) {
      const sr = DATA.shiren.pieces.filter((p) => p.years.some((x) => x.year === y));
      const rm = DATA.shiren.remarks.filter((r) => r.year === y);
      if (sr.length || rm.length) html += '<div class="refs year-works"><b>時人文字（' + (sr.length + rm.length) + '）</b><ul>' +
        sr.map((p) => '<li><a href="#/shiren/' + p.id + '">' + esc(p.author) + '〈' + esc(p.title) + '〉</a> <span class="src">' + (p.date && p.date.year === y ? '作於此年' : '篇中紀年') + '</span></li>').join('') +
        rm.map((r) => '<li><a href="#/shiren" >' + esc(r.who) + '</a> <span class="src">' + esc(r.what) + '（' + esc(r.src.name) + '）</span></li>').join('') + '</ul></div>';
    }
    return html;
  }

  function yearBlock(t, full) {
    const dots = t.place.map((p) => '<span class="dot" style="background:' + (PLACE_COLORS[p] || '#ccc') + '"></span>' + esc(placeName(p))).join(' → ');
    const quiet = !t.events.length && !full;
    let html = '<div class="tl-year' + (quiet ? ' quiet' : '') + '" id="y' + t.year + '">' +
      '<div class="y"><b><a href="#/year/' + t.year + '">' + t.year + '</a></b><span>' + esc(t.era) + '</span><span>' + esc(t.ganzhi) + ' · ' + t.age + '歲</span></div><div>' +
      '<div class="place">' + dots + (t.office ? ' · ' + esc(t.office) : '') + '</div>';
    if (t.events.length) html += '<ul>' + t.events.map((e) => {
      const ev = typeof e === 'string' ? { text: e } : e;
      const cls = ev.status === '已核' ? 'ok' : ev.status === '有出入' ? 'warn' : 'none';
      return '<li>' + esc(ev.text) + (ev.status ? '<span class="tag st-' + cls + '">' + esc(ev.status) + '</span>' : '') +
        (full && (ev.note || (ev.sources && ev.sources.length)) ? '<br><span class="src">' + esc(ev.note || '') + (ev.sources && ev.sources.length ? '（' + ev.sources.map((x) => ev.links && ev.links[x] ? '<a href="' + esc(ev.links[x]) + '">' + esc(x) + '</a>' : esc(x)).join('；') + '）' : '') + '</span>' : '') + '</li>';
    }).join('') + '</ul>';
    if (full) {
      html += yearWorksHtml(t.year);
      if (t.wang) html += '<div class="refs wang"><b>王宗稷《東坡先生年譜》</b>' + t.wang.text.map((p) => '<p class="prose-text">' + esc(p) + '</p>').join('') + '<div class="src">——<a href="' + esc(t.wang.url) + '">' + esc(t.wang.source) + '</a>；原文無標點，照錄</div></div>';
      if (t.refs && t.refs.length) html += '<div class="refs small"><b>史料摘句</b><ul>' + t.refs.map((r) => '<li>' + esc(r.text) + ' <span class="src">——<a href="' + esc(r.url) + '">' + esc(r.source) + '</a></span></li>').join('') + '</ul></div>';
    } else if (t.refs && t.refs.length) {
      html += '<div class="small muted">史料摘句 ' + t.refs.length + ' 條</div>';
    }
    html += '</div></div>';
    return html;
  }

  function renderTimeline() {
    setTitle('年表'); setNav('timeline');
    app.innerHTML = '<h1>年表</h1>' +
      '<p class="muted small">年齡按虛歲計；改元之年按新年號標記。每條事件已與《宋史》卷三百三十八〈蘇軾傳〉、維基百科〈蘇軾〉、朱祖謀《東坡樂府》詞序案語、宋王宗稷《東坡先生年譜》逐條核查，並參考豆瓣網友所輯〈苏轼年谱〉、伏牛山文化圈研究中心〈苏轼年谱简编〉（皆二手資料），標「已核」「有出入」「未見於所據史料」；點入年份可見各家說法與出處。孔凡禮《蘇軾年譜》尚待核對。</p>' +
      DATA.timeline.map((t) => yearBlock(t, false)).join('');
  }

  async function renderYear(y) {
    const t = DATA.yearMap[y];
    if (!t) return renderNotFound();
    app.innerHTML = '<p class="loading">載入中……</p>';
    await Promise.all([need('shi'), need('wen'), needShuhua(), needShiren()]);
    setTitle(y + ' ' + t.era); setNav('timeline');
    const prev = DATA.yearMap[y - 1], next = DATA.yearMap[y + 1];
    app.innerHTML = '<h1>' + y + ' · ' + esc(t.era) + '</h1>' +
      '<p class="muted">' + esc(t.emperor) + ' · ' + esc(t.ganzhi) + ' · 蘇軾' + t.age + '歲（虛歲）</p>' +
      yearBlock(t, true) +
      (t.status ? '<p class="muted small">' + esc(t.status) + '</p>' : '') +
      '<nav class="pager"><span>' + (prev ? '<a href="#/year/' + prev.year + '">← ' + prev.year + '</a>' : '') + '</span>' +
      '<span><a href="#/timeline">全部年表</a></span>' +
      '<span>' + (next ? '<a href="#/year/' + next.year + '">' + next.year + ' →</a>' : '') + '</span></nav>';
  }

  /* ---------- 異文表 ---------- */
  function renderVariants() {
    setTitle('異文表'); setNav('variants');
    const rows = [];
    DATA.ci.forEach((w) => (w.variants || []).forEach((v) => rows.push([w, v])));
    const works = DATA.ci.filter((w) => w.variants && w.variants.length).length;
    app.innerHTML = '<h1>異文表</h1>' +
      '<p class="small">底本 chinese-poetry 與校本 Werneror/Poetry 逐字比對（不計標點；繁體轉換後字形相同者附註原字形），共 <b>' + rows.length + '</b> 條，涉及 ' + works + ' 首。2026-12-13 主人審定：全部從校本，已寫入定本；單篇頁可切換查看底本。下載 <a href="reports/ci_variants.csv">CSV</a>。</p>' +
      '<div class="table-wrap"><table><tr><th>作品</th><th>底本</th><th>校本（已採）</th><th>上下文</th></tr>' +
      rows.map(([w, v]) => '<tr><td><a href="#/ci/' + w.id + '">' + esc(w.title) + '</a></td><td>' + vcell(v.base, v.base_s, v) + '</td><td>' + vcell(v.other, v.other_s, v) + '</td><td class="var-ctx">' + variantCtx(v) + '</td></tr>').join('') +
      '</table></div>';
  }

  /* ---------- 凡例 ---------- */
  function renderAbout() {
    setTitle('凡例'); setNav('about');
    app.innerHTML = '<h1>凡例</h1><div class="prose">' +
      '<p>「一樽江月」是蘇軾（蘇東坡，1037–1101）作品全集與年表網站，目標是收錄其存世全部作品，並將每篇作品掛在可瀏覽的年表上，按年份、地點、人物互相關聯。網站名出自〈念奴嬌·赤壁懷古〉「人閒如夢，一尊還酹江月」（<a href="#/ci/ci-0020">原詞</a>）；舊名「吟嘯且徐行」出自〈定風波·莫聽穿林打葉聲〉。</p>' +
      '<h2>原則</h2><ul>' +
      '<li><b>原文零生成</b>：所有原文由腳本自數據源導入，不由人工智能手打、補字或修正。疑誤只標記，不逕改。</li>' +
      '<li><b>以四庫本為準</b>：四庫本《東坡全集》所有的作品，正文一律從四庫本；他本文字不同處於篇末出校記「《某集》又作……」（主人 2026-12-13 決定）。四庫本所無者（詞、補遺等）另列清單待定。</li>' +
      '<li><b>來源可追溯</b>：每篇作品記錄所據數據集與條目；每條繫年記錄依據。</li>' +
      '<li><b>存疑從寬</b>：繫年、真偽有爭議者標注存疑，不強行定論。</li></ul>' +
      '<h2>字形</h2><p>詩、文以四庫本《東坡全集》、詞以朱祖謀《東坡樂府》為底本，照錄底本字形（含舊字形、異體），不經簡繁轉換。補遺篇目照錄維基文庫原頁字形。</p>' +
      '<h2>定本與校記</h2><p><b>詩、文</b>：以四庫本《東坡全集》為準（主人 2026-12-13 決定），正文照錄四庫本，他本（全宋詩、Werneror/Poetry、維基文庫標點本、《東坡志林》等）文字不同處列為篇末校記「《某集》又作……」，同字異體不出校。底本次序（主人 2026-12-13 定）：朱本《東坡樂府》→ 四庫本《東坡全集》→ 維基文庫《東坡全集》補遺 →《全宋詞》→《全宋詩》，每篇皆有所本。</p><p><b>詞</b>（四庫本全集不收）：以朱祖謀《東坡樂府》為準，朱本所無者依次以維基文庫《東坡全集》補遺、全宋詞為底本（主人 2026-12-13 決定）；他本異文作校記。每篇可切換查看《全宋詞》本。</p>' +
      '<p>各本文字不同處，於正文後出校記，格式為「……底本上下文……：《某集》又作某」。chinese-poetry 宋詞、宋詩數據錄自唐圭璋編《全宋詞》、北京大學《全宋詩》，校記即稱《全宋詞》《全宋詩》；Werneror/Poetry 未說明所據版本，徑稱「Werneror/Poetry 本」。同字異體不出校。</p>' +
      '<h2>繫年</h2><p>繫年以朱祖謀《東坡樂府》編年本（彊村叢書本，據 Project Gutenberg 電子本）為主要依據：卷一、卷二編年，卷三不編年。朱本案語只載一個年份者逕採；案語涉及幾個年份者，取與題序或朱本前後編次相合者，標「存疑」並列出另說；無案語者據朱本編次繫年。題序中明載年號、干支者，與朱本互相參證。再以龍榆生《東坡樂府箋》（簡稱龍箋，上海古籍出版社 2017 年簡體版，頁碼據此本）參證：龍箋依朱本編年而每年有年份標題，編次明確；朱本只能據編次推定或案語數說並存者，改從龍箋，原說列為另說；朱本案語或題序明載年份而龍箋不同者，不改，龍箋列為另說並標存疑；朱本列不編年而龍氏改編或案語指明年份者，據龍箋繫年。龍箋只作繫年參考，不錄其箋注（主人 2026-12-14 定）。其餘待依孔凡禮《蘇軾年譜》等補繫。</p>' +
      '<h2>數據來源</h2><ul>' +
      '<li>《全宋詞》《全宋詩》：<a href="https://github.com/chinese-poetry/chinese-poetry">chinese-poetry</a>「宋词」及「全唐诗」目錄下之宋詩數據，MIT 許可。</li>' +
      '<li>Werneror/Poetry 本：<a href="https://github.com/Werneror/Poetry">Werneror/Poetry</a>「宋」，MIT 許可。</li>' +
      
      '<li>補遺：維基文庫<a href="https://zh.wikisource.org/wiki/%E6%9D%B1%E5%9D%A1%E5%85%A8%E9%9B%86">《東坡全集》</a>目錄卷一百十五之後的「補遺」（四庫本未收），與本站已有作品比對去重後，分入詩、詞、文；正文、標點照錄原頁。繫年依題中或篇首篇末紀年，或篇中所言地名（只限年表中僅居留一段時期之地，暫繫居留首年），各注依據；目錄連到消歧義頁的 33 條未收。比對結果見 reports/buyi.json、reports/ci_buyi_compare.csv。</li>' +
      '<li>文、奏議、書信、題跋等：<a href="https://zh.wikisource.org/wiki/%E6%9D%B1%E5%9D%A1%E5%85%A8%E9%9B%86_(%E5%9B%9B%E5%BA%AB%E5%85%A8%E6%9B%B8%E6%9C%AC)">維基文庫《東坡全集》四庫全書本</a>卷三十三至一百十五，照錄原文；標點據維基文庫<a href="https://zh.wikisource.org/wiki/%E6%9D%B1%E5%9D%A1%E5%85%A8%E9%9B%86">《東坡全集》有標點本</a>逐字對齊移入，正文用字不改；未有原標記的篇題由程式推斷，標「篇題待審」。</li>' +
      '<li>年表史料摘句：《宋史》卷三百三十八〈蘇軾傳〉及卷十二至十四本紀（維基文庫點校本）、維基百科（繁體版）〈蘇軾〉（CC BY-SA 4.0），只摘原句，逐條附出處。維基百科繁體版是維基百科自身的繁簡轉換系統所呈現的臺灣正體文字（轉換表由編者維護），非本站轉換；未能取得繁體版的段落，仍以 OpenCC 轉換並標明。</li>' +
      '<li>年表亦據蘇軾奏議、表狀、書簡中的紀年與署銜（四庫本《東坡全集》）及李燾《續資治通鑑長編》（四庫全書本，維基文庫）核定月份；AI 問答所提線索只作查找方向，均以原典覆核後採用，並引原典為據。</li>' +
      '<li>首頁畫像：元趙孟頫繪蘇軾像（〈赤壁二賦〉冊前），圖源 <a href="https://commons.wikimedia.org/wiki/File:Su_shi.jpg">Wikimedia Commons</a>，公有領域。</li>' +
      '<li>行跡與人物：底圖 <a href="https://www.naturalearthdata.com/">Natural Earth</a> 1:50m（公有領域）；今地座標、人物簡介取維基百科（繁體版）各條目（CC BY-SA 4.0）；居留年份、人物出處由本站年表、王宗稷《年譜》、詞題序機械計算與檢索。</li>' +
      '<li>年表核查：宋王宗稷《東坡先生年譜》（《東坡全集》四庫全書本卷首，維基文庫；各年頁面附原文），各條多引蘇軾自序、蘇轍〈墓誌〉為據；與維基百科不合處列為另說。</li>' +
      '<li>年表核查參考：豆瓣小組帖<a href="https://www.douban.com/group/topic/1101122/">〈苏轼年谱〉</a>（網友整理，2006；同文亦見 <a href="https://www.wcai.net/poetry/sudongpo/nianpu2.htm">wcai.net〈苏轼年谱〉</a>）。此本以宋王宗稷《東坡先生年譜》為綱，屬二手資料，僅用其所引蘇軾自序、蘇轍〈墓誌銘〉、王宗稷《年譜》等原始材料核對年月，不錄其文字。</li>' +
      '<li>年表核查參考：伏牛山文化圈研究中心<a href="https://fns.pdsu.edu.cn/info/1062/1655.htm">〈苏轼年谱简编〉</a>（佚名，2010）。二手資料，僅用以核對年月。與維基百科不合處依維基，並注明「某某定為某年」，舊說列為另說。</li>' +
      '<li>行跡頁地圖：<a href="https://github.com/MrWengKB/SuDongpo/releases/tag/xingzongkao">李常生《蘇軾行蹤考》</a>（電子書，2019）<a href="https://github.com/MrWengKB/SuDongpo/releases/download/xingzongkao/04.pdf">第一篇〈緒論〉頁 12，圖 01004</a>（圖題〈蘇軾一生行跡圖〉，李常生參考譚其驤《中國歷史地圖集》繪製）。作者於自序說明，此書不另出版，電子檔寄送需要者或掛在各網站上，「任由需要研究者下載並參考使用」（自序見<a href="https://book.douban.com/subject/34810992/discussion/616414384/">豆瓣</a>）。本站照原圖轉載，未加改動，只在圖上加圈標出可點之地。</li>' +
      '<li>年表補充：李常生<a href="https://github.com/MrWengKB/SuDongpo/releases/tag/xingzongkao">《蘇軾行蹤考》</a>（2019；作者據孔凡禮《蘇軾年譜》及實地考察撰）。現有年表各條已核，不據此書改動；只補入本站未收的事件與月日，各條注明篇、頁並連到該篇檔案。書中引有蘇軾詩文原文可覆核者標「已核」，只有作者推定者標「據行蹤考」。</li>' +
      '<li>年表核查參考：蘇東坡網<a href="https://www.sudongpo.org/nian-biao/">〈苏轼生卒年表〉</a>（YU 撰，2019；據李一冰《蘇東坡新傳》附錄等整理）。二手資料，只作線索：其所記而本站未收者，須在王宗稷《年譜》、蘇軾詩文、《宋史》中找到原文才補入；與原典不合者列為另說，不取。</li>' +
      '<li>年表核查參考：《東坡詩詞月意象研究》附錄一〈蘇軾生平與詩詞月意象作品對照表〉（國立政治大學學位論文，2004）。二手資料，所記月日與原典不合者列為另說，不取。</li>' +
      '<li>書畫目錄：國立故宮博物院「典藏資料檢索」、故宮博物院（北京）藏品資料、各館網頁與報導、張家偉與曹建〈蘇軾書法的公私收藏〉（《中國書畫》2021 年第 8 期）、卞永譽《式古堂書畫彙考》（四庫全書本，維基文庫）；各條所據見<a href="#/shuhua">書畫頁</a>。</li>' +
      '<li>網站標題「一樽江月」，語出〈念奴嬌·赤壁懷古〉「一尊還酹江月」；標題四字集自臺北故宮藏蘇軾墨跡（國立故宮博物院 Open Data，經 Wikimedia Commons）：一，〈前赤壁賦〉（故書000068）「不能以一瞬」；樽，〈中山松醪賦〉（中書000045）「酌以癭藤之紋樽」（〈前赤壁賦〉作「舉匏罇以相屬」，字作罇，故改取此卷之樽）；江，〈前赤壁賦〉「惟江上之清風」；月，〈前赤壁賦〉「與山間之明月」。〈前赤壁賦〉卷首三十六字為文徵明補書，不取。樽字略放大加粗以與他字相稱。各字去底色、統一墨色。</li>' +
      '<li>舊標題「吟嘯且徐行」（2026-12-14 使用）集字出處：吟，三希堂法帖刻〈杜甫榿木詩〉；嘯，〈李太白仙詩卷〉（大阪市立美術館藏，編者提供圖）；且，〈前赤壁賦〉；徐，〈治平帖〉；行，〈新歲展慶帖〉。</li>' +
      '<li>網站圖標「蘇」字：蘇軾手書，取自〈祭黃幾道文〉卷（元祐二年，1087，上海博物館藏），圖源 <a href="https://commons.wikimedia.org/wiki/File:%E8%8B%8F%E8%BD%BC_%E6%A5%B7%E4%B9%A6%E7%A5%AD%E9%BB%84%E5%B9%BE%E9%81%93%E6%96%87%E5%8D%B7.jpg">Wikimedia Commons</a>，公有領域；經描摹為向量圖。</li>' +
      '<li>校勘與繫年參考：中華書局《蘇軾詩集》《蘇軾文集》、孔凡禮《蘇軾年譜》等。僅引事實與出處，不錄其注釋校記。</li></ul>' +
      '</div>';
  }

  /* ---------- 意象（主人 2026-12-14 定方法；數據由 scripts/build_yixiang.py 生成） ---------- */
  const YX_GROUPS = {
    '甲': ['常見意象', '詩詞合計出現 150 次以上。'],
    '乙': ['特色意象', '出現 30 次以上，且比同代詩人明顯多用（對《全宋詩》或《全宋詞》的對數似然比 G² ≥ 15.13，p < 0.0001）。'],
    '丙': ['專名', '地名、人名，出現 20 次以上，且明顯多用（G² ≥ 10.83，p < 0.001）。'],
    '丁': ['編者所選', '不合以上標準，由編者選入。']
  };
  const YX_KIND = { ci: '詞', shi: '詩', fu: '賦' };
  const YX_PATH = { ci: 'ci', shi: 'shi', fu: 'wen' };

  async function needYixiang() {
    if (!DATA.yixiang) DATA.yixiang = await fetch('data/yixiang.json').then((r) => r.json());
  }

  function yxRatio(s) {
    const r = s.qss[2] ? s.qss[1] / s.qss[2] : 0;
    return '每萬字 ' + s.qss[1].toFixed(1) + ' 次，《全宋詩》其他詩人 ' + s.qss[2].toFixed(1) + ' 次' + (r ? '（' + r.toFixed(2) + ' 倍）' : '');
  }

  async function renderYixiang() {
    setTitle('意象'); setNav('yixiang');
    app.innerHTML = '<p class="loading">載入中……</p>';
    await needYixiang();
    const d = DATA.yixiang;
    let h = '<h1>意象</h1><p>本頁的意象清單由統計決定，不憑印象挑選：數出蘇軾詩詞中每個名物出現的次數，再與同時代詩人比較。每個意象一頁，列出詩、詞、賦中的全部用例，連到原作。</p>';
    Object.keys(YX_GROUPS).forEach((g) => {
      const items = d.items.filter((s) => s.group === g);
      h += '<h2>' + g + '、' + YX_GROUPS[g][0] + '（' + items.length + '）</h2><p class="muted small">' + YX_GROUPS[g][1] + (g === '甲' ? '帶 * 者同時合乎特色意象的標準。' : '') + '</p>' +
        '<ul class="yx-grid">' + items.map((s) => '<li><a href="#/yixiang/' + encodeURIComponent(s.term) + '"><b>' + esc(s.term) + (g === '甲' && s.distinct ? '<sup>*</sup>' : '') + '</b>' +
          '<span>' + s.total + '</span></a></li>').join('') + '</ul>';
    });
    h += '<h2>選取方法</h2><ol class="small prose">' +
      '<li><b>語料</b>：本站詩 ' + d.corpus.shi.toLocaleString('en-US') + ' 首、詞 ' + d.corpus.ci + ' 首的正文（不計篇題、小序、自注）。賦 ' + d.corpus.fu + ' 篇只列用例，不計入選取，因為比較的基線是詩詞。其餘文章（尺牘、奏議等）不收，例如「月」在文中多是紀日。</li>' +
      '<li><b>比較基線</b>：<a href="https://github.com/chinese-poetry/chinese-poetry">chinese-poetry</a> 數據中的《全宋詩》（除去蘇軾，' + (d.baseline.qss_other_chars / 1e4).toFixed(0) + ' 萬字）和《全宋詞》（除去蘇軾，' + (d.baseline.qsc_other_chars / 1e4).toFixed(0) + ' 萬字）。比較時蘇軾一方也用同一數據中的蘇軾詩詞，使字形系統一致。</li>' +
      '<li><b>異體合併</b>：四庫本與《全宋詩》字形常不一致（如髙／高、鴈／雁、缾／瓶），以 OpenCC 異體字表和四庫本與《全宋詩》逐字對齊所得的對照，共 ' + d.variant_pairs + ' 字合併計數。</li>' +
      '<li><b>候選範圍</b>：只收名物，即天象、山水、草木、禽獸、器物飲食、居所、身體，以及地名人名。哪些字算名物，是編者的判斷。全部候選及其數字見 <a href="reports/意象候選統計.csv">意象候選統計.csv</a>，可逐條覆核。時令和時間詞（' + d.time_words.join('、') + '）不收。</li>' +
      '<li><b>常見意象中剔除</b>：' + Object.entries(d.excluded_A).map(([k, v]) => '「' + esc(k) + '」' + esc(v)).join('；') + '（主人 2026-12-14 定）。</li>' +
      '<li><b>義項排除</b>：表時間的「正月」「歲月」不算「月」，「風俗」「風度」不算「風」，等等。各頁注明排除規則，排除的例句也列在頁末，可以核對。</li>' +
      '<li><b>合併</b>：「白髮」併入「髮」。多字詞（扁舟、孤鴻等）包含在單字頁內。</li>' +
      '<li><b>不做年份分布</b>：已繫年的詩只有約一成半，分布圖會失真（主人 2026-12-14 定）。各用例後如有繫年，附年份，連到年表。</li>' +
      '<li><b>統計方法</b>：G² 為對數似然比（Dunning 1993），自由度 1 時 10.83 對應 p = 0.001，15.13 對應 p = 0.0001。這只說明「用得比別人多」，不說明好壞或重要與否：「月」「鴻」並不比宋人多用，它們的名氣來自〈水調歌頭〉〈卜算子〉等名篇。</li></ol>' +
      '<p class="src">生成腳本：scripts/build_yixiang.py（' + esc(d.generated) + '）。主題另見<a href="#/zhuti">主題</a>頁。</p>';
    app.innerHTML = h;
  }

  function yxLine(line, pos, len) {
    const cs = Array.from(line);
    const mark = new Set();
    pos.forEach((p) => { for (let i = 0; i < len; i++) mark.add(p + i); });
    let out = '', open = false;
    cs.forEach((c, i) => {
      const m = mark.has(i);
      if (m && !open) { out += '<mark>'; open = true; }
      if (!m && open) { out += '</mark>'; open = false; }
      out += esc(c);
    });
    return out + (open ? '</mark>' : '');
  }

  async function renderYixiangItem(term) {
    app.innerHTML = '<p class="loading">載入中……</p>';
    await needYixiang();
    const d = DATA.yixiang;
    const i = d.items.findIndex((s) => s.term === term);
    if (i < 0) return renderNotFound();
    const s = d.items[i];
    setTitle(term + ' · 意象'); setNav('yixiang');
    const x = await fetch('data/yixiang/' + encodeURIComponent(term) + '.json').then((r) => r.json());
    const len = Array.from(term).length;
    const kinds = ['ci', 'shi', 'fu'].filter((k) => x.hits[k].length);
    let h = '<p class="small muted"><a href="#/yixiang">← 意象</a> · ' + s.group + '、' + YX_GROUPS[s.group][0] + ' · ' + esc(s.cat) + '</p>' +
      '<h1>' + esc(term) + '</h1>' +
      '<ul class="small yx-stats">' +
      '<li>詩：' + s.site.shi[0] + ' 次，見於 ' + s.site.shi[1] + ' 首；詞：' + s.site.ci[0] + ' 次，見於 ' + s.site.ci[1] + ' 首；賦：' + s.site.fu[0] + ' 次。</li>' +
      '<li>與同代比較（詩）：' + yxRatio(s) + '；G² = ' + s.g2 + '。' + (s.distinct ? '<span class="tag">明顯多用</span>' : '') + '</li>' +
      '<li>與同代比較（詞）：每萬字 ' + s.qsc[1].toFixed(1) + ' 次，《全宋詞》其他詞人 ' + s.qsc[2].toFixed(1) + ' 次；G² = ' + s.ci_g2 + '。</li>' +
      (x.sense_rule ? '<li>不計：' + esc(x.sense_rule) + '，共 ' + x.excluded.length + ' 例（列於頁末）。</li>' : '') +
      (x.sub && x.sub.length ? '<li>含「' + x.sub.map(esc).join('」「') + '」。</li>' : '') +
      '</ul><p class="src">比較數字據 chinese-poetry《全宋詩》《全宋詞》，用例數據本站底本，故兩者次數略有出入。方法見<a href="#/yixiang">意象</a>頁。</p>' +
      '<div class="toolbar"><input type="search" id="q" placeholder="在用例中搜尋（如「明月」）">' +
      kinds.map((k) => '<label><input type="checkbox" data-k="' + k + '" checked> ' + YX_KIND[k] + '（' + x.hits[k].length + ' 句）</label>').join('') +
      '</div><p class="count" id="count"></p><div id="yxl"></div>';
    if (x.excluded.length) {
      h += '<details class="small yx-excl"><summary>排除的用例（' + x.excluded.length + '）</summary><ul>' + x.excluded.map((e) =>
        '<li>' + yxLine(e[3], e[4], len) + ' <a class="muted" href="#/' + YX_PATH[e[0]] + '/' + e[1] + '">〈' + esc(e[2]) + '〉</a></li>').join('') + '</ul></details>';
    }
    const prev = d.items[i - 1], next = d.items[i + 1];
    h += '<nav class="pager"><span>' + (prev ? '<a href="#/yixiang/' + encodeURIComponent(prev.term) + '">← ' + esc(prev.term) + '</a>' : '') + '</span>' +
      '<span><a href="#/yixiang">全部意象</a></span><span>' + (next ? '<a href="#/yixiang/' + encodeURIComponent(next.term) + '">' + esc(next.term) + ' →</a>' : '') + '</span></nav>';
    app.innerHTML = h;
    const q = document.getElementById('q');
    const boxes = Array.from(app.querySelectorAll('[data-k]'));
    function update() {
      const t = q.value.trim();
      let n = 0;
      const html = kinds.filter((k) => boxes.find((b) => b.dataset.k === k).checked).map((k) => {
        const rows = x.hits[k].filter((r) => !t || r[2].indexOf(t) >= 0);
        n += rows.length;
        if (!rows.length) return '';
        return '<h2 class="small">' + YX_KIND[k] + '（' + rows.length + '）</h2><ol class="yx-list">' + rows.map((r) =>
          '<li><span class="yx-line">' + yxLine(r[2], r[3], len) + '</span> <a class="yx-src" href="#/' + YX_PATH[k] + '/' + r[0] + '">〈' + esc(r[1]) + '〉</a>' +
          (r[4] && DATA.yearMap[r[4]] ? ' <a class="tag" href="#/year/' + r[4] + '">' + r[4] + '</a>' : '') + '</li>').join('') + '</ol>';
      }).join('');
      document.getElementById('count').textContent = '共 ' + n + ' 句';
      document.getElementById('yxl').innerHTML = html;
    }
    q.addEventListener('input', update);
    boxes.forEach((b) => b.addEventListener('input', update));
    update();
  }

  /* ---------- 主題（只彙集有出處的說法；數據由 scripts/build_zhuti.py 生成並逐字核對） ---------- */
  async function renderZhuti() {
    setTitle('主題'); setNav('zhuti');
    app.innerHTML = '<p class="loading">載入中……</p>';
    if (!DATA.zhuti) DATA.zhuti = await fetch('data/zhuti.json').then((r) => r.json());
    const KP = { ci: 'ci', shi: 'shi', wen: 'wen' };
    const wlink = (w) => '<a href="#/' + KP[w.kind] + '/' + w.id + '">〈' + esc(w.title) + '〉</a>' + (w.year && DATA.yearMap[w.year] ? ' <a class="tag" href="#/year/' + w.year + '">' + w.year + '</a>' : '');
    const th = DATA.zhuti.themes;
    let h = '<h1>主題</h1><p>本站不自行歸納蘇軾作品的主題，只彙集有出處的說法：古人的評論照錄原文，連到維基文庫原頁；蘇軾自己的話連到本站作品。每條引文都由腳本與所據文本逐字核對過。各主題下只有一句說明，交代這些說法談的是甚麼，不加評斷。</p>' +
      '<p class="muted small">現代學者的論述，須讀到原書原文才收錄，尚待補充。意象另見<a href="#/yixiang">意象</a>頁。</p>' +
      '<ul class="zt-toc small">' + th.map((t) => '<li><a href="#/zhuti" data-go="' + t.id + '">' + esc(t.title) + '</a></li>').join('') + '</ul>';
    th.forEach((t) => {
      h += '<section class="zt" id="zt-' + t.id + '"><h2>' + esc(t.title) + '</h2><p class="muted small">' + esc(t.intro) + '</p><ul class="zt-q">' +
        t.quotes.map((q) => '<li><blockquote>' + esc(q.text) + '</blockquote><div class="src">——' +
          (q.work ? '蘇軾' + wlink(q.work) : '<a href="' + esc(q.src.url) + '">' + esc(q.src.name) + '</a>') +
          (q.note ? '。' + esc(q.note) : '') + '</div></li>').join('') + '</ul>';
      if (t.works.length || t.links.length) {
        h += '<p class="small">相關：' + t.works.map(wlink).concat(t.links.map((l) => '<a href="' + l[0] + '">' + esc(l[1]) + '</a>')).join('、') + '</p>';
      }
      h += '</section>';
    });
    h += '<p class="src">生成腳本：scripts/build_zhuti.py（' + esc(DATA.zhuti.generated) + '）。古人評論的字形照錄維基文庫所據之本。</p>';
    app.innerHTML = h;
    app.querySelectorAll('[data-go]').forEach((a) => a.addEventListener('click', (e) => {
      e.preventDefault();
      document.getElementById('zt-' + a.dataset.go).scrollIntoView({ behavior: 'smooth' });
    }));
  }

  /* ---------- 時人（時人紀念、評價蘇軾之文；數據由 scripts/build_shiren.py 自維基文庫四庫全書本截取） ---------- */
  async function needShiren() {
    if (!DATA.shiren) DATA.shiren = await fetch('data/shiren.json').then((r) => r.json());
    return DATA.shiren;
  }
  function srYear(y, inTl) {
    return inTl ? '<a class="tag" href="#/year/' + y + '">' + y + '</a>' : '<span class="tag">' + y + '</span>';
  }
  function srAuthor(a) {
    const info = DATA.shiren.authors[a];
    return esc(a) + (info ? ' <span class="muted small">' + esc(info.years) + '，' + esc(info.rel) + '</span>' : '');
  }

  async function renderShiren() {
    setTitle('時人'); setNav('shiren');
    app.innerHTML = '<p class="loading">載入中……</p>';
    const D = await needShiren();
    const n = D.pieces.length;
    let h = '<h1>時人</h1><p>蘇軾同時人紀念、評價他的文字：墓誌、祭文、挽詞、像贊、書信，以及論他書畫詩詞的題跋。「時人」指與蘇軾同時、與他有交往的人，如蘇轍、歐陽修和蘇門諸人；後世之作（宋孝宗的贊與贈官制、《宋史》本傳等）不收。</p>' +
      '<p class="muted small">全文由腳本自維基文庫所收四庫全書本截取，照錄底本字形，不改字、不補字。四庫本原無標點：維基文庫另有有標點本的（蘇轍〈亡兄子瞻端明墓誌銘〉〈子瞻和陶淵明詩集引〉），按字對齊移入標點，兩本異文出校記；其餘各篇網上未見可據的標點本，由本站加標點，不改一字，經腳本逐字核對。每篇都可切換回四庫原式。篇中紀年換算為公元，在年表範圍內者連到年表。蘇軾與他們的唱和詩、往來書信數以百計，屬往來而非紀念評價，不收。</p>' +
      '<ul class="zt-toc small">' + D.groups.map((g) => '<li><a href="#/shiren" data-go="' + g.id + '">' + esc(g.title) + '</a></li>').join('') +
      '<li><a href="#/shiren" data-go="remarks">短評</a></li></ul>';
    D.groups.forEach((g) => {
      const ps = D.pieces.filter((p) => p.group === g.id);
      h += '<section class="zt" id="sr-' + g.id + '"><h2>' + esc(g.title) + '（' + ps.length + '）</h2><ul class="sr-list">' + ps.map((p) =>
        '<li><a href="#/shiren/' + p.id + '">〈' + esc(p.title) + '〉</a> <span class="muted small">' + esc(p.author) + ' · ' + esc(p.genre) + ' · ' + p.text.join('').length + ' 字</span>' +
        (p.punct && p.punct.source !== '本站' ? '<span class="tag">據標點本</span>' : '') +
        p.years.map((y) => ' ' + srYear(y.year, y.in_timeline)).join('') + '</li>').join('') + '</ul></section>';
    });
    h += '<section class="zt" id="sr-remarks"><h2>短評</h2><p class="muted small">原文已佚或只見於史傳的時人言行，照錄所據之書，引文由腳本自原頁截取。《宋史》為元人所修，屬後世記載。</p><ul class="zt-q">' +
      D.remarks.map((r) => '<li><p class="small"><b>' + srAuthor(r.who) + '</b>　' + esc(r.what) + (r.year ? ' ' + srYear(r.year, r.in_timeline) : '') + '</p>' +
        '<blockquote>' + esc(r.text) + '</blockquote><div class="src">——<a href="' + esc(r.src.url) + '">' + esc(r.src.name) + '</a></div></li>').join('') + '</ul></section>';
    h += '<p class="src">共 ' + n + ' 篇、短評 ' + D.remarks.length + ' 條。生成腳本：scripts/build_shiren.py（' + esc(D.generated) + '）。</p>';
    app.innerHTML = h;
    app.querySelectorAll('[data-go]').forEach((a) => a.addEventListener('click', (e) => {
      e.preventDefault();
      document.getElementById('sr-' + a.dataset.go).scrollIntoView({ behavior: 'smooth' });
    }));
  }

  async function renderShirenItem(id) {
    app.innerHTML = '<p class="loading">載入中……</p>';
    const D = await needShiren();
    const i = D.pieces.findIndex((p) => p.id === id);
    if (i < 0) return renderNotFound();
    const p = D.pieces[i], prev = D.pieces[i - 1], next = D.pieces[i + 1];
    const g = D.groups.find((x) => x.id === p.group);
    setTitle(p.title + ' · ' + p.author); setNav('shiren');
    const para = (ls) => ls.map((l) => '<p>' + esc(l) + '</p>').join('');
    let body;
    if (p.text_punct) {
      body = '<div class="view-toggle small"><a href="#" data-v="p" class="on">' + (p.punct.source === '本站' ? '加標點' : '標點本') + '</a> · <a href="#" data-v="o">四庫原式（無標點）</a></div>' +
        '<div class="text prose-text" data-view="p">' + para(p.text_punct) + '</div>' +
        '<div class="text prose-text" data-view="o" hidden>' + para(p.text) + '</div>' +
        (p.punct.source === '本站'
          ? '<p class="small muted"><span class="tag warn">本站標點</span> 網上未見此篇可據的標點本（維基文庫、殆知閣所收皆四庫本系統的無標點文字），標點、分段為本站所加；只加標點，不改一字，經腳本與四庫本逐字核對。斷句或有不當，可切換「四庫原式」看原文。</p>'
          : '<p class="small muted">標點據<a href="' + esc(p.punct.url) + '">' + esc(p.punct.source) + '</a>逐字對齊移入（兩本相合 ' + Math.round(p.punct.ratio * 100) + '%）；正文用字照四庫本。</p>');
    } else {
      body = '<div class="text prose-text">' + para(p.text) + '</div><p class="small muted"><span class="tag warn">無標點</span> 維基文庫未見此篇的有標點本，照四庫本原式不加標點。</p>';
    }
    let jj = '';
    if (p.jiaoji.length) {
      jj = '<h2 class="small">校記</h2><ol class="jiaoji">' + p.jiaoji.map((j) => '<li>' + esc(j.context) + '：' + esc(j.src.replace(/（.*）$/, '')) +
        (j.other ? '作「' + esc(j.other) + '」' : '無「' + esc(j.base) + '」') + (j.base ? '' : '（底本無此字）') + '。</li>').join('') +
        '</ol><p class="src">以四庫本為底本；〔〕內為底本文字，他本異文列出備考（同字異體不出校）。</p>';
    }
    const yrs = p.years.length ? p.years.map((y) => srYear(y.year, y.in_timeline)).join(' ') + ' <span class="muted small">（篇中紀年；1101 年以後不在年表範圍）</span>' : '<span class="muted">篇中無紀年</span>';
    app.innerHTML = '<p class="small muted"><a href="#/shiren">← 時人</a> · ' + esc(g.title) + '</p>' +
      '<article class="poem"><h1>' + esc(p.title) + '</h1>' +
      '<p class="muted">' + srAuthor(p.author) + '</p>' +
      (p.subtitle ? '<p class="preface">' + esc(p.subtitle) + '</p>' : '') +
      body + jj + '</article>' +
      '<section class="meta"><dl><dt>作者</dt><dd>' + esc(p.author) + '</dd><dt>文體</dt><dd>' + esc(p.genre) + '</dd>' +
      '<dt>出處</dt><dd><a href="' + esc(p.source.url) + '">' + esc(p.author) + esc(p.source.book) + esc(p.source.vol) + '</a>（' + esc(p.source.edition) + '）</dd>' +
      (p.date ? '<dt>寫作</dt><dd>' + srYear(p.date.year, p.date.in_timeline) + ' <span class="src">據' + esc(p.date.basis) + '</span></dd>' : '') +
      '<dt>年份</dt><dd>' + yrs + '</dd>' +
      (p.note ? '<dt>說明</dt><dd class="small">' + esc(p.note) + '</dd>' : '') +
      (p.links.length ? '<dt>相關</dt><dd>' + p.links.map((l) => '<a href="' + l[0] + '">' + esc(l[1]) + '</a>').join('、') + '</dd>' : '') +
      '<dt>字形</dt><dd class="muted">照錄四庫本字形；四庫本缺字以□標示</dd></dl></section>' +
      '<nav class="pager"><span>' + (prev ? '<a href="#/shiren/' + prev.id + '">← ' + esc(prev.title) + '</a>' : '') + '</span>' +
      '<span><a href="#/shiren">全部</a></span><span>' + (next ? '<a href="#/shiren/' + next.id + '">' + esc(next.title) + ' →</a>' : '') + '</span></nav>';
    app.querySelectorAll('.view-toggle a').forEach((a) => a.addEventListener('click', (e) => {
      e.preventDefault();
      app.querySelectorAll('.view-toggle a').forEach((b) => b.classList.toggle('on', b === a));
      app.querySelectorAll('[data-view]').forEach((d) => { d.hidden = d.dataset.view !== a.dataset.v; });
    }));
  }

  function renderNotFound() {
    setTitle('找不到頁面'); setNav('');
    app.innerHTML = '<h1>找不到頁面</h1><p><a href="#/">回首頁</a></p>';
  }


  /* ---------- 行跡地圖 ---------- */
  // 李常生圖上各地圓點位置（原圖 1269×1524 像素，據圖中地名標記逐一量取）
  const XJ_W = 1269, XJ_H = 1524;
  const XJ_PTS = {
    meishan: [193, 714], bianjing: [736, 369], fengxiang: [380, 407], hangzhou: [1091, 599],
    mizhou: [991, 247], xuzhou: [884, 380], huzhou: [1081, 573], huangzhou: [805, 628],
    jinling: [1001, 502], changzhou: [1062, 516], dengzhou: [1025, 130], yingzhou: [803, 457],
    yangzhou: [1035, 481], dingzhou: [741, 91], huizhou: [841, 1118], danzhou: [552, 1357],
  };
  function placeDetail(id) {
    const p = DATA.placeById[id];
    if (!p) return '';
    let h = '<h2>' + esc(p.song_name) + '</h2><p class="small muted">今' + esc(p.modern_name) + '</p>' +
      '<p>在此年份（據本站年表）：' + p.years.map((y) => '<a href="#/year/' + y + '">' + y + '</a>').join('、') + '</p>';
    const works = DATA.ci.filter((w) => w.place === p.id);
    if (works.length) h += '<p class="small">繫於此地之詞：' + works.map((w) => '<a href="#/ci/' + w.id + '">' + esc(w.title) + '</a>').join('、') + '</p>';
    return h;
  }
  function renderMap(sel) {
    setTitle('行跡'); setNav('map');
    const ps = placeSpans();
    const hs = ps.order.filter((id) => XJ_PTS[id]).map((id) => {
      const [x, y] = XJ_PTS[id];
      return '<a class="hs' + (sel === id ? ' sel' : '') + '" data-id="' + id + '" href="#/map/' + id + '" title="' + esc(placeName(id)) + '" style="left:' + (x / XJ_W * 100).toFixed(2) + '%;top:' + (y / XJ_H * 100).toFixed(2) + '%;--c:' + (PLACE_COLORS[id] || '#666') + '"><span>' + esc(placeName(id).replace(/（.*）/, '')) + '</span></a>';
    }).join('');
    const table = '<table class="small placetable"><tr><th>地名（按初到之年）</th><th>今地</th><th>所在年份</th></tr>' + ps.order.map((id) => { const q = DATA.placeById[id]; return '<tr><td><i class="sw" style="background:' + (PLACE_COLORS[id] || '#ccc') + '"></i><a href="#/map/' + id + '" data-id="' + id + '">' + esc(q.song_name) + '</a></td><td>' + esc(q.modern_name) + '</td><td>' + ps.spans(id) + '</td></tr>'; }).join('') + '</table>';
    app.innerHTML = '<h1>行跡</h1>' +
      '<figure class="xingji"><div class="xingji-box"><div class="xj-inner" id="xjinner"><img id="xjimg" src="img/su-shi-xingji-li-changsheng.jpg" width="1269" height="1524" alt="蘇軾一生行跡圖（李常生參考譚其驤《中國歷史地圖集》繪製）">' + hs + '</div></div>' +
      '<figcaption class="src">出處：<a href="https://github.com/MrWengKB/SuDongpo/releases/tag/xingzongkao">李常生《蘇軾行蹤考》</a>（電子書，2019）<a href="https://github.com/MrWengKB/SuDongpo/releases/download/xingzongkao/04.pdf">第一篇〈緒論〉頁 12，圖 01004</a>「蘇軾一生概略行走路線及為官、居住參考圖」（圖題〈蘇軾一生行跡圖〉；李常生參考譚其驤《中國歷史地圖集》繪製，2018）。作者於<a href="https://book.douban.com/subject/34810992/discussion/616414384/">自序</a>說明，此書電子檔供研究者下載參考使用。圖上加圈之 16 處為本站年表所列居留之地，點圈查看年份與詞作；點圖空白處放大，再點還原。</figcaption></figure>' +
      '<div class="map-panel" id="mappanel">' + placeDetail(sel) + '</div>' + table +
      '<p class="small muted">居留年份由<a href="#/timeline">年表</a>計算；年表各條核查狀態見年表頁。圖中路線、地點以李常生原圖為準。</p>';
    const inner = document.getElementById('xjinner');
    document.getElementById('xjimg').addEventListener('click', () => inner.classList.toggle('zoomed'));
    const show = (id, scroll) => {
      inner.querySelectorAll('.hs').forEach((a) => a.classList.toggle('sel', a.dataset.id === id));
      const panel = document.getElementById('mappanel');
      panel.innerHTML = placeDetail(id);
      history.replaceState(null, '', '#/map/' + id);
      if (scroll) panel.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    };
    app.querySelectorAll('a[data-id]').forEach((a) => a.addEventListener('click', (e) => {
      e.preventDefault(); show(a.dataset.id, true);
    }));
  }

  /* ---------- 人物 ---------- */
  function renderPeople() {
    setTitle('人物'); setNav('people');
    app.innerHTML = '<h1>人物</h1><ul class="people">' + DATA.people.map((p) => '<li><a href="#/people/' + p.id + '">' + esc(p.name) + '</a>' +
      (p.years ? ' <span class="muted small">' + esc(p.years) + '</span>' : '') + ' <span class="muted small">見於本站 ' + p.mentions.length + ' 處</span></li>').join('') + '</ul>' +
      '<p class="small muted">簡介引自維基百科（繁體版）首段（CC BY-SA 4.0）；「見於」為本站年表、王宗稷《年譜》原文、詞題序中以姓名及字號機械檢索所得，未經人工篩選。</p>';
  }

  function renderPerson(id) {
    const p = DATA.people.find((x) => x.id === id);
    if (!p) return renderNotFound();
    setTitle(p.name); setNav('people');
    let html = '<h1>' + esc(p.name) + (p.years ? ' <span class="muted small">' + esc(p.years) + '</span>' : '') + '</h1>';
    if (p.bio) html += '<blockquote class="bio">' + esc(p.bio.text) + '<div class="src">——<a href="' + esc(p.bio.url) + '">' + esc(p.bio.source) + '</a>（' + esc(p.bio.license) + '）</div></blockquote>';
    else html += '<p class="small muted">' + esc(p.bio_note || '') + '</p>';
    html += '<p class="small muted">檢索詞：' + p.keys.map(esc).join('、') + '</p>';
    const groups = { '年表': [], '王譜': [], '詞': [] };
    p.mentions.forEach((m) => groups[m.kind].push(m));
    const label = { '年表': '年表事件', '王譜': '王宗稷《東坡先生年譜》', '詞': '詞題、詞序' };
    Object.keys(groups).forEach((k) => {
      if (!groups[k].length) return;
      html += '<h2>' + label[k] + '（' + groups[k].length + '）</h2><ul class="mentions">' + groups[k].map((m) => '<li>' +
        (m.year ? '<a href="#/year/' + m.year + '">' + m.year + '</a> ' : '') +
        (m.id ? '<a href="#/ci/' + m.id + '">' + esc(m.text) + '</a>' : esc(m.text)) + '</li>').join('') + '</ul>';
    });
    app.innerHTML = html + '<p><a href="#/people">← 全部人物</a></p>';
  }

  function route() {
    const h = location.hash.replace(/^#/, '') || '/';
    const [path, qs] = h.split('?');
    const params = new URLSearchParams(qs || '');
    const parts = path.split('/').filter(Boolean);
    window.scrollTo(0, 0);
    if (!parts.length) renderHome();
    else if (parts[0] === 'ci' && parts[1]) renderCi(parts[1]);
    else if (parts[0] === 'ci') renderCiList(params);
    else if (KINDS[parts[0]] && parts[1]) renderWork(parts[0], parts[1]);
    else if (KINDS[parts[0]]) renderWorkList(parts[0], params);
    else if (parts[0] === 'shuhua' && parts[1]) renderShuhuaItem(parts[1]);
    else if (parts[0] === 'shuhua') renderShuhua(params);
    else if (parts[0] === 'timeline') renderTimeline();
    else if (parts[0] === 'year') renderYear(parseInt(parts[1], 10));
    else if (parts[0] === 'map') renderMap(parts[1]);
    else if (parts[0] === 'people' && parts[1]) renderPerson(parts[1]);
    else if (parts[0] === 'people') renderPeople();
    else if (parts[0] === 'variants') { location.hash = '#/about'; }
    else if (parts[0] === 'about') renderAbout();
    else if (parts[0] === 'progress') renderProgress();
    else if (parts[0] === 'xingji') location.replace('#/map');
    else if (parts[0] === 'yixiang' && parts[1]) renderYixiangItem(decodeURIComponent(parts[1]));
    else if (parts[0] === 'yixiang') renderYixiang();
    else if (parts[0] === 'zhuti') renderZhuti();
    else if (parts[0] === 'shiren' && parts[1]) renderShirenItem(parts[1]);
    else if (parts[0] === 'shiren') renderShiren();
    else renderNotFound();
    if (typeof gtag === 'function') gtag('event', 'page_view', { page_path: '/' + path });
  }

  /* 外部連結一律另開新分頁（主人 2026-12-14：館藏等外站開啟很慢，不應離開本站） */
  function externalLinks(root) {
    (root || document).querySelectorAll('a[href]').forEach((a) => {
      if (a.host && a.host !== location.host && /^https?:$/.test(a.protocol)) {
        a.target = '_blank';
        a.rel = 'noopener noreferrer';
      }
    });
  }
  externalLinks(document);
  new MutationObserver(() => externalLinks(app)).observe(app, { childList: true, subtree: true });

  load().then(() => {
    window.addEventListener('hashchange', route);
    route();
  }).catch((e) => {
    app.innerHTML = '<p>數據載入失敗：' + esc(e.message) + '</p>';
  });
})();
