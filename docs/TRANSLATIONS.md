# Language maintenance

English is the source language. The Settings selector exposes English and Simplified Chinese. Review 1.1 uses the two compiled resources from this repository so an older language ZIP does not silently replace them.

| Source | Runtime | Review 1.1 audit |
| --- | --- | --- |
| zh.po | zh.mo via GNU gettext | 3,160 active entries checked, 1,216 enabled |
| zh.ts | zh.qm via Qt Linguist | 1,028 messages checked, 712 enabled |
| research.py | REVIEW_EN and ui_text | Review-specific bilingual labels |

The audit combined catalogue-wide terminology and formatting checks with manual corrections to the main menus, AI status and activity log, speaker labels, settings, categories and interview coding. Entries still marked fuzzy or unfinished, empty translations and unsafe placeholder matches fall back to English. The totals count catalogue entries and include duplicate messages in different contexts. They do not measure the percentage of visible screens translated.

For changes, edit the source catalogue in UTF-8. Preserve line breaks, interpolation fields, rich-text tags and keyboard shortcuts. Check sentence fragments alongside the values the application inserts. Clear fuzzy or unfinished status only after checking the complete message in context. Rebuild zh.mo with GNU msgfmt or polib and zh.qm with Qt lrelease -nounfinished. Commit both source and compiled files. Run the bundle self-test in addition to checking both languages in the application.

## 简体中文约定

- Action Log 用“日志”，Journals 用“研究日志”，两者分别记录软件操作与研究者自己的思考。
- Code 用“编码”，Category 用“分类”，Coder 用“编码员”，Case 用“案例”，Speaker 用“发言人”。
- AI 保留缩写。AI Agent 用“AI 助手”，AI: Ready 用“AI 就绪”。模型、协议、产品名和文件格式保留常用写法。
- 先核对按钮触发的动作，再区分“刷新”“刷新并整理”“保存整理”和“应用”。取消片段标记与删除编码是不同操作。
- 仅翻译界面固定文案。保留访谈、编码名、姓名、文件路径和备忘录的原始内容。
