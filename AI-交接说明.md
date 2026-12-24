# 薄肌俱乐部 v4.14 工作目录（当前版本 v5.32）· 给 AI 的交接说明

> 本文写给**接过这个项目的 AI 或开发者**。读完这一页，你应该知道：它是什么、
> 哪些东西不能动、代码在哪、要改某个功能该动哪一段、改完怎么验证。
> 面向普通用户的使用说明见 `README.md`。

---

## 0. 一页速览

| 项 | 值 |
|---|---|
| 项目 | 薄肌俱乐部（ThinMuscle）—— 个人训练与身体档案，单文件离线 Web 应用 |
| 版本 | `v5.32`（2026-12-24，吸收「精密仪器」式数据呈现：饮食宏量四环与实时汇总、桌面训练记录双列、周报大读数、PR 卡重排，不换纸本与水彩；目录名沿用 v4.14）；历史记录 `v5.31`、`v5.30`、`v5.29`、`v5.28`、`v5.27`、`v5.26`、`v5.25`、`v5.24`、`v5.23`、`v5.22`、`v5.21`、`v5.20`、`v5.19`、`v5.18`、`v5.17`、`v5.16`、`v5.15` … `v5.0`、`v4.14` |
| 唯一运行时文件 | `index.html`（约 1,526,303 字节 / 15,334 行；`<style>` 9–5022 行，主脚本 5022–15334 行；行号随版本漂移，优先按函数名搜索） |
| 技术栈 | 纯原生 HTML + CSS + JavaScript，无框架、无构建、无依赖、无网络请求 |
| 数据 | 主数据在 `localStorage`（主库 `thinMuscle.trainSys.v1`），可导出 / 导入 JSON；**对比照与头像单独存本机 IndexedDB `thinMusclePhotos`（photos / avatar 两个 store），不进 JSON** |
| 主题 | 3 套：墨蓝 `dark` / 野径 `lime` / 纸本 `light`（默认） |
| 页面 | 底部 5 个主 tab（今日 / 记录 / 饮食 / 养护 / 我的）+ 10 个二级页（共 15 路由） |
| 内置数据 | 动作 90（健身房全套 82 个）· **食物 149**（6 类，带 `alias` 别名与 `serv` 常用份量）· 补剂 17 · 中医 11 · 松解 17 · 抗衰 20 · 护肤 17 |
| 验证 | `sh tests/run.sh`：逻辑回归 68 / 68、静态语法 13 / 13、Playwright 端到端 169 / 169（Chromium，320/390/1440，三主题）通过；jsdom 脱敏回归缺依赖时明确跳过；验收记录见 `docs/ui-refactor/v5.5-验收记录.md`（§32 为 v5.32） |

---

## 1. 它是什么

一句话：**一条「薄肌不是减脂」路线的个人训练日志**——体重可以不动甚至上升，
只要体脂在降、围度在收、力量在涨。

和常见减脂 App 的差异（设计时有意为之，改功能时别把它改回去）：

- 成功标准看体脂/围度/力量，体重只是参考；
- 记录粒度是**逐组**（重量 × 次数），**组就是行**；
- 训练建议按昨夜睡眠与历史表现**自动减量**（Epley e1RM 比较）；
- 饮食目标是**训练日 / 休息日双档**，附吃练匹配度与油盐判定；
- 所有数据只落本地，可导出、可导入、可回滚。

---

## 2. 硬约束（不要破坏）

1. **单文件、零依赖、可离线**。全部 HTML/CSS/JS 在 `index.html` 里。
   不引 CDN、不引网络字体、不加构建步骤。唯一的"外链"是动作演示图（加载失败自动隐藏）。
2. **数据键名不能改**：`thinMuscle.trainSys.v1`（主库）、`thinMuscle.theme.v1`、
   `thinMuscle.tab.v1`、`thinMuscle.logDraft.v1`、`thinMuscle.backup.v1.<时间戳>`。
   键名是历史遗留，改了老用户数据就读不到。
3. **任何动态拼进 HTML 的字符串必须过 `esc()`**（在 UI 模块里）。用户输入/导入数据均不可信。
4. **颜色只用 CSS 变量**（`var(--txt-1)` 之类），不要写死 `#hex`。三套主题（墨蓝 / 野径 / 纸本）靠变量切换，
   写死颜色会在其它主题里瞎掉。唯一的字面色只允许出现在主题定义块与控制条自己里。
5. **`Schema.normalize()` 是新字段的入口**。任何要持久化的新字段必须同步加进白名单，
   否则用户改个名字保存一次就静默丢失。已在 4.10 踩过（fat/carb/sodium 必须同时进
   foods 与 diet 两处白名单）。
6. **移动端优先**：320px 起无横向溢出；触控目标 ≥32px（偏好 44px）；输入框字号 16px
   （否则 iOS 聚焦会强制放大整页）。这几条是 v4.11–v4.12 的实测结论，别改回去。
7. **版本号两处必须同源**：`const APP_VERSION`（主脚本顶部）与 HTML 的 `<span id="ver">`
   当前都写 `v5.32`，`tests/verify-syntax.js` 会断言两者一致；不要只改一处。
8. **内容有立场**：知识库带 A/B/C/D 证据等级、禁忌提醒与「请先就医」边界；
   不写"治愈/保证"式文案；方剂类只做溯源科普。改内容时保持这个口吻。

---

## 3. 怎么运行

双击 `index.html` 即可。或者：

```bash
python3 -m http.server 8000      # 访问 http://localhost:8000/index.html
```

不需要 `npm install`，不需要构建。建议 Chrome / Edge / Safari 最新版。

数据存在浏览器本地。换设备用「我的 → 备份与设置」导出 / 导入 JSON：导出只有真正触发下载后才记为已备份；导入可直接选 JSON 文件或展开高级区粘贴，先预览再确认。对比照在 IndexedDB，不随 JSON 导出导入，需在「管理照片」逐张保存。
首次打开是内置的中性示例画像（30 岁 / 175cm / 67kg / 体脂 20%），若尚未改过资料，首页会显示示例画像提示卡。

---

## 4. 文件地图

```
薄肌俱乐部-v4.14/
├── index.html                    ★ 主应用（唯一运行时文件）
├── README.md                     用户向的项目说明
├── AI-交接说明.md                本文件（面向 AI）
├── LICENSE                       MIT + 免责声明
├── LICENSES.md                   第三方资源与许可台账
├── profile.local.example.js      可选：文件级预置画像模板（复制成 profile.local.js 用）
├── soft-discipline-design-philosophy.md   设计哲学
├── fat-loss-plan-women.html      独立页面：女性减脂计划表（不依赖 index.html）
├── docs/                         历史文档与验收记录；docs/images/ 是 README 配图（v4.14 示例数据截图，不参与运行）；当前截图在 docs/ui-refactor/shots/
├── tests/                        回归脚本（verify-logic.js / verify-syntax.js / verify-e2e.py / run.sh 等）
└── tools/                        内容清单与基线数据（迁移时用于「内容零丢失」比对）
```

`docs/` 中的早期文字文档面向旧版本，仅供溯源；`docs/ui-refactor/v5.5-验收记录.md` 持续追加到 v5.32。
`tests/verify-logic.js` 保留 68 条断言；`tests/verify-syntax.js` 为 v5.16 新增零依赖静态/语法检查；`tests/verify-e2e.py` 为 v5.16 新增 Playwright 端到端回归（v5.26 增至 169 项，v5.32 仍为 169 项；v5.32 起训练记录相关用例会按周计划选择含负重动作的日期，不再写死动作名/日期）；`tests/run.sh` 是统一入口。
`tests/verify-dom.js` / `verify-integration.js` / `verify-visual.js` 的 DOM 契约停留在旧版，不再默认执行；`verify-privacy.js` 需要可选依赖 jsdom，缺失时退出码 2 并由 `run.sh` 明确跳过。
**改主程序时以 `index.html`、`README.md` 与本文件顶部速览为准**。

