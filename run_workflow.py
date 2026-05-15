from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

from llm_client import ZhipuChatClient, load_project_env


PROJECT_ROOT = Path(__file__).resolve().parent
PROMPTS_DIR = PROJECT_ROOT / "prompts"
CONFIG_DIR = PROJECT_ROOT / "config"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "output"
LIBRARY_DIR = PROJECT_ROOT / "library"


def read_text(file_path: str | Path) -> str:
    return Path(file_path).read_text(encoding="utf-8")


def write_text(file_path: str | Path, content: str) -> None:
    Path(file_path).write_text(content, encoding="utf-8")


def write_json(file_path: str | Path, payload: Any) -> None:
    write_text(file_path, json.dumps(payload, ensure_ascii=False, indent=2))


def safe_name(value: str) -> str:
    value = re.sub(r"[\\/:*?\"<>|]+", "_", value).strip()
    value = re.sub(r"\s+", "_", value)
    return value or "job"


def ensure_output_dir(output_root: Path, job_name: str | None) -> Path:
    base_name = safe_name(job_name or datetime.now().strftime("%Y%m%d_%H%M%S"))
    candidate = output_root / base_name
    if not candidate.exists():
        candidate.mkdir(parents=True, exist_ok=True)
        return candidate

    suffix = 1
    while True:
        numbered = output_root / f"{base_name}_{suffix}"
        if not numbered.exists():
            numbered.mkdir(parents=True, exist_ok=True)
            return numbered
        suffix += 1


def load_prompt_template(filename: str) -> str:
    content = read_text(PROMPTS_DIR / filename)
    match = re.search(r"## Prompt 全文\s*```([\s\S]*?)```", content)
    if match:
        return match.group(1).strip()
    return content


def render_prompt(template: str, values: dict[str, str]) -> str:
    rendered = template
    for key, value in values.items():
        rendered = rendered.replace(f"{{{{{key}}}}}", value)
    return rendered


def load_samples(sample_paths: list[str]) -> str:
    parts: list[str] = []
    for index, path in enumerate(sample_paths, start=1):
        sample_path = Path(path)
        parts.append(f"### 样本 {index}: {sample_path.name}\n{read_text(sample_path).strip()}")
    return "\n\n".join(parts)


def extract_sample_lines(sample_paths: list[str]) -> list[str]:
    lines: list[str] = []
    for path in sample_paths:
        for raw_line in read_text(path).splitlines():
            line = raw_line.strip()
            if not line:
                continue
            if "：" in line:
                prefix, value = line.split("：", 1)
                if prefix.startswith("标题") or prefix.startswith("字幕"):
                    line = value.strip()
            lines.append(line)
    return lines


def top_recurring_fragments(lines: list[str]) -> list[str]:
    counter: Counter[str] = Counter()
    for line in lines:
        fragments = re.split(r"[，。！？；、,.!?]", line)
        for fragment in fragments:
            fragment = fragment.strip()
            if 4 <= len(fragment) <= 14:
                counter[fragment] += 1
    return [fragment for fragment, count in counter.most_common(8) if count >= 2]


def find_visual_cues(lines: list[str]) -> list[str]:
    cue_keywords = [
        "手持",
        "俯拍",
        "镜头",
        "台面",
        "厨房",
        "街道",
        "健身房",
        "边走",
        "自拍",
        "特写",
        "近景",
        "自然光",
    ]
    cues: list[str] = []
    for line in lines:
        if any(keyword in line for keyword in cue_keywords):
            cues.append(line)
    return cues[:8]


def build_sample_analysis(sample_paths: list[str]) -> dict[str, Any]:
    lines = extract_sample_lines(sample_paths)
    content_lines = [line for line in lines if not line.startswith("###")]
    line_lengths = [len(line) for line in content_lines if line]
    opening_samples = content_lines[:4]
    ending_samples = content_lines[-4:] if content_lines else []
    first_person_lines = [line for line in content_lines if "我" in line][:6]
    question_count = sum("？" in line or "?" in line for line in content_lines)
    exclamation_count = sum("！" in line or "!" in line for line in content_lines)
    short_line_count = sum(len(line) <= 15 for line in content_lines)

    return {
        "sample_file_count": len(sample_paths),
        "sample_line_count": len(content_lines),
        "average_line_length": round(sum(line_lengths) / len(line_lengths), 1) if line_lengths else 0,
        "short_line_ratio": round(short_line_count / len(content_lines), 2) if content_lines else 0,
        "question_line_count": question_count,
        "exclamation_line_count": exclamation_count,
        "opening_samples": opening_samples,
        "ending_samples": ending_samples,
        "first_person_examples": first_person_lines,
        "recurring_fragments": top_recurring_fragments(content_lines),
        "visual_cues": find_visual_cues(content_lines),
    }


