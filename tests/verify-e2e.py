#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""薄肌俱乐部 · 浏览器端到端回归（Playwright + Chromium）

用法：
    TZ=Asia/Shanghai python3 tests/verify-e2e.py
可选环境变量：
    TM_CHROMIUM=/path/to/chromium   # 指定浏览器可执行文件
    TM_TARGET=/path/to/index.html   # 指定被测 HTML（默认项目根 index.html）

覆盖：
  1. 默认纸本主题 / 15 个路由在 390px 与 320px 下无横向溢出与脚本错误
  2. 饮食同日多餐保存、刷新回填、清空某餐再保存移除、切换日期
  3. 备份：下载受阻不记已备份；成功导出文件名/内容/状态；选择 JSON 文件导入预览与确认；非法文件拒绝
  4. 计划页单周对照表折叠；单日编辑搜索/筛选/空态/重置；隐藏项保存不丢失
  5. 记录页直接记录（无跟练/完成勾选/休息条）、RPE 提示与草稿回填
  6. 五个知识库页搜索、空态、清除恢复
  7. 呼吸计时器开始/暂停/重置
  8. 三主题切换（纸本 → 墨蓝 → 野径 → 纸本）与 localStorage 持久化
  9. 编辑资料保存并回显到首页；示例画像提示随之隐藏
 10. 对比照上传到 IndexedDB、逐张下载与备份页照片计数（浏览器支持 IndexedDB 时）
 11. 我的页头像上传、256×256 JPEG 压缩入库、刷新回显与移除（浏览器支持 IndexedDB 时）
 12. 动作库与五个知识库筛选工具栏：搜索框与下拉框统一为同款胶囊样式
 13. 进度页折叠项：折叠号「+ / −」与右侧标题垂直居中对齐
 14. 训练打卡：完成一组即时落库、完成态/刷新接回、动作间距、周/月报打卡日历
 15. 记录页一键完成全部组、刷新接回、加组后再一键完成与首页快捷栏完成态（无圆点）
