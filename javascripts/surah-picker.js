/* surah-picker.js — بحث فوري وتصفية تفاعلية ذكية لسور القرآن الـ ١١٤ في الصفحة الرئيسية */
(function () {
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
      .replace(/^\s*سورة\s+/, "")
      .trim()
      .toLowerCase();
  }

  function setupSurahPicker() {
    var input = document.getElementById("surah-search-input");
    var grid = document.getElementById("home-surah-grid");
    var noResults = document.getElementById("surah-no-results");
    var filterBtns = document.querySelectorAll(".surah-filter-btn");
    if (!input || !grid) return;

    var chips = Array.prototype.slice.call(grid.querySelectorAll(".surah-chip"));

    function applyFilter() {
      var q = normalizeArabic(input.value);
      var qNum = q.replace(/^0+/, "");
      var mode = grid.getAttribute("data-mode") || "populated";
      var visibleCount = 0;

      chips.forEach(function (chip) {
        var name = normalizeArabic(chip.getAttribute("data-name") || "");
        var num = chip.getAttribute("data-num") || "";
        var padded = num.padStart(3, "0");
        var isPop = chip.getAttribute("data-populated") === "1";

        if (!q) {
          chip.classList.remove("is-search-match");
          chip.hidden = (mode === "populated" && !isPop);
          if (!chip.hidden) visibleCount++;
          return;
        }

        var matches =
          name.indexOf(q) !== -1 ||
          num === qNum ||
          padded.indexOf(q) !== -1;

        if (matches) {
          chip.classList.add("is-search-match");
          chip.hidden = false;
          visibleCount++;
        } else {
          chip.classList.remove("is-search-match");
          chip.hidden = true;
        }
      });

      if (noResults) {
        noResults.hidden = visibleCount > 0;
      }
    }

    if (!input.dataset.qfBound) {
      input.dataset.qfBound = "1";
      input.addEventListener("input", applyFilter);
      input.addEventListener("keydown", function (e) {
        if (e.key === "Enter") {
          var first = grid.querySelector(".surah-chip:not([hidden])");
          if (first) {
            e.preventDefault();
            first.click();
          }
        }
      });
    }

    filterBtns.forEach(function (btn) {
      if (btn.dataset.qfBound) return;
      btn.dataset.qfBound = "1";
      btn.addEventListener("click", function () {
        var mode = btn.getAttribute("data-filter") || "populated";
        grid.setAttribute("data-mode", mode);
        filterBtns.forEach(function (b) {
          b.classList.toggle("is-active", b === btn);
        });
        applyFilter();
      });
    });

    applyFilter();
  }

  if (typeof document$ !== "undefined") {
    document$.subscribe(setupSurahPicker);
  } else {
    if (document.readyState !== "loading") setupSurahPicker();
    else document.addEventListener("DOMContentLoaded", setupSurahPicker);
  }
})();