def style_card_needs_retry(style_card: dict[str, Any]) -> bool:
    generic_terms = {
        "美食推荐",
        "生活分享",
        "生活小技巧",
        "介绍美食",
        "制作步骤",
        "健康小贴士",
        "总结分享",
    }
    checks: list[str] = []
    checks.extend(str(item) for item in style_card.get("hook_types", []))
    checks.extend(str(item) for item in style_card.get("content_structure", []))
    checks.extend(str(item) for item in style_card.get("style_rules", {}).get("must_have", []))
    checks.append(str(style_card.get("language_style", {}).get("ending_formula", "")))
    source_evidence = style_card.get("source_evidence", [])

    if len(source_evidence) < 4:
        return True
    for text in checks:
        if text in generic_terms:
            return True
    return False


def load_risk_config() -> dict[str, list[str]]:
    config_path = CONFIG_DIR / "risk_keywords.yaml"
    return yaml.safe_load(read_text(config_path))


def extract_snippet(text: str, keyword: str, width: int = 16) -> str:
    index = text.find(keyword)
    if index == -1:
        return keyword
    start = max(0, index - width)
    end = min(len(text), index + len(keyword) + width)
    return text[start:end].strip()


def build_rule_based_quality_report(script_text: str, risk_config: dict[str, list[str]]) -> dict[str, Any]:
    risk_items: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()

    def add_item(original_text: str, risk_type: str, risk_level: str, reason: str, suggestion: str) -> None:
        key = (original_text, risk_type)
        if key in seen:
            return
        seen.add(key)
        risk_items.append(
            {
                "risk_id": len(risk_items) + 1,
                "original_text": original_text,
                "risk_type": risk_type,
                "risk_level": risk_level,
                "reason": reason,
                "suggestion": suggestion,
                "source": "规则",
            }
        )

    for keyword in risk_config.get("core_forbidden_keywords", []):
        if keyword in script_text:
            add_item(
                extract_snippet(script_text, keyword),
                "功效词",
                "高",
                f"出现敏感功效词“{keyword}”，存在明显违规风险。",
                "删除该表述，改为客观口感、使用场景或个人主观体验。",
            )

    for keyword in risk_config.get("absolute_terms", []):
        if keyword in script_text:
            add_item(
                extract_snippet(script_text, keyword),
                "绝对化",
                "中",
                f"出现绝对化用语“{keyword}”，可能触发广告法风险。",
                "改为更克制的主观表达，避免绝对结论。",
            )

    for keyword in risk_config.get("implicit_health_claims", []):
        if keyword in script_text:
            add_item(
                extract_snippet(script_text, keyword),
                "隐性暗示",
                "中",
                f"表述“{keyword}”可能被理解为健康或效果承诺。",
                "改为个人体验或场景描述，不暗示可验证效果。",
            )

    for keyword in risk_config.get("risky_cta", []):
        if keyword in script_text:
            add_item(
                extract_snippet(script_text, keyword),
                "虚假宣传",
                "中",
                f"强刺激购买口径“{keyword}”容易显得硬广且有夸大风险。",
                "改为自然分享或轻量行动引导。",
            )

    for keyword in risk_config.get("comparison_patterns", []):
        if keyword in script_text:
            snippet = extract_snippet(script_text, keyword)
            if not re.search(r"\d", snippet):
                add_item(
                    snippet,
                    "虚假宣传",
                    "中",
                    "出现与同类产品比较的说法，但缺少可验证数值或来源支撑。",
                    "补充明确数据来源，或改为主观体验描述。",
                )

    overall = "低"
    if any(item["risk_level"] == "高" for item in risk_items):
        overall = "高"
    elif any(item["risk_level"] == "中" for item in risk_items):
        overall = "中"

    summary = "规则检查未发现明显高风险词。"
    if overall == "高":
        summary = "规则检查发现高风险词，建议先修改后再进入投放或归档。"
    elif overall == "中":
        summary = "规则检查发现若干中风险表达，建议人工复核并优化措辞。"

    return {
        "overall_risk_level": overall,
        "pass": overall != "高",
        "risk_items": risk_items,
        "summary": summary,
    }


