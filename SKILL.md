---
name: ai-native-readiness-audit
description: >-
  评估任意软件工程项目的「AI 原生工程度」（AI-Native Engineering Readiness），通过只读代码库体检与 1–2 轮精准研发访谈，
  输出一份严格脱敏的完整 Markdown 诊断报告与一页式科技蓝 HTML 管理层摘要，包含当前成熟度分级（L0–L4）、核心卡点、分阶段改造路线图，
  以及目标项目超出常规基准的优秀工程实践。适用于企业研发团队 AI 提效咨询、老项目工程化摸底、或评估项目是否具备接入高自治 AI 研发工作流的条件。
---

# AI 原生工程度诊断（AI-Native Engineering Readiness Audit）

本 Skill 用于对目标软件工程仓库执行**安全、只读、跨技术栈**的 AI 原生工程度评估，结合少量高信息量研发访谈，产出一份**可直接用于内部对齐或对外咨询交流的脱敏诊断报告（Markdown + 单文件 HTML 摘要）**。

本评估不绑定特定编程语言、框架或工具链，重点衡量：**当前工程体系能否支撑 AI 从“代码补全工具”升级为“可理解、可修改、可自测、可证据化交付、可辅助运维的工程协作者”。**

---

## 1. 不可逾越的安全与脱敏红线

执行全程必须严格遵守以下约束：

1. **严格只读仓库**：
   - 禁止修改目标仓库中的任何源码、配置、文档或 Git 状态；禁止 `git commit` / `git push` / `git checkout`。
   - 禁止安装依赖、启动未知服务脚本、连接生产环境或执行任何带副作用的项目命令。
2. **禁止读取敏感文件内容**：
   - 严禁读取 `.env`、`.env.*`（仅允许读取 `.env.example` / `.env.sample` / `.env.template`）、`*.pem`、`*.key`、`*secret*`、`*credential*`、云厂商配置、生产数据导出或数据库 dump 的**文件内容**；只允许判断文件是否存在。
3. **默认写到仓库外路径**：
   - 诊断产物默认输出到 `/tmp/ai-native-readiness-report/`（或用户显式指定的非 Git 跟踪目录），绝不污染目标仓库工作区。
4. **严格脱敏交付**：
   - 输出报告中**严禁**出现真实公司名、项目名、仓库名、Git Remote URL、内部域名/IP、员工姓名/邮箱、业务数据库表名/字段名、原始业务源码片段、API Key/Token、真实 Commit Hash。
   - 统一使用代号替代（如 `Target-Project`、`Service-A`、`Web-Client`、`Core-DB`、`Engineer-A`）。

---

## 2. 执行流程（4 个阶段）

### 阶段 1：静默只读仓库体检

先完成客观摸底，再向研发提问——**禁止上来就抛出一堆问卷**。

1. **优先运行内置只读扫描脚本**（Python 3 标准库实现，零依赖、不读密钥、不追踪软链接死循环）：
   ```bash
   python3 <SKILL_DIR>/scripts/scan_repo.py --repo <TARGET_REPO_PATH> --out /tmp/ai-native-readiness-report/scan-metrics.json
   ```
   *(若目标机器无 Python 3，则使用只读文件列举与受限读取手工采集同等维度的结构化指标。)*
2. **补充关键工程元文件只读抽查**（仅看结构与规范质量，绝不抄录业务源码）：
   - AI 入口规范与工程文档（如 `AGENTS.md`、`CLAUDE.md`、`.cursorrules`、`README.md`、`CONTRIBUTING.md`、架构文档索引）
   - 构建、静态检查与测试配置（如 `package.json`、`pyproject.toml`、`pom.xml`、`go.mod`、`Makefile`、CI workflow、PR 模板）
   - 环境与运维描述（如 `Dockerfile`、`docker-compose*`、`.devcontainer`、部署流水线与数据库迁移结构）
   - 若扫描发现大量超长文件，应进一步区分业务核心逻辑与静态资源/i18n/mock 夹具，避免仅凭行数机械判分。
3. **识别两类关键信息缺口**：
   - **“纸面有 vs 真实可用”的可疑断层**：例如存在 `README` 或 `docker-compose` 但长期未更新；有测试目录但近期提交极少改动测试；存在大量超过 800–1500 行的巨型文件等。
   - **“仓外盲区”（严禁仅凭仓库没看到就直接判 0 分）**：很多企业的 **CI 流水线（如独立 Jenkins / 云效 / 内部构建平台）** 和 **运维/观测环境（如独立部署平台、K8s 控制台、集中日志、监控告警、测试/预发环境）** 并不放在代码仓库里，或者即使存在也未必方便接入仓库给 AI 读取。扫描未发现时，必须标记为 `[待向运行者补充确认]`，在阶段 2 明确核实两件事：① 仓外到底有没有；② 是否方便接入仓库/开放只读通道给 AI。

---

### 阶段 2：精准研发访谈与仓外信息补充（1–2 轮，每轮最多 4–5 题）

阅读 [references/interview-guide.md](references/interview-guide.md)，结合阶段 1 的扫描事实发起**验证式、低摩擦**对话（提供简洁编号选择题，让研发回复如 `1B, 2A, 3B...` 即可快速填写）：

