# ai-native-readiness-audit

一个跨技术栈、严格只读、支持脱敏交付的 **AI 原生工程度诊断 Skill**（适用于 Codex CLI、Claude Code、Cursor、Antigravity 等支持 `SKILL.md` 的 Agent 工具）。

用于帮企业研发团队快速摸底现有项目离“高自治 AI 研发 / 无人值守开发经理”还有多远：通过**只读仓库扫描 + 1–2 轮精准研发访谈**，输出一份可安全外发审阅的**脱敏 Markdown 诊断报告**与**一页式科技蓝 HTML 管理层摘要**。

---

## 核心评估维度（通用 6 维度 + L0–L4 分级）

不绑定特定编程语言或业务形态，对不适用子项支持 `N/A` 裁剪：

1. **上下文与工程契约**：AI 入口规范、版本化架构文档、接口契约与可复用工程 SOP
2. **代码结构与静态护栏**：模块耦合度、超长核心/样式文件风险、秒级类型/Lint 拦截
3. **可复现环境与隔离能力**：一键本地启动、示例配置与测试数据、多任务/Worktree 并行隔离
4. **自动化验证闭环**：分层自动化测试、CI 可信度与 AI 可接入性、外部依赖 Mock 与独立预览
5. **需求清晰度与证据化交付**：需求/Bug 可验收度、PR 门禁、从“逐行看代码”升级为“审方案+审证据”
6. **发布自动化、可观测与安全边界**：CI/CD 与回滚、仓外运维/日志的 AI 只读可接入性、安全护栏

*(若目标项目本身包含 AI/LLM 产品功能，自动启用可选扩展项 `Ext-AI` 单独评估模型评测与成本治理，不扭曲六维均分。)*

除了现状定级（`L0–L4`）和按 ROI 排序的三阶段改造路线图外，报告还会**反向提炼目标项目超出常规基准的优秀工程实践**，促进跨团队互学。

---

## 目录结构

```text
.
├── SKILL.md                      # Skill 主入口与四阶段执行流程
├── references/
│   ├── rubric.md                 # 通用 6 维度评分标尺与 L0–L4 定级规则
│   ├── interview-guide.md        # 1–2 轮低摩擦研发访谈与仓外 CI/运维盲区核实
│   └── report-template.md        # 脱敏规范与完整 Markdown 报告模板
└── scripts/                      # Python 3 标准库实现，零第三方依赖
    ├── scan_repo.py              # 只读、不读密钥、防软链接循环的结构指标扫描器
    ├── render_summary_html.py    # 生成完全离线可用的一页式科技蓝 HTML 摘要
    └── check_redaction.py        # 交付前自动脱敏泄露自检脚本
```

---

## 快速使用

### 方式一：一句话直接交给 AI（推荐）

在目标项目根目录打开你的 AI 编程工具（Codex CLI、Claude Code、Cursor、Antigravity 等），直接发送：

```text
https://github.com/slovx2/ai-native-readiness-audit
下载以上 skill，并用该 skill 评估当前项目
```

AI 会自动拉取本 Skill 并按流程完成只读体检、1–2 轮简短访谈和脱敏报告输出。

### 方式二：手动安装到本地 Skill 目录（可选）

如果希望在多个项目中长期复用，可手动克隆到对应工具的 Skill 目录：

```bash
# Codex / 通用全局目录
git clone https://github.com/slovx2/ai-native-readiness-audit.git ~/.codex/skills/ai-native-readiness-audit

# 当前工作区 .agents/skills/（兼容 Antigravity / Codex / 多工具）
git clone https://github.com/slovx2/ai-native-readiness-audit.git .agents/skills/ai-native-readiness-audit

# Claude Code 全局目录
git clone https://github.com/slovx2/ai-native-readiness-audit.git ~/.claude/skills/ai-native-readiness-audit
```

安装后在目标项目中直接发送：

```text
请使用 ai-native-readiness-audit skill 评估当前项目的 AI 原生工程度。
```

### 执行过程与产物

1. **静默只读扫描**：自动运行 `scripts/scan_repo.py` 与关键元文件抽查，不改代码、不读密钥。
2. **1–2 轮精准访谈**：用 4–5 道带上下文的选择题核实本地启动、仓外 CI/运维平台及 AI 可接入性（回复如 `1C, 2B, 3C, 4B, 5B+C` 即可）。
3. **生成脱敏双产物并自动自检**：默认输出到 `/tmp/ai-native-readiness-report/`（不污染目标 Git 仓库）：
   - `ai-native-readiness-report.md`：完整脱敏诊断报告
   - `ai-native-readiness-summary.html`：离线单文件科技蓝管理层摘要（含六维雷达图与路线图）
   - 自动运行 `scripts/check_redaction.py` 检查是否泄露真实仓库名、人名、邮箱、IP、内部 URL、密钥或 Commit Hash。

---

## 安全与脱敏边界

- **严格只读**：不修改目标仓库任何源码或 Git 状态，不安装依赖，不执行未知项目脚本。
- **禁读敏感文件**：自动跳过 `.env`、密钥、证书、凭据文件内容，仅检测 `.env.example` 等示例模板。
- **二次人工复核**：脚本自检通过后，仍建议研发团队在对外分享报告前快速人工复核一遍。
