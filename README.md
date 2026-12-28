# QualCoder Review

**QualCoder Review 1.1.1** · [Downloads / 下载](https://github.com/Pancrasding/QualCoder-Review/releases) · [English guide](docs/README.md) · [中文使用手册](docs/README.zh-CN.md) · [Build checks](https://github.com/Pancrasding/QualCoder-Review/actions/workflows/build.yml)

An independent English and Simplified Chinese edition of [QualCoder 4.0](https://github.com/ccbogel/QualCoder/tree/4.0) for qualitative research.

I’m a PhD student in human geography and urban planning. I used **vibe coding** to adapt QualCoder to the way I analyse Chinese-language interviews. I wanted to read transcripts, compare participants and organise codes without losing my place.

我是人文地理和城市规划领域的博士生。我用 vibe coding 把自己的中文访谈分析习惯融入 QualCoder，方便一边读原文，一边整理编码和记录想法。

My thanks to Colin Curtain, the QualCoder developers, translators and community for their work. This is an independent modification, with no claim of endorsement. See the [original manual](https://qualcoder.org/), [upstream introduction](UPSTREAM.md) and [LGPL licence](LICENSE.txt).

Based on upstream tag 4.0, commit `b95e021c93eb29a646ee7a8de196c281b7890ddf`. The modifications are distributed under LGPL-3.0-or-later.

## Versions / 版本

**Review** refers to revisiting excerpts and checking codes against the transcript. This edition has its own release numbers. [Review 18](https://github.com/Pancrasding/QualCoder-Review/releases/tag/v4.0-review.18) used the old build count. **1.1** succeeds it. A fix can be released as **1.1.1**, a feature update as **1.2** and a major change as **2.0**.

**Review** 指回看原文、复核编码。**1.1** 接续原先按开发轮次命名的 Review 18。后续修复用 **1.1.1**，新增功能用 **1.2**，重大改版用 **2.0**。原版 QualCoder 的版本号单独保留，方便查阅和引用。

## A typical workflow

1. Open **Coding → Code text** and select **Diagram** beside a transcript.
2. Compare two interview files by colour. Double-click a code to open its passage without losing your place in the diagram.
3. Edit code and excerpt memos alongside the text. Export file notes to Word, Markdown or plain text.
4. Apply changes after reviewing the hierarchy. A local draft can recover pending diagram edits after an interruption.

English is the default. To use Simplified Chinese, select **Project → Settings → Language → 简体中文** and restart. You may still encounter English in upstream dialogs. Never include interview files, project archives or identifying screenshots in public issues.

首次启动默认英文。在 **Project → Settings → Language** 选择“简体中文”，重启后生效。可一边阅读访谈一边整理编码，按受访者配色、筛选、定位原文。整理图草稿保存在本机，正式提交前请核对“保存整理”的预览。反馈问题时请用虚构材料。

## Building and contributing

Use Python 3.12 in a clean virtual environment. Follow the [build workflow](.github/workflows/build.yml) for the platform-specific dependency install. Set `PYTHONPATH` to `src` and run `python -m qualcoder` from the repository root. For automated checks, set `QT_QPA_PLATFORM=offscreen`, run `python -m unittest discover tests`, build with `python -m PyInstaller --clean QualCoder-Review.spec` and run the packaged executable with `--review-self-test`. Unset the offscreen option before interactive use.

Review uses a source snapshot of QualCoder. To bring in upstream fixes, compare the baseline tag above with the proposed version, port the relevant changes on a separate branch and test with disposable projects. Pay particular attention to changes in the database schema, code trees and data export. Retain the original authors’ credits.

The Chinese catalogues are under [src/qualcoder/i18n](src/qualcoder/i18n). Review additions use fixed UI labels in [research.py](src/qualcoder/research.py). See the [translation notes](docs/TRANSLATIONS.md) for the current scope and checks.

## Credits and licensing

The [LGPL 3.0](LICENSE.txt) incorporates the [GNU GPL 3.0](GPL-3.0.txt). The original authors and citation are retained in the source and [CITATION.cff](CITATION.cff). For a specific build, see its release notes for the corresponding source revision. Third-party components retain their own licences.
