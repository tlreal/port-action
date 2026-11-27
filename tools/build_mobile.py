# -*- coding: utf-8 -*-
"""由原版《几猫国产3A大作_V1.html》生成手机版（强制横屏、去掉全部「几猫」、首页只留三个按钮）。

原则
  - 原文件只读、不修改；手机版每次都从原文件重新生成，可以反复执行。
  - 对游戏本身的压缩代码只做「定点替换」。每个锚点必须恰好命中预期次数，
    否则直接报错退出，不生成半成品。
  - 新功能写成一段可读的附加脚本 / 样式（见 mobile/addon.js、mobile/addon.css），
    接在原脚本之后，通过 window.__G 与游戏衔接。
  - 生成后强制检查：成品里不能再出现任何「几猫」和宣传语。

用法
  python -I build_mobile.py <原版html> <输出html> [--lamps] [--test]

  --lamps  生成 Lamps 平台包：注入平台桥接脚本（lamps/ 目录，需已就位）、
           整段移除全屏代码（平台审计禁用全屏 API，横屏由宿主锁定）、
           输出旁放置 lamps-devtool.html 本地调试页。
  --test   额外注入测试垫片（定时器驱动动画帧、把设备报成触屏、拿掉全屏接口、采集控制台日志），
           只给本机自动化测试用，正式版本不要带。
"""
import argparse
import os
import re
import shutil
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # -I 模式下不读 PYTHONIOENCODING,自己设

HERE = os.path.dirname(os.path.abspath(__file__))
GAME_TITLE = "港区行动"  # 浏览器标签 / 添加到主屏幕时显示的名字，只是一个占位名，随时可改

