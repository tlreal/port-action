// 本机自动化测试辅助:在 ZCode 内置浏览器里开游戏、注入「合成触摸」工具。
// 只给测试用;不属于游戏产物。
// 用法(在浏览器调用里):读入本文件文本,去掉 export,用 new Function("agent", src) 执行得到 H。
//
// 内置浏览器会不定期回收标签页:每次都按「地址 + 视口尺寸」核对现有标签页,没有就新开。
// 换视口尺寸会让页面重载,所以尺寸不同一律新开。
const BASE = "http://127.0.0.1:8101";

async function openGame(browser, url, { width = 844, height = 390 } = {}) {
  const tabs = await browser.tabs.list();
  const path = url.split("?")[0];
  const match = tabs.find((t) => (t.url || "").startsWith(path) && t.viewport.width === width && t.viewport.height === height);
  if (match) {
    const tab = await browser.tabs.get(match.id);
    if ((await tab.url()) === url) return { tab, reused: true, tabs };
    await tab.goto(url);
    await tab.playwright.waitForLoadState({ state: "domcontentloaded" });
    return { tab, reused: true, tabs };
  }
  for (const t of tabs) {
    if (!(t.url || "").startsWith(BASE)) continue;
    try { await (await browser.tabs.get(t.id)).close(); } catch {}
  }
  const tab = await browser.tabs.new();
  await tab.setViewportSize({ width, height });
  await tab.goto(url);
  await tab.playwright.waitForLoadState({ state: "domcontentloaded" });
  return { tab, reused: false, tabs };
}

async function waitReady(tab, tries = 80) {
  for (let i = 0; i < tries; i++) {
    const r = await tab.playwright.evaluate(() => !!(window.__ready || window.__fatal));
    if (r) break;
    await tab.playwright.waitForTimeout(300);
  }
  return tab.playwright.evaluate(() => ({ ready: window.__ready, fatal: window.__fatal, errors: (window.__errors || []).slice(0, 5) }));
}

const TOUCH_HELPER = `(() => {
  const mk = (id, el, x, y) => new Touch({ identifier: id, target: el, clientX: x, clientY: y, pageX: x, pageY: y, screenX: x, screenY: y, radiusX: 8, radiusY: 8, force: 1 });
  const fire = (type, el, list) => el.dispatchEvent(new TouchEvent(type, { touches: list, targetTouches: list, changedTouches: list, bubbles: true, cancelable: true }));
  const canvas = document.getElementById("view");
  window.__t = {
    canvas,
    down(id, el, x, y) { fire("touchstart", el, [mk(id, el, x, y)]); },
    move(id, el, x, y) { fire("touchmove", el, [mk(id, el, x, y)]); },
    up(id, el, x, y) { fire("touchend", el, [mk(id, el, x, y)]); },
    center(sel) { const e = document.querySelector(sel); const r = e.getBoundingClientRect(); return [e, Math.round(r.left + r.width / 2), Math.round(r.top + r.height / 2)]; },
    tap(sel) { const [e, x, y] = this.center(sel); this.down(99, e, x, y); this.up(99, e, x, y); if (e.click) e.click(); return e.className; },
  };
  window.__snap = () => { const G = window.__G, p = G.player; return { state: G.game.state, pos: [p.pos.x, p.pos.y, p.pos.z].map(v => +v.toFixed(2)), yaw: +p.yaw.toFixed(4), pitch: +p.pitch.toFixed(4), crouching: p.crouching, onGround: p.onGround, sprinting: p.sprinting, move: [+G.input.move.x.toFixed(2), +G.input.move.y.toFixed(2)], fire: G.input.fire, crouch: G.input.crouch, sprint: G.input.sprint, ammo: G.weapon && G.weapon.ammo, hp: p.health, frames: window.__frames, hidden: document.hidden, errors: (window.__errors || []).length }; };
  return true;
})()`;

async function installTouch(tab) {
  await tab.playwright.evaluate(TOUCH_HELPER);
}

async function waitState(tab, state, tries = 20) {
  let s = null;
  for (let i = 0; i < tries; i++) {
    s = await tab.playwright.evaluate(() => window.__G.game && window.__G.game.state);
    if (s === state) break;
    await tab.playwright.waitForTimeout(400);
  }
  return s;
}

// 触摸方式点「开始行动」并等到对局开始
async function touchDeploy(tab) {
  const hit = await tab.playwright.evaluate(() => window.__t.tap('.m-screen[data-s="title"] .btn.primary'));
  const state = await waitState(tab, "playing", 24);
  return { hit, state };
}
