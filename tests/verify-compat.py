"""薄肌俱乐部跨浏览器兼容回归（Playwright：Chromium + Firefox）
用法：python3 tests/verify-compat.py
环境：需安装 playwright 与 firefox（PLAYWRIGHT_BROWSERS_PATH 可指向已下载内核）。
覆盖：12 视口 × 15 路由、三主题、主题/饮水/备份导出导入/周报 PNG/照片 IndexedDB、
      禁用 localStorage/IndexedDB、离线 file://、触控热区与移动端输入字号、旧 CSS 降级。
"""
import asyncio, base64, functools, http.server, json, threading
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
FILE_URL = (ROOT / 'index.html').as_uri()
HTTP_URL = ''  # 由 main() 里的临时本地服务写入
ROUTES = ['home','log','diet','care','me','progress','report','plan','library','data','supps','herbs','release','longevity','skin']
VIEWPORTS = [
    (320, 568, '320 小屏手机'), (360, 800, '360 安卓手机'), (375, 667, '375 iPhone SE'),
    (390, 844, '390 iPhone 14'), (430, 932, '430 大屏手机'), (768, 1024, '768 iPad 竖屏'),
    (820, 1180, '820 iPad Air'), (1024, 768, '1024 平板横屏'), (1280, 800, '1280 笔记本'),
    (1440, 900, '1440 桌面'), (1920, 1080, '1920 桌面'), (844, 390, '844 横屏手机'),
]
PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAIAAAAC64paAAAAFklEQVR4nGP8z8Dwn4EIwESMolGFlAkAABQAA/8B/MX4AAAAAElFTkSuQmCC')

async def nav(pg, route, wait=170):
    await pg.evaluate("window.scrollTo(0,0)")
    if route in ['home','log','diet','care','me']:
        await pg.evaluate("r=>document.querySelector('[data-tab=\"'+r+'\"]').click()", route)
    elif route in ['supps','herbs','release','longevity','skin']:
        await pg.evaluate("()=>document.querySelector('[data-tab=\"care\"]').click()")
        await pg.wait_for_timeout(60)
        await pg.evaluate("r=>document.querySelector('#appInner [data-tab=\"'+r+'\"]').click()", route)
    elif route in ['progress','plan','library','data']:
        await pg.evaluate("()=>document.querySelector('[data-tab=\"me\"]').click()")
        await pg.wait_for_timeout(60)
        await pg.evaluate("r=>document.querySelector('#appInner [data-tab=\"'+r+'\"]').click()", route)
    elif route == 'report':
        await nav(pg, 'progress', wait)
        await pg.evaluate("()=>document.querySelector('#appInner [data-tab=\"report\"]').click()")
    await pg.wait_for_timeout(wait)

async def make_context(browser, bname, w, h, **extra):
    kw = dict(viewport={'width': w, 'height': h}, device_scale_factor=1)
    if w < 768:
        kw['has_touch'] = True
        if bname == 'chromium':
            kw['is_mobile'] = True
    kw.update(extra)
    return await browser.new_context(**kw)

