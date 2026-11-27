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
 *  5. Lamps 平台接线：状态栏安全区、设置云存档、结算击毁榜、死亡页「看视频复活」
 *     （浏览器里没有平台对象时整段空转；全屏代码在 Lamps 包构建时移除，由宿主锁横屏）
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

  // 物理视口 = 浏览器窗口的真实尺寸（先留住原始读法，下面会改写 innerWidth / innerHeight）。
  // 每级都兜底且钳到 ≥1：visualViewport 在某些时刻会报 0，直接用会让游戏把画布量成 2×2（黑屏）
  const descW = Object.getOwnPropertyDescriptor(window, "innerWidth");
  const descH = Object.getOwnPropertyDescriptor(window, "innerHeight");
  const physW = () => Math.max(1, Math.round(
    (window.visualViewport && window.visualViewport.width) ||
    (descW && descW.get ? descW.get.call(window) : 0) ||
    root.clientWidth || 1));
  const physH = () => Math.max(1, Math.round(
    (window.visualViewport && window.visualViewport.height) ||
    (descH && descH.get ? descH.get.call(window) : 0) ||
    root.clientHeight || 1));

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
    const was = rotated;
    rotated = want;
    lastW = w;
    lastH = h;
    root.classList.toggle("m-rot", rotated);
    const props = ["--u-vw", "--u-vh", "--sat", "--sab", "--sal", "--sar", "--gl", "--gr"];
    if (!rotated) {
      app.style.cssText = "";
      // 只有刚从转屏状态退出才清自定义属性；平时不动 --sat（Lamps 平台会写入状态栏高度）
      if (was) {
        for (const k of props) root.style.removeProperty(k);
        if (window.LampsGame && window.LampsGame.applyStatusBarSafeTop) window.LampsGame.applyStatusBarSafeTop();
      }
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

  // [fullscreen-begin] 浏览器版：点「开始 / 继续 / 重试」时全屏锁定横屏。
  // Lamps 包由宿主锁定横屏（平台审计禁用全屏 API），构建时整段移除。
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
  // [fullscreen-end]

  window.addEventListener(
    "touchstart",
    () => {
      touchMode = true;
      root.classList.add("m-touch");
      // 手指真的碰了屏幕 = 触屏设备，无条件采信（不少手机浏览器的
      // matchMedia(pointer:coarse) 会误报 false，导致竖屏旋转回退永不启用）
      if (!touchLike) {
        touchLike = true;
        onResize();
      }
    },
    { passive: true, capture: true },
  );

  // 页面从后台切回时重测一次尺寸（微信/浏览器后台会挂起定时器，恢复后视口可能已变）
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) {
      onResize();
      setTimeout(onResize, 300);
    }
  });

  // [fullscreen-begin]
  // 安卓按返回键会先退出全屏：这时把对局暂停，避免在小窗口里继续挨打
  document.addEventListener("fullscreenchange", () => {
    if (document.fullscreenElement) return;
    if (touchMode && G.game && G.game.state === "playing") G.game.pause();
  });
  // [fullscreen-end]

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

  /* ---------- 5. Lamps 平台接线（浏览器里没有平台对象，整段空转） ----------
   * 按平台各能力 skill 接入：只调 window.LampsPlatform / window.LampsGame，
   * 发奖只认 res.ok === true，失败展示 res.message，不做自动重试。 */
  const LampsPlatform = window.LampsPlatform || null;
  const LampsGameApi = window.LampsGame || null;

  if (LampsPlatform || LampsGameApi) {
    // 状态栏：平台脚本加载时已自动写入 --sat；转屏结束后恢复平台值的逻辑在 syncViewport 里

    // —— 云存档：只镜像「设置」（本作一局约五分钟、无检查点，没有中途进度要恢复）——
    const KEY_GAME_SET = "saltline.settings.v1"; // 游戏自身的设置键（本机缓存，游戏直接读它）
    function snapshot() {
      let s = {};
      try { s = JSON.parse(store.get(KEY_GAME_SET) || "{}"); } catch { s = {}; }
      return {
        settings: {
          quality: typeof s.quality === "string" ? s.quality : undefined,
          sens: typeof s.sens === "number" ? s.sens : undefined,
          invertY: !!s.invertY,
          volume: typeof s.volume === "number" ? s.volume : undefined,
          fov: typeof s.fov === "number" ? s.fov : undefined,
        },
        fps,
      };
    }
    function saveProgress() {
      if (!LampsPlatform || !LampsPlatform.saveGameProgress) return;
      LampsPlatform.saveGameProgress(snapshot()).then((res) => {
        if (!res || res.ok !== true) console.warn("[lamps] saveGameProgress 失败:", res && res.message);
      });
    }
    // 恢复：云端设置合并回本机缓存（游戏启动时会读），再把能立即生效的项直接应用
    if (LampsPlatform.getGameProgress) {
      LampsPlatform.getGameProgress().then((res) => {
        if (!res || res.ok !== true) return; // 读取失败：继续用本机设置，不拦启动（无进度可恢复）
        const payload = res.data && res.data.record && res.data.record.gamePayload;
        if (!payload || typeof payload !== "object") return;
        let cur = {};
        try { cur = JSON.parse(store.get(KEY_GAME_SET) || "{}"); } catch { cur = {}; }
        const inc = payload.settings || {};
        if (typeof inc.quality === "string") cur.quality = inc.quality;
        if (typeof inc.sens === "number") cur.sens = inc.sens;
        if (typeof inc.invertY === "boolean") cur.invertY = inc.invertY;
        if (typeof inc.volume === "number") cur.volume = inc.volume;
        if (typeof inc.fov === "number") cur.fov = inc.fov;
        store.set(KEY_GAME_SET, JSON.stringify(cur));
        if (payload.fps === 30 || payload.fps === 60) setFps(payload.fps);
        try {
          if (G.input) {
            if (typeof cur.sens === "number") G.input.sensitivity = cur.sens;
            G.input.invertY = !!cur.invertY;
          }
          if (G.audio && G.audio.setVolume && typeof cur.volume === "number") G.audio.setVolume(cur.volume);
          if (G.player && G.player.setFov && typeof cur.fov === "number") G.player.setFov(cur.fov);
        } catch {}
      });
    }
    // 保存时机：关设置面板（确认设置）、切帧率上限
    document.addEventListener(
      "click",
      (e) => {
        const b = e.target && e.target.closest && e.target.closest('button[data-act="close-panel"], button[data-fps]');
        if (b) saveProgress();
      },
      true,
    );

    // —— 激励视频：死亡页「看视频原地复活」，每次任务限一次 ——
    let reviveUsed = false;
    if (G.events && G.events.on) G.events.on("game:state", (e) => {
      if (!e) return;
      if (e.state === "intro") reviveUsed = false;
      if (e.state === "dead") ensureReviveButton();
    });
    function ensureReviveButton() {
      if (!LampsGameApi || !LampsGameApi.showRewardedVideo) return;
      const actions = document.querySelector('.m-screen[data-s="dead"] .m-actions');
      if (!actions) return;
      let b = actions.querySelector('[data-act="ad-revive"]');
      if (!b) {
        b = document.createElement("button");
        b.className = "btn primary";
        b.dataset.act = "ad-revive";
        actions.insertBefore(b, actions.firstChild);
      }
      // 每次死亡都把按钮复位（复活成功后它停留在「正在拉起视频…」的禁用态）
      b.disabled = false;
      b.textContent = "看视频 · 原地复活";
    }
    function reviveNow() {
      const p = G.player;
      if (!p) return;
      p.alive = true;
      p.health = p.maxHealth;
      p.invulnerable = true;
      setTimeout(() => { try { p.invulnerable = false; } catch {} }, 2500);
      if (G.game.menus && G.game.menus.show) G.game.menus.show("none");
      if (G.input && G.input.setGameplay) G.input.setGameplay(true);
      if (G.hud && G.hud.show) G.hud.show(true);
      if (G.render && G.render.post) G.render.post.fade = 0;
      if (G.audio && G.audio.setPaused) G.audio.setPaused(false);
      const prev = G.game.state;
      G.game.state = "playing";
      if (G.events && G.events.emit) G.events.emit("game:state", { state: "playing", prev });
      if (G.hud && G.hud.message) G.hud.message("已复活 · 短暂无敌", 2.5);
    }
    document.addEventListener(
      "click",
      (e) => {
        const b = e.target && e.target.closest && e.target.closest('button[data-act="ad-revive"]');
        if (!b || reviveUsed || !LampsGameApi) return;
        reviveUsed = true;
        b.disabled = true;
        b.textContent = "正在拉起视频…";
        LampsGameApi.showRewardedVideo({ source: "revive" }).then((res) => {
          if (res && res.ok === true) {
            reviveNow();
            return;
          }
          reviveUsed = false;
          b.disabled = false;
          b.textContent = "看视频 · 原地复活";
          if (G.hud && G.hud.message) G.hud.message((res && res.message) || "观看视频失败，请重试", 3);
        });
      },
      true,
    );

    // —— 排行榜：任务完成时提交击毁数（整数，高分为佳），结算页显示本人最佳 ——
    let lbDone = false;
    function ensureBestRow() {
      const dl = document.querySelector('.m-screen[data-s="complete"] .m-stats');
      if (!dl || dl.querySelector('[data-f="lb-best"]')) return;
      const div = document.createElement("div");
      div.innerHTML = "<dt>击毁榜最佳</dt><dd data-f=\"lb-best\">—</dd>";
      dl.appendChild(div);
    }
    if (G.events && G.events.on) G.events.on("game:state", (e) => {
      if (!e || e.state !== "complete" || lbDone) return;
      lbDone = true;
      if (!LampsPlatform) return;
      ensureBestRow();
      const kills = (G.combat && G.combat.stats && G.combat.stats.kills) || 0;
      if (LampsPlatform.submitLeaderboardScore) {
        LampsPlatform.submitLeaderboardScore(kills | 0, undefined, {
          time: Math.round((G.game.run && G.game.run.time || 0) * 10) / 10,
        }).then((res) => {
          if (!res || res.ok !== true) console.warn("[lamps] submitLeaderboardScore 失败:", res && res.message);
        });
      }
      if (LampsPlatform.getMyLeaderboardRecord) {
        LampsPlatform.getMyLeaderboardRecord().then((res) => {
          const el = document.querySelector('[data-f="lb-best"]');
          if (!el) return;
          const r = res && res.ok === true && res.data && res.data.record;
          el.textContent = r ? "第" + r.rank + "名 · " + r.score + " 击毁" : "暂无上榜";
        });
      }
    });
  }
})();