# (说明, 原文, 替换, 期望命中次数)
PATCHES = [
    # ================= 去掉「几猫」:界面文字 =================
    ("去几猫: 简报标题", "<h2 class=\"m-h\">几猫港区已解除封锁</h2>", "<h2 class=\"m-h\">港区已解除封锁</h2>", 1),
    ("去几猫: 过场地点卡", "<b>几猫港区 · 四号泊位 · 05:42</b>", "<b>港区 · 四号泊位 · 05:42</b>", 1),
    ("去几猫: 过场地点卡副标题", "<span>几猫突击小队 · 单兵行动，无人支援</span>", "<span>突击小队 · 单兵行动，无人支援</span>", 1),
    ("去几猫: 指挥中心开场台词", 'intro:"几猫队员，这里是指挥中心。', 'intro:"队员，这里是指挥中心。', 1),
    ("去几猫: 指挥中心收尾台词", 'done:"几猫队员已登船，', 'done:"队员已登船，', 1),
    ("去几猫: 启动失败提示", 'e.textContent="几猫启动失败："+i}', 'e.textContent="启动失败："+i}', 1),
    ("去几猫: 启动进度文案", '"正在检查几猫制式步枪"', '"正在检查制式步枪"', 1),
    ("去几猫: 性能测试标题", "几猫性能测试", "性能测试", 1),
    # ================= 去掉「几猫」:场景贴图上的字 =================
    ("去几猫: 集装箱船公司 1", '"几猫北航","北极 · 大西洋 · 支线运输"', '"北方","北极 · 大西洋 · 支线运输"', 1),
    ("去几猫: 集装箱船公司 2", '"几猫远洋","集装箱运输"', '"远洋","集装箱运输"', 1),
    ("去几猫: 集装箱船公司 3", '"几猫太平洋","远洋 · 冷链 · 散货"', '"太平洋","远洋 · 冷链 · 散货"', 1),
    ("去几猫: 集装箱船公司 4", '"几猫联运","多式联运"', '"联运","多式联运"', 1),
    ("去几猫: 集装箱门喷字", '"几猫港区  B4-0271"', '"港区  B4-0271"', 1),
    ("去几猫: 冷藏箱贴纸", '"几猫船用制冷"', '"船用制冷"', 1),
    ("去几猫: 木箱编号", 'code:"几猫04"+t.seed%2', 'code:"B4-04"+t.seed%2', 1),
    ("去几猫: 线缆盘喷字", '"NYY-J 4x95 mm2  500 m":"几猫港区"', '"NYY-J 4x95 mm2  500 m":"港区"', 1),
    ("去几猫: 设备铭牌", 't.label("几猫",{color:"black",font:"sans"', 't.label("港务",{color:"black",font:"sans"', 1),
    ("去几猫: 吊机编号喷字", 'i.mats.label("几猫04号",{color:"white"', 'i.mats.label("04号",{color:"white"', 1),
    ("去几猫: 撤离艇船名喷字", 'i.mats.label("几猫撤离艇",{color:"white"', 'i.mats.label("撤离艇",{color:"white"', 1),
    ("去几猫: 关卡信息", 'shipName:"几猫撤离艇",craneId:"几猫04号"', 'shipName:"撤离艇",craneId:"04号"', 1),
    ("去几猫: 撤离艇模型名", 'name:"几猫撤离艇"}}function xb(', 'name:"撤离艇"}}function xb(', 1),
    ("去几猫: 武器名", 'name:"几猫九式突击步枪"', 'name:"九式突击步枪"', 1),
    ("去几猫: 枪身刻字", 't("maker","几猫兵工厂 · 港区装备"', 't("maker","港区兵工厂 · 制式装备"', 1),
    # ================= 首页 / 面板 =================
    ("首页: 删掉「项目介绍」标签页按钮", '<button class="tab" role="tab" data-tab="about" aria-selected="false">项目介绍</button>', "", 1),
    ("操作说明: 键鼠部分标记为仅非触屏设备显示(标题)", "<h3>键盘 · 鼠标</h3>", '<h3 class="m-kb">键盘 · 鼠标</h3>', 1),
    ("操作说明: 键鼠部分标记为仅非触屏设备显示(说明)", '<p class="panel-note">若浏览器无法捕获鼠标', '<p class="panel-note m-kb">若浏览器无法捕获鼠标', 1),
    ("操作说明: 键鼠按键列表同样仅非触屏设备显示", 'var $C=`\n  <dl class="keys">', 'var $C=`\n  <dl class="keys m-kb">', 1),
    ("设置: 灵敏度改叫视角灵敏度(触屏上管的是手指拖动)", '<label for="s-sens">鼠标灵敏度</label>', '<label for="s-sens">视角灵敏度</label>', 1),
    # ================= 画质: 在「低」下面加一档「手机」，手机自动选用 =================
    ("画质档: 新增 mobile 预设",
     'low:{name:"low",scale:.7,msaa:0,shadow:2048,tex:512,volSteps:12,ao:!1,planar:0,bloom:!0,motionBlur:!1,rain:.5},',
     'low:{name:"low",scale:.7,msaa:0,shadow:2048,tex:512,volSteps:12,ao:!1,planar:0,bloom:!0,motionBlur:!1,rain:.5},'
     'mobile:{name:"mobile",scale:.7,msaa:0,shadow:1024,tex:512,volSteps:8,ao:!1,planar:0,bloom:!0,motionBlur:!1,rain:.4},',
     1),
    ("画质档: 手机(iPad 的桌面 UA 也算)自动选 mobile",
     'if(/Android|iPhone|iPad|Mobile/i.test(navigator.userAgent)||navigator.maxTouchPoints>1&&Math.min(screen.width,screen.height)<900)return{...Pr.low};',
     'if(/Android|iPhone|iPad|Mobile/i.test(navigator.userAgent)||navigator.maxTouchPoints>1&&(/Macintosh/.test(navigator.userAgent)||Math.min(screen.width,screen.height)<900))return{...Pr.mobile};',
     1),
    ("画质档: 各档的后处理像素预算加上 mobile",
     '{low:1e6,medium:15e5,high:23e5,ultra:37e5}',
     '{mobile:7e5,low:1e6,medium:15e5,high:23e5,ultra:37e5}',
     1),
    ("画质档: 自适应降画质的链条延长到 mobile",
     'ultra:"high",high:"medium",medium:"low"}[i.quality.name]',
     'ultra:"high",high:"medium",medium:"low",low:"mobile"}[i.quality.name]',
     1),
    ("画质档: 设置面板的可选项加上 mobile",
     '"low","medium","high","ultra"]',
     '"mobile","low","medium","high","ultra"]',
     1),
    ("画质档: 设置面板的名称加上「手机」",
     '{low:"低",medium:"中",high:"高",ultra:"极高"}',
     '{low:"低",medium:"中",high:"高",ultra:"极高",mobile:"手机"}',
     2),
    ("画质档: 自动画质的提示语",
     '），运行不流畅时可降低画质。`',
     '），卡顿时可调低画质或把帧率上限设为 30。`',
     1),
    # ================= 自适应分辨率: 判定快慢的阈值乘上帧率预算(60 / 所选帧率上限) =================
    ("自适应分辨率: 支持 30 帧上限",
     'let X=S.scale;if(F>21.5&&X>.6?(X=F>45?.6:Math.max(.6,X-(F>30?.2:.1)),S.upDelay=Math.min(60,S.upDelay*2),S.upWait=S.upDelay)'
     ':F<17.4&&X<1&&S.upWait<=0?(X=Math.min(1,X+.1),S.upWait=2):F<17.4&&X>=1&&(S.upDelay=4),X=Math.round(X*10)/10,X<=.6&&F>26){',
     'let X=S.scale,__fb=globalThis.__frameBudget||1;'
     'if(F>21.5*__fb&&X>.6?(X=F>45*__fb? .6:Math.max(.6,X-(F>30*__fb? .2:.1)),S.upDelay=Math.min(60,S.upDelay*2),S.upWait=S.upDelay)'
     ':F<17.4*__fb&&X<1&&S.upWait<=0?(X=Math.min(1,X+.1),S.upWait=2):F<17.4*__fb&&X>=1&&(S.upDelay=4),X=Math.round(X*10)/10,X<=.6&&F>26*__fb){',
     1),
    # ================= 触屏: 补一个「蹲下」切换键(键鼠和手柄本来就有蹲伏, 只有触屏没有) =================
    ("蹲下键: 按钮节点",
     '<button class="t-btn t-pause" data-a="pause" aria-label="暂停">',
     '<button class="t-btn t-crouch" data-a="crouch" aria-label="蹲下"><span>蹲下</span></button>'
     '<button class="t-btn t-pause" data-a="pause" aria-label="暂停">',
     1),
    ("蹲下键: 登记到按键表",
     'interact:V(".t-interact"),pause:V(".t-pause")}}',
     'interact:V(".t-interact"),crouch:V(".t-crouch"),pause:V(".t-pause")}}',
     1),
    ("蹲下键: 开关变量",
     'D=-1,C=0,G=0,j=!1;function N(){',
     'D=-1,C=0,G=0,j=!1,ct=!1;function N(){',
     1),
    ("蹲下键: 按一下切换蹲 / 站",
     'if(L==="ads"){j=!j,Z.classList.toggle("active",j);return}',
     'if(L==="ads"){j=!j,Z.classList.toggle("active",j);return}'
     'if(L==="crouch"){ct=!ct,Z.classList.toggle("active",ct);return}',
     1),
    ("蹲下键: 抬手不取消(它是开关, 不是按住)",
     'oe.stopPropagation(),L!=="ads"){',
     'oe.stopPropagation(),L!=="ads"&&L!=="crouch"){',
     1),
    ("蹲下键: 接到玩家的蹲伏状态",
     'f.crouch=r&&n.has("crouch")}',
     'f.crouch=r&&(n.has("crouch")||ct)}',
     1),
    ("蹲下键: 结束对局 / 暂停时复位",
     'u=0,j=!1,M&&(M.btn.ads.classList.remove("active"),ie(),q=-1,D=-1)}',
     'u=0,j=!1,ct=!1,M&&(M.btn.ads.classList.remove("active"),M.btn.crouch.classList.remove("active"),ie(),q=-1,D=-1)}',
     1),
    ("蹲下键: 操作说明补一行",
     '<div><dt>冲刺</dt><dd>将摇杆推到最前方</dd></div>',
     '<div><dt>冲刺</dt><dd>将摇杆推到最前方</dd></div>\n    <div><dt>蹲伏</dt><dd>点一下“蹲下”切换蹲 / 站</dd></div>',
     1),
    # ================= 强制横屏: 画面被转 90° 时, 触摸坐标要换算 =================
    # __PT / __PD 由适配层提供(window.__pt / __pd); 没有适配层时原样返回
    ("强制横屏: 坐标换算入口",
     "function v_(i){",
     "let __PT=(x,y)=>(globalThis.__pt||((a,b)=>[a,b]))(x,y),__PD=(x,y)=>(globalThis.__pd||((a,b)=>[a,b]))(x,y);"
     "function v_(i){",
     1),
    ("强制横屏: 左半屏判定摇杆(起点保持物理坐标, 位移计算要用)",
     "V.clientX<innerWidth*.45&&w<0?(w=V.identifier,S=V.clientX,z=V.clientY,",
     "__PT(V.clientX,V.clientY)[0]<innerWidth*.45&&w<0?(w=V.identifier,S=V.clientX,z=V.clientY,",
     1),
    ("强制横屏: 摇杆 UI 用换算坐标显示",
     "M.stick.style.transform=`translate3d(${S}px,${z}px,0)`",
     "M.stick.style.transform=`translate3d(${__PT(S,z)[0]}px,${__PT(S,z)[1]}px,0)`",
     1),
    ("强制横屏: 摇杆位移",
     "let Y=V.clientX-S,L=V.clientY-z,Z=Math.hypot(Y,L);",
     "let _d=__PD(V.clientX-S,V.clientY-z),Y=_d[0],L=_d[1],Z=Math.hypot(Y,L);",
     1),
    ("强制横屏: 转视角位移",
     "function Q(P,V){f.look.dx+=P*d_*f.sensitivity,f.look.dy+=V*d_*f.sensitivity*(f.invertY?-1:1)}",
     "function Q(P,V){let L=__PD(P,V);f.look.dx+=L[0]*d_*f.sensitivity,f.look.dy+=L[1]*d_*f.sensitivity*(f.invertY?-1:1)}",
     1),
]