---

## 5. 架构地图

`index.html` 的结构：

| 段 | 行号（约） | 说明 |
|---|---|---|
| `<style>` | 9–5111 | 全部 CSS：令牌、组件、三套主题、响应式；v5.29 改单行步进器并新增末尾移动端层，v5.30 补紧凑完成按钮，v5.31 日期字段改 data-dtype 选择器，v5.32 末尾追加宏量环 / 桌面双列 / 周报与 PR 卡样式（搜 `v5.30` / `v5.31` / `v5.32`） |
| `<body>` 骨架 | 5022–5049 | 页头、`#app`、`#appInner`、底部导航、弹层容器 |
| 主脚本 | 5022–15334 | 全部逻辑与渲染（行号随改动漂移，按函数名/模块注释搜） |

主脚本里按 IIFE 模块组织，顺序即依赖顺序（靠前的被靠后的调用）：

| 模块 | 行号 | 职责 |
|---|---|---|
| `Util` | 2964 | 日期口径（本地日）、克隆、id 等小工具 |
| `DatePick` / `TimePick` | 2964 段内 | 自绘日历 / 时间弹层（拦掉原生 date/time 控件；时间弹层有 22:30/23:00/07:00 等快捷项） |
| `KbData` | 3593 | **全部内置内容**：动作（`DEFAULT_LIBRARY` 3599）、**食物（`DEFAULT_FOODS` 4304，149 条）**、补剂、中医、松解、抗衰、护肤；`TARGET_LOCK` 在 3452 |
| `Schema` | 4999 | `normalize()`：导入/加载时的字段白名单与兜底（新字段必进这里） |
| `Store` | 3592 段后（`Schema` 之后） | 主库读写、滚动备份、迁移、损坏抢救 |
| `Library` | 5539 | 动作库分类与索引 |
| `Scn` | 5571 | 场景系统（健身房/居家/户外 × 器械档） |
| `Plan` | 5772 | 周计划与今日安排 |
| `Log` | 5844 | 逐组训练记录；v4.13 新增 `update / records / prCheck` |
| `Progress` | 5924 | 体测趋势、`avg7`、`assessPlateau`、`assessMaintain` |
| `Diet` | 6117 | 饮食条目、`match()` 吃练匹配（含油盐判定） |
| `Profile` | 6217 | 画像读写与活动系数（5 档） |
| `Body` | 6339 | 睡眠 / 柔韧 / 舌象；v4.13 新增 `dayList/dayOf/daySet/waterTarget/sleepRegularity` |
| `Foods` | 6411 | v4.13 重写：`list(q)`（name+alias 搜索、前缀优先）、`add`（去重入「我的食物」）、`byId/catLabel/recent/CATS` |
| `Adapt` | 6484 | 自适应引擎（吞吐规则 + v4.13 RPE 规则） |
| `Photos` | 6585 | v4.13：IndexedDB 对比照（`compress(file,maxSide)` 长边 ≤1080 JPEG 0.82） |
| `Milestones` | 6646 | v4.13：6 项里程碑（`list()` 返回 `{k,name,desc,ok,prog,note}`） |
| `Insights` | 6695 | v4.13：首页「今日 3 件事」确定性规则（`today()` 最多 3 条，带 `to` 跳转） |
| `Supplements` / `Herbs` / `Release` / `Longevity` / `Skin` / `Care` | 6748 起 | 五个养护模块 + 养护页聚合 |
| `Theme` | 搜 `const Theme` | 三主题切换（墨蓝 `dark` / 野径 `lime` / 纸本 `light`，默认 `light`） |
| `UI` | 主脚本后半 | 路由、渲染、事件、几乎所有页面函数（行号漂移，按函数名搜索） |

`UI` 内部关键锚点（按名称搜索，不要按旧行号定位）：

| 名称 | 用途 |
|---|---|
| `APP_VERSION` | 版本号（与 HTML `<span id="ver">` 保持同源） |
| `TAB_GROUPS` / `SUB_OF` | 底部 5 tab 定义；二级页归属 |
| `Pages` | 15 个页面的渲染函数登记表（`home/care/me/plan/library/log/diet/progress/report/supps/herbs/release/longevity/skin/data`） |
| 首页新块 | 搜 `todayTipsHTML` / `homeWellHTML` / `refreshHomeMetrics` / `.demo-banner` | 今日 3 件事 / 每日状态 / Hero 两项指标 / 示例画像提示 |
| 饮食新块 | 搜 `fillDay` / `clearMealForm` / `fillFromMeal` / `updateHungryHint` / `openFoodSheet` | 整日回填 / 多餐保存 / 复制昨天·上次 / 实时合计 / 食物弹窗 |
| 备份新块 | 搜 `exportJSON` / `previewImportJSON` / `#impFile` / `[data-photo-dl]` | 非破坏性导出、文件选择导入预览、照片逐张下载 |
| 计划 / 知识库 | 搜 `#ed_search` / `#planWeekFold` / `renderKBList` / `searchInput` | 单日编辑筛选、周表折叠、五知识库搜索 |
| `esc()` / `rich()` | HTML 转义、受限富文本 |
| `GLOSSARY` | 7131 | 术语对照表（概览页底部折叠） |
| `DS2` / `DS` | 7650 / 7667 | 动作演示图映射（外链，失败自动隐藏） |
| `assessPace` | 3178 | 减重速度安全阈值（每周 0.5–1 kg） |
| `assessScope` | 3230 | BMI 分层与适用边界（孕哺/未成年/慢病→先就医） |
| `assessPlateau` | 5496 | 平台期排查（近 14 天 <0.3kg 判定停滞） |
| `assessMaintain` | 5560 | 维持期 + 警戒线（目标 +3kg，用历史最低判「到过目标」） |
| `Art` / `Art.ART` | 9510 / 9517 | v5.28：14 张三主题通用的透明 WebP 水彩插图（base64 内嵌），`Art.svg(kind)` 返回 `<img class="art-img">`，未知 kind 回落 `generic` |
| `TopicArt` / `THEMES` / `ART` / `IMG` | 14144 起 | v5.28：七类主题静物重绘为 144×144 透明 WebP；`TopicArt.art(topic,size,x)` 按 `IMG` 归并引用，加载失败仍回退同尺寸内联 SVG；无匹配不渲染 |

---

## 6. 数据模型

主库一个键：`thinMuscle.trainSys.v1`，值是 `DEFAULT_DATA` 形状的对象：

```
{
  profile:   {age, sex, height, weight, bodyfat, goal, goalWeight, activity, tdee, ...},
  library:   [ ...90 个动作 ],
  plan:      { 周计划 },
  logs:      [ 训练记录（逐组；entries[] 新增 rpe(1-10|null)、pr(bool)） ],
  metrics:   [ 体测：weight/bodyfat/waist/flex/sleep + v4.13 围度 chest/hip/arm/thigh（可 null） ],
  diet:      [ 饮食记录（meals[]: name/food/wt/kcal/pro/carb/fat/fid 等） ],
  dayState:  [ v4.13 每日状态：{id,date,water(ml),energy(1-5|null),stress(1-5|null)}，同一天 upsert ],
  supps:     [ 补剂勾选 ],
  foods:     [ 自定义/内置食物（含 kcal/protein/fat/carb/sodium + v4.13 cat 白名单 / alias 别名 / serv 常用份量） ],
  herbs:     [ 中医 ],
  releases:  [ 松解 ],
  longevity: [ 抗衰 ],
  skincare:  [ 护肤 ],
  sleep:     [ 睡眠：hours/quality/bedtime + v4.13 wake ]
  steps:     [ 每日步数 NEAT ],
  flex:      [ 柔韧 ],
  tongue:    [ 舌象 ],
  journal:   [ 日记 ],
  removedBuiltin: [ 用户删掉的内置动作 id（合并内置时尊重） ],
  ...
}
```

