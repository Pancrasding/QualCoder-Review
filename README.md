# QualCoder Review

**QualCoder Review 1.4.3** · [Downloads / 下载](https://github.com/Pancrasding/QualCoder-Review/releases) · [English guide](docs/README.md) · [中文使用手册](docs/README.zh-CN.md) · [Build checks](https://github.com/Pancrasding/QualCoder-Review/actions/workflows/build.yml)

An independent English and Simplified Chinese edition of [QualCoder 4.0](https://github.com/ccbogel/QualCoder/tree/4.0) for qualitative research.

## Code text · 在原文旁整理编码

**Why take the long way home?** Lin walks by the river to unwind after work. Zhou takes the same detour between the school run and the start of the working day. Both passages share one code, *Riverside detour*. Click either excerpt below the transcript to read it in context. The diagram keeps its filters, position and zoom.

![Code text showing the two participants’ colour-coded diagram, Lin’s transcript, both excerpts and file notes](docs/images/code-text-diagram-en.png)

*Fictional interviews in the Windows app. [See the code tree](docs/images/code-text-tree-en.png) · [查看中文编码树](docs/images/code-text-tree-zh.png)*

**同样是绕路走河边，两个人为什么这样走？** 小林在下班后多走十分钟，好从工作中抽离出来。小周把送完孩子到上班前的空当留给自己。在下面的虚构访谈里，选中左侧的“绕路走河边 [2]”，就能看到两位受访者的原话和各自的备忘录。

![中文文本编码界面，左侧对照两份访谈，中间高亮原文，下方按受访者列出片段，右侧记录追问](docs/images/code-text-diagram-zh.png)

| Task / 操作 | In Code text / 文本编码界面 |
| --- | --- |
| **Read · 初读** | Select a code in the tree to highlight a passage. Use **Prev / Next** to step through matches. 在编码树里点选编码，按“上一处 / 下一处”逐段回看。 |
| **Compare · 对照** | Switch to **Diagram** and select two files. Colours identify participants. Double-click a code to jump to the transcript. 切换到整理图，多选两份访谈，按颜色区分受访者。双击编码可跨文件定位。 |
| **Write · 记录** | Double-click a code or excerpt memo to edit it. Use file notes on the right for questions to revisit. 双击下方备忘录即可编辑，右侧文件笔记可以记录追问，导出为 Word、Markdown 或纯文本。 |
| **Organise · 归类** | Right-click a node to move it. Review pending changes before applying them. 右键调整分类和层级，核对后点“保存整理”。未提交的整理图改动会在本机保留草稿。 |

### 1.3.1 · Save Project As / 项目另存为

Use **Project → Save Project As** to continue in a checked copy. The title bar shows the active project. New code and category dialogs keep their size while you type and erase.

用「项目 → 项目另存为」创建副本并切换到新项目。标题栏显示当前项目名。新建编码或分类时，反复输入和退格不会再撑高窗口。

### 1.3.0 · 整理图与 Memo 跳转

Right-click a sticky note and choose **Show in memo summary** to highlight it alongside the other memos for that interview. Click any parent in the details pane to focus the diagram without losing your reading position. **Exactly 0** finds codes with no text excerpts across the project.

右键便签，选「在 Memo 汇总中查看」，即可高亮该条目，同时对照本次访谈的其他 Memo。点击「隶属」路径中的任意一级，左图定位，原文留在原处。「恰好 0 段」可找出全项目没有文本标记的编码。

## Memo maps · 从文件笔记到分析图

**Does having ten minutes to spare always mean choosing the river?** Open **Coding → Memo summary**, start an analysis and link the excerpts. Zhou’s change of route after dark challenges that idea. Double-click a card to edit its memo or right-click an excerpt to check the interview.

![An analytical memo with two participants, a comparison and a counterexample](docs/images/code-text-map-en.png)

**有空就会走河边吗？** 在文件笔记点「＋ 分析」，把小林和小周的访谈放到一起。小周天黑后改走有人的街道，这条反例提醒我们还要考虑安全感。右键片段回到上下文，再决定是否调整原来的判断。

[中文分析图](docs/images/code-text-map-zh.png) · [Memo 汇总示例](docs/images/code-text-memos-zh.png) · [Worked example / 双语练习](docs/memo-example.md)

### 1.4.3 · Review suggested links / 复核沙盒建议

With a matching local proposal batch, open **Memo summary → Memo map → AI sandbox**. Filter by interview or theme, then select a memo to trace its code and passage. The sandbox controls are currently in Chinese. [Batch format and transfer](docs/sandbox.md)

有本机建议批次时，从「Memo 汇总 → 分析图 → AI 沙盒」进入。先按访谈或主题看总览，再点一条追问核对编码与原文。项目关系与建议分开展示，逐条确认后才写入。整理图使用 `[2]` 表示该编码对应两段文本。[批次格式与换机](docs/sandbox.md)

## Codex plugin · 本地插件

[Download QC Review for Codex 1.1.0](https://github.com/Pancrasding/QualCoder-Review/releases/download/v1.4.3/QC-Review-Codex-1.1.0.zip) · [Setup and permissions / 安装与权限](integrations/codex/README.md)

Search codes, excerpts and analytical memos. Read saved maps, trace claims back to interviews and check for counterexamples or gaps. Sandbox keeps proposals separate. Full access allows edits through QualCoder. Results returned to Codex enter the model context.

在 Codex 中检索编码、片段和独立分析 Memo，查看分析图，从论点追溯原文，也能从原文反查论点、核对反例和证据缺口。沙盒将建议单独保存，完全访问可通过 QC 写回。返回的材料会进入 Codex 模型上下文。

## About this edition · 关于这个版本

I’m a PhD student in human geography and urban planning. I used **vibe coding** to adapt QualCoder to the way I analyse Chinese-language interviews. I wanted to read transcripts, compare participants and organise codes without losing my place.

我是人文地理和城市规划领域的博士生。我用 vibe coding 把自己的中文访谈分析习惯融入 QualCoder，方便一边读原文，一边整理编码和记录想法。

My thanks to Colin Curtain, the QualCoder developers, translators and community for their work. This is an independent modification, with no claim of endorsement. See the [original manual](https://qualcoder.org/), [upstream introduction](UPSTREAM.md) and [LGPL licence](LICENSE.txt).

Based on upstream tag 4.0, commit `b95e021c93eb29a646ee7a8de196c281b7890ddf`. The modifications are distributed under LGPL-3.0-or-later.

## Versions / 版本

**Review** refers to revisiting excerpts and checking codes against the transcript. This edition has its own release numbers. [Review 18](https://github.com/Pancrasding/QualCoder-Review/releases/tag/v4.0-review.18) used the old build count. **1.1** succeeds it. A fix can be released as **1.1.2**, a feature update as **1.2** and a major change as **2.0**.

**Review** 指回看原文、复核编码。**1.1** 接续原先按开发轮次命名的 Review 18。后续修复用 **1.1.2**，新增功能用 **1.2**，重大改版用 **2.0**。原版 QualCoder 的版本号单独保留，方便查阅和引用。

English is the default. To use Simplified Chinese, select **Project → Settings → Language → 简体中文** and restart. You may still encounter English in upstream dialogs. Never include interview files, project archives or identifying screenshots in public issues.

首次启动默认英文。在 **Project → Settings → Language** 选择“简体中文”，重启后生效。可一边阅读访谈一边整理编码，按受访者配色、筛选、定位原文。整理图草稿保存在本机，正式提交前请核对“保存整理”的预览。反馈问题时请用虚构材料。

## Building and contributing

Use Python 3.12 in a clean virtual environment. Follow the [build workflow](.github/workflows/build.yml) for the platform-specific dependency install. Set `PYTHONPATH` to `src` and run `python -m qualcoder` from the repository root. For automated checks, set `QT_QPA_PLATFORM=offscreen`, run `python -m unittest discover tests`, build with `python -m PyInstaller --clean QualCoder-Review.spec` and run the packaged executable with `--review-self-test`. Unset the offscreen option before interactive use.

Review uses a source snapshot of QualCoder. To bring in upstream fixes, compare the baseline tag above with the proposed version, port the relevant changes on a separate branch and test with disposable projects. Pay particular attention to changes in the database schema, code trees and data export. Retain the original authors’ credits.

The Chinese catalogues are under [src/qualcoder/i18n](src/qualcoder/i18n). Review additions use fixed UI labels in [research.py](src/qualcoder/research.py). See the [translation notes](docs/TRANSLATIONS.md) for the current scope and checks.

## Credits and licensing

The [LGPL 3.0](LICENSE.txt) incorporates the [GNU GPL 3.0](GPL-3.0.txt). The original authors and citation are retained in the source and [CITATION.cff](CITATION.cff). For a specific build, see its release notes for the corresponding source revision. Third-party components retain their own licences.