# (说明, 起始标记, 结束标记(保留在成品里则为 True), 新内容)
BETWEEN = [
    ("首页: 只留三个按钮",
     '<section class="m-screen m-title" data-s="title"',
     "</section>",
     '<section class="m-screen m-title" data-s="title" aria-label="主菜单">\n'
     "      <div class=\"m-actions\">\n"
     "        <button class=\"btn primary\" data-act=\"deploy\">开始行动</button>\n"
     "        <button class=\"btn\" data-act=\"settings\">设置</button>\n"
     "        <button class=\"btn\" data-act=\"controls\">操作说明</button>\n"
     "      </div>\n"
     "    </section>"),
    ("删掉「项目介绍」内容",
     '<div class="panel-b about-copy" data-pane="about" hidden>',
     '<div class="panel-b" data-pane="settings">',
     '<div class="panel-b" data-pane="settings">'),
    ("操作说明: 删掉手柄说明",
     "<h3>手柄</h3>",
     "Start 暂停。</p>",
     ""),
]

HTML_PATCHES = [
    ("去几猫: 浏览器标签标题", "<title>几猫3A大作</title>", "<title>%s</title>" % GAME_TITLE),
    ("去几猫: 启动页的大字", '<div class="boot-mark">几猫</div>', ""),
    ("去几猫: 启动页文案", 'id="boot-msg">正在载入几猫港区<', 'id="boot-msg">正在载入港区<'),
]

