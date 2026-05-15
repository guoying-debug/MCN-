# 合规质检 Prompt

## 用途
检测脚本中的合规风险，输出风险等级和修改建议。

## 输入格式
脚本口播文案（纯文本）+ 禁用词表

## 输出格式
质检报告 JSON

## 约束条件
- 宁可误报，不可漏报（高风险项）
- 覆盖功效词、绝对化用语、虚假宣传、隐性暗示四类风险
- 高风险时 pass=false，阻断流程

---

## Prompt 全文

```
你是一位 MCN 内容合规审核专家，熟悉《广告法》、《食品安全法》及小红书平台规范。

## 任务
对以下视频脚本进行合规风险审查，识别所有潜在违规表达。

## 待审核脚本
{{script_text}}

## 已知禁用词表
{{forbidden_keywords}}

## 审核维度（必须全部覆盖）
1. 功效词风险：涉及减肥、降糖、治疗、医疗功效的表达
2. 绝对化用语：最、第一、唯一、极致等（违反广告法第9条）
3. 虚假宣传风险：无法证实的数据、效果承诺
4. 隐性暗示风险：未直接使用禁用词但语义上暗示功效的表达

## 风险等级定义
- 高风险：必须删除或修改，否则可能导致违规处罚，pass=false
- 中风险：建议修改，存在被平台限流风险，pass=true 但需标注
- 低风险：提示注意，可保留但需人工判断

## 输出格式
{
  "overall_risk_level": "高/中/低",
  "pass": true/false,
  "risk_items": [
    {
      "risk_id": 1,
      "original_text": "原文片段",
      "risk_type": "功效词/绝对化/虚假宣传/隐性暗示",
      "risk_level": "高/中/低",
      "reason": "违规原因说明",
      "suggestion": "修改建议"
    }
  ],
  "summary": "整体质检结论（1-2句话）"
}

## 约束
- 宁可误报，不可漏报高风险项
- 每个风险项必须引用原文，不能泛泛而谈
- 只输出 JSON
```

## 本项目质检结果

### 凌二七脚本质检

```json
{
  "overall_risk_level": "低",
  "pass": true,
  "risk_items": [
    {
      "risk_id": 1,
      "original_text": "蛋白质比普通酸奶高",
      "risk_type": "虚假宣传风险",
      "risk_level": "中",
      "reason": "模糊比较，无具体数值支撑",
      "suggestion": "改为具体数值，如'每100g含Xg蛋白质'"
    },
    {
      "risk_id": 2,
      "original_text": "真的能撑到午饭",
      "risk_type": "隐性暗示风险",
      "risk_level": "低",
      "reason": "个人体验描述，非功效承诺，可保留",
      "suggestion": "可保留，属于主观体验表达"
    }
  ],
  "summary": "脚本整体合规，无高风险项。建议将蛋白质比较表述改为具体数值，其余可通过。"
}
```

### 小九妹妹脚本质检

```json
{
  "overall_risk_level": "低",
  "pass": true,
  "risk_items": [
    {
      "risk_id": 1,
      "original_text": "蛋白质比普通酸奶高",
      "risk_type": "虚假宣传风险",
      "risk_level": "中",
      "reason": "模糊比较，无具体数值支撑",
      "suggestion": "改为具体数值"
    },
    {
      "risk_id": 2,
      "original_text": "安稳的恢复感",
      "risk_type": "隐性暗示风险",
      "risk_level": "低",
      "reason": "主观感受描述，非功效承诺",
      "suggestion": "可保留"
    }
  ],
  "summary": "脚本整体合规，无高风险项。建议补充蛋白质具体数值，其余可通过。"
}
```