async def scan_browser(bname, browser):
    out = {'matrix': [], 'themes': [], 'issues': []}
    for w, h, label in VIEWPORTS:
        ctx = await make_context(browser, bname, w, h)
        pg = await ctx.new_page()
        errs, cerrs, externals = [], [], []
        pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        pg.on('console', lambda m: cerrs.append(m.text[:200]) if m.type == 'error' else None)
        def req(r):
            if not r.url.startswith((HTTP_URL.rsplit('/index.html', 1)[0], 'file:')) and not r.url.startswith('data:'):
                externals.append(r.url[:160])
        pg.on('request', req)
        await pg.goto(HTTP_URL)
        await pg.wait_for_timeout(260)
        theme0 = await pg.evaluate("document.documentElement.dataset.theme")
        bad = []
        small_inputs = {}
        for r in ROUTES:
            await nav(pg, r)
            info = await pg.evaluate("""()=>({
                route:document.body.dataset.route, sw:document.documentElement.scrollWidth, cw:document.documentElement.clientWidth,
                len:(document.querySelector('#appInner')?.innerText||'').trim().length,
                bad:/\\bNaN\\b|\\bundefined\\b|\\[object Object\\]/.test(document.querySelector('#appInner')?.innerText||''),
                nav: [...document.querySelectorAll('.mobile-nav button')].filter(b=>getComputedStyle(b).display!=='none'&&b.getBoundingClientRect().width>0).length
            })""")
            if info['sw'] > info['cw'] + 1 or info['bad'] or info['len'] < 20:
                bad.append({'route': r, **info})
            if w <= 430:
                small = await pg.evaluate("""()=>{
                    const out=[]; const vis=el=>{const r=el.getBoundingClientRect(),s=getComputedStyle(el); return r.width>0&&r.height>0&&s.visibility!=='hidden'&&s.display!=='none'};
                    document.querySelectorAll('#appInner input:not([type=hidden]),#appInner select,#appInner textarea').forEach(el=>{if(vis(el)){const fs=parseFloat(getComputedStyle(el).fontSize); if(fs<15.5) out.push((el.id||el.className||el.tagName)+':'+fs);}});
                    return [...new Set(out)];
                }""")
                for x in small:
                    small_inputs.setdefault(x, []).append(r)
        if bad or errs or cerrs or externals or (w <= 430 and small_inputs):
            out['issues'].append({'viewport': label, 'bad': bad, 'pageerrors': errs[:3], 'console_errors': cerrs[:3], 'external': externals[:3], 'small_inputs': small_inputs})
        out['matrix'].append({'viewport': label, 'theme': theme0, 'routes': len(ROUTES), 'bad': len(bad), 'pageerrors': len(errs), 'console_errors': len(cerrs), 'external': len(externals), 'small_inputs': len(small_inputs)})
        await ctx.close()

    # themes × routes at 390 & 1440
    for w, h in [(390, 844), (1440, 900)]:
        ctx = await make_context(browser, bname, w, h)
        pg = await ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        await pg.goto(HTTP_URL); await pg.wait_for_timeout(220)
        for th in ['dark', 'lime', 'light']:
            await pg.evaluate("t=>localStorage.setItem('thinMuscle.theme.v1',t)", th)
            await pg.reload(); await pg.wait_for_timeout(220)
            got = await pg.evaluate("document.documentElement.dataset.theme")
            bad = []
            for r in ROUTES:
                await nav(pg, r, 105)
                info = await pg.evaluate("({sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth})")
                if info['sw'] > info['cw'] + 1:
                    bad.append(r)
            out['themes'].append({'viewport': w, 'theme': th, 'applied': got, 'overflow': bad, 'errors': len(errs)})
            if got != th or bad:
                out['issues'].append({'theme_test': f'{w}/{th}', 'applied': got, 'overflow': bad, 'errors': errs[:2]})
        await ctx.close()
    return out