其它键：

- `thinMuscle.theme.v1` —— 当前主题（`dark|lime|ember|light`）
- `thinMuscle.tab.v1` —— 上次所在 tab（sessionStorage）
- `thinMuscle.logDraft.v1` —— 训练记录草稿（未保存自动恢复）
- `thinMuscle.backup.v1.<时间戳>` —— 滚动备份，最多保留若干份
- IndexedDB `thinMusclePhotos`（库）/ `photos`（store，keyPath `id`）—— v4.13 对比照，**仅本机，不进 JSON 导出/导入**；字段大致 `{id, ts, date, pose, blob}`

v4.13 注意两处易踩的坑：
- **`f_milk / f_sweetpotato / f_spinach / f_almond` 曾被一条「下架清理」迁移按 id 删除**（Store 初始化里 `REMOVED_FOOD_IDS`）。v4.13 重新收录这 4 条时把清单缩成只剩 `['f_tofu']`，否则每次开页都会被静默删掉、149 变 145。以后加食物不要复用这几个历史 id 以外的黑名单 id。
- `Log.prCheck(entries, excludeId)` 只在**打破已有纪录**时返回命中，**首练不算 PR**；编辑旧记录时传自己的 id 排除自身。

**改数据结构时的固定动作**：

1. `Schema.normalize()` 里加字段（带类型兜底与默认值）；
2. `DEFAULT_DATA` 里加默认值（若是数组/对象）；
3. 若有「删除黑名单」之类逻辑，同步处理；
4. 老备份仍能导入（normalize 幂等、缺字段补默认）。

---

## 7. 路由与页面

- 路由用 hash：`#/home`、`#/log`、`#/diet`、`#/care`、`#/me`、
  `#/progress`、`#/report`、`#/plan`、`#/library`、`#/supps`、`#/herbs`、
  `#/release`、`#/longevity`、`#/skin`、`#/data`
- 底部 5 个主 tab 由 `TAB_GROUPS` 渲染；二级页挂靠关系在 `SUB_OF`
- 新增一个 tab 需要动：`TAB_GROUPS` + `Pages`（再确认 `SUB_LABEL`）
- 页面渲染函数都在 `UI` 里，函数名 = 路由名（`home()`、`log()` …）

---

## 8. 视觉规范（改样式前读）

- **令牌起点**：`:root` 块在第 38 行起；各主题覆盖块在 186（lime）/ 249（ember）/ 328（light）。
  当前约有 91 个自定义属性、约 1500 处 `var()` 引用。
- **字号梯度**：`--fs-xs` 12px … `--fs-md` 14px；移动端正文 15px（`@media (max-width:767px)`）。
- **触控**：`--h-ctrl` / `--h-row` 在 `pointer:coarse` 下为 44px；
  小按钮（`theme-btn` / `subback`）靠 `::after` 扩热区，不靠把盒子撑大。
- **输入框**：移动端 `font-size:16px`（避免 iOS 聚焦缩放）；
  外层 `.input-unit` / `.stepper` 不描边，只由容器出一层框。
- **v4.13 区块**：`<style>` 末尾有一整段 `/* v4.13 — 记录减负 / 证据链 / 训练闭环 / 今日洞察 */`，集中放新组件样式
  （`.meal-tools/.meal-chip`、`.portion-row/.portion-chip`、`#sheetList` 覆盖、`.food-chip/.food-cat-title`、
  `.rpe-row/.rpe-chip/.rpe-hint`、`.pr-badge/.hist-ops/.hist-det`、`.shape-ratios/.shape-tile/.girth-grid/.girth-tile`、
  `.photo-tools/.pc-grid/.pc-img`、`.sleep-reg`、`.breath-box/.breath-orb` + `@keyframes brIn/brHold/brOut`、
  `.tips/.tip-row/.tip-n/.tip-tag`、`.well-water/.ww-*/.well-lvl/.wl-*`、`.ms-grid/.ms-card`、`.report-sheet/.report-img-wrap`）。
  颜色全部走既有令牌：`--accent` 只表达可交互，`--st-*` 表达判定，分类色用 `--cat-3/4/5/7/8`（围度图 `s-chest` 等）。
- **导航**：桌面用顶部 tabs，移动端用底部固定导航（`.mobile-nav`，`--pad-nav:60px`）。
  `body.is-mobile` 由 JS 加；移动端页头（品牌 + 主题胶囊 + `env(safe-area-inset-top)`）、
  底栏安全区、日期 / 时间展示层的样式都在样式表**末尾的 v4.12 区块**里（行号会漂，按注释搜）。
  日期 / 时间字段的可见文本由 `decorateDTFields()`（`markWideFields` 内调用）以
  `.dt-wrap > .dt-val + .dt-ic` 叠层渲染，原 `input` 仍是唯一 value / change 来源。

---

## 9. 常见改动该改哪里

| 想做的事 | 改哪里 |
|---|---|
| 加一个动作 | `KbData` 的 `DEFAULT_LIBRARY`（3268 起）；场景归属看 `SCENE_TAGS`（4484） |
| 改动作演示图链接 | `DS2`（7650，静态 jpg）或 `DS`（7667，动画 gif） |
| 加一个食物 | `KbData` 的 `DEFAULT_FOODS`（3973 起），记得带 `fat/carb/sodium` |
| 加一条补剂/中医/松解/抗衰/护肤 | 对应 `DEFAULT_*`（3761 / 3894 / 4009 / 4135 / 4286） |
| 改目标热量/蛋白口径 | `TARGET_LOCK`（3121 附近）、`Diet` 模块、`Profile` 模块 |
| 改活动系数档位 | `ACT` 表（约 3145）：`{sed:1.2, light:1.375, mid:1.55, high:1.725, max:1.9}` |
| 改减重速度判定 | `assessPace`（3178） |
| 改平台期/维持期判定 | `assessPlateau`（5496）/ `assessMaintain`（5560） |
| 改主题配色 | `:root` 与 `html[data-theme="..."]` 块；同时看 `Theme.SWATCH`（6192） |
| 改底部导航 / 二级页归属 | `TAB_GROUPS` / `SUB_OF`（6422–6440） |
| 加一个页面 | 写 `function xxx(){...}` → 登记进 `Pages` → 在 `TAB_GROUPS` 或 `SUB_OF` 挂上 |
| 改版本号 | `APP_VERSION`（UI 模块顶部） |
| 改主题配图 | `ART` / `IMG`（每主题一张静物图的 data URI，尺寸 160×160） |
| 改免责/边界文案 | `assessScope`（3230 附近）与 README 的免责声明 |
| 加食物 | `DEFAULT_FOODS`（4304）；字段 `{id,cat,name,kcal,protein,fat,carb,sodium,per,serv,alias}`，cat 只能是 `protein/carb/produce/drink/snack/waimai/custom/other` |
| 改今日建议规则 | `Insights`（6695 附近）的 `today()`，规则顺序即优先级，最多 3 条 |
| 改饮水目标 | `Body.waterTarget()`（6339 段内，体重×35ml 取整到 50，最低 1500） |
| 改里程碑 | `Milestones.list()`（6646 附近），`k/name/desc/ok/prog/note` |
| 改周报图片 | `buildReportCanvas()` / `showReportImage()`（UI 内，搜 `function buildReportCanvas`），720×1220 PNG |
| 改围度图表刻度 | `renderChart()` 搜 `gBounds`（围度图用共享真实 cm 刻度，核心图仍是 0-100% 相对刻度） |

