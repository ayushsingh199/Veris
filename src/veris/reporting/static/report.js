// Veris evaluation report — minimal vanilla JS, no external dependencies.
(function () {
  "use strict";

  var STORAGE_KEY = "veris-report-theme";
  var root = document.documentElement;
  var toggle = document.querySelector("[data-theme-toggle]");

  function applyTheme(theme) {
    if (theme === "dark" || theme === "light") {
      root.setAttribute("data-theme", theme);
    } else {
      root.removeAttribute("data-theme");
    }
    if (toggle) {
      var isDark =
        theme === "dark" ||
        (!theme && window.matchMedia("(prefers-color-scheme: dark)").matches);
      toggle.textContent = isDark ? "Light mode" : "Dark mode";
    }
  }

  function currentTheme() {
    try {
      return window.localStorage.getItem(STORAGE_KEY) || "";
    } catch (err) {
      return "";
    }
  }

  applyTheme(currentTheme());

  if (toggle) {
    toggle.addEventListener("click", function () {
      var isDark = root.getAttribute("data-theme") === "dark";
      var next = isDark ? "light" : "dark";
      try {
        window.localStorage.setItem(STORAGE_KEY, next);
      } catch (err) {
        // localStorage unavailable (e.g. file:// in some browsers); theme just won't persist.
      }
      applyTheme(next);
    });
  }

  // Highlight the sticky-nav link for the section currently in view.
  var navLinks = Array.prototype.slice.call(document.querySelectorAll(".report-nav a[href^='#']"));
  var sections = navLinks
    .map(function (link) {
      return document.getElementById(link.getAttribute("href").slice(1));
    })
    .filter(Boolean);

  if (sections.length && "IntersectionObserver" in window) {
    var observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          var link = document.querySelector('.report-nav a[href="#' + entry.target.id + '"]');
          if (!link) {
            return;
          }
          if (entry.isIntersecting) {
            navLinks.forEach(function (l) {
              l.style.background = "";
              l.style.color = "";
            });
            link.style.background = "var(--neutral-bg)";
            link.style.color = "var(--text)";
          }
        });
      },
      { rootMargin: "-10% 0px -70% 0px" }
    );
    sections.forEach(function (section) {
      observer.observe(section);
    });
  }
})();