async def functional_suite(bname, browser):
    res = {}
    errors = []
    async def new_ctx(**extra):
        return await make_context(browser, bname, 390, 844, **extra)
    def hook(pg, tag):
        pg.on('pageerror', lambda e: errors.append(f'{tag}:pageerror:{str(e)[:220]}'))
        pg.on('console', lambda m: errors.append(f'{tag}:console:{m.text[:180]}') if m.type == 'error' and 'favicon' not in m.text else None)
    # main flow: theme, water, export, import, report
    ctx = await new_ctx(); pg = await ctx.new_page(); hook(pg, 'main')
    await pg.goto(HTTP_URL); await pg.wait_for_timeout(320)
    res['default_theme'] = await pg.evaluate("document.documentElement.dataset.theme")
    await pg.evaluate("document.querySelector('#themeBtn').click()"); await pg.wait_for_timeout(120)
    res['theme_menu'] = await pg.evaluate("[...document.querySelectorAll('[data-thm]')].map(b=>b.textContent.trim()+(b.getAttribute('aria-checked')==='true'?'*':''))")
    await pg.evaluate("document.querySelector('[data-thm=\"dark\"]').click()"); await pg.wait_for_timeout(130)
    res['choose_dark'] = await pg.evaluate("({theme:document.documentElement.dataset.theme,saved:localStorage.getItem('thinMuscle.theme.v1'),label:document.querySelector('#themeBtn').textContent.trim()})")
    await pg.reload(); await pg.wait_for_timeout(280)
    res['reload_dark'] = await pg.evaluate("document.documentElement.dataset.theme")
    await pg.evaluate("document.querySelector('#themeBtn').click()"); await pg.wait_for_timeout(100)
    await pg.evaluate("document.querySelector('[data-thm=\"light\"]').click()"); await pg.wait_for_timeout(120)
    res['back_light'] = await pg.evaluate("document.documentElement.dataset.theme")

    # water +250 / -250
    before = await pg.evaluate("JSON.stringify(Object.entries(localStorage).sort())")
    await pg.evaluate("document.querySelector('.ww-btns [data-water=\"250\"]').click()"); await pg.wait_for_timeout(160)
    after = await pg.evaluate("JSON.stringify(Object.entries(localStorage).sort())")
    await pg.evaluate("document.querySelector('.ww-btns [data-water=\"-250\"]').click()"); await pg.wait_for_timeout(160)
    res['water'] = {'changed': before != after, 'minus_back': await pg.evaluate("JSON.stringify(Object.entries(localStorage).sort())") == before}

    # backup export
    await nav(pg, 'data')
    dl_info = {'ok': False}
    try:
        async with pg.expect_download(timeout=5000) as di:
            await pg.evaluate("document.querySelector('#exp').click()")
        dl = await di.value
        path = await dl.path()
        txt = Path(path).read_text(encoding='utf-8') if path else ''
        obj = json.loads(txt) if txt else {}
        dl_info = {'ok': True, 'filename': dl.suggested_filename, 'chars': len(txt), 'keys': list(obj.keys())[:6]}
    except Exception as e:
        dl_info = {'ok': False, 'error': str(e).splitlines()[0][:160]}
    await pg.wait_for_timeout(320)
    dl_info['io_chars'] = await pg.evaluate("document.querySelector('#io')?.value.length||0")
    dl_info['fold_open'] = await pg.evaluate("!!document.querySelector('#ioFold')?.open")
    res['backup_export'] = dl_info

    # import preview + invalid JSON
    if dl_info.get('io_chars', 0) > 50:
        await pg.evaluate("document.querySelector('#ioFold').open=true")
        await pg.wait_for_timeout(80)
        await pg.evaluate("document.querySelector('#imp').click()"); await pg.wait_for_timeout(220)
        res['import_preview'] = await pg.evaluate("({show:document.querySelector('#importPreview').classList.contains('show'),text:(document.querySelector('#importPreview').innerText||'').slice(0,30)})")
        await pg.evaluate("document.querySelector('#impCancel')?.click()"); await pg.wait_for_timeout(80)
        await pg.evaluate("document.querySelector('#io').value='{bad'; document.querySelector('#imp').click()"); await pg.wait_for_timeout(200)
        res['import_invalid_err'] = await pg.evaluate("(document.querySelector('#io_err')?.innerText||'').slice(0,50)")
    else:
        res['import_preview'] = {'skipped': True}

    # weekly report image (canvas)
    await nav(pg, 'report')
    await pg.evaluate("document.querySelector('#jr_export').click()"); await pg.wait_for_timeout(450)
    res['report_sheet'] = await pg.evaluate("""()=>{const s=document.querySelector('#reportSheet'); if(!s) return {exists:false}; const im=s.querySelector('img'); return {exists:true, img:!!im, w:im?im.naturalWidth:0, h:im?im.naturalHeight:0};}""")
    await pg.evaluate("document.querySelector('[data-sheet-close]')?.click()"); await pg.wait_for_timeout(120)
    await ctx.close()

    # photo IndexedDB (http)
    ctx = await new_ctx(); pg = await ctx.new_page(); hook(pg, 'photo')
    await pg.goto(HTTP_URL); await pg.wait_for_timeout(300)
    await nav(pg, 'progress', 300)
    res['idb_supported'] = await pg.evaluate("Photos.supported()")
    try:
        await pg.set_input_files('#photoFile', files=[{'name':'test.png','mimeType':'image/png','buffer':PNG}])
        await pg.wait_for_timeout(1000)
        res['photo_upload'] = await pg.evaluate("({imgs:document.querySelectorAll('#photoBox img').length,text:(document.querySelector('#photoBox').innerText||'').slice(0,60)})")
        await pg.reload(); await pg.wait_for_timeout(300); await nav(pg, 'progress', 450)
        res['photo_persist'] = await pg.evaluate("({imgs:document.querySelectorAll('#photoBox img').length,text:(document.querySelector('#photoBox').innerText||'').slice(0,60)})")
    except Exception as e:
        res['photo_upload'] = {'error': str(e).splitlines()[0][:160]}
    await ctx.close()

    # localStorage blocked
    ctx = await new_ctx(); pg = await ctx.new_page(); hook(pg, 'nostorage')
    await pg.add_init_script("""(()=>{const t=()=>{throw new Error('storage blocked')}; try{Storage.prototype.getItem=t;Storage.prototype.setItem=t;Storage.prototype.removeItem=t;}catch(e){}})();""")
    await pg.goto(HTTP_URL); await pg.wait_for_timeout(400)
    res['no_storage'] = await pg.evaluate("({len:(document.querySelector('#appInner')?.innerText||'').trim().length,hasHome:(document.querySelector('#appInner')?.innerText||'').includes('今日'),toast:(document.querySelector('.toast')?.innerText||'').slice(0,40)})")
    await ctx.close()

    # IndexedDB blocked
    ctx = await new_ctx(); pg = await ctx.new_page(); hook(pg, 'noidb')
    await pg.add_init_script("try{Object.defineProperty(window,'indexedDB',{value:undefined,configurable:true});}catch(e){}")
    await pg.goto(HTTP_URL); await pg.wait_for_timeout(300); await nav(pg, 'progress', 420)
    res['no_idb'] = await pg.evaluate("({supported:Photos.supported(),text:(document.querySelector('#photoBox')?.innerText||'').slice(0,60),len:(document.querySelector('#appInner')?.innerText||'').trim().length})")
    await ctx.close()

    # offline file://
    ctx = await new_ctx(offline=True); pg = await ctx.new_page(); hook(pg, 'offline')
    reqs = []
    pg.on('request', lambda r: reqs.append(r.url[:100]))
    try:
        await pg.goto(FILE_URL); await pg.wait_for_timeout(400)
        res['offline_file'] = await pg.evaluate("({len:(document.querySelector('#appInner')?.innerText||'').trim().length,theme:document.documentElement.dataset.theme,hasHome:(document.querySelector('#appInner')?.innerText||'').includes('今日')})")
        res['offline_file']['nonfile_requests'] = [u for u in reqs if not u.startswith('file:') and not u.startswith('data:')]
    except Exception as e:
        res['offline_file'] = {'error': str(e).splitlines()[0][:160]}
    await ctx.close()
    res['errors'] = errors
    return res

