# Skill: mcn-script-assistant

## 适用场景

MCN 机构为品牌方交付小红书商单脚本，需要：
- 快速匹配博主风格生成种草内容
- 合规质检后自动归档至飞书文档
- 可复用于不同品牌、不同博主、不同场景的脚本交付

---

## 输入材料

### 必填

| 参数 | 类型 | 说明 |
|------|------|------|
| `brief` | 文本 | 品牌 Brief（支持纯文本） |
| `influencer_samples` | 文本列表 | 博主内容样本，至少 2-3 条字幕/文案原文 |

### 可选参数

| 参数 | 默认值 | 可选值 |
|------|--------|--------|
| `scene` | 早餐场景 | 早餐场景 / 运动后场景 / 下午茶场景 |
| `script_count` | 1 | 1-3 |
| `write_feishu` | false | true / false |
| `feishu_title` | null | 飞书文档标题，开启写入时可选 |
| `risk_threshold` | 高风险阻断 | 高风险阻断 / 中风险阻断 |

---

## 执行步骤

```
Step 1  Brief 拆解
        Prompt: prompts/01_brief_parser.md
        输入: brief 文本
        输出: brief_structured.json

Step 2  博主风格提取
        Prompt: prompts/02_style_extractor.md
        输入: influencer_samples
        输出: style_card.json
        注: 支持人工编辑 style_card.json 覆盖 AI 提取结果

Step 3  脚本生成
        Prompt: prompts/03_script_generator.md
        输入: brief_structured.json + style_card.json + scene
        输出: script_draft.json

Step 4  合规质检
        Prompt: prompts/04_risk_checker.md
        输入: script_draft.json 中的口播文案 + brief_structured.forbidden_keywords
        输出: quality_report.json
        阻断逻辑: overall_risk_level=高 → 返回修改意见，不继续
                  overall_risk_level=中/低 → 标注后继续

Step 5  飞书文档写入
        脚本: feishu/write_to_feishu.py
        输入: 通过质检的 final_script.md + feishu_title
        输出: 飞书文档 URL + 写入日志
```

---

## 输出格式

```
output/{job_id}/
  brief_structured.json      # 结构化 Brief
  style_card.json            # 博主风格卡片
  script_draft.json          # 脚本草稿（含分镜）
  quality_report.json        # 质检报告
  final_script.md            # 最终脚本（Markdown，供人工查阅）
  feishu_url.txt             # 飞书文档链接（如已写入）
```

---

## 风险检查清单

在脚本进入飞书写入步骤前，需通过以下全部检查：

- [ ] 无功效词（减肥 / 降糖 / 治疗 / 医疗）
- [ ] 无绝对化用语（最 / 第一 / 唯一）
- [ ] 无未经证实的数据承诺
- [ ] 产品植入自然，无硬广感
- [ ] 脚本时长在 60-90 秒范围内（字数 180-270 字）
- [ ] 语言风格与博主 style_card 匹配
- [ ] quality_report.json 中 pass=true

---

## 调用方式

### CLI

```bash
python run_workflow.py ^
  --brief examples/brief_轻醒.txt ^
  --samples examples/凌二七_samples.txt ^
  --influencer-name 凌二七 ^
  --scene 早餐场景 ^
  --job-name 凌二七_早餐_demo ^
  --write-feishu ^
  --feishu-title "轻醒-凌二七-早餐脚本"
```

### API

```
POST /api/skills/mcn-script-assistant
Content-Type: application/json

{
  "brief": "...",
  "influencer_samples": ["字幕原文1", "字幕原文2"],
  "scene": "早餐场景",
  "write_feishu": true,
  "feishu_title": "轻醒-凌二七-早餐脚本"
}
```

---

## 替换与扩展

| 需求 | 操作 |
|------|------|
| 换 LLM | 修改 `.env` 中的 `ZHIPU_MODEL` 或 `ZHIPU_BASE_URL` |
| 换质检规则 | 编辑 `config/risk_keywords.yaml`，无需改代码 |
| 换飞书为 Notion | 替换 `feishu/write_to_feishu.py`，保持相同的输入接口 |
| 新增博主 | 提供新博主字幕样本，重新运行 Step 2，其余步骤不变 |
