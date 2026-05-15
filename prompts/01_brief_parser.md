# Brief 拆解 Prompt

## 用途
将非结构化品牌 Brief 转换为标准化 JSON，供后续步骤消费。

## 输入格式
纯文本品牌 Brief

## 输出格式
固定字段 JSON

## 约束条件
- 不推断、不补充 Brief 中未明确提及的信息
- forbidden_keywords 必须包含 Brief 中明确的限制词，以及行业通用合规限制
- 只输出 JSON，不输出任何解释文字

---

## Prompt 全文

```
你是一位 MCN 内容策划专家，负责将品牌 Brief 解析为结构化数据。

## 任务
将以下品牌 Brief 解析为标准 JSON 格式，严格按照输出格式要求输出，不添加 Brief 中未明确提及的内容。

## 输入 Brief
{{brief_text}}

## 输出格式（严格遵循）
{
  "brand_name": "品牌名称",
  "product_name": "产品名称",
  "product_features": ["卖点1", "卖点2"],
  "target_audience": {
    "age_range": "年龄范围",
    "gender": "性别",
    "location": "城市级别",
    "interests": ["兴趣标签1", "兴趣标签2"]
  },
  "use_scenarios": ["场景1", "场景2"],
  "platform": "平台名称",
  "content_style": "内容调性描述",
  "forbidden_claims": ["禁止表达1", "禁止表达2"],
  "forbidden_keywords": ["禁用词1", "禁用词2"]
}

## 约束
- forbidden_claims 必须包含：减肥、治疗、降糖、降血糖、医疗功效、瘦身等功效性表达
- 如 Brief 中某字段信息不足，填写 null，不要推断
- 只输出 JSON，不输出任何解释文字
```

## 本项目实际输入

```
品牌：轻食酸奶「轻醒」
产品：0蔗糖高蛋白希腊酸奶，口味包含原味、蓝莓、黄桃
主要卖点：高蛋白、饱腹感、低负担，适合早餐、运动后、下午茶
目标人群：22-35岁城市女性，关注健身、控糖、轻食和上班族效率生活
投放平台：小红书短视频；希望内容自然种草，不要硬广
限制：不能承诺减肥、治疗、降糖等功效；避免夸大效果；脚本需要适合真实达人拍摄
```

## 本项目实际输出

```json
{
  "brand_name": "轻醒",
  "product_name": "0蔗糖高蛋白希腊酸奶",
  "product_features": ["高蛋白", "饱腹感强", "低负担", "0蔗糖", "口味多样（原味/蓝莓/黄桃）"],
  "target_audience": {
    "age_range": "22-35岁",
    "gender": "女性",
    "location": "城市",
    "interests": ["健身", "控糖", "轻食", "上班族效率生活"]
  },
  "use_scenarios": ["早餐", "运动后", "下午茶"],
  "platform": "小红书",
  "content_style": "自然种草，不要硬广",
  "forbidden_claims": ["承诺减肥", "治疗功效", "降糖", "降血糖", "瘦身", "夸大效果"],
  "forbidden_keywords": ["减肥", "治疗", "降糖", "降血糖", "医疗", "功效", "最", "第一", "唯一"]
}
```
