// 目次：いま読んでいる節を濃くする
(function () {
  var links = Array.prototype.slice.call(document.querySelectorAll(".toc__link"));
  if (!links.length) return;
  var sections = links.map(function (a) {
    return document.getElementById(a.getAttribute("href").slice(1));
  });
  var current = -1;
  var ticking = false;

  function update() {
    ticking = false;
    var line = window.innerHeight * 0.3;
    var idx = 0;
    for (var i = 0; i < sections.length; i++) {
      if (sections[i] && sections[i].getBoundingClientRect().top <= line) idx = i;
    }
    var doc = document.documentElement;
    if (window.innerHeight + window.scrollY >= doc.scrollHeight - 2) idx = sections.length - 1;
    if (idx === current) return;
    if (current >= 0) {
      links[current].classList.remove("is-current");
      links[current].removeAttribute("aria-current");
    }
    links[idx].classList.add("is-current");
    links[idx].setAttribute("aria-current", "location");
    current = idx;
  }

  function onScroll() {
    if (!ticking) {
      ticking = true;
      window.requestAnimationFrame(update);
    }
  }

  window.addEventListener("scroll", onScroll, { passive: true });
  window.addEventListener("resize", onScroll);
  update();
})();