---

## 10. 验证（改完请跑）

**语法**（最快，几秒）：

```bash
node -e "
const fs=require('fs');const h=fs.readFileSync('index.html','utf8');
const re=/<script(?![^>]*src=)[^>]*>([\s\S]*?)<\/script>/g;let m,i=0,bad=0;
while((m=re.exec(h))){i++;try{new Function(m[1])}catch(e){bad++;console.log('#'+i+' '+e.message)}}
console.log('scripts='+i+' err='+bad);"
```

**真实浏览器**：用 Chrome headless / Playwright 打开 `index.html#/<tab>` 实测
（本项目的验证习惯是「真实数据 + 截图确认」，不靠肉眼猜）。
建议至少覆盖：15 个路由 × 320/390/1440 三档宽度、三套主题（墨蓝 / 野径 / 纸本）、
输入框聚焦、`details` 展开、导出/导入 JSON（含失败分支）、照片 IndexedDB 上传与下载。

**v4.14 实测结果**（本轮 · 交互动效整改）：
- 语法：`audit/checkjs.py` → `scripts= 2 err= 0`。
- 逻辑回归：`TZ=Asia/Shanghai node tests/verify-logic.js` → **PASS 68 / FAIL 0**（断言未改）。
- 兼容回归：`audit/v414_compat.py`（由 compat_v413 改为指向 v4.14）：九档宽度 × 全页 + 弹层 + 编辑态 + details + 周报弹层 → **TOTAL ISSUES 0，0 报错**。
- 交互回归：`audit/v414_smoke2.py`、`audit/v414_smoke3.py` 全通过、`ERRORS 0`。
- 动效实测（`audit/v414_motion_audit.py` / `v414_motion_audit2.py` / `v414_probe3.py`，390×844 触屏 + 1280×800 桌面）：
  - 饮水/精力/压力点按：`#todayTips` / `#homeWell` 节点不再被替换，无 `tm-in` 重播；仅进度条 `width` 过渡（260ms）；焦点留在原按钮；精力/压力芯片 `aria-pressed` 正确切换。
  - 抽屉横滑：hash 保持 `#/diet`、抽屉保留（修复前会被 SwipeTab 接管切到 `#/care` 并关闭抽屉）。
  - 抽屉/弹窗：打开播 `ov-fade-in 180ms` + `sheet-in 260ms`（桌面 `dlg-in`），Esc 后 `is-closing` 播 150ms 退场再移除并归还焦点；连点确认只删除一次；重开抽屉只剩 1 个浮层且焦点在新搜索框。
  - toast 连发：间隔 350ms 两次，第二条在 1.55s 仍可见、2.05s 后隐藏（计时正确重置）。
  - 切场景 / 重复点当前 tab：不再重播面板动画；重复点当前 tab 平滑回顶（900 → 0，无重渲染）。
  - 锚点跳转：首页「睡眠」→ 进度页 `jump-hl 1200ms` 高亮 `sleepPanel`、无整页面板动画；编辑记录 `formTop=52px`（不被吸顶栏遮挡）且焦点进首个可编辑字段。
  - 桌面 1280×800 抽屉：top 83 / bottom 720 / 宽 558 居中（修复前贴底 top 128 / bottom 800）；`dlg-in` / `dlg-out` 动画生效。
  - reduced-motion：抽屉即时出现/消失、切页无残留动画、JS 平滑滚动退化为瞬时。

**v4.13 实测结果**（上一轮，历史记录）：
- 语法：`audit/checkjs.py` 输出 `scripts= 2 err= 0`（用 node `--check` 逐段校验）。
- 逻辑回归：`TZ=Asia/Shanghai node tests/verify-logic.js` → **PASS 68 / FAIL 0**。
  （本轮修了两处过期测试：① 纯 Node 沙箱补了最小 `document/window` 桩——v4.12 的日期/时间选择器在
  顶层注册了 `document.addEventListener`；② 饮食达标断言的数据改到当前 `TARGET_LOCK` 口径 1780–1950kcal / 蛋白 155g。）
- 浏览器回归（Playwright + Chromium，未随包分发，脚本在源工作区 `audit/`）：
  - `audit/compat_v413.py`：320/360/390/414/430（触屏）+ 768/1024/1280/1440（桌面）九档宽度 ×
    15 个页面 + 食物弹层（全部/搜索）+ 训练编辑态 + 进度页全部 details 展开 + 周报图片弹层 → **0 溢出、0 控制台报错**。
  - `audit/smoke2.py`：端到端交互（选食物→份量 ½→自定义食物→存入我的食物→保存→复制昨天/上次；
    填 RPE→保存→编辑历史→再练破 PR→删除；围度录入→围度图切换；上传两张对比照；时间弹层选 23:00/07:00→自动算 8h→打卡；
    呼吸计时器启停；周报图片导出 720×1220）→ 全通过。
  - `audit/smoke3.py`：今日 3 件事点击跳转、睡眠面板「2 分钟呼吸」快捷键定位、打印按钮、别名搜索（地瓜/巴旦木/西红柿/牛奶）、刷新持久化、四套主题截图。
- **历史遗留说明（v4.14 时期）**：`tests/verify-dom.js` / `verify-privacy.js` 曾是 v3.35 时代旧契约，当时 `run.sh` 跑到会失败；v5.16 已将 `run.sh` 改为逻辑 + 语法 + E2E + 可选脱敏，旧 DOM 脚本不再默认执行。

---

## 11. 最近版本改了什么（避免改回去）