OLD_VIEWPORT = '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
NEW_VIEWPORT = ('<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no, viewport-fit=cover">\n'
                '<meta name="theme-color" content="#0b0d0f">\n'
                '<meta name="mobile-web-app-capable" content="yes">\n'
                '<meta name="apple-mobile-web-app-capable" content="yes">\n'
                '<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">\n'
                '<meta name="apple-mobile-web-app-title" content="%s">' % GAME_TITLE)

# 成品里绝对不允许再出现的字样
FORBIDDEN = ["几猫", "Fable", "国产", "3A大作", "各位老师", "项目介绍"]

# 仅供本机自动化测试:
#  - 内置浏览器在后台时不出动画帧, 用定时器驱动游戏循环
#  - 把设备报成触屏手机, 好测强制横屏
#  - 嵌入式浏览器里请求全屏会把标签页弄丢, 所以拿掉全屏接口(等同 iPhone)
TEST_SHIM = """<script>
(function(){
  var w = window, logs = w.__logs = [];
  ['log', 'warn', 'error'].forEach(function(k){
    var orig = console[k].bind(console);
    console[k] = function(){ if (logs.length < 300) logs.push(k + ' ' + Array.prototype.map.call(arguments, function(a){ return a && a.stack ? a.stack : String(a); }).join(' ')); orig.apply(null, arguments); };
  });
  w.requestAnimationFrame = function(cb){ return setTimeout(function(){ cb(performance.now()); }, 16); };
  w.cancelAnimationFrame = function(id){ clearTimeout(id); };
  var mm = w.matchMedia.bind(w);
  w.matchMedia = function(q){ var m = mm(q); if (/pointer:\\s*coarse|hover:\\s*none/.test(q)) { return { matches: true, media: q, onchange: null, addListener: function(){}, removeListener: function(){}, addEventListener: function(){}, removeEventListener: function(){}, dispatchEvent: function(){ return false; } }; } return m; };
  ['requestFullscreen', 'webkitRequestFullscreen'].forEach(function(k){
    Object.defineProperty(document.documentElement, k, { value: undefined, configurable: true, writable: true });
  });
})();
</script>
"""