def merge_quality_reports(rule_report: dict[str, Any], llm_report: dict[str, Any]) -> dict[str, Any]:
    merged_items: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()

    for source_name, report in (("规则", rule_report), ("模型", llm_report)):
        for item in report.get("risk_items", []):
            original_text = str(item.get("original_text", "")).strip()
            risk_type = str(item.get("risk_type", "")).strip()
            if not original_text or not risk_type:
                continue
            key = (original_text, risk_type)
            if key in seen:
                continue
            seen.add(key)
            merged_items.append(
                {
                    "risk_id": len(merged_items) + 1,
                    "original_text": original_text,
                    "risk_type": risk_type,
                    "risk_level": str(item.get("risk_level", "低")).strip() or "低",
                    "reason": str(item.get("reason", "")).strip(),
                    "suggestion": str(item.get("suggestion", "")).strip(),
                    "source": item.get("source", source_name),
                }
            )

    overall = "低"
    if any(item["risk_level"] == "高" for item in merged_items):
        overall = "高"
    elif any(item["risk_level"] == "中" for item in merged_items):
        overall = "中"

    high_count = sum(1 for item in merged_items if item["risk_level"] == "高")
    medium_count = sum(1 for item in merged_items if item["risk_level"] == "中")
    low_count = sum(1 for item in merged_items if item["risk_level"] == "低")
    summary = f"综合规则与模型审查，共识别 {len(merged_items)} 项风险：高风险 {high_count} 项，中风险 {medium_count} 项，低风险 {low_count} 项。"

    return {
        "overall_risk_level": overall,
        "pass": overall != "高",
        "risk_items": merged_items,
        "summary": summary,
    }


def join_voiceover(script_draft: dict[str, Any]) -> str:
    segments = script_draft.get("script_segments") or []
    voiceovers = [str(segment.get("voiceover", "")).strip() for segment in segments if segment.get("voiceover")]
    if voiceovers:
        return "\n".join(voiceovers)
    return json.dumps(script_draft, ensure_ascii=False)


def markdown_table(rows: list[list[str]]) -> list[str]:
    if not rows:
        return []
    header = "| " + " | ".join(rows[0]) + " |"
    separator = "| " + " | ".join(["---"] * len(rows[0])) + " |"
    body = ["| " + " | ".join(row) + " |" for row in rows[1:]]
    return [header, separator, *body]


def build_markdown(
    influencer_name: str,
    scene: str,
    style_card: dict[str, Any],
    script_draft: dict[str, Any],
    quality_report: dict[str, Any],
) -> str:
    title = str(script_draft.get("title", f"{influencer_name} 脚本"))
    lines = [
        f"# {influencer_name} | AI 生成脚本与分镜",
        "",
        f"**标题**：{title}",
        f"**场景**：{scene}",
        f"**风险等级**：{quality_report.get('overall_risk_level', '未知')}",
        "",
        "## 风格卡片摘要",
        f"- 钩子类型：{', '.join(style_card.get('hook_types', []))}",
        f"- 内容结构：{' -> '.join(style_card.get('content_structure', []))}",
        f"- 语言风格：{style_card.get('language_style', {}).get('tone', '')}",
        f"- 镜头偏好：{style_card.get('shot_preferences', {}).get('camera_style', '')}",
        "",
        "## 脚本正文",
        "",
    ]

    for segment in script_draft.get("script_segments", []):
        time_range = segment.get("time_range", "")
        voiceover = segment.get("voiceover", "")
        scene_note = segment.get("scene_note", "")
        lines.extend(
            [
                f"### [{time_range}]",
                f"> {voiceover}",
                "",
                f"场景：{scene_note}",
                "",
            ]
        )

    lines.extend(
        [
            "## 产品植入说明",
            str(script_draft.get("product_placement_note", "未提供")),
            "",
            "## 合规质检",
            quality_report.get("summary", ""),
            "",
        ]
    )

    risk_rows = [["风险级别", "风险类型", "原文片段", "建议"]]
    for item in quality_report.get("risk_items", []):
        risk_rows.append(
            [
                str(item.get("risk_level", "")),
                str(item.get("risk_type", "")),
                str(item.get("original_text", "")).replace("\n", " "),
                str(item.get("suggestion", "")).replace("\n", " "),
            ]
        )
    if len(risk_rows) > 1:
        lines.extend(markdown_table(risk_rows))
    else:
        lines.append("未发现需要标注的风险项。")

    storyboard_rows = [["镜头", "画面", "口播", "道具/场景", "时长"]]
    for shot in script_draft.get("storyboard", []):
        storyboard_rows.append(
            [
                str(shot.get("shot_id", "")),
                str(shot.get("visual", "")).replace("\n", " "),
                str(shot.get("voiceover", "")).replace("\n", " "),
                str(shot.get("props", "")).replace("\n", " "),
                str(shot.get("duration_seconds", "")),
            ]
        )

    lines.extend(["", "## 分镜设计"])
    if len(storyboard_rows) > 1:
        lines.extend(markdown_table(storyboard_rows))
    else:
        lines.append("未提供分镜。")

    lines.extend(
        [
            "",
            f"**总字数**：{script_draft.get('word_count', '未知')}",
            f"**预估时长**：{script_draft.get('total_duration_estimate', '未知')} 秒",
        ]
    )
    return "\n".join(lines).strip() + "\n"