- **v5.30**（2026-12-23 · 紧凑完成按钮与日期面板修复）：`@media (pointer:coarse),(max-width:767px)` 下 `#logForm .log-allbtn` 覆盖 `.btn.sm` 的 44px 高，改为 28px 高 / 12px 字号 / 0 10px 内边距 / 图标 12px，`::after{inset:-8px -4px}` 保留 44px 触控热区；桌面端不变。`DatePick` 的 `cur` 增加 `touch` 标记（pointerdown 按 `e.pointerType`，键盘按 `'key'`），触屏 `commit()` 与 `close()` 不再把焦点还给 `input[type=date]`（避开 Android WebView 聚焦再弹原生选择器），并新增 document `click` 捕获层对 date input `preventDefault()`；日期格子点击 `stopPropagation()` 防穿透，桌面键盘选完仍回焦。E2E 169 项全通过；新增 `v530-*` 截图 8 张。
- **v5.29**（2026-12-23 · 360px 移动端全功能适配）：`stepperHtml()` 把 input 与单位包进 `<label class="st-val">`，点击数值区任意处都能聚焦；`.stepper` 改为单行 flex（高 `var(--h-ctrl)`，粗指针 44px），`.st` 为 34×44（≤359 为 32×44），`.st-val` 居中排 `input + unit`，input 16px 防 iOS 缩放，支持 `field-sizing:content` 时宽度随位数增长（不支持回落 2.3em / ≤359 1.85em）。删除 v5.12–v5.13 遗留的两行网格、粗指针 44px 按钮、`!important` 列宽与 `.st::after` 外扩规则；新增 `.stepper .st{min-width:0}` 解除全局粗指针 `button{min-width:44px}` 的撑宽。末尾 v5.29 CSS 层还修了：首页 `.hv-sub-tail` 防止「8-15 RM」被拆行；动作库 `.lib-toolbar` 在 ≤767px 搜索整行、下拉 flex1、新增按钮自适应；我的页 ≤374px `.me-derive` 收紧；计划热身与动作卡折叠摘要箭头对齐首行（`.fold-warmup` / `.card.lib-card details>summary`）；饮食 `.portion-row` 标签独占一行、四枚份量芯片同行；`.fld-v` 允许任意断行。360/320 全 15 路由无横向溢出，三主题无脚本错误；E2E 169 项全通过；新增 `v529-*` 截图 20 张。
- **v5.28**（2026-12-23 · 全站插图重塑）：`Art` 的内部 `SCENES` 内联 SVG 整套替换为 `ART` 14 张透明 WebP（320×320，base64 内嵌）+ `<img class="art-img">`；覆盖首页六类训练 Hero、记录/饮食/养护/数据页头、空态（记录 log / 体测 metric / 饮食 diet / 搜索 search / 留档 data / 通用 generic）与「我的」罗盘。`TopicArt.ART` 7 张旧 160×160 静物换为统一水彩画风 144×144 WebP，`TopicArt` 尺寸提到 40/52/60px（≤374px 36/48px），主题图取消深色 `brightness/saturate` 滤镜与方框底色，改为透明底 + 奶油纸圆盘。`.hv-art` / `.page-head-art` / `.identity-art` / `.empty-art` 取消 `opacity:.9`，补 `.art-img{object-fit:contain}`；页头移动端 72→84px（≤359 66px），Hero 维持 80/68px 避免副标题换行。21 张图共约 329KB，仍离线零请求。E2E 169 项全通过；新增 `v528-*` 截图 16 张。
- **v5.27**（2026-12-23 · 去掉快捷栏完成圆点）：删除 `.hv-quick-btn` 的 `position:relative`、`.hv-quick-btn.on::after` 6px 绿点与 hover 下的 `::after` 阴影，保留 `.hv-quick-btn.on` 同底色 `--surface-2`、hover `--surface-3`、图标 `--accent` 与 `aria-label="训练，今日已完成"` 语义。`test_allcheck` 改为断言四个快捷按钮 `::after` 均为 `none` 且训练按钮仍带完成态语义（仍 169 项）；版本号两处同改 `v5.27`。
- **v5.26**（2026-12-23 · 记录页一键完成与快捷栏完成态）：记录头部 `.log-session-hd` 改为 `.log-session-top` 左右布局，右侧新增 `#completeAllSets`「一键完成」（编辑模式仍为取消编辑）；`completeAllSets()` 先校验全部 `.sr` 都填了数值，再给所有组加 `.is-done/.just-done`、逐卡 `refreshAct()` 并 `syncLiveLog()` 一次落库；`refreshLogAllBtn()` 在每次 `refreshAct()` 末尾同步按钮状态（全部完成→禁用「已全部完成」，加组后自动恢复）。首页 `.hv-quick-btn.on` 取消整块 `--accent-bg`，改为与其它入口同底色 `--surface-2`，右上角 `::after` 6px `--st-ok` 小绿点 + 图标 `--accent`。E2E 新增 `test_allcheck`（156→169 项）；版本号两处同改 `v5.26`。
- **v5.25**（2026-12-23 · 记录页组打卡与周/月汇总）：记录页每个 `.act` 增加 `.act-done-stamp`「已完成」印章与 `.act-checkin` 控制条（进度 `已完成 x/N 组` + `[data-check-set]`「完成第 N 组」主按钮）；点一下当前未打卡组即加 `.is-done`（组号 `--st-ok` 绿底对勾、输入框成功态底色、`setDonePop` 轻弹）。`liveLogId` 维护当前表单对应的记录：`syncLiveLog()` 用 `formEntries(form,true)` 只收集已打卡组，`Log.add` 一次、之后 `Log.update` 同一条；加组、减组（删到已打卡组会重算）、已打卡组改数值（500ms 防抖 `queueLiveSync`）都会同步；底部保存用 `formEntries(form,false)` 收集所有填了数字的组，若已有 `liveLogId` 则更新同一条不新增。草稿新增每组 `done` 与 `logId`，`draftRestore` 接回已完成组与 `liveLogId`；编辑已保存记录时全部组预标 `.is-done`。周报页 `trainCheckinData()` / `checkinReportHTML()` 新增 `#trainCheckin`「训练打卡」面板，`reportPeriod` 在 `week` / `month` 间切换（`[data-tc-range]`），展示打卡天数 / 训练次数 / 完成组数、周历或 7 列月历、逐日动作明细；`skipEnter=true; render()` 原地重绘。间距：`#logForm .act-ctx + .sr{padding-top:12px}`、`.act-top + .act-ctx{margin-top:6px}`、移动端 `.field{gap:6px}`、`.meal-num-k{margin-bottom:4px}`。E2E 新增 `test_checkin` 18 项（156 项）；版本号两处同改 `v5.25`。
- **v5.24**（2026-12-23 · 记录页去掉跟练与逐组勾选）：删除 `followMode`、`[data-follow]` 跟练按钮、组间休息节拍器（`restStart/restTick/restStop`、`#restBar`、`is-resting`）与逐组完成勾选（`.chk`、`.aprog` 进度条、`on` 状态、`updateActProg`）；组行从 4 列改为 3 列「组 / 数值 / 次数」（单值动作 `.one` 为 2 列），`#logModeNote` 改为静态的「改完数字直接点底部保存；没做的组减掉，或把数字清空即可跳过。」；保存改为对所有填了重量或次数的 `.sr` 行直接落库，空行跳过；草稿只存 `{w,r}` 并忽略旧草稿的 `on`。E2E `test_log` 重写并覆盖无旧控件、三列表头、步进器、免勾选直接保存、草稿回填（138 项）；版本号两处同改 `v5.24`。
- **v5.23**（2026-12-22 · 进度页折叠号对齐）：`.prog-more>summary,.prog-extra>summary` 的 `align-items` 由 `baseline` 改为 `center`，`::before` 的 `+ / −` 圆形折叠号在 44px 触控行内与右侧标题垂直居中，修复柔韧自测、围度与体型、对比照三处错位。E2E 新增 2 项折叠标题对齐检查（137 项）；版本号两处同改 `v5.23`。
- **v5.22**（2026-12-22 · 筛选工具栏统一胶囊风格）：删除 `#libSearch` 的 10px 圆角 / `--input-fill` / 内阴影专属规则与移动端 `#libSearch` 字号补丁；在 v5.14 下拉框统一规则后新增 `.toolbar>input` 胶囊样式（`border:0`、999px 圆角、`var(--surface-1)`、40px 高，触屏/≤767px 为 44px、`padding:0 14px`、`font-weight:500`、`line-height:1.2`、`box-shadow:none!important`，hover `surface-2`，focus 2px `--ring`），覆盖动作库及补剂 / 中医 / 松解 / 抗衰 / 护肤五个知识库工具栏；不设 `font-size`，桌面继承 14px、移动端继承全局 16px 防 iOS 聚焦放大。动作库搜索框补齐 `type="search" autocomplete="off" enterkeyhint="search"`。E2E 新增 2 项工具栏一致性检查（135 项）；版本号两处同改 `v5.22`。
- **v5.21**（2026-12-22 · 我的页头像上传）：`Photos` 模块的 IndexedDB 从 v1 升到 v2，保留 `photos` store 并新增 `avatar` store（固定 key `me`）；新增 `compressAvatar(file,256)`（居中裁方形 JPEG 0.85）、`getAvatar/putAvatar/removeAvatar`，均不进入 `Photos.list()`，因此对比照计数不受影响。`me()` 中 `.me-av` 改为 `<button data-avatar-btn>`，内含名字首字/`<img id="meAvImg">`/相机角标，名字下方 `.me-av-links` 提供 `[data-avatar-pick]` 与 `[data-avatar-del]`；`applyAvatar()` 管理 blob URL 与 aria-label，`mountAvatar()` 绑定文件选择、压缩入库、移除确认与异步回显（`avatarSeq` 防旧读取覆盖新上传）。头像只存本机 IndexedDB，不写入 `Store`/localStorage/JSON 备份；备份页与导入预览文案已同步说明。E2E 新增头像上传/回显/移除 6 项检查（133 项）；版本号两处同改 `v5.21`。
- **v5.20**（2026-12-22 · Hero 标题加粗）：首页 Hero 标题 `.hv-day`（`#hvDay`）的最终生效规则位于 v5.0 重构层，`font-family:var(--ff-serif)`（内嵌思源宋体可变字重 200–900），字重由 `300` 改为 `600`；字号 28px、行高 1.25、字距 `-.02em`、三主题标题色均未改。E2E 新增标题 `font-weight=600` 检查（127 项）；版本号两处同改 `v5.20`。
- **v5.19**（2026-12-22 · 快捷打卡图标化）：首页 `.hv-quick-btn` 文字左侧的 `::before` 6px 圆圈改为 16px 线性图标 `<svg class="qic"><use href="#ni-..."/></svg>`；`todayDone` 每项增加 `icon` 字段：训练 `ni-lift`、饮食 `ni-food`、睡眠新增 `ni-moon`、体测新增 `ni-scale`（24×24 描边符号，与既有 `ni-*` 图标同风格）。未完成 `.qic` 用 `--txt-3`，完成态 `.hv-quick-btn.on .qic` 用 `--accent` 且描边 1.9；图标 `aria-hidden`，按钮 `aria-label` 与 `aria-pressed` 保持不变。E2E 新增快捷打卡图标检查（126 项）；版本号两处同改 `v5.19`。
- **v5.18**（2026-12-22 · 首页 Hero 边缘修复）：`.hv` 基础样式由 `border:1px solid var(--line-1)` 改为 `border:0`，并从 `.hv,.hv-meta>span,...{border-color:transparent}` 扁平化规则中移除 `.hv`。原因是保留 1px 透明边框叠加圆角与渐变背景时，左上/顶部边缘会出现 1px 发糊亮线；若后续还想“去描边”，请直接 `border:0`，不要用透明边框占位。高对比模式 `prefers-contrast:more` 仍以 `!important` 恢复 1px 可见描边。E2E 新增 Hero 无透明描边检查；版本号两处同改 `v5.18`。
- **v5.17**（2026-12-22 · 去掉标题装饰横杠）：删除 `#appInner>.panel::after`（22×2 主题色短横杠）、`.sec-head::before`（章节标题短横杠）及窄屏覆盖；同步移除 `.page-head`、`#appInner>.panel>h2`、`.sec-head` 为横杠预留的 `padding-top:14px`，标题直接落在面板留白上。E2E 新增全站路由伪元素检查；版本号两处同改 `v5.17`。
- **v5.16**（2026-12-22 · 可用性审计修复 + 回归工程）：
  - 饮食 `diet()` 新增 `fillDay(date)` / `clearMealForm()`：初始与切换日期都回填整日；同日保存合并多餐、清空某餐即移除；`#dietDayNote` 提示当天状态；按钮在「保存打卡 / 更新当天记录」间切换；`updateHungryHint(totalKcal)` 由实时合计驱动。
  - 备份：`Store.exportJSON(override)` 非破坏性覆盖 `lastBackupAt`，只在 `a.click()` 真正触发下载后才写入并更新卡片；失败展开高级区提示可复制且记为未备份；`#impFile` 直接选文件，`previewImportJSON` 预览含来源文件名与照片不随 JSON 提醒；`[data-photo-dl]` 下载单张对比照；数据页文案区分 localStorage 与 IndexedDB 并异步显示照片张数。
  - 计划：移除重复的第二个周表 `.panel`，改为主面板内 `#planWeekFold` 折叠；`editDay()` 加 `#ed_search/#ed_cat/#ed_only/#ed_clear/#ed_count/#ed_empty`，隐藏项保存不丢。
  - 记录：`#logModeNote` 说明补记 / 跟练；RPE 行改「体感 RPE 可选」，未选时 `.rpe-hint` 隐藏。
  - 首页：`.hv-stats` 去掉重复饮水；空数据且示例画像时显示 `.demo-banner`；养护副标题说明「›」进模块管理清单；五知识库 toolbar 都加搜索并支持空态清除。
  - P2：饮食合计文案指向真实入口；`.lib-cat-bar` 渐隐与 scroll snap；`.meal-nums .input-unit` 46px 高。
  - 测试：新增 `tests/verify-syntax.js`（13 项）与 `tests/verify-e2e.py`（123 项）；`verify-privacy.js` 缺 jsdom 干净退出 2；`tests/run.sh` 改为逻辑 + 语法 + E2E + 可选脱敏。版本号两处同改 `v5.16`。