- **第 1 轮（4–5 题）**：聚焦静态扫描看不到的两类核心事实——
  1. **真实运行态**：当前 AI 编码与人工 Review/测试的真实比例、本地一键拉起是否真跑得通；
  2. **仓外 CI 与运维环境补充**：明确核实 CI 流水线、自动化测试触发、部署发布、监控日志与测试环境是否在仓外存在，以及**能否方便地将状态/日志回写或开放只读能力给 AI**（而不是只能人肉打开网页看再复制粘贴给 AI）。
- **第 2 轮（可选，2–3 题）**：针对第 1 轮暴露的关键瓶颈做追问，并**必问 1 道反向发掘题**——请研发指出团队目前最满意、或觉得做得特别扎实的工程实践。
- **【硬停止门禁】**：除非用户在提示词中明确要求“跳过访谈、直接基于静态扫描出初稿”，否则在第 1 轮输出时**必须只展示简明初步发现与第 1 轮访谈问题并立即停止等待用户回复**，严禁在未收到回答前抢先生成 `ai-native-readiness-report.md`、`summary-data.json` 或 `ai-native-readiness-summary.html`。
- **【终态完整输出】**：全部访谈问题必须完整写在当前回合的**最后一条正式回复**中（每个选项独立换行、清晰易读），严禁把问题发在中间过程消息里、再在最后一条回复中写“请回答上方问题”（部分客户端会折叠中间消息导致用户看不到题目）。
- 如果用户确实明确要求“先按仓库静态结果快速出初稿，稍后再补访谈”，对仓外 CI/运维与运行态项**禁止直接按 0 分武断扣分**，必须显式标注 `[待补充确认]`，不可伪造未证实的结论。

---

### 阶段 3：6 维度评估、成熟度定级与亮点提炼

严格参照 [references/rubric.md](references/rubric.md) 对以下 **6 个通用维度**逐项评分（`0–4` 分，支持 `N/A` 裁剪；若项目本身含 AI 产品功能，额外评估可选扩展项 `Ext-AI`）：

1. **上下文与工程契约**：AI 进入仓库后能否不靠口头问答就看懂结构、契约与边界
2. **代码结构与静态护栏**：模块化程度、巨型文件风险、秒级类型/Lint/架构静态拦截能力
3. **可复现环境与隔离能力**：一键本地启动、示例配置与测试数据、多任务/多分支隔离并行能力
4. **自动化验证闭环**：分层快测/集成测/E2E、外部依赖 Mock/沙箱、UI/接口可自验预览能力
5. **需求清晰度与证据化交付**：需求/Bug 输入可验收度、PR 自动门禁、从“逐行看代码”转向“审方案+审证据”
6. **发布自动化、可观测与安全边界**：CI/CD 与回滚、结构化日志/监控/只读排障通道、密钥与生产权限护栏

完成评分后，输出四项核心判断：
- **综合成熟度等级（L0–L4）**与 **高自治 AI 研发工作流就绪度结论**（尚未就绪 / 局部可试 / 基本就绪），说明客观依据，不强行推销任何工具。
- **Top 3 最高优先级卡点**（解释为什么这些卡点直接拖慢了 AI 提效，导致“人仍需大量手动测试/逐行审查/人肉运维”）。
- **分阶段改造路线图**（1–2 周快速见效 Top 3 / 1–2 个月闭环升级 / 长期迈向高自治 AI 研发），避免给老项目一次性甩出令人绝望的大清单。
- **目标项目亮点实践（超出常规基准的部分）**：只写有仓库实证或访谈实证、且确实优于常规工程基准的做法；若无明显超出项，如实说明“具备常规良好工程实践”，严禁空洞客套。

---

### 阶段 4：生成脱敏双产物并执行脱敏自检

1. **生成完整脱敏 Markdown 报告**：
   - 参照 [references/report-template.md](references/report-template.md)，写入：
     `/tmp/ai-native-readiness-report/ai-native-readiness-report.md`
2. **生成一页式科技蓝 HTML 管理层摘要**：
   - 先将脱敏后的结构化摘要数据写入 `/tmp/ai-native-readiness-report/summary-data.json`（数据结构见 `scripts/render_summary_html.py --schema`；`dimensions` 数组仅放 `D1–D6` 六大通用维度，若评估了可选扩展项 `Ext-AI`，请放在顶层 `ext_ai` 字段，不要混入 `dimensions` 导致雷达图错位）。
   - 写文件时优先用直接写文件工具或标准 Python `json.dump`，避免复杂 Shell heredoc 引发反引号/引号转义失败。
   - 执行渲染脚本生成完全离线可用的单文件 HTML：
     ```bash
     python3 <SKILL_DIR>/scripts/render_summary_html.py \
       --input /tmp/ai-native-readiness-report/summary-data.json \
       --output /tmp/ai-native-readiness-report/ai-native-readiness-summary.html
     ```
3. **执行强制脱敏自检**：
   ```bash
   python3 <SKILL_DIR>/scripts/check_redaction.py \
     --repo <TARGET_REPO_PATH> \
     /tmp/ai-native-readiness-report/ai-native-readiness-report.md \
     /tmp/ai-native-readiness-report/ai-native-readiness-summary.html
   ```
   - 若检出任何疑似泄露（真实仓库名、邮箱、IP、内部域名、人员名、密钥特征、Commit Hash 等），**必须先清理修复并复检通过**，再向用户交付。
4. **交付提示**：
   - 向用户提供 Markdown 报告与 HTML 摘要的本地文件路径，总结核心结论（当前等级、Top 3 改造项、亮点实践）。
   - 明确提示研发团队：**请先人工复核报告内容确认无业务敏感信息后，再对外分享或提交给外部顾问。**