# Lamps 平台包的脚本注入（顺序即执行顺序，能力两两成对：先 bridge 后 platform）
LAMPS_SCRIPTS = [
    "lamps/status-bar-bridge.js",
    "lamps/status-bar-platform.js",
    "lamps/progress-bridge.js",
    "lamps/progress-platform.js",
    "lamps/rewarded-video-bridge.js",
    "lamps/rewarded-video-platform.js",
    "lamps/leaderboard-bridge.js",
    "lamps/leaderboard-platform.js",
]

# Lamps 平台审计禁用全屏 API：适配层里整段移除
FULLSCREEN_RE = re.compile(r"[ \t]*// \[fullscreen-begin\][\s\S]*?// \[fullscreen-end\]\n?", re.M)

LAMPS_DEVTOOL = """<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>Lamps Dev Tool</title>
    <script src="https://l1.hoorahgo.com/lamps/creator/qa/lamps-dev-tool.js"></script>
    <style>
      html,
      body {
        margin: 0;
        height: 100%;
        background: #07060a;
      }
      iframe {
        display: block;
        width: 100%;
        height: 100%;
        border: 0;
      }
    </style>
  </head>
  <body>
    <iframe src="./index.html" allow="autoplay; fullscreen; gamepad"></iframe>
  </body>
</html>
"""