- **v5.13–v5.15**（2026-12-22）：底部导航改全宽贴底 60px（含安全区）；计划/动作库场景改胶囊单选；全站下拉框统一轻量化外观；编辑资料弹层输入框焦点环与 `#pf_goal` 边界修复；主题收敛为墨蓝 / 野径 / 纸本，默认纸本。细节见 `docs/ui-refactor/v5.5-验收记录.md` §13–§16。
- **v5.0**（2026-12-21 · Human-Craft UI 整站视觉重构）：设计方向「训练刊物 · FIELD LOG」，重绘四主题令牌、首页 2D Bento 构图、饮水进度环、悬浮五格 dock、全站面板/表单/卡片/知识库；符号清理为内联 SVG 与 CSS 图形，阅读字号 ≥12px，触控热区按 44px 重排。未改数据字段与存储键，`verify-logic.js` 68/68 通过，静态审计 0 findings，320–1440px 无横向溢出与脚本报错。详见 `docs/ui-refactor/v5.0-验收记录.md`。
- **v4.14**（2026-12-16 · 交互动效与手感打磨，不改数据字段）：
  1. **面板入场只跟导航**：CSS `.panel{animation:tm-in}` → `#app.route-enter .panel{animation:tm-in}`；
     `render()` 里 `navEnter = cur !== lastRenderedCur && !skipEnter`，且先 `ap.classList.remove('route-enter')` 再重建 DOM，
     渲染完 `if(navEnter && !pendingDir){ void ap.offsetWidth; ap.classList.add('route-enter'); }`
     （`pendingDir` 非空时不加，否则 swipe 类移除瞬间面板动画会再播一次）。同页 `render()`（保存睡眠 / 切场景 / bm 切换等）不再闪。
  2. **首页动态区就地更新**：`refreshHomeDynamic()` 不再 `outerHTML` 替换 `#todayTips`/`#homeWell`；
     tips 文案没变不碰 DOM，变了只换 `.tips` 的 `innerHTML`（`tipsRowsHTML()` 与 `todayTipsHTML()` 共用）；
     饮水只改 `.ww-v b` 文本 / `.ww-bar` 的 `aria-valuemax/valuenow` / `i.style.width`（`.ww-bar i{transition:width var(--dur-3)}` 终于能触发）；
     精力/压力只切 `.wl-chip.on` 与 `aria-pressed`。实测不再重播 `tm-in`、焦点不掉 `BODY`。
     `renderPR()` 改为取 `#prPanel` 后只换 `innerHTML`（保留 `<details open>` 状态），不再 `outerHTML` 重播入场。
  3. **SwipeTab 浮层白名单**：`inNoSwipe` 增加 `.sheet-backdrop, .sheet, .modal-backdrop, .modal, [role="dialog"]`
     （监听挂在 `document`，不排除的话抽屉里横滑会切页并让 `render()` 清掉抽屉）。
  4. **浮层统一进出场**：新增顶层 `reduceMotion()` 与 `dismissOverlay(el, immediate)`（加 `.is-closing` 播 150ms 退场，
     `animationend` + 240ms 兜底移除；`immediate` / reduce-motion / 不支持 `animate` 时直接 `remove()`）。
     CSS 新增 `ov-fade-in/out`、`sheet-in/out`、`dlg-in/out`、`modal-in/out`；接入点：食物抽屉 `closeFoodSheet(immediate)`、
     资料抽屉 `closeProfileSheet(restore, immediate)`、`TimePick.close(immediate)`、周报 `showReportImage`、`confirmDel`（加 `closed` 防重入）。
     **重开同 id 浮层必须传 `immediate=true`**：旧节点立即移除且不延迟回焦——否则会短暂同 id、并把焦点从新抽屉搜索框抢回旧按钮。
     桌面端（≥768px）`.sheet-backdrop` 改居中、`.sheet` 最大宽 560、最大高 80vh、圆角 20（放在 `<style>` 末尾覆盖 `84dvh/86dvh` 规则）。
  5. **手感一致性**：全局过渡列表补 `.meal-chip,.portion-chip,.food-chip,.sheet-x,.subback,.rowlink`；
     `.wl-chip`/`.rpe-chip`/`button.tip-row` 自身 transition 列表加 `transform`；`.mnav` 加 color/background 过渡。
  6. **toast 计时**：`toastTimer` 单例，先 `clearTimeout` 再设 1800ms；若已在显示中则 `className='toast ...'` → `void offsetWidth` → 加回 `show` 重播入场。
  7. **跳转与回顶**：`jumpToEl(el)`（瞬时 `scrollIntoView` + `.jump-hl` 1.2s 描边脉冲）；`data-goto-any` 带锚点时置 `skipEnter=true`；
     编辑记录定位到 `#logForm`（新增 `#logForm{scroll-margin-top:var(--h-header)}`）并 `focus({preventScroll:true})` 第一个可编辑字段；
     重复点当前主导航 `data-tab`（`#mobileNav/#tabs/#moreSheet`）改为滚动回顶、不 render（页面内 `care-more` 等非导航 `data-tab` 不受影响）；
     所有 JS `behavior:'smooth'` 改走 `reduceMotion()?'auto':'smooth'`。
  8. **无数据字段变更**，Schema/localStorage 键名与 v4.13 完全一致。