async def touch_audit(bname, browser):
    ctx = await make_context(browser, bname, 390, 844)
    pg = await ctx.new_page(); await pg.goto(HTTP_URL); await pg.wait_for_timeout(300)
    small = []
    inputs = {}
    for r in ROUTES:
        await nav(pg, r)
        s = await pg.evaluate("""()=>{
          const vis=el=>{const s=getComputedStyle(el),r=el.getBoundingClientRect();return s.display!=='none'&&s.visibility!=='hidden'&&r.width>0&&r.height>0};
          const out=[];
          document.querySelectorAll('button, a[href], input:not([type=hidden]), select, textarea, summary, [role=button]').forEach(el=>{
            if(!vis(el)||!el.closest('#appInner')&&!el.closest('header')&&!el.closest('.mobile-nav')&&!el.closest('.toast')) return;
            const r=el.getBoundingClientRect(); if(r.width>=43.5&&r.height>=43.5) return;
            const cls=el.className.toString(); const tag=el.tagName;
            if(tag==='A' && !cls && el.closest('p,li,details,.small')) return; // inline text link exemption
            const a=getComputedStyle(el,'::after'); let exempt=''; let ah=0, aw=0;
            if(a.content!=='none'&&a.position==='absolute'){ ah=parseFloat(a.height)||0; aw=parseFloat(a.width)||0; }
            if(ah>=43.5 || (el.closest('.theme-btn,.privacy-btn,.tag.act-link') && a.content!=='none')) exempt='pseudo';
            const iu=el.closest('.input-unit'); if(iu && iu.getBoundingClientRect().height>=43.5) exempt='container';
            if(!exempt) out.push({tag,cls:cls.slice(0,28),w:Math.round(r.width),h:Math.round(r.height),name:(el.getAttribute('aria-label')||el.innerText||'').trim().slice(0,14),after:ah||undefined});
          });
          document.querySelectorAll('#appInner input:not([type=hidden]),#appInner select,#appInner textarea').forEach(el=>{
            if(!vis(el))return; const fs=parseFloat(getComputedStyle(el).fontSize); if(fs<15.5) out.push({tag:el.tagName,fs,id:el.id||el.className});
          });
          return out;
        }""")
        for x in s:
            key = json.dumps(x, ensure_ascii=False, sort_keys=True)
            small.append((r, x))
    seen = set(); uniq = []
    for r, x in small:
        k = json.dumps(x, ensure_ascii=False, sort_keys=True)
        if k not in seen:
            seen.add(k); uniq.append({'route': r, **x})
    await ctx.close()
    return uniq

