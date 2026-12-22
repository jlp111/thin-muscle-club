/* 薄肌俱乐部 · 静态与语法回归（零依赖）
   用法：TZ=Asia/Shanghai node tests/verify-syntax.js
   检查：单文件自包含、内联脚本可解析、版本号同源、基础页面骨架完整。 */
const fs = require('fs');
const path = require('path');

const P = process.env.TM_TARGET
  ? path.resolve(process.env.TM_TARGET)
  : path.join(__dirname, '..', 'index.html');
const html = fs.readFileSync(P, 'utf8');

let pass = 0, fail = 0;
function ok(name, cond, extra) {
  if (cond) { pass++; console.log('  PASS  ' + name); }
  else { fail++; console.log('  FAIL  ' + name + (extra !== undefined ? '  → ' + String(extra).slice(0, 160) : '')); }
}

console.log('\n== 文件形态 ==');
ok('文件非空且包含完整 HTML 骨架', /<!doctype html>/i.test(html) && /<\/html>\s*$/i.test(html));
ok('无外部脚本引用 <script src>', !/<script\b[^>]*\bsrc\s*=/i.test(html));
ok('无外部样式表 <link rel=stylesheet>', !/<link\b[^>]*rel\s*=\s*["']?stylesheet/i.test(html));
ok('无 @import 拉取外部样式', !/@import\s+(url\()?["']?https?:/i.test(html));
ok('包含 viewport 元信息', /<meta\b[^>]*name=["']viewport["']/i.test(html));
ok('存在全局唯一导航容器 #app 与挂载点 #appInner', /id=["']app["']/.test(html) && /id=["']appInner["']/.test(html));

console.log('\n== 版本号 ==');
const mVer = html.match(/const\s+APP_VERSION\s*=\s*['"]([^'"]+)['"]/);
const mSpan = html.match(/id=["']ver["'][^>]*>([^<]+)</);
ok('APP_VERSION 常量存在', !!mVer, mVer && mVer[1]);
ok('页面版本号与 APP_VERSION 同源', !!(mVer && mSpan && mVer[1].trim() === mSpan[1].trim()), (mVer && mVer[1]) + ' vs ' + (mSpan && mSpan[1]));

console.log('\n== 内联脚本语法 ==');
const scripts = [...html.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi)];
ok('至少存在一个内联脚本', scripts.length >= 1);
let scriptBytes = 0, bad = 0;
scripts.forEach(function (m, i) {
  const attrs = m[1] || '';
  const code = m[2] || '';
  if (/type\s*=\s*["']application\/json/i.test(attrs)) return;
  scriptBytes += Buffer.byteLength(code, 'utf8');
  try {
    new Function(code);
  } catch (e) {
    bad++;
    console.log('    script[' + i + '] 语法错误：' + e.message);
  }
});
ok('全部内联脚本可被 JavaScript 引擎解析（共 ' + scripts.length + ' 段，' + Math.round(scriptBytes / 1024) + ' KB）', bad === 0);

console.log('\n== 关键保护字段 ==');
ok('仍使用 thinMuscle.* 持久化键前缀', /thinMuscle\.trainSys\.v1/.test(html));
ok('Schema.normalize 入口仍在', /normalize\s*[:(]/.test(html) && /const\s+Schema\s*=/.test(html));
ok('示例画像可在「我的 → 编辑资料」修改的注释仍在', /首次使用为中性示例值/.test(html));

console.log('\n' + '='.repeat(64));
console.log('静态与语法回归结果：  PASS ' + pass + '   FAIL ' + fail);
console.log('='.repeat(64));
process.exit(fail ? 1 : 0);