- **v4.13**（2026-12-16 · 记录减负 / 证据链 / 训练闭环 / 今日洞察）：
  1. **饮食减负**：`DEFAULT_FOODS` 25 → 149 条（6 类，带 `alias` 别名、`serv` 常用份量）；`Foods` 模块重写；
     食物弹层改为「最近常吃 chips + 分类标题 + `.food-grid`」结构（`#sheetList` 恢复块流——v4.12 的
     `.sheet-list` 自身是 1fr 1fr 网格，不覆盖会把分类标题和网格并排挤成两列）；自定义区带「存入我的食物」勾选；
     每餐卡片有「复制昨天 / 上次」`.meal-chip` 与份量快捷 `.portion-row`（½ / 1 / 1.5 / 2 份）；
     保存 meals 写入 `fid`（供「最近常吃」按 id 推导）。
  2. **训练闭环**：每个动作 `.rpe-row`（6–10 芯片，可取消）；`Adapt.suggestion()` 接入 RPE（≤7 且达标 → +2.5% 上探并写明原因；
     ≥9 且未达标 → 维持重量并追加恢复提示）；`Log.records()` 用 Epley e1RM 排行（`#prPanel`）；`Log.prCheck()` 保存时标 PR；
     历史记录「编辑」进入 `editingLogId` 编辑态（`.log-session.is-editing`、按钮「保存修改」、`#cancelEditLog`），走 `Log.update`，
     不挂草稿；历史表格「动作/组次」内容包一层 `.hist-det`（移动端 `td` 是 flex，不包会被 PR 徽章切成多个 flex item 排成竖条）。
  3. **身体证据链**：`metrics` 增 `chest/hip/arm/thigh`（体测表单折叠在 `.girth-fold`）；进度页新增 `#shapePanel`
     （腰高比/腰臀比 `.shape-tile` + 围度 `.girth-grid` + 全部围度表）与 `#photoPanel`（IndexedDB 对比照，添加/选角度/A-B 对比/删除）；
     `renderChart()` 支持 `chartMode='core'|'girth'`，**围度图用共享真实 cm 刻度**（5 条线同单位，各自归一化会叠成一条线），
     核心图末点数值做防重叠、目标线文字挪到左侧、横轴最后一个刻度右对齐；`sleepPanel` 增 `#sl_wake` 与「睡眠规律性」`.sleep-reg`。
  4. **陪伴与反馈**：首页 `#todayTips`（`Insights.today()` 规则：昨夜睡眠<6h → 压力≥4 → 蛋白缺口/未记饮食/达标 →
     今日训练未完成或周末抗阻<3 → 饮水<60% → 近 7 天容量为 0 的肌群 → 兜底）与 `#homeWell`
     （饮水 `data-water` ±250/500、精力 `data-energy`、压力 `data-stress`，`Body.daySet` upsert 到 `dayState`），
     用 `refreshHomeDynamic()` 局部替换两块，不整页重渲；进度页 `#breathPanel` 2 分钟 4-7-8 呼吸计时器
     （`breathTimer/breathStop/breathTimerResetForPage`，离开 progress 自动停）；周报 `#msBox` 6 项里程碑、
     `#jr_export` 生成 720×1220 PNG 周报图片（`buildReportCanvas/showReportImage`，`#reportSheet`）、`#jr_print` 打印。
  5. **CSS**：末尾追加 v4.13 整块（约 14KB），全部用变量；`@media (max-width:359px)` 单独处理 RPE 芯片一行放下。
  6. **测试**：`tests/verify-logic.js` 修到 68/0；`verify-dom.js` / `verify-privacy.js` 仍是旧契约。
