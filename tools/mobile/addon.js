/* ===========================================================================
 * 手机适配层 —— 接在游戏脚本之后运行，只通过 window.__G 和 DOM 与游戏衔接。
 *
 *  1. 强制横屏：点「开始行动 / 继续 / 重试」时请求全屏并锁定横屏（安卓 Chrome 可用）；
 *     锁不了、手机又处在竖屏时，把整个游戏转 90° 显示，玩家把手机横过来就能玩。
 *     触摸坐标的换算入口是 window.__pt / window.__pd（build_mobile.py 把它们接进了游戏的触屏代码）。
 *  2. 帧率上限（60 / 30），并让游戏自带的「自适应分辨率」按所选帧率判断快慢
 *  3. 设置面板加一行「帧率上限」
 *  4. 浏览器手势：双指缩放、长按菜单、回弹滚动
 *
 * 「蹲下」按键本身（键位、开关逻辑）在 build_mobile.py 里直接补进了游戏的触屏代码。
 * =========================================================================== */
(() => {
  "use strict";
  const G = window.__G;
  if (!G) return;

  const KEY_FPS = "port.fps";
  const store = {
    get(k) { try { return localStorage.getItem(k); } catch { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch {} },
  };
  const root = document.documentElement;
  const app = document.getElementById("app");

  /* ---------- 1. 接管动画帧：帧率上限 ---------- */
  const raf = window.requestAnimationFrame.bind(window);
  const caf = window.cancelAnimationFrame.bind(window);
  const live = new Map(); // 首次拿到的帧 id -> {dead}；用于取消还没跑起来的回调
  let minFrame = 0; // 0 表示不限
  let last = 0;
  let fps = 60;

  window.requestAnimationFrame = (cb) => {
    const entry = { dead: false };
    const step = (t) => {
      if (entry.dead) return;
      if (minFrame && t - last < minFrame - 2) {
        raf(step); // 这一帧不跑，但链条要保住
        return;
      }
      live.delete(id);
      last = t;
      cb(t);
    };
    const id = raf(step);
    live.set(id, entry);
    return id;
  };
  window.cancelAnimationFrame = (id) => {
    const entry = live.get(id);
    if (entry) entry.dead = true;
    caf(id);
  };

  function setFps(n) {
    fps = n === 30 ? 30 : 60;
    minFrame = fps === 30 ? 1000 / 30 : 0;
    window.__frameBudget = fps === 30 ? 2 : 1; // 游戏内自适应分辨率按 60 帧为基准，乘上这个系数
  }
  setFps(store.get(KEY_FPS) === "30" ? 30 : 60);

  /* ---------- 2. 强制横屏 ---------- */
  const isTouchLike = () => {
    try {
      return matchMedia("(pointer: coarse)").matches || matchMedia("(hover: none)").matches;
    } catch {
      return false;
    }
  };
  let touchLike = isTouchLike(); // 手机 / 平板：主输入是触摸
  let touchMode = false; // 已经收到过触摸事件
  if (touchLike) root.classList.add("m-touch");

  // 物理视口 = 浏览器窗口的真实尺寸（先留住原始读法，下面会改写 innerWidth / innerHeight）
  const descW = Object.getOwnPropertyDescriptor(window, "innerWidth");
  const descH = Object.getOwnPropertyDescriptor(window, "innerHeight");
  const physW = () => (window.visualViewport ? Math.round(window.visualViewport.width) : descW && descW.get ? descW.get.call(window) : root.clientWidth) || 1;
  const physH = () => (window.visualViewport ? Math.round(window.visualViewport.height) : descH && descH.get ? descH.get.call(window) : root.clientHeight) || 1;

  let rotated = false; // 是否正把游戏转了 90°
  let lastW = 0;
  let lastH = 0;

  // 游戏代码靠 innerWidth / innerHeight 判断布局：转屏时给它「横屏的」尺寸
  try {
    Object.defineProperty(window, "innerWidth", { configurable: true, get: () => (rotated ? physH() : physW()) });
    Object.defineProperty(window, "innerHeight", { configurable: true, get: () => (rotated ? physW() : physH()) });
  } catch {}

  // 触摸坐标换算。转屏后画面顺时针转了 90°：物理 (x, y) → 逻辑 (y, 宽 - x)；位移同理
  window.__pt = (x, y) => (rotated ? [y, lastW - x] : [x, y]);
  window.__pd = (dx, dy) => (rotated ? [dy, -dx] : [dx, dy]);

  function syncViewport() {
    const w = physW();
    const h = physH();
    const want = touchLike && h > w; // 触屏设备且手机竖着 → 转成横屏
    if (want === rotated && w === lastW && h === lastH) return false;
    rotated = want;
    lastW = w;
    lastH = h;
    root.classList.toggle("m-rot", rotated);
    const props = ["--u-vw", "--u-vh", "--sat", "--sab", "--sal", "--sar", "--gl", "--gr"];
    if (!rotated) {
      app.style.cssText = "";
      for (const k of props) root.style.removeProperty(k);
      return true;
    }
    app.style.cssText = `left:0;top:0;right:auto;bottom:auto;width:${h}px;height:${w}px;transform:translateX(${w}px) rotate(90deg)`;
    // 样式里的 vw / vh 换成长屏尺寸下的值
    root.style.setProperty("--u-vw", h / 100 + "px");
    root.style.setProperty("--u-vh", w / 100 + "px");
    // 刘海和 Home 条也跟着转了：物理的上/右/下/左 对应 逻辑的 左/上/右/下
    root.style.setProperty("--sat", "env(safe-area-inset-right, 0px)");
    root.style.setProperty("--sab", "env(safe-area-inset-left, 0px)");
    root.style.setProperty("--sal", "env(safe-area-inset-top, 0px)");
    root.style.setProperty("--sar", "env(safe-area-inset-bottom, 0px)");
    root.style.setProperty("--gl", "max(16px, env(safe-area-inset-top, 0px))");
    root.style.setProperty("--gr", "max(16px, env(safe-area-inset-bottom, 0px))");
    return true;
  }

  // 必须排在游戏的 resize 监听之前，游戏重新量尺寸时拿到的才是新尺寸。
  // 只有处在(或刚离开)转屏状态时才补发一次 resize，桌面窗口拖动不受影响
  function onResize() {
    const was = rotated;
    const changed = syncViewport();
    if (changed && (rotated || was)) window.dispatchEvent(new Event("resize"));
  }
  syncViewport();

  // 时序竞争：游戏可能在适配层转屏之前就已经按竖屏尺寸建好了渲染器（启动路径不产生
  // resize 事件）。等渲染器一出现就让它按转屏后的尺寸重新量一次。
  const bootPoll = setInterval(() => {
    if (G.render && G.render.resize) {
      clearInterval(bootPoll);
      G.render.resize();
    }
  }, 120);
  setTimeout(() => clearInterval(bootPoll), 60000); // 兜底：两分钟还没起来就别轮询了
  window.addEventListener("resize", () => {
    onResize();
    // iOS 转屏后视口尺寸会晚一点才稳定，再查两次
    setTimeout(onResize, 150);
    setTimeout(onResize, 450);
  });
  window.addEventListener("orientationchange", () => setTimeout(onResize, 60));
  if (window.visualViewport) window.visualViewport.addEventListener("resize", onResize);

  // 必须在用户点按的同一个事件里调用，浏览器才允许全屏
  function tryImmersive() {
    const req = root.requestFullscreen || root.webkitRequestFullscreen;
    const lock = () => {
      try {
        const p = screen.orientation && screen.orientation.lock && screen.orientation.lock("landscape");
        p && p.catch && p.catch(() => {});
      } catch {}
    };
    if (!req) return;
    try {
      const p = req.call(root, { navigationUI: "hide" });
      if (p && p.then) p.then(lock, () => {});
      else document.addEventListener("webkitfullscreenchange", lock, { once: true });
    } catch {}
  }

  const START_ACTS = /^(deploy|resume|retry|restart|redeploy)$/;
  document.addEventListener(
    "click",
    (e) => {
      const btn = e.target && e.target.closest && e.target.closest("button[data-act]");
      if (btn && touchMode && START_ACTS.test(btn.dataset.act)) tryImmersive();
    },
    true,
  );

  window.addEventListener(
    "touchstart",
    () => {
      touchMode = true;
      root.classList.add("m-touch");
      if (!touchLike && isTouchLike()) {
        touchLike = true;
        onResize();
      }
    },
    { passive: true, capture: true },
  );

  // 安卓按返回键会先退出全屏：这时把对局暂停，避免在小窗口里继续挨打
  document.addEventListener("fullscreenchange", () => {
    if (document.fullscreenElement) return;
    if (touchMode && G.game && G.game.state === "playing") G.game.pause();
  });

  /* ---------- 3. 设置面板：帧率上限 ---------- */
  function whenSettingsPane(cb) {
    const find = () => document.querySelector('[data-pane="settings"]');
    const pane = find();
    if (pane) {
      cb(pane);
      return;
    }
    const mo = new MutationObserver(() => {
      const p = find();
      if (p) {
        mo.disconnect();
        cb(p);
      }
    });
    mo.observe(document.getElementById("ui"), { childList: true, subtree: true });
  }

  function paintFps(row) {
    for (const b of row.querySelectorAll("button[data-fps]")) {
      b.setAttribute("aria-pressed", String(+b.dataset.fps === fps));
    }
  }

  whenSettingsPane((pane) => {
    const row = document.createElement("div");
    row.className = "row m-fps";
    row.innerHTML =
      '<label id="l-fps">帧率上限</label><div class="seg" role="group" aria-labelledby="l-fps">' +
      '<button type="button" data-fps="60" aria-pressed="false">60</button>' +
      '<button type="button" data-fps="30" aria-pressed="false">30</button></div>';
    paintFps(row);
    row.addEventListener("click", (e) => {
      const b = e.target && e.target.closest("button[data-fps]");
      if (!b) return;
      setFps(+b.dataset.fps);
      paintFps(row);
      store.set(KEY_FPS, String(fps));
    });
    const qualityRow = pane.querySelector(".row");
    pane.insertBefore(row, qualityRow ? qualityRow.nextSibling : null);
  });

  /* ---------- 4. 浏览器手势 ---------- */
  // 双指缩放（设置面板里的滑块、菜单按钮都不需要缩放）
  document.addEventListener("touchmove", (e) => {
    if (e.touches.length > 1 && e.cancelable) e.preventDefault();
  }, { passive: false });
  // iOS Safari 的捏合手势
  document.addEventListener("gesturestart", (e) => e.preventDefault());
  // 长按弹出的系统菜单
  document.addEventListener("contextmenu", (e) => {
    if (touchMode) e.preventDefault();
  });
})();