# Lamps 平台包专属补丁：设置面板的「显示模式/全屏」也要剥掉（审计禁用全屏 API）。
# 行为等价：整行永久隐藏；M() 变为提示「不支持全屏」的空操作；E 不再读全屏状态。
LAMPS_PATCHES = [
    ("Lamps: 移除设置面板的全屏调用",
     'let x=o(\'[data-row="fs"]\'),y=o("#fs-t"),b=()=>document.fullscreenElement||document.webkitFullscreenElement||null,'
     'm=document.getElementById("app")||document.documentElement;'
     'm&&(m.requestFullscreen||m.webkitRequestFullscreen)&&document.fullscreenEnabled!==!1&&document.webkitFullscreenEnabled!==!1||(x.hidden=!0);'
     'function _(){y.textContent="当前环境不支持全屏"}'
     'function M(){try{if(b()){(document.exitFullscreen||document.webkitExitFullscreen).call(document);return}'
     'let U=(m.requestFullscreen||m.webkitRequestFullscreen).call(m);U&&U.catch&&U.catch(_)}catch{_()}}',
     'let x=o(\'[data-row="fs"]\'),y=o("#fs-t"),m=document.getElementById("app")||document.documentElement;'
     'x.hidden=!0;function _(){y.textContent="当前环境不支持全屏"}function M(){_()}',
     1),
    ("Lamps: 全屏状态监听不再读全屏状态",
     'let E=()=>{y.textContent=b()?"退出全屏":"进入全屏"};',
     'let E=()=>{y.textContent="进入全屏"};',
     1),
]


def read(path):
    with open(path, "r", encoding="utf-8", newline="") as f:
        return f.read()


def apply_patches(html, patches):
    for item in patches:
        name, old, new, expect = item
        n = html.count(old)
        if n != expect:
            raise SystemExit("[build] 锚点命中 %d 次(期望 %d): %s" % (n, expect, name))
        html = html.replace(old, new)
        print("  [patch] %s" % name)
    return html


def apply_between(html):
    for name, start, end, new in BETWEEN:
        if html.count(start) != 1:
            raise SystemExit("[build] 起始锚点命中 %d 次(期望 1): %s" % (html.count(start), name))
        i = html.index(start)
        j = html.find(end, i)
        if j < 0:
            raise SystemExit("[build] 结束锚点未找到: %s" % name)
        j += len(end)
        html = html[:i] + new + html[j:]
        print("  [patch] %s (删 %d 字符)" % (name, j - i))
    return html


