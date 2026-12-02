// Navigation, plus the small amount of motion the site uses: sections that
// rise into place as they are scrolled to, counters that count up, and a
// progress bar across the top. Everything here checks for reduced-motion
// first and leaves the page completely static when it is asked for.
(function () {
  "use strict";

  var still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var observable = "IntersectionObserver" in window;

  /* ----------------------------------------------------------- navigation */

  var toggle = document.querySelector(".nav-toggle");
  var links = document.getElementById("nav-links");
  if (toggle && links) {
    toggle.addEventListener("click", function () {
      var open = links.classList.toggle("open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });
    // Close the menu after following a link on small screens.
    links.addEventListener("click", function (event) {
      if (event.target.tagName === "A") {
        links.classList.remove("open");
        toggle.setAttribute("aria-expanded", "false");
      }
    });
  }

  // The top bar gains a shadow once the page has been scrolled at all.
  var topbar = document.getElementById("topbar");
  var progress = document.querySelector(".scroll-progress");
  if (topbar || progress) {
    var onScroll = function () {
      var y = window.scrollY || document.documentElement.scrollTop;
      if (topbar) topbar.classList.toggle("scrolled", y > 8);
      if (progress) {
        var height = document.documentElement.scrollHeight - window.innerHeight;
        progress.style.transform =
          "scaleX(" + (height > 0 ? Math.min(y / height, 1) : 0) + ")";
      }
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
  }

  if (still) {
    // Nothing below this point should run: reveal everything and stop.
    document.querySelectorAll("[data-reveal]").forEach(function (el) {
      el.classList.add("shown");
    });
    return;
  }

  document.documentElement.classList.add("motion");

  /* --------------------------------------------------------------- reveal */

  // Sections, cards and figures rise a little as they come into view. Items
  // inside one group go one after another rather than all at once.
  var groups = [
    ".section > h2",
    ".section > .lede",
    ".tiles > *",
    ".grid > *",
    ".gallery > *",
    ".stats > *",
    ".feature-text",
    ".feature-figure",
    ".research-text",
    ".research-figure",
    ".news-list > li",
    ".pub-list > li",
    ".section > .philosophy",
    ".section > .awards",
    ".section > .table-wrap",
    ".section > .funding"
  ];
  var targets = [];
  groups.forEach(function (selector) {
    var found = document.querySelectorAll(selector);
    found.forEach(function (el, i) {
      if (el.hasAttribute("data-reveal")) return;
      el.setAttribute("data-reveal", "");
      // Stagger within a row, but never delay by more than a moment.
      el.style.setProperty("--reveal-delay", Math.min(i % 6, 5) * 70 + "ms");
      targets.push(el);
    });
  });

  if (!observable) {
    targets.forEach(function (el) { el.classList.add("shown"); });
  } else {
    var reveal = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("shown");
        reveal.unobserve(entry.target);
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.05 });
    targets.forEach(function (el) { reveal.observe(el); });
  }

  /* ------------------------------------------------------------- counters */

  function countUp(el) {
    var target = parseInt(el.getAttribute("data-count"), 10);
    if (isNaN(target)) return;
    var started = null;
    var span = 1100;
    function frame(now) {
      if (started === null) started = now;
      var t = Math.min((now - started) / span, 1);
      // Ease out, so it slows into the final number.
      el.textContent = Math.round(target * (1 - Math.pow(1 - t, 3)));
      if (t < 1) requestAnimationFrame(frame);
      else el.textContent = target;
    }
    requestAnimationFrame(frame);
  }

  var counters = document.querySelectorAll("[data-count]");
  if (counters.length && observable) {
    var watch = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        countUp(entry.target);
        watch.unobserve(entry.target);
      });
    }, { threshold: 0.6 });
    counters.forEach(function (el) {
      el.textContent = "0";
      watch.observe(el);
    });
  }
})();
