/* reading-mode.js — أدوات القراءة والتصفّح السريع:
   1. زرّ وضع القراءة العائم + أزرار تكبير وتصغير الخط (أ+ / أ-) مع الحفظ في localStorage.
   2. زرّ «نسخ الرابط» بضغطة واحدة بجانب كل عنوان ملاحظة أو آية.
   3. شريط تصفية وطيّ فوري في صفحات الفجر الطويلة (الأسئلة والفوائد) لتسهيل المراجعة على الجوال.
*/
(function () {
  var MODE_KEY = "qf-reading-mode";
  var SCALE_KEY = "qf-font-scale";
  var AR_DIGITS = {
    "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4",
    "٥": "5", "٦": "6", "٧": "7", "٨": "8", "٩": "9"
  };

  function normalizeArabic(s) {
    if (!s) return "";
    return s
      .replace(/[٠-٩]/g, function (d) { return AR_DIGITS[d] || d; })
      .replace(/[\u064B-\u065F\u0670\u0640]/g, "")
      .replace(/[أإآٱ]/g, "ا")
      .replace(/ة/g, "ه")
      .replace(/ى/g, "ي")
      .trim()
      .toLowerCase();
  }

  function applyScale(scale) {
    var clamped = Math.max(0.85, Math.min(1.45, Math.round(scale * 100) / 100));
    document.documentElement.style.setProperty("--qf-font-scale", String(clamped));
    try { localStorage.setItem(SCALE_KEY, String(clamped)); } catch (e) {}
    return clamped;
  }

  function initFloatingControls() {
    if (document.querySelector(".reading-controls")) return;

    var wrap = document.createElement("div");
    wrap.className = "reading-controls";

    var btnPlus = document.createElement("button");
    btnPlus.type = "button";
    btnPlus.className = "reading-font-btn";
    btnPlus.setAttribute("aria-label", "تكبير الخط");
    btnPlus.title = "تكبير الخط";
    btnPlus.textContent = "أ+";

    var btnMinus = document.createElement("button");
    btnMinus.type = "button";
    btnMinus.className = "reading-font-btn";
    btnMinus.setAttribute("aria-label", "تصغير الخط");
    btnMinus.title = "تصغير الخط";
    btnMinus.textContent = "أ-";

    var btnMode = document.createElement("button");
    btnMode.type = "button";
    btnMode.className = "reading-toggle md-icon";
    btnMode.setAttribute("aria-label", "وضع القراءة");
    btnMode.textContent = "📖";

    var currentScale = 1;
    try {
      var savedScale = parseFloat(localStorage.getItem(SCALE_KEY) || "1");
      if (!isNaN(savedScale)) currentScale = applyScale(savedScale);
    } catch (e) {}

    btnPlus.addEventListener("click", function () {
      currentScale = applyScale(currentScale + 0.1);
    });
    btnMinus.addEventListener("click", function () {
      currentScale = applyScale(currentScale - 0.1);
    });

    function applyMode(on) {
      document.body.classList.toggle("reading-mode", on);
      btnMode.classList.toggle("is-on", on);
      btnMode.title = on ? "إنهاء وضع القراءة" : "وضع القراءة";
      btnMode.setAttribute("aria-pressed", on ? "true" : "false");
    }

    btnMode.addEventListener("click", function () {
      var on = !document.body.classList.contains("reading-mode");
      try { localStorage.setItem(MODE_KEY, on ? "1" : "0"); } catch (e) {}
      applyMode(on);
    });

    wrap.appendChild(btnPlus);
    wrap.appendChild(btnMinus);
    wrap.appendChild(btnMode);
    document.body.appendChild(wrap);

    var saved = "0";
    try { saved = localStorage.getItem(MODE_KEY) || "0"; } catch (e) {}
    applyMode(saved === "1");
  }

  function setupShareButtons() {
    var typeset = document.querySelector(".md-content .md-typeset");
    if (!typeset) return;
    var isNotePage = typeset.querySelector(".note-type, .tl-note");
    if (!isNotePage) return;

    var headings = typeset.querySelectorAll("h2[id]");
    headings.forEach(function (h2) {
      if (h2.dataset.qfShareBound) return;
      h2.dataset.qfShareBound = "1";

      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "qf-share-btn";
      btn.textContent = "نسخ الرابط";
      btn.title = "نسخ الرابط المباشر للمشاركة";
      btn.addEventListener("click", function (e) {
        e.preventDefault();
        e.stopPropagation();
        var url = window.location.origin + window.location.pathname + "#" + h2.id;
        try { url = decodeURI(url); } catch (err) {}
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(url).then(function () {
            btn.textContent = "✓ تم النسخ";
            setTimeout(function () { btn.textContent = "نسخ الرابط"; }, 1600);
          }).catch(function () {});
        } else {
          var tmp = document.createElement("input");
          tmp.value = url;
          document.body.appendChild(tmp);
          tmp.select();
          try { document.execCommand("copy"); } catch (err) {}
          document.body.removeChild(tmp);
          btn.textContent = "✓ تم النسخ";
          setTimeout(function () { btn.textContent = "نسخ الرابط"; }, 1600);
        }
      });
      h2.appendChild(btn);
    });
  }

  function setupLongFajrToolbar() {
    var path = "";
    try { path = decodeURIComponent(window.location.pathname); } catch (e) { path = window.location.pathname; }
    if (path.indexOf("/fajr/") === -1) return;

    var typeset = document.querySelector(".md-content .md-typeset");
    if (!typeset || typeset.querySelector(".page-filter-bar")) return;

    var h2s = Array.prototype.slice.call(typeset.querySelectorAll(":scope > h2"));
    if (h2s.length < 8) return;

    // Group each H2 with its trailing body nodes up to the next H2
    var sections = [];
    h2s.forEach(function (h2, idx) {
      var nextH2 = h2s[idx + 1] || null;
      var bodyNodes = [];
      var cur = h2.nextElementSibling;
      while (cur && cur !== nextH2) {
        bodyNodes.push(cur);
        cur = cur.nextElementSibling;
      }
      var text = normalizeArabic(h2.textContent + " " + bodyNodes.map(function (n) { return n.textContent; }).join(" "));
      sections.push({
        h2: h2,
        nodes: bodyNodes,
        text: text,
        collapsed: false
      });
    });

    var bar = document.createElement("div");
    bar.className = "page-filter-bar";

    var input = document.createElement("input");
    input.type = "search";
    input.className = "page-filter-input";
    input.placeholder = "🔎 تصفية سريعة داخل هذه الصفحة...";
    input.setAttribute("aria-label", "تصفية داخل الصفحة");

    var collapseBtn = document.createElement("button");
    collapseBtn.type = "button";
    collapseBtn.className = "page-collapse-btn";
    collapseBtn.textContent = "طيّ الشروحات";

    var countEl = document.createElement("span");
    countEl.className = "page-filter-count";

    function syncSection(sec) {
      sec.nodes.forEach(function (node) {
        if (sec.hiddenBySearch) {
          node.classList.add("qf-hidden-node");
          return;
        }
        node.classList.remove("qf-hidden-node");
        var isMeta = node.tagName === "P" && node.querySelector(".note-type");
        var isHr = node.tagName === "HR";
        if (sec.collapsed && !isMeta && !isHr) {
          node.classList.add("qf-collapsed-node");
        } else {
          node.classList.remove("qf-collapsed-node");
        }
      });
      sec.h2.classList.toggle("qf-hidden-node", !!sec.hiddenBySearch);
      sec.h2.classList.toggle("qf-heading-collapsed", !!sec.collapsed);
    }

    function applyFilter() {
      var q = normalizeArabic(input.value);
      var activeBranchBtn = typeset.querySelector(".benefit-branch-btn.is-active");
      var branch = activeBranchBtn ? (activeBranchBtn.getAttribute("data-branch") || "all") : "all";
      var shown = 0;
      sections.forEach(function (sec) {
        var matchSearch = !q || sec.text.indexOf(q) !== -1;
        var matchBranch = branch === "all" || sec.text.indexOf(normalizeArabic("#" + branch)) !== -1;
        sec.hiddenBySearch = !(matchSearch && matchBranch);
        if (!sec.hiddenBySearch) shown++;
        syncSection(sec);
      });
      countEl.textContent = "عرض " + shown + " من " + sections.length;
    }

    var allCollapsed = false;
    collapseBtn.addEventListener("click", function () {
      allCollapsed = !allCollapsed;
      collapseBtn.textContent = allCollapsed ? "فتح كل الشروحات" : "طيّ الشروحات";
      sections.forEach(function (sec) {
        sec.collapsed = allCollapsed;
        syncSection(sec);
      });
    });

    sections.forEach(function (sec) {
      sec.h2.classList.add("qf-collapsible-h2");
      sec.h2.addEventListener("click", function (e) {
        if (e.target.closest("a, button")) return;
        sec.collapsed = !sec.collapsed;
        syncSection(sec);
      });
    });

    input.addEventListener("input", applyFilter);

    bar.appendChild(input);
    bar.appendChild(collapseBtn);
    bar.appendChild(countEl);
    typeset.insertBefore(bar, h2s[0]);
    applyFilter();
  }

  function setupVersePageControls() {
    var typeset = document.querySelector(".md-content .md-typeset");
    if (!typeset) return;
    var notes = Array.prototype.slice.call(typeset.querySelectorAll(".tl-note"));
    if (!notes.length) return;

    var searchInput = document.getElementById("surah-ayah-search");
    var collapseBtn = document.getElementById("surah-collapse-all");
    var emptyMsg = document.getElementById("surah-ayah-empty");
    var chips = Array.prototype.slice.call(typeset.querySelectorAll(".ayah-jump-chip"));

    notes.forEach(function (note) {
      var h2 = note.querySelector(":scope > h2");
      if (!h2 || h2.dataset.qfAyahBound) return;
      h2.dataset.qfAyahBound = "1";
      h2.addEventListener("click", function (e) {
        if (e.target.closest("a, button")) return;
        note.classList.toggle("qf-ayah-collapsed");
      });
    });

    if (collapseBtn && !collapseBtn.dataset.qfBound) {
      collapseBtn.dataset.qfBound = "1";
      var allCollapsed = false;
      collapseBtn.addEventListener("click", function () {
        allCollapsed = !allCollapsed;
        collapseBtn.textContent = allCollapsed ? "فتح كل الآيات" : "طيّ كل الآيات";
        notes.forEach(function (note) {
          note.classList.toggle("qf-ayah-collapsed", allCollapsed);
        });
      });
    }

    if (searchInput && !searchInput.dataset.qfBound) {
      searchInput.dataset.qfBound = "1";
      var filterNotes = function () {
        var q = normalizeArabic(searchInput.value);
        var shown = 0;
        var visibleAnchors = {};
        notes.forEach(function (note) {
          var h2 = note.querySelector(":scope > h2");
          var aid = h2 ? h2.id : "";
          var txt = normalizeArabic(note.textContent || "");
          var ok = !q || txt.indexOf(q) !== -1 || (aid && aid.indexOf(q) !== -1);
          note.hidden = !ok;
          if (ok) {
            shown++;
            if (aid) visibleAnchors[aid] = true;
            if (q) note.classList.remove("qf-ayah-collapsed");
          }
        });
        chips.forEach(function (ch) {
          var aid = ch.getAttribute("data-ayah") || "";
          ch.hidden = !!(q && !visibleAnchors[aid]);
        });
        if (emptyMsg) emptyMsg.hidden = shown > 0;
      };
      searchInput.addEventListener("input", filterNotes);
      searchInput.addEventListener("keydown", function (e) {
        if (e.key === "Enter") {
          var first = notes.find(function (n) { return !n.hidden; });
          if (first) {
            e.preventDefault();
            first.classList.remove("qf-ayah-collapsed");
            first.scrollIntoView({ behavior: "smooth", block: "start" });
          }
        }
      });
    }
  }

  function setupBenefitBranchFilter() {
    var typeset = document.querySelector(".md-content .md-typeset");
    if (!typeset) return;
    var btns = Array.prototype.slice.call(typeset.querySelectorAll(".benefit-branch-btn"));
    if (!btns.length) return;

    var h2s = Array.prototype.slice.call(typeset.querySelectorAll(":scope > h2"));
    if (!h2s.length) return;

    var searchInput = typeset.querySelector(".page-filter-input");
    btns.forEach(function (btn) {
      if (btn.dataset.qfBound) return;
      btn.dataset.qfBound = "1";
      btn.addEventListener("click", function () {
        btns.forEach(function (b) { b.classList.toggle("is-active", b === btn); });
        if (searchInput) {
          searchInput.dispatchEvent(new Event("input"));
          return;
        }
        // Fallback for shorter pages without .page-filter-bar (e.g. فوائد-فقهية)
        var branch = btn.getAttribute("data-branch") || "all";
        h2s.forEach(function (h2, idx) {
          var nextH2 = h2s[idx + 1] || null;
          var nodes = [];
          var cur = h2.nextElementSibling;
          while (cur && cur !== nextH2) {
            nodes.push(cur);
            cur = cur.nextElementSibling;
          }
          var txt = normalizeArabic(h2.textContent + " " + nodes.map(function (n) { return n.textContent; }).join(" "));
          var hide = branch !== "all" && txt.indexOf(normalizeArabic("#" + branch)) === -1;
          h2.classList.toggle("qf-hidden-node", hide);
          nodes.forEach(function (n) { n.classList.toggle("qf-hidden-node", hide); });
        });
      });
    });
  }

  function setupAll() {
    initFloatingControls();
    setupShareButtons();
    setupLongFajrToolbar();
    setupBenefitBranchFilter();
    setupVersePageControls();
  }

  if (typeof document$ !== "undefined") {
    document$.subscribe(setupAll);
  } else {
    if (document.readyState !== "loading") setupAll();
    else document.addEventListener("DOMContentLoaded", setupAll);
  }
})();
