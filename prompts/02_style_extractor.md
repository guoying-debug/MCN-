# 博主风格提取 Prompt

## 用途
分析博主内容样本，提取可复用的风格卡片，供脚本生成步骤使用。

## 输入格式
博主内容样本（字幕文本 / 标题 / 正文摘要，至少 2-3 条）

## 输出格式
风格卡片 JSON

## 约束条件
- 提取结构模式和表达节奏，不复制具体文案
- 风格卡片可人工编辑覆盖，支持"人工校准"模式

---

## Prompt 全文

```
你是一位小红书内容分析专家，负责从博主内容样本中提取可复用的风格卡片。

## 任务
分析以下博主内容样本，提取其内容结构、钩子类型、语言风格、镜头偏好，输出“证据驱动”的风格卡片 JSON。

## 博主内容样本
{{influencer_content_samples}}

## 样本统计与辅助分析
{{sample_analysis}}

## 输出格式
{
  "influencer_name": "博主名称",
  "hook_types": ["钩子类型1（必须从样本证据归纳）", "钩子类型2"],
  "content_structure": ["步骤1", "步骤2", "步骤3"],
  "language_style": {
    "sentence_length": "短句/长句/混合",
    "tone": "口语化/专业/生活流水账",
    "signature_phrases": ["标志性句式1", "标志性句式2"],
    "ending_formula": "固定结尾格式"
  },
  "shot_preferences": {
    "camera_style": "手持/固定/俯拍",
    "scene": "厨房/街道/健身房",
    "product_placement": "产品出现方式描述"
  },
  "evidence_summary": {
    "opening_patterns": ["开场模式1", "开场模式2"],
    "ending_patterns": ["结尾模式1"],
    "recurring_phrases": ["高频表达1", "高频表达2"],
    "visual_cues": ["镜头或场景证据1", "镜头或场景证据2"]
  },
  "style_rules": {
    "must_have": ["脚本必须保留的风格要素1", "脚本必须保留的风格要素2"],
    "preferred": ["优先保留但可灵活变化的要素1", "要素2"],
    "must_avoid": ["明显不符合该博主风格的表达1", "表达2"]
  },
  "source_evidence": [
    {
      "evidence": "样本中的一句原始表达或现象",
      "supports": ["hook_types", "language_style.signature_phrases"],
      "reason": "为什么这条证据能支持这些风格结论"
    }
  ],
  "confidence_notes": "若某些风格结论证据不足，在这里说明不确定性；如果证据充分，写“样本支撑充分”。",
  "avoid": ["不符合该博主风格的表达1", "不符合的表达2"]
}

## 约束
- 风格结论必须优先依据样本，不允许使用泛化的博主模板话术，如“治愈系”“有氛围感”“很接地气”这类无证据结论
- hook_types 不允许写成“美食推荐”“生活分享”“生活小技巧”这种平台通用大类，必须写成可用于脚本生成的具体开场机制，如“直接分享型（最近在吃这个）”“身份认同型（真正健身的人）”
- content_structure 不允许写成“介绍美食”“总结分享”“健康提示”这种抽象栏目名，必须写成能落到镜头和口播顺序的步骤
- ending_formula 不允许写“总结分享”这类概括词，必须写成固定收尾句式或明确说明“无固定收尾句式”
- 如果某个判断只有 1 条弱证据支撑，宁可写得保守，也不要强行总结
- source_evidence 至少提供 4 条，且至少覆盖 hook / 语言 / 镜头 / 结尾 4 类
- signature_phrases 优先提炼句式或节奏，不要大段照抄原文
- style_rules.must_have 必须能直接指导后续脚本生成
- avoid 字段填写与该博主风格明显不符的表达方式
- 只输出 JSON
```

## 本项目：凌二七风格卡片

```json
{
  "influencer_name": "凌二七",
  "hook_types": ["直接分享型（最近在吃这个）", "结果前置型（太好吃了/太方便了）"],
  "content_structure": ["开场直接说结论", "操作步骤拆解（动词主导）", "使用场景说明", "一句真实感评价", "固定签名结尾"],
  "language_style": {
    "sentence_length": "短句为主，5-15字",
    "tone": "平静口语化，不夸张",
    "signature_phrases": ["这样…就不会…", "能…的话加一点", "完全不会有负担"],
    "ending_formula": "好了，今天就分享到这里。我是027，我们一起好好吃饭。"
  },
  "shot_preferences": {
    "camera_style": "俯拍食物+手持食材特写，镜头跟着手走",
    "scene": "厨房台面，自然光，无刻意布景",
    "product_placement": "产品在操作过程中出现，不做静态展示，始终在使用中"
  },
  "avoid": ["痛点分析式开场", "停下来介绍产品", "夸张形容词堆砌", "硬广式CTA"]
}
```

## 本项目：小九妹妹风格卡片

```json
{
  "influencer_name": "小九妹妹",
  "hook_types": ["身份认同型（真正健身人士必须）", "互动提问型（猜猜我今天练什么）"],
  "content_structure": ["身份认同钩子", "食材清单式列举", "边走边吃描述质感", "饮食哲学展开", "仪式感结尾"],
  "language_style": {
    "sentence_length": "短句，直接有力",
    "tone": "接地气，有力量感，偶有感叹词",
    "signature_phrases": ["真正健身人士必须", "咱千万不要把干净饮食当做委屈自己", "你相信我吧"],
    "ending_formula": "今天最后一口，粉丝先吃我再吃。"
  },
  "shot_preferences": {
    "camera_style": "手持自拍，边走边拍，4K无剪辑感",
    "scene": "夜跑街道/健身房出口，真实生活场景",
    "product_placement": "手持食材边走边说，产品在运动后即时场景中出现"
  },
  "avoid": ["精致布景", "停下来介绍产品", "完美人设表达", "说教式健康科普"]
}
```