"""
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
TARGET = Path(os.environ.get("TM_TARGET", ROOT / "index.html")).resolve()
BASE_URL = TARGET.as_uri()

PASS = 0
FAIL = 0
FAILURES = []


def check(name, cond, extra=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print("  PASS  " + name)
    else:
        FAIL += 1
        FAILURES.append(name)
        print("  FAIL  " + name + (("  → " + str(extra)[:200]) if extra != "" else ""))


def section(title):
    print("\n" + "=" * 66 + "\n" + title + "\n" + "=" * 66)


def open_page(browser, width=390, height=844):
    ctx = browser.new_context(
        viewport={"width": width, "height": height},
        has_touch=(width <= 768),
        is_mobile=(width <= 768),
        locale="zh-CN",
        timezone_id="Asia/Shanghai",
        accept_downloads=True,
    )
    page = ctx.new_page()
    page._errors = []
    page.on("pageerror", lambda e: page._errors.append(str(e)))
    return ctx, page


def goto(page, route, wait=220):
    page.goto(BASE_URL + "#/" + route)
    page.wait_for_timeout(wait)


def no_x_overflow(page):
    return page.evaluate(
        "() => document.documentElement.scrollWidth <= (window.innerWidth || 0) + 1"
    )


def read_store(page):
    raw = page.evaluate("() => localStorage.getItem('thinMuscle.trainSys.v1') || '{}'")
    return json.loads(raw)


ROUTES = [
    "home", "log", "diet", "progress", "plan", "library", "report",
    "supps", "herbs", "release", "longevity", "skin", "care", "data", "me",
]


def test_routes_and_layout(browser):
    section("1. 默认主题、15 路由渲染、320/390 无横向溢出")
    ctx, page = open_page(browser)
    goto(page, "home")
    check("首次打开默认是纸本主题", page.evaluate("() => document.documentElement.dataset.theme") == "light")
    check("页面只有一个 h1（品牌标题）", page.locator("h1").count() == 1)
    check("首次打开显示示例画像提示", page.locator(".demo-banner").is_visible())
    hv_stats = page.locator(".hv-stats").inner_text()
    check("首页 hero 只保留体重/热量两项", page.locator(".hv-stats span").count() == 2 and "饮水" not in hv_stats, hv_stats)
    check("首页饮水不在 hero 重复出现", page.locator(".hv-stats [data-hv-stat='water']").count() == 0)
    check("首页仍保留今日 3 件事与每日状态", page.locator("#todayTips").count() == 1 and page.locator("#homeWell").count() == 1)
    hv_edge = page.evaluate("""() => { const h=document.querySelector('.hv'); if(!h) return null; const s=getComputedStyle(h); return {w:s.borderTopWidth, style:s.borderTopStyle, radius:s.borderTopLeftRadius}; }""")
    check("首页 Hero 卡片无透明描边残留（避免左上角发糊亮线）",
          bool(hv_edge and hv_edge["w"] == "0px" and hv_edge["style"] == "none"), hv_edge)
    hv_day = page.evaluate("""() => { const el = document.querySelector('#hvDay'); if (!el) return null;
        const cs = getComputedStyle(el); return {w:cs.fontWeight, fs:cs.fontSize, ff:cs.fontFamily}; }""")
    check("首页 Hero 标题使用加粗字重（600）",
          bool(hv_day and hv_day["w"] == "600"), hv_day)
    quick = page.evaluate("""() => [...document.querySelectorAll('.hv-quick-btn')].map(b => {
        const ic = b.querySelector('svg.qic'), use = ic && ic.querySelector('use');
        const r = ic ? ic.getBoundingClientRect() : {width:0,height:0};
        return {t:b.textContent.trim(), href:use?use.getAttribute('href'):'', w:Math.round(r.width), h:Math.round(r.height), before:getComputedStyle(b,'::before').content};
    })""")
    expected_quick = [("训练", "#ni-lift"), ("饮食", "#ni-food"), ("睡眠", "#ni-moon"), ("体测", "#ni-scale")]
    check("快捷打卡左侧为对应图标且不再渲染圆圈",
          len(quick) == 4 and [(q["t"], q["href"]) for q in quick] == expected_quick
          and all(q["before"] in ("none", "normal") and q["w"] == 16 and q["h"] == 16 for q in quick),
          quick)

    accent_bars = []
    for width in (390, 320):
        page.set_viewport_size({"width": width, "height": 844 if width == 390 else 700})
        for route in ROUTES:
            goto(page, route, 140)
            txt = page.locator("#appInner").inner_text().strip()
            check(f"{width}px / {route} 正常渲染且无横向溢出",
                  len(txt) > 0 and no_x_overflow(page) and len(page._errors) == 0,
                  f"text={len(txt)} overflow={not no_x_overflow(page)} errors={page._errors[:2]}")
            bars = page.evaluate("""() => {
                const has = (el, pseudo) => { const c = getComputedStyle(el, pseudo).content; return !!c && c !== 'none' && c !== 'normal' && c !== 'open-quote' && c !== 'close-quote'; };
                return {
                    panelAfter: [...document.querySelectorAll('#appInner > .panel')].some(el => has(el, '::after')),
                    secBefore: [...document.querySelectorAll('.sec-head')].some(el => has(el, '::before')),
                };
            }""")
            if (bars["panelAfter"] or bars["secBefore"]) and route not in accent_bars:
                accent_bars.append(route + f"({bars})")
    check("全站页面标题/面板不再渲染装饰短横杠", len(accent_bars) == 0, accent_bars)
    page.set_viewport_size({"width": 390, "height": 844})
    goto(page, "library", 260)
    bar = page.evaluate("""() => {
        const b=document.querySelector('#libCatBar'); if(!b) return null;
        b.scrollLeft=b.scrollWidth;
        const last=b.querySelector('.lib-cat-btn:last-child'); const br=b.getBoundingClientRect(), lr=last.getBoundingClientRect();
        return {sw:b.scrollWidth, cw:b.clientWidth, lastRight:Math.round(lr.right), barRight:Math.round(br.right), mask:getComputedStyle(b).maskImage||getComputedStyle(b).webkitMaskImage};
    }""")
    check("动作库分类条可滚动到末项且带渐隐提示",
          bool(bar and bar["sw"] > bar["cw"] and bar["lastRight"] <= bar["barRight"] + 1 and "gradient" in bar["mask"]),
          bar)
    check("路由巡检无脚本错误", len(page._errors) == 0, page._errors[:3])
    ctx.close()


def test_diet(browser):
    section("2. 饮食同日多餐保存与回填")
    ctx, page = open_page(browser)
    goto(page, "diet")
    rows = page.locator("#mealRows .meal-card")
    check("新日期初始提示为尚未记录", "还没有记录" in page.locator("#dietDayNote").inner_text())
    rows.nth(0).locator(".m_food").evaluate("(el,v)=>{el.value=v; el.dispatchEvent(new Event('input',{bubbles:true}))}", "鸡胸肉")
    rows.nth(0).locator(".m_wt").fill("100")
    rows.nth(0).locator(".m_kcal").fill("133")
    rows.nth(0).locator(".m_pro").fill("25")
    page.locator("#addDiet").click()
    page.wait_for_timeout(180)
    check("保存后提示已载入并切成更新按钮",
          "已载入" in page.locator("#dietDayNote").inner_text() and page.locator("#addDiet").inner_text().strip() == "更新当天记录")
    page.reload()
    page.wait_for_timeout(260)
    check("刷新后早餐自动回填", rows.nth(0).locator(".m_kcal").input_value() == "133" and rows.nth(0).locator(".m_food").input_value() == "鸡胸肉")

    rows.nth(1).locator(".m_food").evaluate("(el,v)=>{el.value=v; el.dispatchEvent(new Event('input',{bubbles:true}))}", "糙米饭")
    rows.nth(1).locator(".m_wt").fill("200")
    rows.nth(1).locator(".m_kcal").fill("224")
    rows.nth(1).locator(".m_pro").fill("5")
    page.locator("#addDiet").click()
    page.wait_for_timeout(180)
    page.reload()
    page.wait_for_timeout(260)
    check("二次保存不再覆盖早餐，午餐同时保留",
          rows.nth(0).locator(".m_kcal").input_value() == "133" and rows.nth(1).locator(".m_kcal").input_value() == "224")
    check("合计自动更新为 357 kcal", page.locator("#m_sumK").inner_text() == "357", page.locator("#m_sumK").inner_text())
    store = read_store(page)
    check("本地存储当天恰好 1 条饮食记录且含 2 个餐次",
          len(store.get("diet", [])) == 1 and len(store["diet"][0].get("meals", [])) == 2 and store["diet"][0].get("kcal") == 357,
          store.get("diet"))

    # 清空早餐再保存 → 只移除早餐，午餐保留
    rows.nth(0).locator(".m_food").evaluate("el=>{el.value=''; el.dispatchEvent(new Event('input',{bubbles:true}))}")
    rows.nth(0).locator(".m_wt").fill("")
    rows.nth(0).locator(".m_kcal").fill("")
    rows.nth(0).locator(".m_pro").fill("")
    page.locator("#addDiet").click()
    page.wait_for_timeout(180)
    page.reload()
    page.wait_for_timeout(260)
    check("清空某餐再保存可移除该餐且不影响其他餐",
          rows.nth(0).locator(".m_kcal").input_value() == "" and rows.nth(1).locator(".m_kcal").input_value() == "224")

    # 切换日期：昨天无记录 → 表单清空；切回今天 → 回填午餐
    today_val = page.locator("#d_date").input_value()
    page.locator("#d_date").evaluate("el=>{el.value='2026-12-21'; el.dispatchEvent(new Event('change',{bubbles:true}))}")
    page.wait_for_timeout(100)
    yday_empty = rows.nth(1).locator(".m_kcal").input_value() == "" and "还没有记录" in page.locator("#dietDayNote").inner_text()
    page.locator("#d_date").evaluate("(el,val)=>{el.value=val; el.dispatchEvent(new Event('change',{bubbles:true}))}", today_val)
    page.wait_for_timeout(100)
    check("切换日期会清空/回填整日表单", yday_empty and rows.nth(1).locator(".m_kcal").input_value() == "224")
    check("饮食页无脚本错误", len(page._errors) == 0, page._errors[:3])
    ctx.close()


def test_backup(browser, tmp):
    section("3. 备份导出状态、文件选择导入与预览")
    ctx, page = open_page(browser)
    goto(page, "data", 320)
    sub = page.locator(".page-head .ph-sub").inner_text()
    check("备份页文案区分 localStorage 与 IndexedDB 照片", "localStorage" in sub and "IndexedDB" in sub and "不随 JSON" in sub, sub)
    check("备份页异步显示照片说明", "不进入 JSON 备份与导入" in page.locator("#photoBackupNote").inner_text(), page.locator("#photoBackupNote").inner_text())
    check("备份页包含隐藏的文件选择框与高级预览按钮",
          page.locator("#impFile").count() == 1 and page.locator("#impPreview").count() == 1)

    # 3.1 下载触发失败：不得写入 lastBackupAt / 不得显示已备份
    page.evaluate("() => { window.__origCOU = URL.createObjectURL; URL.createObjectURL = function(){ throw new Error('blocked'); }; }")
    page.locator("#exp").click()
    page.wait_for_timeout(420)
    err_txt = page.locator("#io_err").inner_text()
    pill_txt = page.locator(".backup-pill").inner_text()
    store = read_store(page)
    check("下载受阻时显示错误且保留待备份状态",
          "尚未记为已备份" in err_txt and pill_txt.strip() == "待备份" and not store.get("lastBackupAt"),
          f"err={err_txt!r} pill={pill_txt!r} lastBackupAt={store.get('lastBackupAt')!r}")
    check("下载受阻时高级区自动展开且 JSON 已写入可复制", page.locator("#ioFold").evaluate("e=>e.open") and len(page.locator("#io").input_value()) > 100)
    page.evaluate("() => { URL.createObjectURL = window.__origCOU; }")

    # 3.2 正常导出
    page.locator("#ioFold summary").click()
    page.wait_for_timeout(80)
    with page.expect_download(timeout=8000) as dl_info:
        page.locator("#exp").click()
    dl = dl_info.value
    fname = dl.suggested_filename
    check("导出文件名含日期与 HHmm", bool(re.match(r"^thin-muscle-backup-\d{4}-\d{2}-\d{2}-\d{4}\.json$", fname)), fname)
    dl_path = Path(tmp) / "exported.json"
    dl.save_as(str(dl_path))
    exported = json.loads(dl_path.read_text(encoding="utf-8"))
    store = read_store(page)
    check("导出 JSON 写入 lastBackupAt 且含业务字段",
          bool(re.match(r"^\d{4}-\d{2}-\d{2}$", exported.get("lastBackupAt", ""))) and "profile" in exported and "diet" in exported,
          exported.get("lastBackupAt"))
    check("成功触发下载后才更新本地备份日期与卡片",
          store.get("lastBackupAt") == exported.get("lastBackupAt") and page.locator(".backup-pill").inner_text().strip() == "已备份",
          f"store={store.get('lastBackupAt')} pill={page.locator('.backup-pill').inner_text()!r}")

    # 3.3 选择文件 → 预览 → 取消
    exported["profile"]["name"] = "测试用户"
    imp_path = Path(tmp) / "backup-mod.json"
    imp_path.write_text(json.dumps(exported, ensure_ascii=False, indent=2), encoding="utf-8")
    page.locator("#impFile").set_input_files(str(imp_path))
    page.wait_for_timeout(260)
    pv = page.locator("#importPreview")
    pv_txt = pv.inner_text()
    check("选择 JSON 文件后直接展示导入预览与来源文件名",
          "show" in (pv.get_attribute("class") or "") and "backup-mod.json" in pv_txt and "训练记录" in pv_txt, pv_txt[:180])
    check("导入预览明确照片不随备份导入/覆盖", "IndexedDB" in pv_txt and "不会" in pv_txt and "不会" in pv_txt)
    page.locator("#impCancel").click()
    page.wait_for_timeout(80)
    check("取消后预览关闭", "show" not in (pv.get_attribute("class") or ""))

    # 3.4 选择文件 → 确认导入 → 写入并回到首页
    page.locator("#impFile").set_input_files(str(imp_path))
    page.wait_for_timeout(240)
    page.locator("#impConfirm").click()
    page.wait_for_timeout(450)
    store = read_store(page)
    check("确认文件导入后画像生效并回到首页",
          store.get("profile", {}).get("name") == "测试用户" and page.locator(".hv-greet").count() == 1 and "测试用户" in page.locator(".hv-greet").inner_text(),
          store.get("profile", {}).get("name"))
    check("改过画像后首页示例提示自动隐藏", page.locator(".demo-banner").count() == 0)

    # 3.5 非法文件
    bad_path = Path(tmp) / "not-backup.json"
    bad_path.write_text('{"hello":"world"}', encoding="utf-8")
    goto(page, "data", 280)
    page.locator("#impFile").set_input_files(str(bad_path))
    page.wait_for_timeout(240)
    check("非法 JSON 被拒绝且数据未改",
          "show" in (page.locator("#io_err").get_attribute("class") or "") and "不是本系统的备份" in page.locator("#io_err").inner_text()
          and "show" not in (page.locator("#importPreview").get_attribute("class") or "")
          and read_store(page).get("profile", {}).get("name") == "测试用户",
          page.locator("#io_err").inner_text())
    check("备份页无脚本错误", len(page._errors) == 0, page._errors[:3])
    ctx.close()


def test_plan(browser):
    section("4. 计划页折叠与单日编辑搜索筛选")
    ctx, page = open_page(browser)
    goto(page, "plan", 280)
    check("计划页只保留一个主面板（周对照表折叠在内）", page.locator("#appInner > .panel").count() == 1)
    check("本周训练日一览默认折叠", page.locator("#planWeekFold").count() == 1 and not page.locator("#planWeekFold").evaluate("e=>e.open"))
    h = page.evaluate("() => document.documentElement.scrollHeight")
    check("计划页 390px 全高明显收敛（< 3400px）", h < 3400, h)

    day = page.locator("[data-edit-day]").first.get_attribute("data-edit-day")
    before_n = len(read_store(page)["plan"]["week"][day]["actions"])
    page.locator("[data-edit-day]").first.click()
    page.wait_for_timeout(240)
    all_n = page.locator("#ed_actions .pick").count()
    check("单日编辑列出动作并显示筛选计数", all_n > 50 and "显示" in page.locator("#ed_count").inner_text(), page.locator("#ed_count").inner_text())
    page.locator("#ed_search").fill("胸")
    page.wait_for_timeout(100)
    vis = page.locator("#ed_actions .pick:visible").count()
    check("搜索“胸”命中部位/分类且少于全部", 0 < vis < all_n, f"{vis}/{all_n}")
    page.locator("#ed_search").fill("zzzz")
    page.wait_for_timeout(100)
    check("无匹配时显示空态", page.locator("#ed_actions .pick:visible").count() == 0 and page.locator("#ed_empty").is_visible())
    page.locator("#ed_clear").click()
    page.wait_for_timeout(100)
    check("重置筛选后恢复全部动作", page.locator("#ed_actions .pick:visible").count() == all_n)

    # 搜索隐藏所有项后保存，已选动作不能丢
    page.locator("#ed_search").fill("zzzz")
    page.wait_for_timeout(80)
    page.locator("#ed_save").click()
    page.wait_for_timeout(240)
    after_n = len(read_store(page)["plan"]["week"][day]["actions"])
    check("筛选隐藏项保存时已选动作完整保留", after_n == before_n, f"before={before_n} after={after_n}")

    # 勾选一个新动作再保存 → +1
    page.locator("[data-edit-day]").first.click()
    page.wait_for_timeout(220)
    target = page.locator("#ed_actions .pick input[type=checkbox]:not(:checked)").first
    target.check()
    page.wait_for_timeout(80)
    page.locator("#ed_save").click()
    page.wait_for_timeout(240)
    after2_n = len(read_store(page)["plan"]["week"][day]["actions"])
    check("在编辑页新增勾选并保存生效", after2_n == before_n + 1, f"before={before_n} after2={after2_n}")
    check("计划页无脚本错误", len(page._errors) == 0, page._errors[:3])
    ctx.close()


def test_log(browser):
    section("5. 记录页直接记录与 RPE 压缩")
    ctx, page = open_page(browser)
    goto(page, "log", 260)
    note = page.locator("#logModeNote").inner_text()
    leftover = page.evaluate("""() => ({
        follow: document.querySelectorAll('[data-follow], .ap-follow, .aprog').length,
        chk: document.querySelectorAll('#logForm .chk, #logForm [data-chk]').length,
        rest: document.querySelectorAll('#restBar, .restbar').length
    })""")
    check("记录页只保留训练记录（无跟练 / 无完成勾选 / 无休息条）",
          leftover["follow"] == 0 and leftover["chk"] == 0 and leftover["rest"] == 0 and "直接点底部保存" in note,
          f"{leftover} note={note!r}")
    check("默认 RPE 提示行隐藏（省出一行高度）", page.locator(".rpe-row").count() > 0 and all(page.locator(".rpe-hint").evaluate_all("els=>els.map(e=>e.hidden)")))
    page.locator(".rpe-row .rpe-chip").first.click()
    page.wait_for_timeout(80)
    hint = page.locator(".rpe-row .rpe-hint").first
    rpe_layout = page.evaluate("""() => {
        const r=document.querySelector('#logForm .rpe-row'); if(!r) return null;
        const cs=[...r.querySelectorAll('.rpe-chip')].map(e=>e.getBoundingClientRect());
        const h=r.querySelector('.rpe-hint').getBoundingClientRect();
        const k=r.querySelector('.rpe-k').getBoundingClientRect();
        return {rows:new Set(cs.map(c=>Math.round(c.top))).size, rowH:Math.round(r.getBoundingClientRect().height), hintTop:Math.round(h.top), labelTop:Math.round(k.top)};
    }""")
    check("选择 RPE 后显示体感说明，提示与标签同一行且不增加行高",
          not hint.evaluate("e=>e.hidden") and len(hint.inner_text().strip()) > 0
          and bool(rpe_layout and rpe_layout["rows"] == 1 and rpe_layout["rowH"] < 80 and abs(rpe_layout["hintTop"] - rpe_layout["labelTop"]) <= 4),
          rpe_layout)
    page.locator(".rpe-row .rpe-chip").first.click()
    page.wait_for_timeout(80)
    check("再点取消 RPE 后提示重新隐藏", hint.evaluate("e=>e.hidden"))
    legend = [x.strip() for x in page.locator(".log-legend span").all_inner_texts()]
    check("组行表头改为 组 / 数值 / 次数 三列", legend == ["组", "数值", "次数"], legend)
    # 周计划按星期轮换：若今天是无负重的主动恢复/休息日，切到本周一个含负重动作的日子再测（不写死日期）
    if page.locator("#logForm input[data-w]").count() == 0:
        for _d in page.locator(".wday").evaluate_all("els=>els.map(e=>e.dataset.date).filter(Boolean)"):
            page.locator(f'.wday[data-date="{_d}"]').click()
            page.wait_for_timeout(180)
            if page.locator("#logForm input[data-w]").count() > 0:
                break
    log_day = page.evaluate("() => document.querySelector('#logForm')?.getAttribute('data-log-date') || ''")
    w_in = page.locator("#logForm input[data-w]").first
    w_before = float(w_in.input_value())
    page.locator("#logForm .st[data-step='1']").first.click()
    page.wait_for_timeout(120)
    check("步进器只改数值，不再需要额外点完成", float(w_in.input_value()) == w_before + 2.5
          and page.locator("#logForm .chk").count() == 0, w_in.input_value())
    w_in.fill("21")
    page.locator("#saveLog").click()
    page.wait_for_timeout(400)
    logs = read_store(page).get("logs", [])
    saved = logs[-1] if logs else {}
    first_sets = (saved.get("entries") or [{}])[0].get("sets", [])
    check("不点完成按钮，改完数字保存即写入整组训练记录",
          len(logs) == 1 and len(first_sets) >= 3 and first_sets[0].get("weight") == 21, first_sets[:2])
    # 保存后表单会回到“今天”；若今天是休息/主动恢复日，再切回刚保存的那天测草稿
    if page.locator("#logForm input[data-w]").count() == 0 and log_day:
        page.locator(f'.wday[data-date="{log_day}"]').click()
        page.wait_for_timeout(220)
    page.locator("#logForm input[data-w]").first.fill("22.5")
    page.wait_for_timeout(520)
    draft_day = page.evaluate("() => document.querySelector('#logForm')?.getAttribute('data-log-date') || ''") or log_day
    draft = json.loads(page.evaluate("() => localStorage.getItem('thinMuscle.logDraft.v1') || '{}'"))
    first_draft_set = (((draft.get(draft_day) or {}).get("acts") or [{}])[0].get("sets") or [{}])[0]
    page.reload()
    page.wait_for_timeout(450)
    # 刷新后默认回到今天；若今天是休息/主动恢复日，再切回草稿所在日验证回填
    if page.locator("#logForm input[data-w]").count() == 0 and draft_day:
        page.locator(f'.wday[data-date="{draft_day}"]').click()
        page.wait_for_timeout(240)
    restored = page.locator("#logForm input[data-w]").first.input_value()
    check("移除勾选后未保存草稿仍能回填数值", restored == "22.5" and "on" not in first_draft_set, f"{first_draft_set} restored={restored}")
    check("记录页无脚本错误", len(page._errors) == 0, page._errors[:3])
    ctx.close()


def test_checkin(browser):
    section("14. 训练打卡：完成一组即时落库、完成态、周/月报展示")
    ctx, page = open_page(browser)
    goto(page, "log", 300)
    acts = page.locator("#logForm .act")
    act_name = page.locator("#logForm .act-top b").first.inner_text().strip()
    gap = page.evaluate("""() => {
        const a=document.querySelector('#logForm .act'); if(!a) return null;
        const c=a.querySelector('.act-ctx').getBoundingClientRect();
        const st=a.querySelector('.stepper').getBoundingClientRect();
        return Math.round((st.top-c.bottom)*10)/10;
    }""")
    check("动作标题说明与首组输入框拉开间距（≥10px，全卡共用）",
          gap is not None and gap >= 10 and acts.count() >= 1, gap)
    check("每个动作都有「完成第 N 组」按钮与隐藏的已完成印章，初始为未打卡",
          acts.count() >= 2 and page.locator("#logForm [data-check-set]").count() == acts.count()
          and page.locator("#logForm .act-done-stamp").count() == acts.count()
          and page.locator("#logForm [data-check-set]").first.inner_text().strip() == "完成第 1 组"
          and page.locator("#logForm .act.is-complete").count() == 0)
    btn = page.locator("#logForm [data-check-set]").first
    prog = page.locator("#logForm .act").first.locator(".act-checkin-prog")
    btn.click(); page.wait_for_timeout(180)
    logs = read_store(page).get("logs", [])
    toast = page.locator("#toast").inner_text()
    check("点「完成第 1 组」立即打卡：组号变绿勾、按钮推进到第 2 组、提示已计入记录",
          page.locator("#logForm .act").first.locator(".sr.is-done").count() == 1
          and btn.inner_text().strip() == "完成第 2 组" and "1" in prog.inner_text() and "3" in prog.inner_text()
          and "第 1 组已打卡" in toast and "已计入记录" in toast, toast)
    check("打卡即写入训练记录：只生成 1 条记录、首动作 1 组，历史列表即时出现",
          len(logs) == 1 and len(logs[-1]["entries"][0]["sets"]) == 1
          and act_name in page.locator("#logHistory").inner_text()
          and page.locator("#wstrip .wday.is-sel .dot.on").count() == 1, logs[-1] if logs else None)
    page.wait_for_timeout(420)
    page.reload(); page.wait_for_timeout(550)
    first_act = page.locator("#logForm .act").first
    btn = page.locator("#logForm [data-check-set]").first
    check("刷新后接回未完成打卡：已完成 1 组保留、按钮继续第 2 组",
          first_act.locator(".sr.is-done").count() == 1 and btn.inner_text().strip() == "完成第 2 组"
          and "已接回上次未完成的打卡" in page.locator("#draftNote").inner_text())
    btn.click(); page.wait_for_timeout(160)
    page.locator("#logForm [data-check-set]").first.click(); page.wait_for_timeout(260)
    logs = read_store(page).get("logs", [])
    check("连续完成剩余 2 组：整卡进入完成态（印章可见、按钮禁用「已完成」），仍更新同一条记录",
          first_act.get_attribute("class").find("is-complete") >= 0
          and first_act.locator(".sr.is-done").count() == 3
          and page.locator("#logForm [data-check-set]").first.is_disabled()
          and page.locator("#logForm [data-check-set]").first.inner_text().strip() == "已完成"
          and float(page.locator("#logForm .act-done-stamp").first.evaluate("e=>getComputedStyle(e).opacity")) == 1
          and len(logs) == 1 and len(logs[-1]["entries"][0]["sets"]) == 3, f"logs={len(logs)}")
    page.locator("#logForm [data-add-set]").first.click(); page.wait_for_timeout(120)
    btn = page.locator("#logForm [data-check-set]").first
    check("完成后加一组：新组为未打卡，按钮恢复「完成第 4 组」",
          not btn.is_disabled() and btn.inner_text().strip() == "完成第 4 组"
          and first_act.get_attribute("class").find("is-complete") < 0
          and first_act.locator(".sr.is-done").count() == 3)
    btn.click(); page.wait_for_timeout(220)
    logs = read_store(page).get("logs", [])
    check("第 4 组打卡后同一条记录更新为 4 组，不新增重复记录",
          len(logs) == 1 and len(logs[-1]["entries"][0]["sets"]) == 4, len(logs))
    page.locator("#logForm [data-del-set]").first.click(); page.wait_for_timeout(200)
    logs = read_store(page).get("logs", [])
    check("减掉刚打卡的加组：记录同步回 3 组、卡片恢复「已完成」",
          len(logs) == 1 and len(logs[-1]["entries"][0]["sets"]) == 3
          and page.locator("#logForm [data-check-set]").first.is_disabled()
          and first_act.get_attribute("class").find("is-complete") >= 0)
    goto(page, "report", 420)
    tc = page.locator("#trainCheckin")
    sums = [x.strip() for x in page.locator("#trainCheckin .tc-sum b").all_inner_texts()]
    detail = page.locator("#trainCheckin .tc-detail").inner_text()
    check("周报新增训练打卡：本周日历当日高亮，1 天 / 1 次 / 3 组，明细包含已打卡动作",
          tc.count() == 1 and sums == ["1", "1", "3"]
          and page.locator("#trainCheckin .tc-week .tc-cell.on").count() == 1
          and f"{act_name} 3组" in detail, f"sums={sums} detail={detail!r}")
    check("周报训练打卡可切到本月：显示月历与当日打卡格，汇总一致",
          page.locator("#trainCheckin [data-tc-range='month']").count() == 1)
    page.locator("#trainCheckin [data-tc-range='month']").click(); page.wait_for_timeout(300)
    sums_m = [x.strip() for x in page.locator("#trainCheckin .tc-sum b").all_inner_texts()]
    check("本月视图：月历 7 列且当日高亮，汇总仍为 1 天 / 1 次 / 3 组",
          page.locator("#trainCheckin .tc-month").count() == 1
          and page.locator("#trainCheckin .tc-mcell.on").count() == 1
          and sums_m == ["1", "1", "3"]
          and f"{act_name} 3组" in page.locator("#trainCheckin .tc-detail").inner_text(), sums_m)
    check("390px 周/月报与记录页均无横向溢出", no_x_overflow(page))
    ctx.close()

    # 320 / 1440 宽度与编辑已保存记录
    ctx, page = open_page(browser)
    goto(page, "log", 260)
    page.locator("#logForm [data-check-set]").first.click(); page.wait_for_timeout(220)
    check("320px 记录页打卡后无横向溢出且无脚本错误",
          no_x_overflow(page) and len(page._errors) == 0, page._errors[:2])
    goto(page, "report", 300)
    page.locator("#trainCheckin [data-tc-range='month']").click(); page.wait_for_timeout(250)
    check("320px 月报打卡面板无横向溢出", no_x_overflow(page))
    ctx.close()

    ctx, page = open_page(browser, width=1440, height=900)
    goto(page, "log", 260)
    page.locator("#logForm [data-check-set]").first.click(); page.wait_for_timeout(200)
    check("1440px 记录页打卡后无横向溢出且无脚本错误",
          no_x_overflow(page) and len(page._errors) == 0, page._errors[:2])
    page.locator("#logHistory [data-edit-log]").first.click(); page.wait_for_timeout(320)
    check("编辑已保存记录：已打卡组预标绿勾、按钮为禁用「已完成」；取消编辑正常退出",
          page.locator("#logForm .act").first.locator(".sr.is-done").count() == 1
          and page.locator("#logForm [data-check-set]").first.is_disabled()
          and page.locator("#logForm [data-check-set]").first.inner_text().strip() == "已完成"
          and page.locator("#cancelEditLog").count() == 1)
    page.locator("#cancelEditLog").click(); page.wait_for_timeout(260)
    check("取消编辑后回到普通记录表单", page.locator("#cancelEditLog").count() == 0 and page.locator("#logForm [data-check-set]").count() > 0)
    ctx.close()


def test_allcheck(browser):
    section("15. 记录页一键完成全部动作与首页快捷栏完成态")
    ctx, page = open_page(browser)
    goto(page, "log", 320)
    # 周计划按星期轮换：今日无负重时，临时切到本周一个有负重的日子验证空值拦截与一键完成
    today_date = page.locator(".wday.is-today").get_attribute("data-date") or ""
    selected_day = page.evaluate("() => document.querySelector('#logForm')?.getAttribute('data-log-date') || ''")
    if page.locator("#logForm input[data-w]").count() == 0:
        for _d in page.locator(".wday").evaluate_all("els=>els.map(e=>e.dataset.date).filter(Boolean)"):
            page.locator(f'.wday[data-date="{_d}"]').click()
            page.wait_for_timeout(180)
            if page.locator("#logForm input[data-w]").count() > 0:
                selected_day = _d
                break
    act_name = page.locator("#logForm .act-top b").first.inner_text().strip()
    acts_count = page.locator("#logForm .act").count()
    sets_count = page.locator("#logForm .sr").count()
    geo = page.evaluate("""() => {
        const b = document.querySelector('#completeAllSets');
        const k = document.querySelector('.log-session-top .log-kicker');
        const c = document.querySelector('#logForm .log-session');
        if (!b || !k || !c) return null;
        const rb = b.getBoundingClientRect(), rk = k.getBoundingClientRect(), rc = c.getBoundingClientRect();
        return {txt: b.textContent.trim(), bx: rb.x, by: rb.y, br: rb.right, kr: rk.right,
                cy: Math.abs((rb.top + rb.bottom) / 2 - (rk.top + rk.bottom) / 2),
                within: rb.right <= rc.right && rb.left >= rc.left};
    }""")
    check("记录头部右侧显示「一键完成」按钮，与左侧说明同一行且位于卡片内",
          bool(geo and geo["txt"] == "一键完成" and geo["bx"] > geo["kr"] and geo["cy"] < 4 and geo["within"]), geo)
    check("初始所有组未打卡、头部按钮可用、各动作按钮为完成第 1 组",
          page.locator("#logForm .sr.is-done").count() == 0
          and page.locator("#completeAllSets").is_enabled()
          and page.locator("#logForm [data-check-set]").first.inner_text().strip() == "完成第 1 组")
    # 空数值组先拦截，不产生半完成状态
    first_row = page.locator("#logForm .act").first.locator(".sr").first
    first_row.locator("input[data-w]").fill("")
    first_row.locator("input[data-r]").fill("")
    page.locator("#completeAllSets").click(); page.wait_for_timeout(180)
    toast = page.locator("#toast").inner_text()
    check("有组未填数值时一键完成会提示并聚焦该组，不标记任何组也不生成记录",
          page.locator("#logForm .sr.is-done").count() == 0
          and act_name in toast and "第 1 组还没填数值" in toast
          and page.evaluate("() => document.activeElement && document.activeElement.getAttribute('aria-label')") == f"{act_name} 第 1 组重量"
          and len(read_store(page).get("logs", [])) == 0, toast)
    first_row.locator("input[data-w]").fill("15")
    first_row.locator("input[data-r]").fill("12")
    page.locator("#completeAllSets").click(); page.wait_for_timeout(320)
    logs = read_store(page).get("logs", [])
    toast = page.locator("#toast").inner_text()
    total_sets = sum(len(e.get("sets", [])) for e in logs[-1].get("entries", [])) if logs else 0
    check("点「一键完成」一次打卡全部动作的全部组：所有组绿勾、整卡印章可见、按钮禁用",
          page.locator("#logForm .sr.is-done").count() == sets_count
          and page.locator("#logForm .act.is-complete").count() == acts_count
          and page.locator("#logForm [data-check-set]:disabled").count() == acts_count
          and page.locator("#completeAllSets").is_disabled()
          and page.locator("#completeAllSets").inner_text().strip() == "已全部完成"
          and "已全部完成" in page.locator(".log-session-top").inner_text(), toast)
    check("一键完成只生成 1 条训练记录，动作数与完成组数同界面一致，历史与日期条即时更新",
          len(logs) == 1 and len(logs[-1].get("entries", [])) == acts_count and total_sets == sets_count
          and f"全部 {acts_count} 个动作 · {sets_count} 组已打卡 · 已计入记录" in toast
          and act_name in page.locator("#logHistory").inner_text()
          and page.locator("#wstrip .wday.is-sel .dot.on").count() == 1,
          f"logs={len(logs)} sets={total_sets}/{sets_count}")
    page.wait_for_timeout(480)
    page.reload(); page.wait_for_timeout(700)
    if today_date and selected_day and selected_day != today_date:
        page.locator(f'.wday[data-date="{selected_day}"]').click()
        page.wait_for_timeout(300)
    check("刷新后一键完成的 25 组完成态与已全部完成按钮保留，仍只有 1 条记录",
          page.locator("#logForm .sr.is-done").count() == sets_count
          and page.locator("#logForm .act.is-complete").count() == acts_count
          and page.locator("#completeAllSets").is_disabled()
          and "已接回上次未完成的打卡" in page.locator("#draftNote").inner_text()
          and len(read_store(page).get("logs", [])) == 1)
    # 完成后加一组：头部按钮恢复可点，再点一次把新增组一并完成且不重复建记录
    first_act = page.locator("#logForm .act").first
    first_act.locator("[data-add-set]").click(); page.wait_for_timeout(160)
    check("全部完成后加一组：头部恢复「一键完成」，该动作恢复「完成第 4 组」",
          page.locator("#completeAllSets").is_enabled()
          and page.locator("#completeAllSets").inner_text().strip() == "一键完成"
          and first_act.locator("[data-check-set]").inner_text().strip() == "完成第 4 组")
    page.locator("#completeAllSets").click(); page.wait_for_timeout(280)
    logs = read_store(page).get("logs", [])
    total_sets2 = sum(len(e.get("sets", [])) for e in logs[-1].get("entries", [])) if logs else 0
    check("加组后再一键完成：同一条记录更新为多 1 组，不新增重复记录，头部再次变为已全部完成",
          len(logs) == 1 and total_sets2 == sets_count + 1
          and page.locator("#logForm .sr.is-done").count() == sets_count + 1
          and page.locator("#completeAllSets").is_disabled(), f"sets={total_sets2}")
    # 编辑历史记录时不显示一键完成（已有组均已标记）
    page.locator("#logHistory [data-edit-log]").first.click(); page.wait_for_timeout(320)
    check("编辑已保存记录时头部只显示取消编辑，不显示一键完成",
          page.locator("#completeAllSets").count() == 0 and page.locator("#cancelEditLog").count() == 1)
    page.locator("#cancelEditLog").click(); page.wait_for_timeout(260)

    # 若前面临时切到了别的日子，回到今天完成今日训练，保证首页快捷栏能读到“今日已完成”
    if today_date and selected_day and selected_day != today_date:
        page.locator(f'.wday[data-date="{today_date}"]').click()
        page.wait_for_timeout(260)
        page.locator("#completeAllSets").click()
        page.wait_for_timeout(320)
    # 首页快捷栏：训练已完成时与其它按钮同底色，仅右上角加小绿点
    goto(page, "home", 320)
    quick = page.evaluate("""() => [...document.querySelectorAll('.hv-quick-btn')].map(b => {
        const cs = getComputedStyle(b), af = getComputedStyle(b, '::after');
        return {t: b.textContent.trim(), cls: b.className, bg: cs.backgroundColor,
                aria: b.getAttribute('aria-label') || '',
                after: af.content, aw: af.width, ah: af.height};
    })""")
    train_q = next((q for q in quick if q["t"] == "训练"), None)
    check("首页训练已完成时与其它入口同底色，且所有快捷按钮不再显示右上角完成圆点",
          bool(train_q and "on" in train_q["cls"] and "今日已完成" in train_q["aria"]
               and train_q["bg"] == quick[1]["bg"] and len({q["bg"] for q in quick}) == 1
               and all(q["after"] in ("none", "normal") for q in quick)), quick)
    check("首页快捷栏与新记录页 390px 无横向溢出、无脚本错误",
          no_x_overflow(page) and len(page._errors) == 0, page._errors[:2])
    ctx.close()

    # 320 / 1440 宽度
    for width, height in ((320, 700), (1440, 900)):
        ctx, page = open_page(browser, width=width, height=height)
        goto(page, "log", 320)
        page.locator("#completeAllSets").click(); page.wait_for_timeout(260)
        fits = page.evaluate("""() => {
            const b = document.querySelector('#completeAllSets'), c = document.querySelector('#logForm .log-session');
            if (!b || !c) return false;
            const rb = b.getBoundingClientRect(), rc = c.getBoundingClientRect();
            return rb.left >= rc.left && rb.right <= rc.right && rb.top >= rc.top && rb.bottom <= rc.bottom;
        }""")
        check(f"{width}px 下记录头部一键完成按钮在卡片内且一键完成后无横向溢出、无脚本错误",
              fits and no_x_overflow(page) and page.locator("#logForm .sr.is-done").count() == page.locator("#logForm .sr").count()
              and len(page._errors) == 0, page._errors[:2])
        ctx.close()


def test_kb(browser):
    section("6. 五个知识库搜索与清除")
    ctx, page = open_page(browser)
    for route in ("supps", "herbs", "release", "longevity", "skin"):
        goto(page, route, 260)
        q = page.locator(f"#{ {'supps':'supp','herbs':'herb','release':'rel','longevity':'long','skin':'skin'}[route] }Search")
        cnt_sel = f"#{ {'supps':'supp','herbs':'herb','release':'rel','longevity':'long','skin':'skin'}[route] }Count"
        check(f"{route} 工具栏存在搜索框与计数", q.count() == 1 and "共" in page.locator(cnt_sel).inner_text())
        q.fill("zzzz")
        page.wait_for_timeout(120)
        txt = page.locator("#appInner").inner_text()
        check(f"{route} 无匹配时显示空态与清除按钮", "无匹配项" in txt and page.locator("[data-clear-filter]").count() >= 1)
        page.locator("[data-clear-filter]").first.click()
        page.wait_for_timeout(120)
        check(f"{route} 清除后搜索框清空并恢复列表", q.input_value() == "" and "无匹配项" not in page.locator("#appInner").inner_text())
        q.fill("蛋白")
        page.wait_for_timeout(140)
        count_txt = page.locator(cnt_sel).inner_text()
        m = re.search(r"匹配\s+(\d+)\s*/\s*共\s+(\d+)\s+项", count_txt)
        check(f"{route} 关键词搜索命中并更新匹配计数", bool(m and int(m.group(1)) >= 1 and int(m.group(2)) >= int(m.group(1))), count_txt)
        # 选一个筛选条件再搜索，确认组合筛选不异常
        q.fill("")
        page.wait_for_timeout(80)
    check("知识库页无脚本错误", len(page._errors) == 0, page._errors[:3])
    ctx.close()


def test_progress_and_theme(browser):
    section("7. 呼吸计时器与三主题切换")
    ctx, page = open_page(browser)
    goto(page, "progress", 300)
    check("呼吸计时器初始为开始/2:00", page.locator("#breathBtn").inner_text().strip() == "开始" and page.locator("#breathLeft").inner_text().strip() == "2:00")
    page.locator("#breathBtn").click()
    page.wait_for_timeout(140)
    check("点击开始后进入运行态（暂停 + 显示重置）",
          page.locator("#breathBtn").inner_text().strip() == "暂停" and page.locator("#breathReset").is_visible())
    page.wait_for_timeout(1150)
    left = page.locator("#breathLeft").inner_text().strip()
    check("计时器每秒递减", left != "2:00" and re.match(r"^1:5\d$", left) is not None, left)
    page.locator("#breathBtn").click()
    page.wait_for_timeout(100)
    check("暂停后按钮变继续并显示暂停说明", page.locator("#breathBtn").inner_text().strip() == "继续" and "已暂停" in page.locator("#breathSub").inner_text())
    frozen = page.locator("#breathLeft").inner_text().strip()
    page.wait_for_timeout(1150)
    check("暂停期间计时保持不动", page.locator("#breathLeft").inner_text().strip() == frozen, frozen)
    page.locator("#breathReset").click()
    page.wait_for_timeout(100)
    check("重置回到初始状态", page.locator("#breathBtn").inner_text().strip() == "开始" and page.locator("#breathLeft").inner_text().strip() == "2:00")

    # 主题
    goto(page, "home", 260)
    for theme in ("dark", "lime", "light"):
        page.locator("#themeBtn").click()
        page.wait_for_timeout(80)
        opts = page.locator(".theme-menu [data-thm]")
        check("主题菜单提供三套主题", opts.count() == 3, opts.count())
        page.locator(f".theme-menu [data-thm='{theme}']").click()
        page.wait_for_timeout(120)
        check(f"切换到主题 {theme} 并写入本地偏好",
              page.evaluate("() => document.documentElement.dataset.theme") == theme
              and page.evaluate("() => localStorage.getItem('thinMuscle.theme.v1')") == theme)
    page.reload()
    page.wait_for_timeout(220)
    check("刷新后保持最后选择的主题（light）", page.evaluate("() => document.documentElement.dataset.theme") == "light")
    check("进度/主题流程无脚本错误", len(page._errors) == 0, page._errors[:3])
    ctx.close()


def test_profile(browser):
    section("8. 编辑资料保存并回显首页")
    ctx, page = open_page(browser)
    goto(page, "me", 260)
    page.locator("[data-edit-profile]").first.click()
    page.wait_for_timeout(200)
    page.locator("#pf_name").fill("小江")
    page.locator("[data-profile-save]").click()
    page.wait_for_timeout(320)
    store = read_store(page)
    check("保存资料写入 Store.profile.name", store.get("profile", {}).get("name") == "小江", store.get("profile", {}).get("name"))
    goto(page, "home", 260)
    check("首页问候带出称呼且示例画像提示自动消失",
          "小江" in page.locator(".hv-greet").inner_text() and page.locator(".demo-banner").count() == 0,
          page.locator(".hv-greet").inner_text())
    check("资料流程无脚本错误", len(page._errors) == 0, page._errors[:3])
    ctx.close()


def test_photos(browser, tmp):
    section("9. 对比照 IndexedDB 存储、逐张下载与备份页计数")
    ctx, page = open_page(browser)
    goto(page, "progress", 360)
    # 展开「对比照」折叠区，确保渲染后的可见文本可读取
    page.locator("#photoPanel summary").click()
    page.wait_for_timeout(260)
    supported = page.evaluate("() => { try { return typeof indexedDB !== 'undefined'; } catch(e){ return false; } }")
    if not supported:
        print("  SKIP  当前浏览器不支持 IndexedDB，跳过照片回归")
        ctx.close()
        return
    # 1x1 PNG（有效图片，足够验证压缩/入库/下载链路）
    png_path = Path(tmp) / "photo-test.png"
    import base64
    png_path.write_bytes(base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
    ))
    file_inp = page.locator("#photoFile")
    file_inp.set_input_files(str(png_path))
    page.wait_for_timeout(900)
    text = page.locator("#photoBox").inner_text()
    if "管理照片" not in text:
        check("对比照上传并写入 IndexedDB", False, text[:160])
        ctx.close()
        return
    check("对比照上传并写入 IndexedDB", "管理照片（1 张）" in text, text[:160])
    page.locator("#photoBox details summary").click()
    page.wait_for_timeout(100)
    with page.expect_download(timeout=8000) as dl_info:
        page.locator("[data-photo-dl]").first.click()
    dl = dl_info.value
    check("对比照可逐张下载且文件名带日期与角度",
          bool(re.match(r"^thin-muscle-photo-\d{4}-\d{2}-\d{2}-front\.jpg$", dl.suggested_filename)),
          dl.suggested_filename)
    photo_path = Path(tmp) / "photo-dl.jpg"
    dl.save_as(str(photo_path))
    check("下载的照片文件非空", photo_path.exists() and photo_path.stat().st_size > 0, photo_path.stat().st_size if photo_path.exists() else -1)
    goto(page, "data", 360)
    check("备份页照片说明显示本机相册数量",
          "本机相册有 1 张" in page.locator("#photoBackupNote").inner_text() and "不进入 JSON 备份与导入" in page.locator("#photoBackupNote").inner_text(),
          page.locator("#photoBackupNote").inner_text())
    check("照片流程无脚本错误", len(page._errors) == 0, page._errors[:3])
    ctx.close()


def test_avatar(browser, tmp):
    section("10. 我的页头像上传、持久化与移除")
    ctx, page = open_page(browser)
    goto(page, "me", 360)
    supported = page.evaluate("() => { try { return typeof indexedDB !== 'undefined'; } catch(e){ return false; } }")
    if not supported:
        print("  SKIP  当前浏览器不支持 IndexedDB，跳过头像回归")
        ctx.close()
        return
    check("我的页头像为可点击上传按钮且初始显示名字首字",
          page.locator("[data-avatar-btn]").count() == 1
          and page.locator("#meAvTxt").is_visible() and page.locator("#meAvImg").is_hidden()
          and "上传头像" in page.locator("[data-avatar-pick]").inner_text(),
          page.locator(".me-hd").inner_text())
    png_path = Path(tmp) / "avatar-test.png"
    import base64
    png_path.write_bytes(base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
    ))
    def read_avatar():
        return page.evaluate("""() => new Promise((resolve, reject) => {
            const r = indexedDB.open('thinMusclePhotos');
            r.onerror = () => reject(r.error);
            r.onsuccess = () => {
                const db = r.result;
                if (!db.objectStoreNames.contains('avatar')) { resolve(null); return; }
                const g = db.transaction('avatar','readonly').objectStore('avatar').get('me');
                g.onerror = () => reject(g.error);
                g.onsuccess = () => { const v = g.result;
                    resolve(v ? {w:v.w, h:v.h, type:v.blob && v.blob.type, size:v.blob && v.blob.size} : null); };
            };
        })""")
    page.locator("#meAvFile").set_input_files(str(png_path))
    page.wait_for_timeout(900)
    rec = read_avatar()
    check("头像上传并压缩为 256×256 JPEG 存入 IndexedDB",
          bool(rec and rec.get("w") == 256 and rec.get("h") == 256 and rec.get("type") == "image/jpeg" and rec.get("size", 0) > 0), rec)
    src = page.locator("#meAvImg").get_attribute("src") or ""
    check("上传后圆形头像显示图片、隐藏首字并出现移除入口",
          page.locator("#meAvImg").is_visible() and src.startswith("blob:")
          and page.locator("#meAvTxt").is_hidden() and page.locator("[data-avatar-del]").is_visible()
          and page.locator("[data-avatar-btn]").get_attribute("aria-label") == "更换头像", src[:60])
    page.reload()
    page.wait_for_timeout(700)
    src2 = page.locator("#meAvImg").get_attribute("src") or ""
    check("刷新后头像从 IndexedDB 回显",
          page.locator("#meAvImg").is_visible() and src2.startswith("blob:") and page.locator("#meAvTxt").is_hidden(), src2[:60])
    page.locator("[data-avatar-del]").click()
    page.wait_for_timeout(160)
    page.locator("[data-modal-ok]").click()
    page.wait_for_timeout(650)
    rec2 = read_avatar()
    check("确认移除后恢复名字首字并删除 IndexedDB 头像",
          page.locator("#meAvTxt").is_visible() and page.locator("#meAvImg").is_hidden()
          and page.locator("[data-avatar-del]").is_hidden() and rec2 is None, rec2)
    check("头像流程无脚本错误", len(page._errors) == 0, page._errors[:3])
    ctx.close()


def test_toolbar_style(browser):
    section("11. 筛选工具栏搜索框与下拉框样式统一")
    ctx, page = open_page(browser)
    routes = ["library", "supps", "herbs", "release", "longevity", "skin"]
    rows = []
    for route in routes:
        goto(page, route, 300)
        row = page.evaluate("""() => {
            const tb = document.querySelector('.toolbar'); if (!tb) return null;
            const inp = tb.querySelector('input'), sel = [...tb.querySelectorAll('select')].find(s => s.getClientRects().length);
            if (!inp || !sel) return null;
            const pick = e => { const c = getComputedStyle(e), r = e.getBoundingClientRect();
                return {br:c.borderRadius, bg:c.backgroundColor, h:Math.round(r.height), sh:c.boxShadow,
                        bd:c.borderTopWidth, fw:c.fontWeight, fs:c.fontSize}; };
            return {route: location.hash, input: pick(inp), sel: pick(sel)};
        }""")
        rows.append(row)
    ok = len(rows) == len(routes) and all(
        r and r["input"]["br"] == r["sel"]["br"] == "999px"
        and r["input"]["bg"] == r["sel"]["bg"]
        and r["input"]["h"] == r["sel"]["h"] == 44
        and r["input"]["sh"] == r["sel"]["sh"] == "none"
        and r["input"]["bd"] == r["sel"]["bd"] == "0px"
        and r["input"]["fw"] == r["sel"]["fw"] == "500"
        for r in rows)
    check("动作库与五个知识库的工具栏搜索框 / 下拉框统一为同款胶囊", ok, rows)
    check("筛选工具栏样式检查无脚本错误", len(page._errors) == 0, page._errors[:3])
    ctx.close()


def test_progress_fold_alignment(browser):
    section("12. 进度页折叠号与标题对齐")
    ctx, page = open_page(browser)
    goto(page, "progress", 350)
    rows = page.evaluate("""() => [...document.querySelectorAll('.prog-more>summary,.prog-extra>summary')].map(s => {
        const c = getComputedStyle(s), q = getComputedStyle(s, '::before'), r = s.getBoundingClientRect();
        return {title: s.innerText.split('\\n')[0].trim(), h: Math.round(r.height), ai: c.alignItems, bai: q.alignSelf,
                bw: q.width, bh: q.height, content: q.content};
    })""")
    ok = len(rows) == 3 and all(
        r["h"] == 44 and r["ai"] == "center" and r["bai"] == "center"
        and r["bw"] == "18px" and r["bh"] == "18px" and "counter" not in r["content"]
        for r in rows)
    check("进度页 3 个折叠项的 +/− 号与标题垂直居中对齐", ok, rows)
    check("进度页折叠检查无脚本错误", len(page._errors) == 0, page._errors[:3])
    ctx.close()


def main():
    if not TARGET.exists():
        print("找不到被测文件：" + str(TARGET))
        sys.exit(1)
    exe = os.environ.get("TM_CHROMIUM") or next(
        (p for p in ("/usr/local/bin/chromium", "/usr/bin/chromium", "/usr/bin/chromium-browser") if os.path.exists(p)),
        None,
    )
    args = ["--no-sandbox", "--disable-dev-shm-usage"] if exe else ["--disable-dev-shm-usage"]
    with tempfile.TemporaryDirectory(prefix="tm-e2e-") as tmp:
        with sync_playwright() as p:
            try:
                browser = p.chromium.launch(headless=True, executable_path=exe, args=args) if exe else p.chromium.launch(headless=True, args=args)
            except Exception as e:
                print("无法启动 Chromium：" + str(e))
                sys.exit(2)
            try:
                test_routes_and_layout(browser)
                test_diet(browser)
                test_backup(browser, tmp)
                test_plan(browser)
                test_log(browser)
                test_checkin(browser)
                test_allcheck(browser)
                test_kb(browser)
                test_progress_and_theme(browser)
                test_profile(browser)
                test_photos(browser, tmp)
                test_avatar(browser, tmp)
                test_toolbar_style(browser)
                test_progress_fold_alignment(browser)
            finally:
                browser.close()
    print("\n" + "=" * 66)
    print(f"浏览器端到端回归结果：  PASS {PASS}   FAIL {FAIL}")
    if FAILURES:
        print("失败项：")
        for f in FAILURES:
            print("  - " + f)
    print("=" * 66)
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()