def read_json_if_exists(file_path: Path, default: Any) -> Any:
    if not file_path.exists():
        return default
    return json.loads(read_text(file_path))


def upsert_index_entry(index_path: Path, key_field: str, entry: dict[str, Any]) -> None:
    entries = read_json_if_exists(index_path, [])
    replaced = False
    for idx, current in enumerate(entries):
        if current.get(key_field) == entry.get(key_field):
            entries[idx] = entry
            replaced = True
            break
    if not replaced:
        entries.append(entry)
    write_json(index_path, entries)


def append_jsonl(file_path: Path, entry: dict[str, Any]) -> None:
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with file_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")


def update_asset_library(
    *,
    job_dir: Path,
    args: argparse.Namespace,
    brief_structured: dict[str, Any],
    style_card: dict[str, Any],
    sample_analysis: dict[str, Any],
    script_draft: dict[str, Any],
    quality_report: dict[str, Any],
) -> None:
    jobs_dir = LIBRARY_DIR / "jobs"
    brands_dir = LIBRARY_DIR / "brands"
    influencers_dir = LIBRARY_DIR / "influencers"
    jobs_dir.mkdir(parents=True, exist_ok=True)
    brands_dir.mkdir(parents=True, exist_ok=True)
    influencers_dir.mkdir(parents=True, exist_ok=True)

    created_at = datetime.now().isoformat(timespec="seconds")
    brand_name = str(brief_structured.get("brand_name", "未知品牌"))
    influencer_name = str(style_card.get("influencer_name") or args.influencer_name)
    job_id = job_dir.name

    job_record = {
        "job_id": job_id,
        "created_at": created_at,
        "model": args.model,
        "brand_name": brand_name,
        "influencer_name": influencer_name,
        "scene": args.scene,
        "sample_files": args.samples,
        "quality_pass": quality_report.get("pass"),
        "risk_level": quality_report.get("overall_risk_level"),
        "output_dir": str(job_dir),
        "final_script_path": str(job_dir / "final_script.md"),
        "quality_report_path": str(job_dir / "quality_report.json"),
    }
    write_json(job_dir / "job_record.json", job_record)
    append_jsonl(jobs_dir / "index.jsonl", job_record)

    brand_asset_path = brands_dir / f"{safe_name(brand_name)}.json"
    brand_asset = read_json_if_exists(
        brand_asset_path,
        {
            "brand_name": brand_name,
            "jobs": [],
        },
    )
    brand_asset.update(
        {
            "brand_name": brand_name,
            "product_name": brief_structured.get("product_name"),
            "product_features": brief_structured.get("product_features", []),
            "target_audience": brief_structured.get("target_audience", {}),
            "use_scenarios": brief_structured.get("use_scenarios", []),
            "content_style": brief_structured.get("content_style"),
            "last_updated_at": created_at,
            "latest_job_id": job_id,
        }
    )
    brand_jobs = [job for job in brand_asset.get("jobs", []) if job.get("job_id") != job_id]
    brand_jobs.append(
        {
            "job_id": job_id,
            "scene": args.scene,
            "influencer_name": influencer_name,
            "risk_level": quality_report.get("overall_risk_level"),
            "output_dir": str(job_dir),
        }
    )
    brand_asset["jobs"] = brand_jobs[-20:]
    write_json(brand_asset_path, brand_asset)
    upsert_index_entry(
        brands_dir / "index.json",
        "brand_name",
        {
            "brand_name": brand_name,
            "product_name": brief_structured.get("product_name"),
            "latest_job_id": job_id,
            "last_updated_at": created_at,
            "asset_path": str(brand_asset_path),
        },
    )

    influencer_asset_path = influencers_dir / f"{safe_name(influencer_name)}.json"
    influencer_asset = read_json_if_exists(
        influencer_asset_path,
        {
            "influencer_name": influencer_name,
            "jobs": [],
        },
    )
    influencer_asset.update(
        {
            "influencer_name": influencer_name,
            "style_card": style_card,
            "sample_analysis": sample_analysis,
            "sample_files": args.samples,
            "last_updated_at": created_at,
            "latest_job_id": job_id,
        }
    )
    influencer_jobs = [job for job in influencer_asset.get("jobs", []) if job.get("job_id") != job_id]
    influencer_jobs.append(
        {
            "job_id": job_id,
            "brand_name": brand_name,
            "scene": args.scene,
            "risk_level": quality_report.get("overall_risk_level"),
            "output_dir": str(job_dir),
        }
    )
    influencer_asset["jobs"] = influencer_jobs[-20:]
    write_json(influencer_asset_path, influencer_asset)
    upsert_index_entry(
        influencers_dir / "index.json",
        "influencer_name",
        {
            "influencer_name": influencer_name,
            "latest_job_id": job_id,
            "last_updated_at": created_at,
            "asset_path": str(influencer_asset_path),
        },
    )


