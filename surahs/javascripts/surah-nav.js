/* surah-nav.js — تحسين التنقل والقوائم الجانبية القابلة للطيّ والفتح:
   1. فتح جدول المحتويات تلقائياً على الجوال داخل القائمة الجانبية.
   2. النقر على السورة أو الصفحة النشطة مجدداً في الشريط الجانبي يطوي/يفتح فهرسها الفرعي (للرجوع السريع لبقية السور).
   3. زرّ إخفاء/إظهار القائمة الجانبية على الحاسوب (`qf-sidebar-hidden`) مع الحفظ في localStorage.
   4. التمرير التلقائي للسورة الحالية عند الرجوع لقائمة السور، وإغلاق قائمة الجوال عند اختيار آية.
*/
(function () {
  var SIDEBAR_KEY = "qf-sidebar-hidden";

  function setupSidebarToggleButton() {
    var headerInner = document.querySelector(".md-header__inner");
    if (!headerInner || headerInner.querySelector(".qf-sidebar-toggle")) return;

    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "qf-sidebar-toggle";
    btn.setAttribute("aria-label", "إظهار أو إخفاء القائمة الجانبية");

    function apply(hidden) {
      document.body.classList.toggle("qf-sidebar-hidden", hidden);
      btn.classList.toggle("is-hidden", hidden);
      btn.textContent = hidden ? "☰ إظهار القائمة" : "✕ طيّ القائمة";
      btn.title = hidden ? "إظهار القائمة الجانبية" : "إخفاء القائمة الجانبية";
      btn.setAttribute("aria-pressed", hidden ? "true" : "false");
    }

    btn.addEventListener("click", function () {
      var hidden = !document.body.classList.contains("qf-sidebar-hidden");
      try { localStorage.setItem(SIDEBAR_KEY, hidden ? "1" : "0"); } catch (e) {}
      apply(hidden);
    });

    var searchBox = headerInner.querySelector(".md-search");
    if (searchBox) headerInner.insertBefore(btn, searchBox);
    else headerInner.appendChild(btn);

    var saved = "0";
    try { saved = localStorage.getItem(SIDEBAR_KEY) || "0"; } catch (e) {}
    apply(saved === "1");
  }

  function setupActiveTocToggle() {
    var activeLinks = document.querySelectorAll(
      ".md-sidebar--primary .md-nav__item--active > a.md-nav__link--active"
    );
    activeLinks.forEach(function (link) {
      var parentItem = link.parentElement;
      if (!parentItem || !parentItem.querySelector(".md-nav--secondary")) return;
      parentItem.classList.add("qf-has-collapsible-toc");
      if (link.dataset.qfTocBound) return;
      link.dataset.qfTocBound = "1";
      link.addEventListener("click", function (e) {
        if (window.innerWidth < 1220) return;
        e.preventDefault();
        parentItem.classList.toggle("qf-toc-collapsed");
      });
    });
  }

  function setupSurahNav() {
    setupSidebarToggleButton();
    setupActiveTocToggle();

    var drawer = document.getElementById("__drawer");
    var toc = document.getElementById("__toc");
    var isMobile = function () {
      return window.innerWidth < 1220;
    };

    if (!toc) return;

    var tocNav = document.querySelector(".md-nav--secondary");
    var hasTocItems = tocNav && tocNav.querySelectorAll(".md-nav__link").length > 0;
    if (!hasTocItems) return;

    function autoExpandToc() {
      if (isMobile()) {
        toc.checked = true;
      }
    }

    autoExpandToc();

    if (drawer && !drawer.dataset.qfBound) {
      drawer.dataset.qfBound = "1";
      drawer.addEventListener("change", function () {
        if (drawer.checked) {
          autoExpandToc();
        }
      });
    }

    var tocTitleLabel = document.querySelector('label.md-nav__title[for="__toc"]');
    if (tocTitleLabel && !tocTitleLabel.dataset.qfBound) {
      tocTitleLabel.dataset.qfBound = "1";
      tocTitleLabel.addEventListener("click", function () {
        setTimeout(function () {
          var activeSurah = document.querySelector(".md-sidebar--primary .md-nav__item--active");
          if (activeSurah) {
            activeSurah.scrollIntoView({ block: "center", behavior: "smooth" });
          }
        }, 150);
      });
    }

    var tocLinks = tocNav.querySelectorAll("a.md-nav__link");
    tocLinks.forEach(function (link) {
      if (link.dataset.qfBound) return;
      link.dataset.qfBound = "1";
      link.addEventListener("click", function () {
        if (drawer && isMobile()) {
          drawer.checked = false;
        }
      });
    });
  }

  if (typeof document$ !== "undefined") {
    document$.subscribe(setupSurahNav);
  } else {
    if (document.readyState !== "loading") {
      setupSurahNav();
    } else {
      document.addEventListener("DOMContentLoaded", setupSurahNav);
    }
  }
})();