- **v4.12**（2026-12-16 · 移动端体验整修）：
  1. **手机页头**：≤767px 原先 `.nav-brand` 是 sr-only，整条 48px 页头只剩右侧「主题：墨色」，
     看起来像没加载完。现在恢复品牌 + 版本在左（与内容栅格同边 26px）、主题胶囊在右，
     页头 52px + `env(safe-area-inset-top)`；`--h-header` 同步为 `calc(52px + env(...))`。
  2. **底部导航**：去掉选中态 `::after` 下划线（它贴在 11px 标签正下方，像文字下划线），
     只留 `--accent-bg` 胶囊 + `inset 1px --accent-bd` 描边 + 加粗图标；
     `--h-nav:46px`、`--pad-nav:60px`，底栏 padding、`#app` 底部留白、`.restbar` 底部、
     `body.is-resting #app` 都加 `env(safe-area-inset-bottom)`；`DatePick.place()` 改为量
     `.mobile-nav` 实际高度（原来 parseInt `--pad-nav`，含安全区的机型会少算一截）。
  3. **日期 / 时间字段**：原生控件显示浏览器语言环境（en-US 是 `12/16/2026`、`08:00 AM`），
     且被 readOnly 后没有可点的视觉线索。新增 `decorateDTFields()` / `fmtDT()`：包一层
     `.dt-wrap`，input 文字透明，叠 `.dt-val`（`2026年12月16日 周三` / `08:00` 24 小时制）
     和 `.dt-ic`（`#ni-cal` / `#ni-clock`），监听 input / change 同步；点击仍走 DatePick / TimePick。
  4. **局部版式**：计划页「本阶段重点部位」改 `.plan-focus` 整行（原先 `.field-row` 两列，
     标题在手机折成「（弱项倾斜，/ 标记★）两行 + 右侧说明」）；资料抽屉活动水平加 `.pf-wide`
     整行（原先半宽，下拉文字被截成「中度（每周 3–5 次」）；饮食 `分餐次录入` 说明拆成
     `.meal-intro` 单独一行；记录页 `.log-session-hd` 手机端改 block（场景一行、标题一行）；
     二级页返回条 `.subback` 视觉 34px（热区 ::after 仍 44px）；`#io` 导出框高度 150px。
  5. **顺手修的语义问题**：`emptyState()` 图标原来是垃圾桶（空状态被读成「要删除」），换空收件盘；
     `#m_rhr` placeholder「55（晨起醒后立即测）」在 2 列里被裁掉，改成「如 55」并把说明移进上方文案；
     `.tip-list li` 圆点（left 8 + padding-left 12）压到 15px 手机字号首字，改 left 5 / padding 16。
- **v4.11**：移动端四项——`viewport-fit=cover`（安全区生效）；输入框 16px 防 iOS 缩放；
  `#app` 底部留白加到 `--pad-nav + --sp-5`；版本号统一到 `APP_VERSION`。
- **v4.10**：从《不完全减肥指南》吸收七项——减重速度阈值、BMI 分层与适用边界、
  食物库 fat/carb/sodium、油盐判定、平台期排查、7 日均值、活动系数 5 档、维持期警戒线。
- **v4.8**：主题配图（7 张静物图内嵌；缺图/失败回退同尺寸内联 SVG；无匹配不渲染）。
- **v4.6**：场景库（健身房/居家/户外 × 器械档），动作 58 → 90。
- **v4.7**：重新引入「日光」浅色主题。

**踩过的坑（改代码时留意）**：

1. 同权重 CSS 规则靠后覆盖——`body.is-mobile #app{padding-bottom:...}` 必须写在
   另一条同名规则**之后**才生效（v4.11 第一次就栽在这）。
2. `transform` 会创建层叠上下文；`details[open]>*:not(summary)` 的过渡动画用它。
3. `content-visibility:auto` 会按 `contain-intrinsic-size` 估算高度——只用在动作库，
   别扩散到知识库页，否则滚动条长度会来回跳、`padding-bottom` 落点错位。
4. `innerHTML` 拼入任何用户数据都过 `esc()`；`rich()` 用于受限富文本。
5. 新增白名单字段要进 `normalize()`，否则「写入即丢」。
6. 判断「有没有到过目标」用**历史最低体重**，不是当前体重。
7. 测触控要用 `pointer:coarse` 模拟（`Emulation.setTouchEmulationEnabled`），
   只改 viewport 不改 pointer 特性。
8. v4.12 日期 / 时间包了 `.dt-wrap` 之后，`input[type=date]{max-width:15rem}` 的旧规则
   仍会命中被包进去的 input——已在 `.dt-wrap > input[type=date|time]` 用更高权重改回
   `max-width:none; width:100%`；以后再动日期框尺寸先看这两条。
9. `@media (pointer:coarse){... .theme-btn{height:36px}}` 之后还有一条
   `@media (max-width:767px) and (pointer:coarse){ .theme-btn{min-height:36px} }`——
   只写 `height:32px` 不会生效；v4.12 直接明确写成 36px。
10. `--pad-nav` 从 64 改成 60（底栏 6+46+6+1=59px）；若再加高底栏，同步改 `--pad-nav`
    和 `DatePick.place()`（它已改为量真实高度，不依赖解析 `--pad-nav`）。
11. v4.13：移动端 `table.data td` 是 `display:flex;justify-content:space-between`——单元格里**不能混排多个文本节点 + 行内 span**
    （PR 徽章曾把一段话拆成 4 个 flex item 竖着排）；整段包进一个子元素（`.hist-det`）再让 span 在内部 inline。
12. v4.13：`#sheetList` 必须显式 `display:block` 覆盖 v4.12 的 `.sheet-list{display:grid;grid-template-columns:1fr 1fr}`，
    否则「分类标题 + `.food-grid`」会被当成两个网格单元并排。
13. v4.13：`REMOVED_FOOD_IDS` 迁移每次开页都跑，`f_milk/f_sweetpotato/f_spinach/f_almond` 已从清单移除（重新收录为 149 条的一部分）。

---

## 12. 许可与声明

- 代码：MIT（见 `LICENSE`）。
- 第三方：见 `LICENSES.md`（动作演示外链、肌群轮廓路径的 MIT 派生署名等）。
- 健康内容：仅供个人健康管理参考，**不构成医疗建议**；方剂类只做溯源科普；
  孕期/哺乳期、儿童青少年、高龄、有慢病或正在服药者请先就医。

---

## 13. 一句话给接手的 AI

**先别改**。先通读 `README.md`、`§2 硬约束`、`§5 架构地图`，跑一遍 §10 的语法校验，
用浏览器打开 `index.html` 看四个主题和五个主 tab，再决定动哪一段。
改完一定跑 §10；改颜色先想主题；改数据先想 `normalize`；改布局先想 320px。
- **v5.31**（2026-12-23 · 日期字段彻底去原生控件）：`#m_date/#f_date/#d_date/#t_date` 从 `type=date` 改为 `type=text data-dtype=date`（`readonly inputmode=none autocomplete=off`，value 仍 `YYYY-MM-DD`）；`DatePick` 新增 `isDateInput()`，pointerdown/click/keydown/commit 全改选择器；全局 `fmtDT/decorateDTFields/markWideFields` 改 `isDateDT()` / `data-dtype` 判定；CSS `.dt-wrap>input[data-dtype="date"]` 同步透明文字与 padding。触屏 `paint()` 不自动聚焦日期格，`onScroll` 首 300ms 只 `place()` 不关闭。E2E 169 项全通过；新增 `v531-*` 截图 4 张。

- **v5.32**（2026-12-24 · 吸收「精密仪器」式数据呈现，不换纸本水彩）：饮食页 `diet()` 在 `#dietDayNote` 后新增 `#macroSum` 四环摘要，`liveDietTotals()` 从表单行实时汇总（脂肪/碳水按 `data-food-fat/carb` 每 100g × 克数），`renderMacroSum()` 绘制 SVG 环（手机 2×2 纵向、≥768px 四列），`bindSum()` 同步刷新；保存餐次与整日记录新增 `carb`，食物卡/快速点选/回填链路补 `data-carb`。≥1100px 下 `#logForm .log-acts` 改双列 grid、隐藏 `.log-legend`（DOM 与移动端不变），`.act` 保留原有触控与完成态逻辑。周报 `.grid.stat.stat-4 .stat` 改大号轻字重数字 + 左细线；PR 卡改 flex 纵向版式（顶栏名称 + 变化率、左缘 `--pr-c` 细色条、大数字、日期），修复旧桌面 grid 大数字与右侧日期/说明重叠。测试改动仅日期无关：训练记录用例会在今日无负重时切到本周含负重日，动作名动态读取；断言数量仍 169。E2E 169 / 逻辑 68 / 静态 13 全通过；新增 `v532-*` 截图 6 张。