def maybe_write_to_feishu(markdown_path: Path, feishu_title: str) -> str:
    from feishu.write_to_feishu import create_document, insert_blocks

    lines = read_text(markdown_path).splitlines()
    document_id, _ = create_document(feishu_title)
    insert_blocks(document_id, lines)
    return f"https://docs.feishu.cn/docx/{document_id}"


def run_json_step(
    client: ZhipuChatClient,
    prompt_file: str,
    values: dict[str, str],
    *,
    temperature: float,
    max_tokens: int | None = None,
) -> Any:
    prompt = render_prompt(load_prompt_template(prompt_file), values)
    return client.generate_json(
        "你是一个严格遵守格式要求的中文内容工作流助手。若用户要求只输出 JSON，你必须返回合法 JSON，且不附加解释。",
        prompt,
        temperature=temperature,
        max_tokens=max_tokens,
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="运行 MCN 商单脚本自动化工作流")
    parser.add_argument("--brief", required=True, help="品牌 brief 文本文件路径")
    parser.add_argument("--samples", nargs="+", required=True, help="达人样本文本文件路径，可传多个")
    parser.add_argument("--influencer-name", required=True, help="达人名称")
    parser.add_argument("--scene", required=True, help="拍摄场景，例如 早餐场景 / 运动后场景")
    parser.add_argument("--job-name", help="输出任务名，默认使用时间戳")
    parser.add_argument("--output-root", default=str(DEFAULT_OUTPUT_DIR), help="输出目录根路径")
    parser.add_argument("--model", default="glm-4-flash", help="智谱模型名称")
    parser.add_argument("--write-feishu", action="store_true", help="质检通过后自动写入飞书")
    parser.add_argument("--feishu-title", help="飞书文档标题，默认使用脚本标题")
    return parser.parse_args()


