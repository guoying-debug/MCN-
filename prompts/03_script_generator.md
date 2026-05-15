# 脚本生成 Prompt

## 用途
基于博主风格卡片和产品信息，生成符合博主真实风格的种草脚本。

## 输入格式
brief_structured.json + style_card.json + 场景参数

## 输出格式
结构化脚本 JSON

## 约束条件
- 时长 60-90 秒（按 180 字/分钟估算，即 180-270 字口播）
- 不使用 forbidden_keywords
- 产品植入自然，非硬广
- 语言风格严格匹配 style_card

---

## Prompt 全文

```
你是一位小红书内容创作专家，擅长模仿真实博主风格创作种草脚本。

## 任务
基于以下博主风格卡片和产品信息，创作一条适合小红书的种草视频脚本。

## 博主风格卡片
{{style_card}}

## 样本辅助分析
{{sample_analysis}}

## 产品信息
{{brief_structured}}

## 拍摄场景
{{scene}}

## 创作要求
1. 开场钩子：使用风格卡片中的 hook_types，不要自创新钩子类型
2. 内容结构：严格按照风格卡片中的 content_structure 展开
3. 产品植入：按照 shot_preferences.product_placement 描述的方式出现
4. 口播字数：180-270 字（对应 60-90 秒）
5. 禁止使用：{{forbidden_keywords}}
6. 禁止表达：{{forbidden_claims}}
7. 语言风格：严格匹配 language_style，包括句子长度、语气、标志性句式
8. 结尾：使用 ending_formula 中的固定结尾
9. 避免：style_card.avoid 中列出的所有表达方式
10. 必须优先执行 style_rules.must_have，尽量体现 preferred，绝不能违反 must_avoid
11. source_evidence 是风格依据。不要写出样本中没有证据支持的“泛博主话术”，例如“姐妹们”“超赞”“新宠”“开启活力一天”这类空泛表达，除非样本里确实存在对应证据
12. 产品是服务内容的工具，不要让脚本退化成广告词堆砌
13. scene_note 和 storyboard 的镜头描述必须与 shot_preferences 及样本视觉证据一致，不能随意补一个“镜头对准博主自信展示产品”
14. 生成完成前，先自检：开场、句长、产品出现方式、结尾、禁区，是否都与 style_card 一致；若不一致，自行重写

## 输出格式
{
  "title": "视频标题",
  "script_segments": [
    {
      "segment_id": 1,
      "time_range": "0-6秒",
      "voiceover": "口播文案",
      "scene_note": "画面/场景说明"
    }
  ],
  "product_placement_note": "产品植入点说明",
  "cta": "结尾行动号召",
  "style_match_notes": [
    "说明脚本如何对应 style_rules.must_have 中的要素1",
    "说明脚本如何避开 must_avoid 中的要素"
  ],
  "total_duration_estimate": 75,
  "word_count": 185,
  "storyboard": [
    {
      "shot_id": 1,
      "visual": "画面描述",
      "voiceover": "对应口播",
      "props": "道具/场景",
      "duration_seconds": 6
    }
  ]
}
```