def rewrite_viewport_units(html):
    """把原样式里的 vw / vh 换成 --u-vw / --u-vh, 画面被转 90° 时才能按横屏尺寸算。"""
    a = html.find("<style>")
    b = html.find("</style>", a)
    if a < 0 or b < 0:
        raise SystemExit("[build] 找不到原样式块")
    css = html[a:b]
    new, n = re.subn(r"(\d+(?:\.\d+)?)(vw|vh)\b", r"calc(var(--u-\2) * \1)", css)
    if n < 20:
        raise SystemExit("[build] 原样式里 vw/vh 只替换了 %d 处, 少得可疑" % n)
    print("  [patch] 原样式里的 vw / vh 换成可重定义的单位: %d 处" % n)
    return html[:a] + new + html[b:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--lamps", action="store_true", help="生成 Lamps 平台包")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()

    html = read(a.src)
    print("[build] 读入 %s (%d 字符)" % (a.src, len(html)))
    if html.count("__PT") or html.count("__PD"):
        raise SystemExit("[build] 原文件里已有 __PT / __PD, 换个名字")

    html = apply_patches(html, PATCHES)
    if a.lamps:
        html = apply_patches(html, LAMPS_PATCHES)
    html = apply_between(html)
    html = rewrite_viewport_units(html)

    for name, old, new in HTML_PATCHES:
        if html.count(old) != 1:
            raise SystemExit("[build] 锚点命中 %d 次(期望 1): %s" % (html.count(old), name))
        html = html.replace(old, new)
        print("  [patch] %s" % name)

    if html.count(OLD_VIEWPORT) != 1:
        raise SystemExit("[build] viewport meta 锚点未命中")
    html = html.replace(OLD_VIEWPORT, NEW_VIEWPORT)
    print("  [patch] head: viewport / 全屏网页应用 / 状态栏颜色")

    css = read(os.path.join(HERE, "mobile", "addon.css")).replace("\r\n", "\n")
    js = read(os.path.join(HERE, "mobile", "addon.js")).replace("\r\n", "\n")
    if "</style" in css or "</script" in js:
        raise SystemExit("[build] 附加文件里不能出现 </style 或 </script")
    for bad in FORBIDDEN:
        if bad in css or bad in js:
            raise SystemExit("[build] 附加文件里出现了不该有的字样: %s" % bad)

    if a.lamps:
        # 平台审计禁用全屏 API：整段移除适配层的全屏逻辑（横屏由宿主锁定）
        js, n_fs = FULLSCREEN_RE.subn("", js)
        if n_fs != 2:
            raise SystemExit("[build] 全屏标记段命中 %d 处(期望 2)" % n_fs)
        for word in ("requestFullscreen", "webkitRequestFullscreen"):
            if word in js:
                raise SystemExit("[build] Lamps 包适配层仍引用 %s" % word)
        print("  [lamps] 已移除全屏代码 (%d 段)" % n_fs)

    i = html.rfind("</body>")
    if i < 0:
        raise SystemExit("[build] 找不到 </body>")
    html = html[:i] + "<style>\n" + css + "</style>\n<script>\n" + js + "</script>\n" + html[i:]
    print("  [add] 手机适配层: 样式 %d 字符, 脚本 %d 字符" % (len(css), len(js)))

    if a.lamps:
        # 注入平台桥接脚本（在 <head> 最前面，早于游戏脚本执行）
        tags = "".join('<script src="./%s"></script>\n' % s for s in LAMPS_SCRIPTS)
        if html.count("<head>") != 1:
            raise SystemExit("[build] <head> 锚点未命中")
        html = html.replace("<head>", "<head>\n" + tags, 1)
        print("  [lamps] 注入平台脚本 %d 个" % len(LAMPS_SCRIPTS))
        for word in ("requestFullscreen", "webkitRequestFullscreen"):
            if word in html:
                raise SystemExit("[build] Lamps 包成品仍引用 %s" % word)

    # 成品检查: 不许残留品牌名和宣传语
    for bad in FORBIDDEN:
        n = html.count(bad)
        if n:
            raise SystemExit("[build] 成品里仍有 %d 处「%s」" % (n, bad))
    print("  [check] 品牌名与宣传语残留: 0")

    if a.test:
        j = html.find("<style>")
        html = html[:j] + TEST_SHIM + html[j:]
        print("  [test] 注入测试垫片")

    out_dir = os.path.dirname(os.path.abspath(a.dst))
    if out_dir and not os.path.isdir(out_dir):
        os.makedirs(out_dir)
    with open(a.dst, "w", encoding="utf-8", newline="") as f:
        f.write(html)
    print("[build] 写出 %s (%d 字符, %.0f KB)" % (a.dst, len(html), len(html.encode("utf-8")) / 1024))

    if a.lamps:
        root_dir = os.path.dirname(os.path.abspath(a.dst))
        lamps_dir = os.path.join(root_dir, "lamps")
        if os.path.isdir(lamps_dir):
            shutil.rmtree(lamps_dir)
        os.makedirs(lamps_dir)
        repo_lamps = os.path.normpath(os.path.join(HERE, "..", "lamps"))
        for name in sorted(os.listdir(repo_lamps)):
            if name.endswith(".js"):
                shutil.copy2(os.path.join(repo_lamps, name), os.path.join(lamps_dir, name))
        devtool = os.path.join(root_dir, "lamps-devtool.html")
        with open(devtool, "w", encoding="utf-8", newline="") as f:
            f.write(LAMPS_DEVTOOL)
        total = os.path.getsize(a.dst) + sum(
            os.path.getsize(os.path.join(lamps_dir, n)) for n in os.listdir(lamps_dir)
        )
        print("[lamps] 包目录: %s (index.html + lamps/*.js + lamps-devtool.html, 合计 %.0f KB)" % (root_dir, total / 1024))


if __name__ == "__main__":
    sys.exit(main())