async def legacy_css_check(browser):
    s = (ROOT / 'index.html').read_text(encoding='utf-8')
    lines = s.split('\n')
    out = []
    for i, l in enumerate(lines):
        if 'color-mix' in l:
            out.append(l)
    # remove only the declaration line containing color-mix; fallback declarations remain
    clean = '\n'.join(l for l in lines if 'color-mix' not in l)
    p = Path('/tmp/compat-nocolormix.html'); p.write_text(clean, encoding='utf-8')
    ctx = await make_context(browser, 'chromium', 390, 844)
    pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:180]))
    await pg.goto(p.as_uri()); await pg.wait_for_timeout(350)
    info = await pg.evaluate("""()=>{const hv=document.querySelector('.home-stage .hv'), ic=document.querySelector('.hv-ic'); return {hvBg:hv?getComputedStyle(hv).backgroundColor:'', hvImg:hv?getComputedStyle(hv).backgroundImage.slice(0,30):'', icBg:ic?getComputedStyle(ic).backgroundColor:'', sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth};}""")
    await ctx.close()
    return {'removed_lines': len(out), 'info': info, 'errors': errs}

def start_server():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f'http://127.0.0.1:{srv.server_address[1]}/index.html'

async def main():
    global HTTP_URL
    srv, HTTP_URL = start_server()
    results = {}
    async with async_playwright() as p:
        for bname, bt in [('chromium', p.chromium), ('firefox', p.firefox)]:
            kw = {'headless': True}
            if bname == 'chromium' and Path('/usr/local/bin/chromium').exists():
                kw['executable_path'] = '/usr/local/bin/chromium'; kw['args'] = ['--no-sandbox']
            try:
                browser = await bt.launch(**kw)
            except Exception as e:
                print(f'== {bname} skipped: {str(e).splitlines()[0][:120]} ==', flush=True)
                continue
            print(f'== {bname} {browser.version} ==', flush=True)
            r = {}
            r['matrix'] = await scan_browser(bname, browser)
            print(' matrix done', flush=True)
            r['functional'] = await functional_suite(bname, browser)
            print(' functional done', flush=True)
            r['touch_small'] = await touch_audit(bname, browser)
            print(' touch done', flush=True)
            if bname == 'chromium':
                r['legacy_css'] = await legacy_css_check(browser)
            results[bname] = r
            await browser.close()
    srv.shutdown()
    out = ROOT / 'docs/ui-refactor/compat-results.json'
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'saved {out}')

if __name__ == '__main__':
    asyncio.run(main())