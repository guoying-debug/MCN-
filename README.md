# MCN 商单脚本生成助手

## 项目概述

本项目用于完成「AI Agent 解决方案实习生-实操测试题（MCN 业务方向）」的交付要求，面向 MCN 商单脚本生产场景，构建了一条可实际运行的工作流：

`Brief 拆解 -> 达人风格提取 -> 脚本生成 -> 合规质检 -> 飞书归档`

当前默认使用智谱 `glm-4-flash` 完成前 4 个 AI 步骤，使用飞书 Docx API 完成最终文档归档。

## 完成情况

| 模块 | 状态 | 说明 |
|------|------|------|
| Brief 拆解 | 已完成并可运行 | 将原始品牌 brief 转成结构化 JSON |
| 达人风格提取 | 已完成并可运行 | 从达人样本中提取证据驱动的风格卡片 |
| 脚本生成 | 已完成并可运行 | 生成结构化脚本正文、分镜和植入说明 |
| 合规质检 | 已完成并可运行 | 规则引擎 + 模型双重审查 |
| 飞书写入 | 已完成并验证 | 质检通过后可自动写入飞书文档 |
| 任务索引 | 已完成并可运行 | 自动沉淀品牌、达人和任务资产 |

## 本次交付内容

- `report.md`：达人调研与方案说明
- `prompts/`：4 个工作流 Prompt
- `run_workflow.py`：端到端工作流入口
- `llm_client.py`：智谱 API 封装
- `config/risk_keywords.yaml`：风险词规则配置
- `examples/`：品牌 brief 与达人样本
- `output/`：脚本、质检结果、飞书链接等运行产物
- `library/`：品牌、达人、任务索引资产库

## 工作流说明

### 1. Brief 拆解

输入品牌 brief，输出 `brief_structured.json`，统一品牌目标、卖点、受众、约束与投放信息。

### 2. 达人风格提取

输入达人样本，输出 `sample_analysis.json` 与 `style_card.json`。当前版本强调“证据驱动”，尽量避免抽象、泛化的人设描述。

### 3. 脚本生成

结合品牌 brief 与达人风格卡，生成符合达人语气、场景和植入方式的脚本正文、分镜、时长与产品植入说明。

### 4. 合规质检

先使用规则引擎检查敏感词、绝对化表达与风险表述，再由模型做语义级二次审查，生成 `quality_report.json`。

### 5. 飞书归档

当质检通过后，自动调用飞书 Docx API 创建文档并写入最终脚本内容，同时落盘 `feishu_url.txt`。

## 飞书验证结果

- 验证状态：已打通
- 验证文档（凌二七）：https://ycnaz4j3o4kr.feishu.cn/docx/GpDUdgz30ozTVrxsokOc3SsZnpd
- 验证文档（小九妹妹）：https://ycnaz4j3o4kr.feishu.cn/docx/PduRdlnuWoaXi4xdReLceY5GnZ1
- 验证说明：已成功创建文档并写入两位达人示例脚本内容

更多接入说明见 [feishu/README.md](feishu/README.md)。

## 交付建议

建议按题目要求以 GitHub 仓库形式提交，并确保评审打开仓库首页即可快速找到以下内容：

- `README.md`：项目概述、运行方式、飞书接入方式、最终飞书链接
- `report.md`：达人调研、参考依据、脚本与分镜设计思路
- `prompts/`：4 个核心 Prompt
- `skills/mcn-script-assistant/SKILL.md`：可复用 Skill 定义
- `references/`：达人主页截图或参考资料
- `output/`：最终脚本、分镜、质检结果、飞书链接

推荐提交顺序：

1. 先看 `README.md`，了解项目完成情况与飞书验证结果
2. 再看 `report.md`，查看达人筛选与内容拆解依据
3. 查看 `prompts/` 与 `SKILL.md`，了解工作流与复用方式
4. 最后打开 `output/` 和飞书链接，核验最终产物

## 快速开始

### 环境准备

```bash
cd mcn-script-assistant
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 环境变量

复制 `.env.example` 为 `.env`，或直接复用上级工作区中的 `.env`。

```bash
ZHIPUAI_API_KEY=your_zhipu_api_key
ZHIPU_MODEL=glm-4-flash
ZHIPU_BASE_URL=https://open.bigmodel.cn/api/paas/v4

FEISHU_APP_ID=cli_xxxxxxxxxxxxxxxx
FEISHU_APP_SECRET=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
FEISHU_FOLDER_TOKEN=
```

说明：

- `ZHIPUAI_API_KEY` 用于调用智谱 `glm-4-flash`
- `FEISHU_*` 仅在需要写入飞书时必填
- `.env` 仅保留在本地，不应提交到 Git

### 运行完整工作流

```bash
python run_workflow.py ^
  --brief examples/brief_轻醒.txt ^
  --samples examples/凌二七_samples.txt ^
  --influencer-name 凌二七 ^
  --scene 早餐场景 ^
  --job-name 凌二七_早餐_demo
```

### 运行并写入飞书

```bash
python run_workflow.py ^
  --brief examples/brief_轻醒.txt ^
  --samples examples/小九妹妹_samples.txt ^
  --influencer-name 小九妹妹 ^
  --scene 运动后场景 ^
  --job-name 小九妹妹_练后_demo ^
  --write-feishu ^
  --feishu-title "轻醒-小九妹妹-练后脚本"
```

## 输出结果

每次运行都会在 `output/<job_name>/` 下生成如下产物：

```text
brief_structured.json
sample_analysis.json
style_card.json
script_draft.json
quality_report_rule.json
quality_report_llm.json
quality_report.json
final_script.md
job_record.json
feishu_url.txt
```

同时自动更新资产索引：

```text
library/brands/index.json
library/brands/<brand>.json
library/influencers/index.json
library/influencers/<name>.json
library/jobs/index.jsonl
```

## 仓库结构

```text
/
├── README.md
├── report.md
├── llm_client.py
├── run_workflow.py
├── config/
│   └── risk_keywords.yaml
├── library/
│   ├── brands/
│   ├── influencers/
│   └── jobs/
├── examples/
│   ├── brief_轻醒.txt
│   ├── 凌二七_samples.txt
│   └── 小九妹妹_samples.txt
├── prompts/
│   ├── 01_brief_parser.md
│   ├── 02_style_extractor.md
│   ├── 03_script_generator.md
│   └── 04_risk_checker.md
├── feishu/
│   ├── README.md
│   └── write_to_feishu.py
└── output/
    └── ...
```

## 项目亮点

- 采用“Prompt + 工作流 + 规则兜底”的组合方式，而不是仅停留在静态 Prompt 展示
- 风格卡抽取加入样本证据分析，降低“泛达人风格”问题
- 输出结构统一为 JSON 与 Markdown，便于后续 API 化和平台接入
- 增加 `library/` 资产库，沉淀品牌、达人与任务索引，便于复用
- 已完成真实飞书接入验证，不是伪代码或概念演示

## 注意事项

- Prompt 资产位于 `prompts/`，修改 Prompt 不需要改主流程代码
- 风险词配置位于 `config/risk_keywords.yaml`，可独立维护
- 若模型输出 JSON 不稳定，优先优化 Prompt 中的格式约束
- 若质检结果为高风险，工作流会阻断飞书写入

## 已知限制

- 当前达人样本输入仍以文本文件为主，尚未接入自动抓取
- 合规检查以规则和通用模型审查为主，不能替代法务审核
- 飞书写入目前按行插入，复杂表格样式会被简化
