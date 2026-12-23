#!/usr/bin/env python3
"""Render a clean, offline, Tech-Blue Executive HTML Summary from sanitized JSON.

Usage:
  python3 render_summary_html.py --input summary-data.json --output ai-native-readiness-summary.html
  python3 render_summary_html.py --schema
"""

from __future__ import annotations

import argparse
import html
import json
import math
import sys
from pathlib import Path
from typing import Any

EXAMPLE_SCHEMA = {
    "project_alias": "Target-Project",
    "project_type": "多端 Web + 后端业务系统",
    "tech_stack": ["TypeScript", "Python", "PostgreSQL"],
    "audit_date": "2026-12-23",
    "data_sources": "仓库只读扫描 + 研发团队访谈",
    "overall_level": "L1.5",
    "overall_stage_name": "AI 辅助编码 → 向可自测闭环过渡",
    "overall_score": 1.7,
    "autonomous_readiness": "尚未就绪",
    "autonomous_readiness_tone": "warn",
    "executive_summary": "项目已具备基础构建与少量测试，但缺少面向 AI 的工程契约、一键隔离环境与可靠自动化回归，目前仍以“AI 写代码 + 人肉审查与手工测试”为主，建议先完成 1–2 周止血改造后再逐步引入更高自治度的 AI 研发工作流。",
    "dimensions": [
        {"id": "D1", "name": "上下文与工程契约", "score": 1.5, "status": "有基础 README，缺 AI 入口规范与最新接口契约"},
        {"id": "D2", "name": "代码结构与静态护栏", "score": 2.0, "status": "具备类型检查，但核心模块存在较多超长耦合文件"},
        {"id": "D3", "name": "可复现环境与隔离能力", "score": 1.5, "status": "本地启动依赖手工配置，多分支并行易冲突"},
        {"id": "D4", "name": "自动化验证闭环", "score": 1.0, "status": "单测覆盖薄弱，改动后主要依赖人工点测验证"},
        {"id": "D5", "name": "需求清晰度与证据化交付", "score": 2.0, "status": "有基础 PR 流程，但评审仍以逐行读代码为主"},
        {"id": "D6", "name": "发布自动化、可观测与安全", "score": 2.0, "status": "具备基础 CI/CD，但线上排障仍偏人工操作"},
    ],
    "top_blockers": [
        {
            "title": "缺少可靠的自动化验证闭环",
            "impact": "AI 改完代码无法自行验证，研发不得不耗费大量精力手工点测与反复返工。",
        },
        {
            "title": "本地环境不可一键复现且无并行隔离",
            "impact": "新会话启动成本高，多任务并行极易互相污染数据库和端口。",
        },
        {
            "title": "核心模块巨型文件多且缺少工程契约文档",
            "impact": "AI 容易理解偏业务边界，修改局部代码时爆炸半径大。",
        },
    ],
    "roadmap": [
        {
            "phase": "第一阶段 · 1–2 周（快速止血）",
            "goal": "让 AI 看得懂、改得稳、能本地跑起来",
            "items": [
                "补充精简版 AGENTS.md，写清目录职责、构建/测试命令与修改红线",
                "整理一键本地启动脚本与 .env.example，消除口头配环境依赖",
                "在 CI 开启强制类型检查与 Linter 增量门禁",
            ],
        },
        {
            "phase": "第二阶段 · 1–2 个月（自测闭环）",
            "goal": "摆脱全人肉测试与逐行看代码",
            "items": [
                "为核心业务链路补齐集成测试与关键外部依赖 Mock",
                "引入证据化 PR 模板（测试结果 + 复现对比 + 关键截图）",
                "改造多任务隔离环境（Worktree / 独立测试库）",
            ],
        },
        {
            "phase": "第三阶段 · 长期（高自治就绪）",
            "goal": "具备接入无人值守 AI 研发协作流底座",
            "items": [
                "将高频研发、发布与只读排障 SOP 沉淀为可复用 Skill",
                "完善自动化发布回滚与受控只读线上观测通道",
            ],
        },
    ],
    "standout_strengths": [
        {
            "title": "数据库迁移脚本版本化管理严谨",
            "detail": "所有表结构变更均通过版本化迁移脚本管理并纳入 CI 校验，降低了 AI 改动数据层的风险。",
        }
    ],
    "ext_ai": None,
}


def esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=True)


def score_color(score: float | None) -> str:
    if score is None:
        return "#94a3b8"
    if score >= 3.0:
        return "#1f7a4c"
    if score >= 2.0:
        return "#4363d8"
    if score >= 1.0:
        return "#b4690e"
    return "#c93b3b"


def build_radar_svg(dimensions: list[dict[str, Any]]) -> str:
    """Build a crisp 6-axis inline SVG radar chart in Tech-Blue."""
    dims = dimensions[:6]
    n = len(dims)
    if n < 3:
        return ""
    cx, cy, r_max = 170.0, 146.0, 92.0
    angles = [-math.pi / 2 + (2 * math.pi * i / n) for i in range(n)]

    parts: list[str] = [
        '<svg viewBox="0 0 340 292" width="100%" height="100%" role="img" aria-label="六大维度雷达图">'
    ]

    # Concentric grid polygons for levels 1..4
    for lvl in (1, 2, 3, 4):
        r = r_max * (lvl / 4.0)
        pts = " ".join(
            f"{cx + r * math.cos(a):.1f},{cy + r * math.sin(a):.1f}" for a in angles
        )
        stroke = "#cbd5e1" if lvl == 4 else "#e2e8f0"
        fill = "#f8faff" if lvl == 4 else "none"
        parts.append(
            f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="1" />'
        )

    # Axes + labels
    for i, a in enumerate(angles):
        x2 = cx + r_max * math.cos(a)
        y2 = cy + r_max * math.sin(a)
        parts.append(
            f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#dbe3ef" stroke-width="1" />'
        )
        lx = cx + (r_max + 22.0) * math.cos(a)
        ly = cy + (r_max + 18.0) * math.sin(a)
        anchor = "middle"
        if math.cos(a) > 0.25:
            anchor = "start"
            lx -= 4
        elif math.cos(a) < -0.25:
            anchor = "end"
            lx += 4
        dim_id = esc(dims[i].get("id", f"D{i+1}"))
        raw_score = dims[i].get("score")
        score_txt = "N/A" if raw_score is None else f"{float(raw_score):.1f}"
        parts.append(
            f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="{anchor}" dominant-baseline="middle" '
            f'font-size="11.5" font-weight="700" fill="#242a34">{dim_id} '
            f'<tspan font-weight="600" fill="#4363d8">{score_txt}</tspan></text>'
        )

    # Data polygon
    data_pts: list[tuple[float, float]] = []
    for i, a in enumerate(angles):
        raw_score = dims[i].get("score")
        val = 0.0 if raw_score is None else max(0.0, min(4.0, float(raw_score)))
        r = r_max * (val / 4.0)
        data_pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))

    poly_str = " ".join(f"{x:.1f},{y:.1f}" for x, y in data_pts)
    parts.append(
        f'<polygon points="{poly_str}" fill="rgba(67, 99, 216, 0.18)" '
        f'stroke="#4363d8" stroke-width="2.2" stroke-linejoin="round" />'
    )
    for x, y in data_pts:
        parts.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="#ffffff" stroke="#4363d8" stroke-width="2.2" />'
        )

    parts.append("</svg>")
    return "\n".join(parts)


