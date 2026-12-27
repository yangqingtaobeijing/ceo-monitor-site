(function () {
  'use strict';

  var state = { company: 'all', type: 'all', kind: 'all', q: '', sort: 'desc' };
  var DATA = null;
  var companyMap = {};
  var typeIndex = {};
  var PAGE = 80;
  var shown = PAGE;
  var sig = '';

  var KIND_LABEL = { daily: '每日新增', baseline: '基线档案', history: '历史归档' };
  var KIND_ORDER = ['daily', 'baseline', 'history'];

  function kindLabel(k) { return KIND_LABEL[k] || '基线档案'; }
  function kindClass(k) { return KIND_LABEL[k] ? k : 'baseline'; }

  var $ = function (sel) { return document.querySelector(sel); };

  function esc(v) {
    return String(v == null ? '' : v)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function pill(kind, value) {
    var key = String(value || '').split('（')[0];
    var cls;
    if (kind === 'kol') {
      cls = { '顶级': 'p5', '高': 'p4', '中高': 'p3', '中': 'p3', '中低': 'p2', '低': 'p2', '极低': 'p1' }[key] || 'p2';
    } else {
      cls = { '极高': 'g5', '高': 'g5', '中高': 'g4', '中': 'g3', '中低': 'g2', '极低': 'g1', '低': 'g1' }[key] || 'g3';
    }
    return '<span class="pill ' + cls + '">' + esc(value) + '</span>';
  }

  function typeClass(t) {
    var i = typeIndex[t];
    return 'type-' + (i == null ? 4 : i);
  }

  function weekday(dateStr) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(dateStr)) return '';
    var d = new Date(dateStr + 'T00:00:00');
    if (isNaN(d.getTime())) return '';
    return '周' + '日一二三四五六'.charAt(d.getDay());
  }

  function cmpDate(a, b) {
    // 将 YYYY-MM 补全为 YYYY-MM-00 便于比较
    function norm(d) { return d.length === 7 ? d + '-00' : d; }
    var x = norm(a.date), y = norm(b.date);
    return x < y ? -1 : x > y ? 1 : 0;
  }

  function getCompany(id) { return companyMap[id] || null; }

  function baseFilter(opts) {
    opts = opts || {};
    var q = state.q.trim().toLowerCase();
    return DATA.updates.filter(function (u) {
      if (state.company !== 'all' && u.companyId !== state.company) return false;
      if (!opts.ignoreType && state.type !== 'all' && u.sourceType !== state.type) return false;
      if (!opts.ignoreKind && state.kind !== 'all' && u.kind !== state.kind) return false;
      if (q) {
        var c = getCompany(u.companyId);
        var hay = [u.title, u.summary, u.ceo, c ? c.name : '', c ? c.ticker : ''].join(' ').toLowerCase();
        if (hay.indexOf(q) < 0) return false;
      }
      return true;
    });
  }

  function syncHash() {
    var h = state.company === 'all' ? '#/' : '#/company/' + encodeURIComponent(state.company);
    if (location.hash !== h) {
      try { history.replaceState(null, '', h); } catch (e) { location.hash = h; }
    }
  }

  function readHash() {
    var m = /^#\/company\/([^/?#]+)/.exec(location.hash || '');
    if (m) {
      var id = decodeURIComponent(m[1]);
      if (companyMap[id]) { state.company = id; return; }
    }
    state.company = 'all';
  }

  /* ---------- Sidebar ---------- */
  function renderSidebar() {
    var list = $('#companyList');
    var html = '';
    DATA.meta.groups.forEach(function (g) {
      var cos = DATA.companies.filter(function (c) { return c.group === g; });
      if (!cos.length) return;
      html += '<div class="side-group-title">' + esc(g) + '</div>';
      cos.forEach(function (c) {
        var n = DATA.updates.filter(function (u) { return u.companyId === c.id; }).length;
        html += '<button class="company-btn' + (state.company === c.id ? ' active' : '') + '" type="button" data-company="' + esc(c.id) + '">' +
          '<span class="cb-main"><span class="cb-name">' + esc(c.name) + '</span><span class="cb-ceo">' + esc(c.ceo) + '</span></span>' +
          '<span class="cb-count">' + n + '</span></button>';
      });
    });
    list.innerHTML = html;
    $('#countAll').textContent = DATA.updates.length;
    $('#sideHint').textContent = DATA.companies.length + ' 家公司';
    var allBtn = document.querySelector('.all-btn');
    if (allBtn) allBtn.classList.toggle('active', state.company === 'all');
  }

  /* ---------- Hero ---------- */
  function renderHero() {
    var el = $('#companyHero');
    var all = baseFilter({ ignoreType: true, ignoreKind: true });
    var scope = state.company === 'all' ? DATA.updates : DATA.updates.filter(function (u) { return u.companyId === state.company; });
    var dailyCount = scope.filter(function (u) { return u.kind === 'daily'; }).length;
    var historyCount = scope.filter(function (u) { return u.kind === 'history'; }).length;

    if (state.company === 'all') {
      var dates = DATA.updates.map(function (u) { return u.date; }).sort();
      var latest = dates.length ? dates[dates.length - 1] : '—';
      el.innerHTML =
        '<div class="ch-top"><div>' +
          '<div class="ch-label"><span class="group-tag">全部公司</span><span class="ticker">22 位 CEO · 23 条 CEO 条目</span></div>' +
          '<h2 class="ch-title">全部公司动态</h2>' +
          '<div class="ch-sub">从左侧选择一家公司，查看该 CEO 过往发布的所有信息；也可用下方搜索与类型筛选快速定位。</div>' +
          '<p class="ch-note">' + esc(DATA.meta.note || '') + '</p>' +
        '</div></div>' +
        '<div class="ch-stats">' +
          '<div class="ch-stat"><b>' + DATA.companies.length + '</b><span>覆盖公司</span></div>' +
          '<div class="ch-stat"><b>' + DATA.updates.length + '</b><span>累计记录</span></div>' +
          '<div class="ch-stat"><b>' + historyCount + '</b><span>历史归档</span></div>' +
          '<div class="ch-stat daily"><b>' + dailyCount + '</b><span>每日新增</span></div>' +
          '<div class="ch-stat"><b>' + esc(latest) + '</b><span>最新发布</span></div>' +
        '</div>';
      return;
    }

    var c = getCompany(state.company);
    var items = DATA.updates.filter(function (u) { return u.companyId === c.id; });
    var ds = items.map(function (u) { return u.date; }).sort();
    var latestC = ds.length ? ds[ds.length - 1] : '—';
    var earliest = ds.length ? ds[0] : '—';
    el.innerHTML =
      '<div class="ch-top"><div>' +
        '<div class="ch-label"><span class="group-tag">' + esc(c.group) + '</span><span class="ticker">' + esc(c.ticker) + '</span></div>' +
        '<h2 class="ch-title">' + esc(c.name) + '</h2>' +
        '<div class="ch-sub">CEO：<b>' + esc(c.ceo) + '</b> · ' + esc(c.ceoTitle) + ' · 年龄 ' + esc(c.age) + ' · 任期 ' + esc(c.tenure) + '</div>' +
        '<p class="ch-note">' + esc(c.note) + '</p>' +
      '</div>' +
      '<div class="ch-badges">' +
        '<div class="badge-line">网红/意见领袖人设 ' + pill('kol', c.kol) + '</div>' +
        '<div class="badge-line">可预测性 ' + pill('pred', c.pred) + '</div>' +
      '</div></div>' +
      '<div class="ch-stats">' +
        '<div class="ch-stat"><b>' + items.length + '</b><span>全部记录</span></div>' +
        '<div class="ch-stat"><b>' + historyCount + '</b><span>历史归档</span></div>' +
        '<div class="ch-stat daily"><b>' + dailyCount + '</b><span>每日新增</span></div>' +
        '<div class="ch-stat"><b>' + esc(earliest) + '</b><span>最早记录</span></div>' +
        '<div class="ch-stat"><b>' + esc(latestC) + '</b><span>最新发布</span></div>' +
      '</div>';
  }

  /* ---------- Chips ---------- */
  function renderChips() {
    var typeBase = baseFilter({ ignoreType: true });
    var tHtml = '<button class="filter-chip' + (state.type === 'all' ? ' active' : '') + '" type="button" data-type="all">全部类型<span class="n">' + typeBase.length + '</span></button>';
    DATA.meta.sourceTypes.forEach(function (t) {
      var n = typeBase.filter(function (u) { return u.sourceType === t; }).length;
      tHtml += '<button class="filter-chip' + (state.type === t ? ' active' : '') + '" type="button" data-type="' + esc(t) + '">' + esc(t) + '<span class="n">' + n + '</span></button>';
    });
    $('#typeChips').innerHTML = tHtml;

    var kindBase = baseFilter({ ignoreKind: true });
    var kHtml = '';
    KIND_ORDER.forEach(function (k) {
      var n = kindBase.filter(function (u) { return (u.kind || 'baseline') === k; }).length;
      if (!n && k !== 'daily') return;
      kHtml += '<button class="filter-chip' + (k === 'daily' ? ' daily-chip' : '') + (k === 'history' ? ' history-chip' : '') +
        (state.kind === k ? ' active' : '') + '" type="button" data-kind="' + k + '">' + kindLabel(k) + '<span class="n">' + n + '</span></button>';
    });
    $('#kindChips').innerHTML = kHtml;
  }

  /* ---------- Timeline ---------- */
  function filterSig() {
    return [state.company, state.type, state.kind, state.q.trim(), state.sort].join('|');
  }

  function renderTimeline() {
    var items = baseFilter();
    items.sort(function (a, b) { return state.sort === 'desc' ? cmpDate(b, a) : cmpDate(a, b); });

    var cur = filterSig();
    if (cur !== sig) { sig = cur; shown = PAGE; }
    var visible = items.slice(0, shown);

    var tl = $('#timeline');
    if (!items.length) {
      tl.innerHTML = '';
      $('#emptyState').classList.remove('hidden');
    } else {
      $('#emptyState').classList.add('hidden');
      var html = visible.map(function (u) {
        var c = getCompany(u.companyId);
        var k = kindClass(u.kind);
        var link = u.url
          ? '<a class="foot-link" href="' + esc(u.url) + '" target="_blank" rel="noopener">' + esc(u.linkLabel || '原文链接') + ' ↗</a>'
          : '<span class="foot-link disabled">原文链接未收录</span>';
        var wd = weekday(u.date);
        return '<article class="item' + (k === 'daily' ? ' is-daily' : '') + (k === 'history' ? ' is-history' : '') + '">' +
          '<div class="item-rail"><time datetime="' + esc(u.date) + '">' + esc(u.date) + '</time>' + (wd ? '<span class="weekday">' + wd + '</span>' : '') + '</div>' +
          '<div class="item-card">' +
            '<div class="item-top">' +
              '<span class="type-pill ' + typeClass(u.sourceType) + '">' + esc(u.sourceType) + '</span>' +
              '<span class="kind-badge ' + k + '">' + kindLabel(k) + '</span>' +
              (state.company === 'all' && c ? '<span class="ticker">' + esc(c.name) + '</span>' : '') +
            '</div>' +
            '<h3>' + esc(u.title) + '</h3>' +
            '<p class="item-summary">' + esc(u.summary) + '</p>' +
            '<div class="item-foot">' +
              '<span class="foot-ceo">' + esc(u.ceo) + (c ? ' · ' + esc(c.name) : '') + '</span>' +
              '<span>核验日期 ' + esc(u.verifiedAt || DATA.meta.cutoff) + '</span>' +
              link +
            '</div>' +
          '</div>' +
        '</article>';
      }).join('');
      if (items.length > shown) {
        html += '<div class="more-wrap"><button class="more-btn" type="button" data-more="1">显示更多（已显示 ' +
          shown + ' / ' + items.length + ' 条，剩余 ' + (items.length - shown) + ' 条）</button></div>';
      }
      tl.innerHTML = html;
    }

    var c = state.company === 'all' ? null : getCompany(state.company);
    $('#resultCount').textContent = (c ? c.name + ' · ' : '全部公司 · ') + '共 ' + items.length + ' 条记录' +
      (state.type !== 'all' ? ' · 类型：' + state.type : '') +
      (state.kind !== 'all' ? ' · 仅' + kindLabel(state.kind) : '') +
      (state.q.trim() ? ' · 关键词「' + state.q.trim() + '」' : '');
  }

  function renderMeta() {
    var daily = DATA.updates.filter(function (u) { return u.kind === 'daily'; });
    var hist = DATA.updates.filter(function (u) { return u.kind === 'history'; });
    $('#statCompanies').textContent = DATA.companies.length;
    $('#statUpdates').textContent = DATA.updates.length;
    $('#statHistory').textContent = hist.length;
    $('#statDaily').textContent = daily.length;
    var hMeta = DATA.meta.history || {};
    $('#metaHistory').textContent = hist.length ? (hMeta.range || (hist.map(function (u) { return u.date; }).sort()[0] + ' 起')) + ' · ' + hist.length + ' 条' : '暂无';
    $('#metaUpdated').textContent = DATA.meta.updatedAt || DATA.meta.cutoff || '—';
    $('#metaSchedule').textContent = DATA.meta.schedule || '每日 09:00（北京时间）';
    var latestDaily = daily.map(function (u) { return u.date; }).sort().pop();
    $('#metaLatestDaily').textContent = latestDaily || '暂无（等待首次同步）';
  }

  function renderAll() {
    renderSidebar();
    renderHero();
    renderChips();
    renderTimeline();
    renderMeta();
  }

  function selectCompany(id) {
    state.company = id;
    syncHash();
    renderAll();
    var main = document.querySelector('.content');
    if (main && window.innerWidth < 1040) main.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  function bind() {
    document.addEventListener('click', function (e) {
      var btn = e.target.closest('[data-company]');
      if (btn) { selectCompany(btn.getAttribute('data-company')); return; }
      var tc = e.target.closest('[data-type]');
      if (tc) { state.type = tc.getAttribute('data-type'); renderChips(); renderTimeline(); return; }
      var kc = e.target.closest('[data-kind]');
      if (kc) { state.kind = kc.getAttribute('data-kind'); renderChips(); renderTimeline(); return; }
      var mb = e.target.closest('[data-more]');
      if (mb) { shown += 200; renderTimeline(); return; }
    });

    var search = $('#searchInput');
    search.addEventListener('input', function () {
      state.q = search.value;
      renderChips();
      renderTimeline();
    });

    $('#sortBtn').addEventListener('click', function () {
      state.sort = state.sort === 'desc' ? 'asc' : 'desc';
      this.textContent = state.sort === 'desc' ? '最新优先 ↓' : '最早优先 ↑';
      renderTimeline();
    });

    $('#resetBtn').addEventListener('click', function () {
      state = { company: 'all', type: 'all', kind: 'all', q: '', sort: 'desc' };
      search.value = '';
      $('#sortBtn').textContent = '最新优先 ↓';
      syncHash();
      renderAll();
    });

    window.addEventListener('hashchange', function () {
      var prev = state.company;
      readHash();
      if (prev !== state.company) renderAll();
    });
  }

  function init(data) {
    DATA = data;
    DATA.meta = DATA.meta || {};
    DATA.meta.sourceTypes = DATA.meta.sourceTypes || [];
    DATA.meta.groups = DATA.meta.groups || [];
    DATA.companies.forEach(function (c) { companyMap[c.id] = c; });
    DATA.meta.sourceTypes.forEach(function (t, i) { typeIndex[t] = i; });
    DATA.updates.forEach(function (u) { if (!u.kind) u.kind = 'baseline'; });
    shown = PAGE;
    sig = '';
    readHash();
    bind();
    renderAll();
  }

  if (window.CEO_MONITOR_DATA) {
    init(window.CEO_MONITOR_DATA);
  } else {
    fetch('data/updates.json').then(function (r) { return r.json(); }).then(init).catch(function () {
      document.getElementById('timeline').innerHTML = '<div class="empty"><h3>数据加载失败</h3><p>请确认 data/updates.json 存在，并通过本地服务器或预览打开本页。</p></div>';
    });
  }
})();
