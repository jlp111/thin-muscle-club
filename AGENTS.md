# 薄肌俱乐部 · Agent 协作说明

## UI 任务：优先调用 human-craft-ui

涉及 UI 设计、交互设计、界面美化、视觉重构、页面/组件改版或 UI 审计时，**优先调用全局技能 `human-craft-ui`**：

- 先读取完整规范：全局技能 `human-craft-ui` 的 `SKILL.md`
- 涉及构图、色彩/表面/图标、动效、交互逻辑等细节时，按需读取同目录 `references/` 下对应文档。

### 推荐执行顺序

1. 读 `SKILL.md`，按规范做参考吸收与构图方向选择（不要跳过，不要直接套通用模板）。
2. 基线审计：
   ```bash
   python3 <human-craft-ui 技能目录>/scripts/audit_ui_craft.py index.html
   ```
3. 实施改动时保持本项目的硬约束。
4. 改完复查审计，并运行：
   ```bash
   sh tests/run.sh
   ```
   `run.sh` 依次跑逻辑回归、静态/语法回归、浏览器端到端（Playwright + Chromium，可用时）与可选 jsdom 脱敏；缺失依赖会明确跳过。同时按项目既有流程验证 320–1440px 宽度、三套主题（墨蓝 dark / 野径 lime / 纸本 light，默认纸本）与核心交互。
5. 当前版本号为 `v5.25`，改版本时同时更新 `const APP_VERSION` 与 `<span id="ver">` 两处（`verify-syntax.js` 会检查同源）。

### 本项目的硬约束

- **单文件自包含、离线优先**：`index.html` 是唯一运行时必需文件，不引入构建步骤、框架、CDN 或联网字体；`localStorage` / IndexedDB / JSON 导入导出语义不变。
- **数据兼容**：保留 `thinMuscle.*` 历史 `localStorage` 键名；不破坏 `Schema.normalize()` 的兼容补齐逻辑。
- **移动端优先**：320px 起无横向溢出，底部五项导航与安全区默认行为不被破坏。
- **视觉调性**：温柔色系、去 AI 味、克制不花哨；避免僵硬白卡堆叠与 Emoji 图标，动效需尊重 `prefers-reduced-motion`。
- **不虚报**：没有实际运行或看过的验证，不写成已通过。

用户明确要求跳过某项流程时，说明影响后按可执行的兜底方案继续。