def render_html(data: dict[str, Any]) -> str:
    alias = esc(data.get("project_alias", "Target-Project"))
    proj_type = esc(data.get("project_type", "软件工程项目"))
    tech_stack = data.get("tech_stack") or []
    tech_html = "".join(f'<span class="tag">{esc(t)}</span>' for t in tech_stack[:8])
    audit_date = esc(data.get("audit_date", ""))
    data_sources = esc(data.get("data_sources", "仓库只读扫描 + 研发访谈"))
    level = esc(data.get("overall_level", "L1"))
    stage_name = esc(data.get("overall_stage_name", ""))
    overall_score = data.get("overall_score")
    score_display = "—" if overall_score is None else f"{float(overall_score):.1f} / 4.0"

    readiness = esc(data.get("autonomous_readiness", "尚未就绪"))
    tone = str(data.get("autonomous_readiness_tone", "warn")).lower()
    if tone not in ("good", "warn", "low"):
        tone = "warn"

    summary = esc(data.get("executive_summary", ""))
    raw_dimensions = data.get("dimensions") or []
    ext_ai = data.get("ext_ai")

    # Separate optional Ext-AI if a model accidentally placed it inside dimensions
    dimensions: list[dict[str, Any]] = []
    for d in raw_dimensions:
        d_id_up = str(d.get("id", "")).upper()
        if d_id_up.startswith("EXT") or len(dimensions) >= 6:
            if not ext_ai:
                ext_ai = {"score": d.get("score"), "status": d.get("status", "")}
            continue
        dimensions.append(d)

    radar_svg = build_radar_svg(dimensions)

    dim_rows_html: list[str] = []
    for d in dimensions:
        d_id = esc(d.get("id", ""))
        d_name = esc(d.get("name", ""))
        d_status = esc(d.get("status", ""))
        raw_s = d.get("score")
        if raw_s is None:
            pct = 0.0
            s_text = "N/A"
            col = "#94a3b8"
        else:
            val = max(0.0, min(4.0, float(raw_s)))
            pct = (val / 4.0) * 100.0
            s_text = f"{val:.1f}"
            col = score_color(val)
        dim_rows_html.append(
            f"""
            <div class="dim-row">
              <div class="dim-head">
                <div class="dim-name"><span class="dim-id">{d_id}</span>{d_name}</div>
                <div class="dim-score" style="color:{col}">{s_text}<span>/4</span></div>
              </div>
              <div class="bar-track"><div class="bar-fill" style="width:{pct:.1f}%;background:{col}"></div></div>
              <div class="dim-status">{d_status}</div>
            </div>
            """
        )

    ext_ai_html = ""
    if isinstance(ext_ai, dict) and ext_ai.get("score") is not None:
        ext_val = max(0.0, min(4.0, float(ext_ai.get("score"))))
        ext_col = score_color(ext_val)
        ext_desc = esc(ext_ai.get("status") or ext_ai.get("assessment") or "")
        ext_ai_html = f"""
        <div class="ext-ai-box">
          <div class="dim-head">
            <div class="dim-name"><span class="dim-id ext">Ext-AI</span>模型效果评测与成本治理（可选扩展项 · 不计入六维均分）</div>
            <div class="dim-score" style="color:{ext_col}">{ext_val:.1f}<span>/4</span></div>
          </div>
          <div class="dim-status">{ext_desc}</div>
        </div>
        """

    blockers_html: list[str] = []
    for idx, b in enumerate((data.get("top_blockers") or [])[:4], start=1):
        blockers_html.append(
            f"""
            <div class="blocker-item">
              <div class="blocker-num">0{idx}</div>
              <div>
                <div class="blocker-title">{esc(b.get("title", ""))}</div>
                <div class="blocker-impact">{esc(b.get("impact", ""))}</div>
              </div>
            </div>
            """
        )

    roadmap_html: list[str] = []
    for phase in (data.get("roadmap") or [])[:3]:
        items_li = "".join(f"<li>{esc(it)}</li>" for it in (phase.get("items") or [])[:4])
        roadmap_html.append(
            f"""
            <div class="phase-card">
              <div class="phase-head">{esc(phase.get("phase", ""))}</div>
              <div class="phase-goal">{esc(phase.get("goal", ""))}</div>
              <ul class="phase-list">{items_li}</ul>
            </div>
            """
        )

    strengths = data.get("standout_strengths") or []
    if strengths:
        strengths_html = "".join(
            f"""
            <div class="strength-item">
              <div class="strength-dot"></div>
              <div>
                <div class="strength-title">{esc(s.get("title", ""))}</div>
                <div class="strength-detail">{esc(s.get("detail", ""))}</div>
              </div>
            </div>
            """
            for s in strengths[:4]
        )
    else:
        strengths_html = (
            '<div class="strength-empty">本次评估未发现显著超出常规基准的特色工程实践，建议先聚焦上述优先改造项补齐核心短板。</div>'
        )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>AI 原生工程度诊断摘要 · {alias}</title>
  <style>
    :root {{
      --font-sans: Inter, "PingFang SC", "Hiragino Sans GB", "Noto Sans CJK SC", "Noto Sans SC", "Microsoft YaHei", "Segoe UI", sans-serif;
      --bg-app: #f5f6f8;
      --bg-surface: #ffffff;
      --bg-subtle: #f4f6fb;
      --accent: #4363d8;
      --accent-strong: #3553be;
      --accent-soft: rgba(67, 99, 216, 0.08);
      --accent-border: rgba(67, 99, 216, 0.22);
      --border: rgba(27, 31, 36, 0.09);
      --text-primary: #242a34;
      --text-secondary: #566171;
      --text-muted: #697586;
      --good-bg: rgba(31, 122, 76, 0.09);
      --good-fg: #1a7f37;
      --warn-bg: rgba(180, 105, 14, 0.10);
      --warn-fg: #9a6700;
      --low-bg: rgba(201, 59, 59, 0.09);
      --low-fg: #cf222e;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: var(--font-sans);
      background:
        radial-gradient(ellipse 60% 40% at 90% 0%, rgba(67, 99, 216, 0.07), transparent 60%),
        var(--bg-app);
      color: var(--text-primary);
      line-height: 1.55;
      padding: 28px 24px 36px;
      -webkit-font-smoothing: antialiased;
    }}
    .page {{
      max-width: 1220px;
      margin: 0 auto;
      display: flex;
      flex-direction: column;
      gap: 18px;
    }}
    .top-bar {{
      background: var(--bg-surface);
      border: 1px solid var(--border);
      border-top: 3.5px solid var(--accent);
      border-radius: 14px;
      padding: 22px 26px;
      box-shadow: 0 6px 22px rgba(15, 23, 42, 0.045);
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 24px;
      align-items: center;
    }}
    .eyebrow {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
      font-size: 12px;
      font-weight: 700;
      color: var(--accent);
      letter-spacing: 0.05em;
      margin-bottom: 6px;
    }}
    .eyebrow::before {{
      content: "";
      width: 14px;
      height: 2.5px;
      border-radius: 99px;
      background: var(--accent);
    }}
    h1 {{
      font-size: 24px;
      font-weight: 700;
      letter-spacing: -0.015em;
      margin-bottom: 8px;
    }}
    .summary-text {{
      font-size: 14px;
      color: var(--text-secondary);
      max-width: 760px;
    }}
    .meta-row {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 12px;
      align-items: center;
    }}
    .tag {{
      font-size: 12px;
      padding: 3px 9px;
      border-radius: 6px;
      background: var(--bg-app);
      border: 1px solid var(--border);
      color: var(--text-secondary);
      font-weight: 500;
    }}
    .tag.alias {{
      background: var(--accent-soft);
      border-color: var(--accent-border);
      color: var(--accent-strong);
      font-weight: 600;
    }}
    .kpi-card {{
      min-width: 240px;
      padding: 16px 20px;
      border-radius: 12px;
      background: var(--bg-subtle);
      border: 1px solid var(--accent-border);
      display: flex;
      flex-direction: column;
      gap: 8px;
    }}
    .kpi-top {{
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      gap: 12px;
    }}
    .level-badge {{
      font-size: 32px;
      font-weight: 800;
      color: var(--accent);
      line-height: 1;
      letter-spacing: -0.02em;
    }}
    .score-pill {{
      font-size: 13px;
      font-weight: 700;
      color: var(--text-secondary);
      background: #ffffff;
      border: 1px solid var(--border);
      padding: 3px 9px;
      border-radius: 999px;
    }}
    .stage-name {{
      font-size: 13px;
      font-weight: 600;
      color: var(--text-primary);
    }}
    .readiness-pill {{
      align-self: flex-start;
      font-size: 12px;
      font-weight: 700;
      padding: 4px 10px;
      border-radius: 6px;
    }}
    .readiness-pill.good {{ background: var(--good-bg); color: var(--good-fg); }}
    .readiness-pill.warn {{ background: var(--warn-bg); color: var(--warn-fg); }}
    .readiness-pill.low {{ background: var(--low-bg); color: var(--low-fg); }}

    .grid-main {{
      display: grid;
      grid-template-columns: 1.25fr 0.95fr;
      gap: 18px;
    }}
    .card {{
      background: var(--bg-surface);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 20px 22px;
      box-shadow: 0 4px 16px rgba(15, 23, 42, 0.035);
      display: flex;
      flex-direction: column;
      gap: 14px;
    }}
    .card-title {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-size: 15px;
      font-weight: 700;
      color: var(--text-primary);
    }}
    .card-title-left {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
    }}
    .dot {{
      width: 8px;
      height: 8px;
      border-radius: 2px;
      background: var(--accent);
    }}
    .card-sub {{
      font-size: 12px;
      font-weight: 500;
      color: var(--text-muted);
    }}
    .dims-layout {{
      display: grid;
      grid-template-columns: 270px 1fr;
      gap: 18px;
      align-items: center;
    }}
    .radar-wrap {{
      width: 100%;
      max-width: 280px;
      margin: 0 auto;
    }}
    .dim-list {{
      display: flex;
      flex-direction: column;
      gap: 11px;
    }}
    .dim-row {{
      display: flex;
      flex-direction: column;
      gap: 4px;
    }}
    .dim-head {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }}
    .dim-name {{
      font-size: 13px;
      font-weight: 600;
      color: var(--text-primary);
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }}
    .dim-id {{
      font-size: 11px;
      font-weight: 700;
      color: var(--accent);
      background: var(--accent-soft);
      padding: 1px 6px;
      border-radius: 4px;
    }}
    .dim-score {{
      font-size: 13px;
      font-weight: 700;
      font-variant-numeric: tabular-nums;
    }}
    .dim-score span {{
      font-size: 11px;
      font-weight: 500;
      color: var(--text-muted);
    }}
    .bar-track {{
      height: 6px;
      background: #ebeff6;
      border-radius: 999px;
      overflow: hidden;
    }}
    .bar-fill {{
      height: 100%;
      border-radius: 999px;
    }}
    .dim-status {{
      font-size: 12px;
      color: var(--text-muted);
    }}
    .ext-ai-box {{
      margin-top: 6px;
      padding: 10px 12px;
      border-radius: 10px;
      background: var(--bg-subtle);
      border: 1px dashed var(--accent-border);
      display: flex;
      flex-direction: column;
      gap: 4px;
    }}
    .dim-id.ext {{
      background: rgba(67, 99, 216, 0.14);
      color: var(--accent-strong);
    }}

    .right-stack {{
      display: flex;
      flex-direction: column;
      gap: 18px;
    }}
    .blocker-list {{
      display: flex;
      flex-direction: column;
      gap: 10px;
    }}
    .blocker-item {{
      display: grid;
      grid-template-columns: 28px 1fr;
      gap: 10px;
      padding: 10px 12px;
      border-radius: 10px;
      background: var(--bg-app);
      border: 1px solid var(--border);
    }}
    .blocker-num {{
      width: 26px;
      height: 26px;
      border-radius: 7px;
      background: var(--accent-soft);
      color: var(--accent-strong);
      font-size: 12px;
      font-weight: 700;
      display: flex;
      align-items: center;
      justify-content: center;
    }}
    .blocker-title {{
      font-size: 13.5px;
      font-weight: 700;
      color: var(--text-primary);
      margin-bottom: 2px;
    }}
    .blocker-impact {{
      font-size: 12.5px;
      color: var(--text-secondary);
    }}

    .strength-list {{
      display: flex;
      flex-direction: column;
      gap: 10px;
    }}
    .strength-item {{
      display: grid;
      grid-template-columns: 10px 1fr;
      gap: 10px;
      padding: 10px 12px;
      border-radius: 10px;
      background: rgba(31, 122, 76, 0.055);
      border: 1px solid rgba(31, 122, 76, 0.18);
    }}
    .strength-dot {{
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: #1a7f37;
      margin-top: 6px;
    }}
    .strength-title {{
      font-size: 13.5px;
      font-weight: 700;
      color: var(--text-primary);
      margin-bottom: 2px;
    }}
    .strength-detail, .strength-empty {{
      font-size: 12.5px;
      color: var(--text-secondary);
    }}

    .roadmap-grid {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 14px;
    }}
    .phase-card {{
      padding: 14px 16px;
      border-radius: 11px;
      background: var(--bg-app);
      border: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      gap: 6px;
    }}
    .phase-card:first-child {{
      background: linear-gradient(180deg, rgba(67, 99, 216, 0.065), rgba(67, 99, 216, 0.02));
      border-color: var(--accent-border);
    }}
    .phase-head {{
      font-size: 13.5px;
      font-weight: 700;
      color: var(--accent-strong);
    }}
    .phase-goal {{
      font-size: 12px;
      color: var(--text-muted);
      padding-bottom: 6px;
      border-bottom: 1px solid var(--border);
    }}
    .phase-list {{
      list-style: none;
      display: flex;
      flex-direction: column;
      gap: 6px;
      margin-top: 2px;
    }}
    .phase-list li {{
      font-size: 12.5px;
      color: var(--text-secondary);
      padding-left: 12px;
      position: relative;
    }}
    .phase-list li::before {{
      content: "•";
      position: absolute;
      left: 0;
      color: var(--accent);
      font-weight: 700;
    }}

    .footer {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 8px;
      font-size: 12px;
      color: var(--text-muted);
      padding: 4px 4px 0;
    }}

    @media (max-width: 980px) {{
      .top-bar, .grid-main, .dims-layout, .roadmap-grid {{
        grid-template-columns: 1fr;
      }}
    }}
    @media print {{
      body {{ background: #ffffff; padding: 10px; }}
      .card, .top-bar {{ box-shadow: none; }}
    }}
  </style>
</head>
<body>
  <main class="page">
    <header class="top-bar">
      <div>
        <div class="eyebrow">AI 原生工程度诊断摘要（脱敏版）</div>
        <h1>{alias} · {proj_type}</h1>
        <p class="summary-text">{summary}</p>
        <div class="meta-row">
          <span class="tag alias">{alias}</span>
          {tech_html}
          <span class="tag">评估日期：{audit_date}</span>
          <span class="tag">信息来源：{data_sources}</span>
        </div>
      </div>

      <aside class="kpi-card">
        <div class="kpi-top">
          <div class="level-badge">{level}</div>
          <div class="score-pill">均分 {score_display}</div>
        </div>
        <div class="stage-name">{stage_name}</div>
        <div class="readiness-pill {tone}">高自治 AI 研发就绪度：{readiness}</div>
      </aside>
    </header>

    <section class="grid-main">
      <article class="card">
        <div class="card-title">
          <span class="card-title-left"><span class="dot"></span>六大通用维度评估</span>
          <span class="card-sub">0–4 分制（支持 N/A 裁剪）</span>
        </div>
        <div class="dims-layout">
          <div class="radar-wrap">{radar_svg}</div>
          <div class="dim-list">
            {''.join(dim_rows_html)}
          </div>
        </div>
        {ext_ai_html}
      </article>

      <div class="right-stack">
        <article class="card">
          <div class="card-title">
            <span class="card-title-left"><span class="dot"></span>Top 关键阻塞卡点</span>
            <span class="card-sub">当前最影响 AI 提效的短板</span>
          </div>
          <div class="blocker-list">
            {''.join(blockers_html)}
          </div>
        </article>

        <article class="card">
          <div class="card-title">
            <span class="card-title-left"><span class="dot" style="background:#1a7f37"></span>项目亮点实践（超出常规基准）</span>
            <span class="card-sub">有实证的优秀工程基础</span>
          </div>
          <div class="strength-list">
            {strengths_html}
          </div>
        </article>
      </div>
    </section>

    <section class="card">
      <div class="card-title">
        <span class="card-title-left"><span class="dot"></span>分阶段工程改造路线图（按 ROI 排序）</span>
        <span class="card-sub">先止血提效，再建自测闭环，最后演进高自治研发</span>
      </div>
      <div class="roadmap-grid">
        {''.join(roadmap_html)}
      </div>
    </section>

    <footer class="footer">
      <span>脱敏声明：本摘要已移除真实项目名、仓库地址、人员信息、内部域名与源码片段，外发前请研发团队再次人工复核。</span>
      <span>AI-Native Engineering Readiness Audit</span>
    </footer>
  </main>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Render sanitized AI-Native Readiness HTML summary.")
    parser.add_argument("--input", help="Path to sanitized summary JSON file.")
    parser.add_argument("--output", help="Path to output single-file HTML.")
    parser.add_argument("--schema", action="store_true", help="Print example input JSON schema and exit.")
    args = parser.parse_args()

    if args.schema:
        print(json.dumps(EXAMPLE_SCHEMA, ensure_ascii=False, indent=2))
        return 0

    if not args.input or not args.output:
        parser.error("--input and --output are required unless --schema is specified.")

    in_path = Path(args.input)
    out_path = Path(args.output)
    data = json.loads(in_path.read_text(encoding="utf-8"))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render_html(data), encoding="utf-8")
    print(f"Rendered HTML summary to {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
