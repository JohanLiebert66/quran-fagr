/* qf-enhancements.js — تحسينات القراءة والتجربة:
   1. تسجيل Service Worker لتشغيل الموقع وبنك الأدعية أوفلاين (PWA).
   2. تمييز وفلترة نتائج البحث العالمي بين مشاركات الحلقة ونتائج الذكاء الاصطناعي.
   3. وضع «تلاوة الدعاء» التفاعلي مع مؤشر التقدّم في بنك الأدعية.
   4. قائمة المفضلة الشخصية (🔖 محفوظاتي) في المتصفح (localStorage).
   5. بطاقة «تدبّر اليوم» المتجددة في الصفحة الرئيسية من أرشيف الختمات.
*/
(function () {
  var BOOKMARKS_KEY = "qf-bookmarks-v1";
  var SEARCH_FILTER_KEY = "qf-search-circle-only";
  var AR_DIGITS = ["٠", "١", "٢", "٣", "٤", "٥", "٦", "٧", "٨", "٩"];
  var deferredInstallPrompt = null;

  function toArabicDigits(val) {
    return String(val).replace(/[0-9]/g, function (d) {
      return AR_DIGITS[Number(d)] || d;
    });
  }

  function siteRootUrl() {
    var manifest = document.querySelector('link[rel="manifest"]');
    if (manifest && manifest.href) {
      try {
        return new URL("./", manifest.href).href;
      } catch (e) {}
    }
    return window.location.origin + "/";
  }

  function toSiteRelUrl(href) {
    try {
      var root = new URL(siteRootUrl());
      var target = new URL(href, window.location.href);
      var rPath = root.pathname;
      var tPath = target.pathname;
      if (tPath.indexOf(rPath) === 0) {
        tPath = tPath.slice(rPath.length);
      }
      tPath = tPath.replace(/^\/+/, "");
      return decodeURIComponent(tPath) + decodeURIComponent(target.hash || "");
    } catch (e) {
      return href;
    }
  }

  function toSiteAbsUrl(rel) {
    try {
      return new URL(rel, siteRootUrl()).href;
    } catch (e) {
      return rel;
    }
  }

  /* =========================================================
     1) PWA Service Worker & زر التثبيت الاختياري
     ========================================================= */
  function setupPwa() {
    if ("serviceWorker" in navigator && !window.__qfSwInit) {
      window.__qfSwInit = true;
      var isLocal = /^(localhost|127\.0\.0\.1|\[::1\])$/.test(window.location.hostname);
      if (isLocal) {
        navigator.serviceWorker.getRegistrations().then(function (regs) {
          regs.forEach(function (r) { r.unregister(); });
        }).catch(function () {});
        if (window.caches && caches.keys) {
          caches.keys().then(function (keys) {
            keys.forEach(function (k) {
              if (k.indexOf("qf-cache-") === 0) caches.delete(k);
            });
          }).catch(function () {});
        }
      } else {
        try {
          var swUrl = new URL("sw.js", siteRootUrl()).href;
          navigator.serviceWorker.register(swUrl).catch(function () {});
        } catch (e) {}
      }
    }

    if (!window.__qfInstallBound) {
      window.__qfInstallBound = true;
      window.addEventListener("beforeinstallprompt", function (e) {
        e.preventDefault();
        deferredInstallPrompt = e;
        injectInstallBtn();
      });
    }
    injectInstallBtn();
  }

  function injectInstallBtn() {
    if (!deferredInstallPrompt) return;
    var wrap = document.querySelector(".reading-controls");
    if (!wrap || wrap.querySelector(".qf-install-btn")) return;

    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "reading-font-btn qf-install-btn";
    btn.title = "تثبيت التطبيق للقراءة دون إنترنت";
    btn.setAttribute("aria-label", "تثبيت التطبيق");
    btn.textContent = "📲";
    btn.addEventListener("click", function () {
      if (!deferredInstallPrompt) return;
      deferredInstallPrompt.prompt();
      deferredInstallPrompt.userChoice.finally(function () {
        deferredInstallPrompt = null;
        if (btn.parentNode) btn.parentNode.removeChild(btn);
      });
    });
    wrap.appendChild(btn);
  }

  /* =========================================================
     2) البحث العالمي: فصل مشاركات الحلقة عن الذكاء الاصطناعي
     ========================================================= */
  function isAiResultHref(href) {
    if (!href) return false;
    var decoded = href;
    try { decoded = decodeURIComponent(href); } catch (e) {}
    return /(?:^|\/)(?:quran|quran2)(?:\/|$)/.test(decoded);
  }

  function setupSearchEnhancement() {
    var resultBox = document.querySelector(".md-search-result");
    var list = document.querySelector(".md-search-result__list");
    if (!resultBox || !list) return;

    var bar = resultBox.querySelector(".qf-search-filter-bar");
    if (!bar) {
      bar = document.createElement("div");
      bar.className = "qf-search-filter-bar";

      var btnAll = document.createElement("button");
      btnAll.type = "button";
      btnAll.className = "qf-search-pill";
      btnAll.setAttribute("data-mode", "all");
      btnAll.textContent = "🌐 كل الموقع (الحلقة أولاً)";

      var btnCircle = document.createElement("button");
      btnCircle.type = "button";
      btnCircle.className = "qf-search-pill";
      btnCircle.setAttribute("data-mode", "circle");
      btnCircle.textContent = "✅ مشاركات الحلقة فقط";

      var noteCount = document.createElement("span");
      noteCount.className = "qf-search-filter-status";

      bar.appendChild(btnCircle);
      bar.appendChild(btnAll);
      bar.appendChild(noteCount);

      var meta = resultBox.querySelector(".md-search-result__meta");
      if (meta && meta.nextSibling) {
        resultBox.insertBefore(bar, meta.nextSibling);
      } else {
        resultBox.insertBefore(bar, list);
      }

      bar.addEventListener("click", function (e) {
        var b = e.target.closest(".qf-search-pill");
        if (!b) return;
        var circleOnly = b.getAttribute("data-mode") === "circle";
        try { localStorage.setItem(SEARCH_FILTER_KEY, circleOnly ? "1" : "0"); } catch (err) {}
        refreshSearchResults();
      });
    }

    function refreshSearchResults() {
      var circleOnly = false;
      try { circleOnly = localStorage.getItem(SEARCH_FILTER_KEY) === "1"; } catch (e) {}

      var pills = bar.querySelectorAll(".qf-search-pill");
      pills.forEach(function (p) {
        var m = p.getAttribute("data-mode");
        p.classList.toggle("is-active", circleOnly ? m === "circle" : m === "all");
      });

      var items = Array.prototype.slice.call(list.children);
      var total = items.length;
      var shown = 0;
      var aiCount = 0;

      items.forEach(function (item) {
        var link = item.querySelector("a[href]");
        var href = link ? link.getAttribute("href") : "";
        var ai = isAiResultHref(href);
        item.classList.toggle("qf-search-ai-item", ai);

        if (ai) {
          aiCount++;
          if (link && !link.querySelector(".qf-ai-search-badge")) {
            var h = link.querySelector("h1, h2, .md-search-result__title") || link;
            var badge = document.createElement("span");
            badge.className = "qf-ai-search-badge";
            badge.textContent = "ذكاء اصطناعي";
            h.appendChild(badge);
          }
        }

        var hide = circleOnly && ai;
        item.hidden = hide;
        if (!hide) shown++;
      });

      var statusEl = bar.querySelector(".qf-search-filter-status");
      if (statusEl) {
        bar.hidden = total === 0;
        if (total > 0) {
          statusEl.textContent = circleOnly
            ? "يُعرض " + toArabicDigits(shown) + " من الحلقة (استُبعد " + toArabicDigits(aiCount) + " بالذكاء الاصطناعي)"
            : (aiCount > 0 ? "بينها " + toArabicDigits(aiCount) + " من تبويبات الذكاء الاصطناعي" : "");
        }
      }
    }

    if (!list.dataset.qfSearchObserved) {
      list.dataset.qfSearchObserved = "1";
      var obs = new MutationObserver(refreshSearchResults);
      obs.observe(list, { childList: true });
    }
    refreshSearchResults();
  }

  /* =========================================================
     3) المفضلة الشخصية (🔖 محفوظاتي) في localStorage
     ========================================================= */
  function readBookmarks() {
    try {
      var raw = localStorage.getItem(BOOKMARKS_KEY);
      var arr = raw ? JSON.parse(raw) : [];
      return Array.isArray(arr) ? arr : [];
    } catch (e) {
      return [];
    }
  }

  function writeBookmarks(list) {
    try {
      localStorage.setItem(BOOKMARKS_KEY, JSON.stringify(list));
    } catch (e) {}
    updateBookmarkHeaderCount(list.length);
  }

  function isBookmarked(relUrl) {
    return readBookmarks().some(function (b) { return b.url === relUrl; });
  }

  function toggleBookmark(item) {
    var list = readBookmarks();
    var idx = -1;
    for (var i = 0; i < list.length; i++) {
      if (list[i].url === item.url) { idx = i; break; }
    }
    var added = false;
    if (idx >= 0) {
      list.splice(idx, 1);
    } else {
      list.unshift({
        url: item.url,
        title: item.title,
        kind: item.kind || "ملاحظة",
        savedAt: new Date().toISOString().slice(0, 10)
      });
      added = true;
    }
    writeBookmarks(list);
    return added;
  }

  function updateBookmarkHeaderCount(count) {
    var badge = document.querySelector(".qf-bookmark-header-count");
    if (badge) {
      badge.textContent = toArabicDigits(count);
      badge.hidden = count === 0;
    }
  }

  function cleanHeadingTitle(h) {
    var clone = h.cloneNode(true);
    var btns = clone.querySelectorAll("button, a.headerlink");
    btns.forEach(function (el) { el.remove(); });
    return (clone.textContent || "").replace(/\s+/g, " ").trim();
  }

  function pageKindLabel() {
    var p = "";
    try { p = decodeURIComponent(window.location.pathname); } catch (e) { p = window.location.pathname; }
    if (p.indexOf("/verses/") !== -1) {
      var h1 = document.querySelector(".md-content h1");
      return h1 ? h1.textContent.replace(/🔗/g, "").trim() : "تدبر الآيات";
    }
    if (p.indexOf("أدعية") !== -1) return "بنك الأدعية";
    if (p.indexOf("/fajr/") !== -1) return "مشاركات الفجر";
    return "قرآن فجر";
  }

  function renderBookmarksModal() {
    var modal = document.getElementById("qf-bookmarks-modal");
    if (!modal) {
      modal = document.createElement("div");
      modal.id = "qf-bookmarks-modal";
      modal.className = "qf-bookmarks-modal";
      modal.hidden = true;
      modal.setAttribute("role", "dialog");
      modal.setAttribute("aria-modal", "true");
      modal.setAttribute("aria-label", "محفوظاتي الشخصية");
      modal.innerHTML =
        '<div class="qf-bookmarks-backdrop"></div>' +
        '<div class="qf-bookmarks-dialog">' +
        '  <div class="qf-bookmarks-head">' +
        '    <h3>🔖 محفوظاتي الشخصية</h3>' +
        '    <div class="qf-bookmarks-actions">' +
        '      <button type="button" class="qf-bm-clear">مسح الكل</button>' +
        '      <button type="button" class="qf-bm-close" aria-label="إغلاق">✕</button>' +
        '    </div>' +
        '  </div>' +
        '  <p class="qf-bookmarks-hint">تُحفظ العلامات محلياً في هذا المتصفح للرجوع السريع إلى الآيات والأدعية والأسئلة المختارة.</p>' +
        '  <div class="qf-bookmarks-list" id="qf-bookmarks-list"></div>' +
        '</div>';
      document.body.appendChild(modal);

      modal.querySelector(".qf-bookmarks-backdrop").addEventListener("click", function () {
        modal.hidden = true;
      });
      modal.querySelector(".qf-bm-close").addEventListener("click", function () {
        modal.hidden = true;
      });
      modal.querySelector(".qf-bm-clear").addEventListener("click", function () {
        writeBookmarks([]);
        renderBookmarksModal();
        syncBookmarkButtons();
      });
      document.addEventListener("keydown", function (e) {
        if (e.key === "Escape" && !modal.hidden) modal.hidden = true;
      });
    }

    var listEl = modal.querySelector("#qf-bookmarks-list");
    var items = readBookmarks();
    listEl.innerHTML = "";

    if (!items.length) {
      var empty = document.createElement("p");
      empty.className = "qf-bookmarks-empty";
      empty.textContent = "لا توجد محفوظات بعد. اضغط زر 🔖 بجانب أي آية أو سؤال أو باقة دعاء لحفظها هنا.";
      listEl.appendChild(empty);
      return modal;
    }

    items.forEach(function (it) {
      var row = document.createElement("div");
      row.className = "qf-bm-row";

      var a = document.createElement("a");
      a.className = "qf-bm-link";
      a.href = toSiteAbsUrl(it.url);
      a.addEventListener("click", function () { modal.hidden = true; });

      var title = document.createElement("span");
      title.className = "qf-bm-title";
      title.textContent = it.title;

      var meta = document.createElement("span");
      meta.className = "qf-bm-meta";
      meta.textContent = it.kind + (it.savedAt ? " · " + it.savedAt : "");

      a.appendChild(title);
      a.appendChild(meta);

      var del = document.createElement("button");
      del.type = "button";
      del.className = "qf-bm-del";
      del.title = "حذف من المحفوظات";
      del.textContent = "✕";
      del.addEventListener("click", function () {
        var next = readBookmarks().filter(function (b) { return b.url !== it.url; });
        writeBookmarks(next);
        renderBookmarksModal();
        syncBookmarkButtons();
      });

      row.appendChild(a);
      row.appendChild(del);
      listEl.appendChild(row);
    });
    return modal;
  }

  function syncBookmarkButtons() {
    document.querySelectorAll(".qf-bookmark-btn[data-qf-bm-url]").forEach(function (btn) {
      var saved = isBookmarked(btn.getAttribute("data-qf-bm-url"));
      btn.classList.toggle("is-saved", saved);
      btn.textContent = saved ? "🔖 محفوظ" : "🔖";
      btn.title = saved ? "إزالة من المحفوظات" : "حفظ في محفوظاتي";
    });
  }

  function setupBookmarks() {
    var headerInner = document.querySelector(".md-header__inner");
    if (headerInner && !headerInner.querySelector(".qf-bookmark-header-btn")) {
      var hBtn = document.createElement("button");
      hBtn.type = "button";
      hBtn.className = "qf-bookmark-header-btn";
      hBtn.setAttribute("aria-label", "عرض محفوظاتي");
      hBtn.title = "محفوظاتي الشخصية";
      hBtn.innerHTML = '🔖 <span class="qf-bookmark-header-label">محفوظاتي</span> <span class="qf-bookmark-header-count" hidden>٠</span>';
      hBtn.addEventListener("click", function () {
        var modal = renderBookmarksModal();
        modal.hidden = false;
      });
      var searchBox = headerInner.querySelector(".md-search");
      if (searchBox) headerInner.insertBefore(hBtn, searchBox);
      else headerInner.appendChild(hBtn);
    }
    updateBookmarkHeaderCount(readBookmarks().length);

    var typeset = document.querySelector(".md-content .md-typeset");
    if (!typeset) return;
    var isNotePage = typeset.querySelector(".note-type, .tl-note");
    if (!isNotePage) return;

    var kind = pageKindLabel();
    typeset.querySelectorAll("h2[id]").forEach(function (h2) {
      if (h2.dataset.qfBmBound) return;
      h2.dataset.qfBmBound = "1";

      var relUrl = toSiteRelUrl(window.location.pathname + "#" + h2.id);
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "qf-bookmark-btn";
      btn.setAttribute("data-qf-bm-url", relUrl);
      btn.addEventListener("click", function (e) {
        e.preventDefault();
        e.stopPropagation();
        toggleBookmark({
          url: relUrl,
          title: cleanHeadingTitle(h2),
          kind: kind
        });
        syncBookmarkButtons();
      });
      h2.appendChild(btn);
    });
    syncBookmarkButtons();
  }

  /* =========================================================
     4) وضع تلاوة الدعاء التفاعلي داخل بنك الأدعية
     ========================================================= */
  function setupDuasBank() {
    var bank = document.querySelector(".md-content .dua-bank");
    if (!bank) {
      document.body.classList.remove("qf-dua-focus");
      var oldExit = document.querySelector(".qf-dua-exit-pill");
      if (oldExit && oldExit.parentNode) oldExit.parentNode.removeChild(oldExit);
      return;
    }

    var items = Array.prototype.slice.call(bank.querySelectorAll("ol > li"));
    var total = items.length;

    if (!bank.querySelector(".dua-recite-bar")) {
      var bar = document.createElement("div");
      bar.className = "dua-recite-bar";

      var topRow = document.createElement("div");
      topRow.className = "dua-recite-actions";

      var focusBtn = document.createElement("button");
      focusBtn.type = "button";
      focusBtn.className = "dua-focus-btn";
      focusBtn.textContent = "🤲 وضع تلاوة الدعاء";

      var h1 = document.querySelector(".md-content h1");
      var pageTitle = h1 ? cleanHeadingTitle(h1) : "باقة دعاء";
      var pageRel = toSiteRelUrl(window.location.pathname);

      var bmBtn = document.createElement("button");
      bmBtn.type = "button";
      bmBtn.className = "qf-bookmark-btn dua-bm-btn";
      bmBtn.setAttribute("data-qf-bm-url", pageRel);
      bmBtn.addEventListener("click", function () {
        toggleBookmark({ url: pageRel, title: pageTitle, kind: "بنك الأدعية" });
        syncBookmarkButtons();
      });

      var countSpan = document.createElement("span");
      countSpan.className = "dua-recite-counter";

      var resetBtn = document.createElement("button");
      resetBtn.type = "button";
      resetBtn.className = "dua-reset-btn";
      resetBtn.textContent = "↻ إعادة";
      resetBtn.title = "إعادة ضبط علامات التلاوة";

      var track = document.createElement("div");
      track.className = "dua-progress-track";
      var fill = document.createElement("div");
      fill.className = "dua-progress-fill";
      track.appendChild(fill);

      topRow.appendChild(focusBtn);
      topRow.appendChild(bmBtn);
      topRow.appendChild(countSpan);
      topRow.appendChild(resetBtn);
      bar.appendChild(topRow);
      bar.appendChild(track);

      bank.insertBefore(bar, bank.firstChild);

      function updateProgress() {
        var done = items.filter(function (li) { return li.classList.contains("is-recited"); }).length;
        countSpan.textContent = "المقروء: " + toArabicDigits(done) + " / " + toArabicDigits(total);
        var pct = total > 0 ? Math.round((done / total) * 100) : 0;
        fill.style.width = pct + "%";
      }

      function toggleFocus(on) {
        document.body.classList.toggle("qf-dua-focus", on);
        focusBtn.classList.toggle("is-on", on);
        focusBtn.textContent = on ? "✕ إنهاء وضع التلاوة" : "🤲 وضع تلاوة الدعاء";
        var exitPill = document.querySelector(".qf-dua-exit-pill");
        if (on && !exitPill) {
          exitPill = document.createElement("button");
          exitPill.type = "button";
          exitPill.className = "qf-dua-exit-pill";
          exitPill.textContent = "✕ إنهاء وضع الدعاء";
          exitPill.addEventListener("click", function () { toggleFocus(false); });
          document.body.appendChild(exitPill);
        } else if (!on && exitPill && exitPill.parentNode) {
          exitPill.parentNode.removeChild(exitPill);
        }
      }

      focusBtn.addEventListener("click", function () {
        toggleFocus(!document.body.classList.contains("qf-dua-focus"));
      });

      resetBtn.addEventListener("click", function () {
        items.forEach(function (li) { li.classList.remove("is-recited"); });
        updateProgress();
      });

      items.forEach(function (li) {
        li.title = "انقر لتحديد الدعاء كمقروء";
        li.addEventListener("click", function (e) {
          if (e.target.closest("a, button")) return;
          li.classList.toggle("is-recited");
          updateProgress();
        });
      });

      updateProgress();
      syncBookmarkButtons();
    }
  }

  /* =========================================================
     5) بطاقة «تدبّر اليوم» على الصفحة الرئيسية
     ========================================================= */
  function dailyIndex(len) {
    var today = new Date().toISOString().slice(0, 10);
    var hash = 0;
    for (var i = 0; i < today.length; i++) {
      hash = (hash * 31 + today.charCodeAt(i)) >>> 0;
    }
    return len > 0 ? hash % len : 0;
  }

  function setupDailyReflection() {
    var card = document.getElementById("daily-reflection-card");
    if (!card) return;

    var kindEl = document.getElementById("daily-kind");
    var titleEl = document.getElementById("daily-title");
    var excerptEl = document.getElementById("daily-excerpt");
    var linkEl = document.getElementById("daily-link");
    var shuffleBtn = document.getElementById("daily-shuffle-btn");
    var currentIdx = -1;

    function renderItem(pool, idx) {
      if (!pool || !pool.length) return;
      currentIdx = idx;
      var it = pool[idx];
      var absUrl = toSiteAbsUrl(it.url);

      if (kindEl) kindEl.textContent = it.kind || "تدبر";
      if (titleEl) {
        titleEl.innerHTML = "";
        var a = document.createElement("a");
        a.href = absUrl;
        a.textContent = it.title;
        titleEl.appendChild(a);
      }

      var quoteEl = card.querySelector(".daily-reflection-quote");
      if (it.quote) {
        if (!quoteEl) {
          quoteEl = document.createElement("blockquote");
          quoteEl.className = "daily-reflection-quote";
          card.insertBefore(quoteEl, excerptEl);
        }
        quoteEl.textContent = it.quote;
      } else if (quoteEl && quoteEl.parentNode) {
        quoteEl.parentNode.removeChild(quoteEl);
      }

      if (excerptEl) excerptEl.textContent = it.excerpt || "";
      if (linkEl) linkEl.href = absUrl;
    }

    function bindPool(pool) {
      if (!Array.isArray(pool) || !pool.length) return;
      renderItem(pool, dailyIndex(pool.length));
      if (shuffleBtn && !shuffleBtn.dataset.qfBound) {
        shuffleBtn.dataset.qfBound = "1";
        shuffleBtn.addEventListener("click", function () {
          if (pool.length <= 1) return;
          var next = currentIdx;
          while (next === currentIdx) {
            next = Math.floor(Math.random() * pool.length);
          }
          renderItem(pool, next);
        });
      }
    }

    if (Array.isArray(window.__qfDailyPool)) {
      bindPool(window.__qfDailyPool);
      return;
    }

    var poolUrl = new URL("assets/daily-pool.json", siteRootUrl()).href;
    fetch(poolUrl)
      .then(function (r) { return r.ok ? r.json() : []; })
      .then(function (pool) {
        window.__qfDailyPool = pool;
        bindPool(pool);
      })
      .catch(function () {});
  }

  function initAll() {
    setupPwa();
    setupSearchEnhancement();
    setupBookmarks();
    setupDuasBank();
    setupDailyReflection();
  }

  if (typeof document$ !== "undefined") {
    document$.subscribe(initAll);
  } else {
    if (document.readyState !== "loading") initAll();
    else document.addEventListener("DOMContentLoaded", initAll);
  }
})();
