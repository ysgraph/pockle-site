// ヘッダーのぼかし、本文の節のふわっと表示、フッターまで来たときの背景色
(function () {
  var header = document.querySelector(".site-header");

  // スクロールしたらヘッダーに半透明の背景とぼかしを入れる
  var scrolled = null;
  function updateHeader() {
    var s = window.scrollY > 4;
    if (s === scrolled) return;
    scrolled = s;
    if (header) header.classList.toggle("is-scrolled", s);
  }
  window.addEventListener("scroll", updateHeader, { passive: true });
  updateHeader();

  if (!("IntersectionObserver" in window)) return;

  // 画面の外にある節だけ隠しておき、入ってきたら出す
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!reduce) {
    var sections = document.querySelectorAll(".doc-section");
    var io = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (e) {
          if (!e.isIntersecting) return;
          e.target.classList.add("is-in");
          e.target.classList.remove("is-pending");
          io.unobserve(e.target);
        });
      },
      { rootMargin: "0px 0px -8% 0px" }
    );
    Array.prototype.forEach.call(sections, function (el) {
      if (el.getBoundingClientRect().top > window.innerHeight) {
        el.classList.add("is-pending");
        io.observe(el);
      }
    });
  }

  // フッターの下端が近づいたら、ページの背景色を紺にする（Safariがツールバーの裏をこの色で塗る）
  var end = document.querySelector(".site-footer__end");
  if (end) {
    new IntersectionObserver(
      function (entries) {
        document.documentElement.classList.toggle("is-at-footer", entries[0].isIntersecting);
      },
      { rootMargin: "0px 0px 160px 0px" }
    ).observe(end);
  }
})();
