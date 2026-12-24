/* 苏电检测 · 交互脚本
   1. 页头滚动态  2. 移动端菜单  3. 滚动进场  4. 回到顶部  5. 锚点偏移
*/
(function () {
  'use strict';

  var header = document.getElementById('siteHeader');
  var burger = document.getElementById('burger');
  var mnav = document.getElementById('mnav');
  var toTop = document.getElementById('toTop');

  /* 1. 页头滚动状态 */
  function onScroll() {
    if (!header) return;
    var y = window.scrollY || window.pageYOffset;
    header.classList.toggle('is-scrolled', y > 40);
    if (toTop) toTop.classList.toggle('is-show', y > 600);
  }
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  /* 2. 移动端菜单 */
  function closeMenu() {
    if (!mnav) return;
    mnav.classList.remove('is-open');
    burger.classList.remove('is-open');
    burger.setAttribute('aria-expanded', 'false');
    document.body.style.overflow = '';
  }
  if (burger && mnav) {
    burger.addEventListener('click', function () {
      var open = !mnav.classList.contains('is-open');
      mnav.classList.toggle('is-open', open);
      burger.classList.toggle('is-open', open);
      burger.setAttribute('aria-expanded', open ? 'true' : 'false');
      document.body.style.overflow = open ? 'hidden' : '';
    });
    mnav.querySelectorAll('a').forEach(function (a) {
      a.addEventListener('click', closeMenu);
    });
    window.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') closeMenu();
    });
  }

  /* 3. 滚动进场（?noanim 用于静态截图/降级预览） */
  var items = document.querySelectorAll('.reveal');
  var noAnim = /(\?|&)noanim/.test(location.search);
  var yParam = location.search.match(/[?&]y=(\d+)/);
  if (yParam) {
    document.documentElement.style.scrollBehavior = 'auto';
    window.scrollTo(0, parseInt(yParam[1], 10));
  }
  if (noAnim) {
    document.documentElement.classList.add('no-anim');
  }
  if (!noAnim && 'IntersectionObserver' in window && items.length) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-in');
          io.unobserve(entry.target);
        }
      });
    }, { rootMargin: '0px 0px -12% 0px', threshold: 0.08 });
    items.forEach(function (el) { io.observe(el); });
  } else if (!noAnim) {
    items.forEach(function (el) { el.classList.add('is-in'); });
  }

  /* 4. 回到顶部 */
  if (toTop) {
    toTop.addEventListener('click', function () {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    });
  }

  /* 5. 锚点滚动补偿固定页头高度 */
  document.querySelectorAll('a[href^="#"]').forEach(function (link) {
    var id = link.getAttribute('href');
    if (!id || id === '#') return;
    link.addEventListener('click', function (e) {
      var target = document.querySelector(id);
      if (!target) return;
      e.preventDefault();
      var offset = header ? header.offsetHeight : 0;
      var top = target.getBoundingClientRect().top + window.pageYOffset - offset + 1;
      window.scrollTo({ top: top, behavior: 'smooth' });
      history.replaceState(null, '', id);
    });
  });

  /* 6. 内页导航高亮（滚动到对应区块） */
  var sections = document.querySelectorAll('main section[id]');
  var navLinks = document.querySelectorAll('.nav > ul > li > a[href^="#"]');
  var homeLink = document.querySelector('.nav > ul > li > a[href="#top"]');
  if (navLinks.length) {
    navLinks.forEach(function (a) { a.classList.remove('is-active'); });
    if (homeLink && (window.scrollY || 0) < 160) homeLink.classList.add('is-active');
    window.addEventListener('scroll', function () {
      if (!homeLink || (window.scrollY || 0) > 160) return;
      navLinks.forEach(function (a) { a.classList.remove('is-active'); });
      homeLink.classList.add('is-active');
    }, { passive: true });
  }
  if (sections.length && navLinks.length && 'IntersectionObserver' in window) {
    var spy = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        var id = '#' + entry.target.id;
        navLinks.forEach(function (a) {
          a.classList.toggle('is-active', a.getAttribute('href') === id);
        });
      });
    }, { rootMargin: '-45% 0px -50% 0px' });
    sections.forEach(function (s) { spy.observe(s); });
  }

  /* 7. 证书放大查看 */
  var certCards = document.querySelectorAll('.cert-card');
  if (certCards.length) {
    var box = document.createElement('div');
    box.className = 'cert-box';
    box.setAttribute('role', 'dialog');
    box.innerHTML = '<button type="button" aria-label="关闭">×</button><img alt="">';
    document.body.appendChild(box);

    var boxImg = box.querySelector('img');
    var closeBtn = box.querySelector('button');
    var closeBox = function () {
      box.classList.remove('is-open');
      document.body.style.overflow = '';
      boxImg.removeAttribute('src');
    };

    certCards.forEach(function (card) {
      card.addEventListener('click', function (e) {
        e.preventDefault();
        var name = card.querySelector('.cert-name');
        boxImg.src = card.getAttribute('href');
        boxImg.alt = name ? name.textContent : '';
        box.classList.add('is-open');
        document.body.style.overflow = 'hidden';
      });
    });

    box.addEventListener('click', function (e) {
      if (e.target === box || e.target === closeBtn) closeBox();
    });

    window.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && box.classList.contains('is-open')) closeBox();
    });
  }
})();
/* 8) 内页正文：没有 Elementor 内容时，套上统一样式容器 */
(function () {
  var entries = document.querySelectorAll('.page-body .entry');
  if (!entries.length) return;
  Array.prototype.forEach.call(entries, function (el) {
    if (!el.querySelector('.elementor')) el.classList.add('entry--plain');
  });
})();