def main() -> None:
    load_project_env()
    args = parse_args()
    output_root = Path(args.output_root)
    output_root.mkdir(parents=True, exist_ok=True)
    job_dir = ensure_output_dir(output_root, args.job_name or f"{args.influencer_name}_{args.scene}")

    client = ZhipuChatClient(model=args.model)
    brief_text = read_text(args.brief).strip()
    sample_text = load_samples(args.samples)
    sample_analysis = build_sample_analysis(args.samples)
    risk_config = load_risk_config()

    print("Step 1/5: 解析 Brief...")
    brief_structured = run_json_step(
        client,
        "01_brief_parser.md",
        {"brief_text": brief_text},
        temperature=0.2,
    )
    write_json(job_dir / "brief_structured.json", brief_structured)

    print("Step 2/5: 提取达人风格...")
    style_prompt_values = {
        "influencer_content_samples": sample_text,
        "sample_analysis": json.dumps(sample_analysis, ensure_ascii=False, indent=2),
    }
    style_card = run_json_step(
        client,
        "02_style_extractor.md",
        style_prompt_values,
        temperature=0.3,
        max_tokens=4096,
    )
    if style_card_needs_retry(style_card):
        print("  检测到风格卡过于泛化，自动重试一次...")
        retry_analysis = dict(sample_analysis)
        retry_analysis["generic_terms_to_avoid"] = [
            "美食推荐",
            "生活分享",
            "生活小技巧",
            "介绍美食",
            "制作步骤",
            "健康小贴士",
            "总结分享",
        ]
        retry_analysis["retry_instruction"] = (
            "请把 hook_types、content_structure、ending_formula 写得更贴近样本原句和内容机制，"
            "避免平台通用分类标签。"
        )
        style_card = run_json_step(
            client,
            "02_style_extractor.md",
            {
                "influencer_content_samples": sample_text,
                "sample_analysis": json.dumps(retry_analysis, ensure_ascii=False, indent=2),
            },
            temperature=0.2,
            max_tokens=4096,
        )
    if not style_card.get("influencer_name"):
        style_card["influencer_name"] = args.influencer_name
    write_json(job_dir / "sample_analysis.json", sample_analysis)
    write_json(job_dir / "style_card.json", style_card)

    print("Step 3/5: 生成脚本...")
    script_draft = run_json_step(
        client,
        "03_script_generator.md",
        {
            "style_card": json.dumps(style_card, ensure_ascii=False, indent=2),
            "sample_analysis": json.dumps(sample_analysis, ensure_ascii=False, indent=2),
            "brief_structured": json.dumps(brief_structured, ensure_ascii=False, indent=2),
            "scene": args.scene,
            "forbidden_keywords": json.dumps(brief_structured.get("forbidden_keywords", []), ensure_ascii=False),
            "forbidden_claims": json.dumps(brief_structured.get("forbidden_claims", []), ensure_ascii=False),
        },
        temperature=0.7,
        max_tokens=4096,
    )
    write_json(job_dir / "script_draft.json", script_draft)

    print("Step 4/5: 进行合规质检...")
    script_text = join_voiceover(script_draft)
    rule_report = build_rule_based_quality_report(script_text, risk_config)
    write_json(job_dir / "quality_report_rule.json", rule_report)

    llm_quality_report = run_json_step(
        client,
        "04_risk_checker.md",
        {
            "script_text": script_text,
            "forbidden_keywords": json.dumps(
                sorted(
                    set(brief_structured.get("forbidden_keywords", []))
                    | set(risk_config.get("core_forbidden_keywords", []))
                ),
                ensure_ascii=False,
            ),
        },
        temperature=0.1,
    )
    llm_quality_report["source"] = "模型"
    write_json(job_dir / "quality_report_llm.json", llm_quality_report)

    quality_report = merge_quality_reports(rule_report, llm_quality_report)
    write_json(job_dir / "quality_report.json", quality_report)

    print("Step 5/5: 导出 Markdown...")
    final_script_markdown = build_markdown(
        args.influencer_name,
        args.scene,
        style_card,
        script_draft,
        quality_report,
    )
    write_text(job_dir / "final_script.md", final_script_markdown)
    update_asset_library(
        job_dir=job_dir,
        args=args,
        brief_structured=brief_structured,
        style_card=style_card,
        sample_analysis=sample_analysis,
        script_draft=script_draft,
        quality_report=quality_report,
    )

    if args.write_feishu and quality_report.get("pass"):
        feishu_title = args.feishu_title or str(script_draft.get("title", f"{args.influencer_name}脚本"))
        feishu_url = maybe_write_to_feishu(job_dir / "final_script.md", feishu_title)
        write_text(job_dir / "feishu_url.txt", feishu_url)
        print(f"飞书写入完成: {feishu_url}")
    elif args.write_feishu:
        print("检测到高风险内容，已阻断飞书写入。")

    print(f"任务输出目录: {job_dir}")


if __name__ == "__main__":
    main()
