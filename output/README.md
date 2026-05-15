# Output 目录说明

本目录同时保留了 `正式交付结果` 与 `迭代调试过程`，便于评审同时查看最终产物和工作流迭代痕迹。

## 建议优先查看

如只看最终结果，建议按以下顺序查看：

1. `凌二七_早餐_正式版/final_script.md`
2. `小九妹妹_练后_正式版/final_script.md`
3. `凌二七_早餐_正式版/quality_report.json`
4. `小九妹妹_练后_正式版/quality_report.json`
5. `凌二七_早餐_正式版/feishu_url.txt`
6. `小九妹妹_练后_正式版/feishu_url.txt`

## 正式版目录

以下目录为本次提交建议重点查看的正式产物：

- `凌二七_早餐_正式版/`
- `小九妹妹_练后_正式版/`

每个正式版目录中包含：

- `brief_structured.json`
- `sample_analysis.json` 或对应风格分析结果
- `style_card.json`
- `script_draft.json`
- `quality_report_rule.json`
- `quality_report_llm.json`
- `quality_report.json`
- `final_script.md`
- `job_record.json`
- `feishu_url.txt`

## 迭代版目录

以下目录为 Prompt 调优、风格抽取优化和流程联调过程中保留的中间版本：

- `凌二七_早餐_demo/`
- `凌二七_早餐_demo_1/`
- `凌二七_早餐_style_v2/`

这些目录用于展示真实迭代过程，不作为最终交付主结果。

## 其他文件说明

- `feishu_url.txt`：历史测试过程中生成的顶层飞书链接文件，保留用于迭代记录，正式结果以各正式版目录中的 `feishu_url.txt` 为准
