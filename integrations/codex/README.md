# QC Review for Codex 1.1.0

[English](#english) · [中文](#中文) · [QualCoder external MCP](https://github.com/ccbogel/QualCoder/blob/master/tools/mcpb/README.md)

## English

This optional local Codex plugin connects to the project open in QualCoder Review 1.4.0 through its loopback MCP endpoint. The plugin runs under Python 3.10+ with the standard library. It does not open project databases or require an additional model login.

Upgrading from 1.0? Replace the plugin files in the same location and rerun the installer. Start a fresh Codex session.

1. Install Python and the Codex CLI with `codex plugin` support. Extract the full plugin ZIP into a permanent folder or use this source directory. Keep the hidden folders.
2. From that directory run `py -3 install.py` on Windows or `python3 install.py` on macOS. This generates a machine-specific `.mcp.json`, registers the local marketplace and installs `qc-review@qc-local`. Keep the folder in place. Never publish the generated file.
3. In QC open **Project → Settings → AI Integration** and select **Sandboxed**. Enable **allow external MCP access** only after reviewing the notice. This exposes your current project to compatible local clients on 127.0.0.1 port 47363. You can turn off the internal AI. If the permissions control is greyed out, temporarily select AI integration to choose the permission level.
4. Start a new Codex conversation or restart Codex. Select QC Review and ask “Check the current project name and permissions only.” Then try “Search code and excerpt memos for follow-up questions. Give code IDs and line numbers without changing the project.”

**Sandbox** blocks project writes through this plugin. On request it saves separate, unencrypted suggestions in `~/.qualcoder/codex-proposals`. The five most recent suggestions are grouped by project name, so same-name copies share results. QC's own read-only mode also blocks new proposals. **Full access** follows QC's shared permission setting. It allows changes via QC tools. Back up the project first, save pending diagrams and avoid switching projects or permissions during an edit. The name check cannot distinguish same-name copies. Confirm destructive actions after preview. Return to Sandbox when finished.

Only public memos are returned. Text from the first `#####` in a memo is private. Material returned to Codex enters the model context and uses your Codex allowance. Use anonymised data where appropriate. Disable external MCP when finished. To remove the plugin run `codex plugin remove qc-review@qc-local` and `codex plugin marketplace remove qc-local`. Local proposals remain.

### Analytical memos and evidence

Try “Find the claim about shaded paths. Show supporting and conflicting passages with source locations, then trace the counterexample back to my claims.” Search by status or text, inspect revisions, and review saved maps with link directions and reasons. A map is read as data, including saved positions. Unsaved edits are unavailable.

The audit flags isolated notes, missing explicit support, missing paths to visible excerpts, recorded counterexamples and potential links via shared references. A coding or shared reference alone proves nothing. Trace returns one shortest route per node per direction, up to eight steps. Check alternative links on the map. Full access can create an analytical memo, revise the active coder's notes and create or update a relation. Request links explicitly when drafting in Codex. Refresh QC after changes.

## 中文

可选的本地插件，连接 QC Review 1.4.0 当前打开的项目。插件通过本机 MCP 接口访问，不直接打开数据库，无需单独登录模型。

从 1.0 升级时，在原目录更新插件文件，重新运行安装器，再开一个 Codex 对话。

1. 准备 Python 3.10 或更高版本，以及支持 `codex plugin` 的 Codex CLI。完整解压到长期保留的目录，保留隐藏文件夹。也可直接在本源码目录安装。
2. 在该目录打开终端，Windows 运行 `py -3 install.py`，Mac 运行 `python3 install.py`。安装器生成本机专用的 `.mcp.json`，注册本地插件目录并安装 `qc-review@qc-local`。请保留该目录，不要分享生成的配置文件。
3. 在 QC「项目 → 设置 → AI 功能」选择「仅限沙盒内操作」，阅读隐私提示后勾选「允许外部 MCP 访问」。其他兼容的本机客户端也能访问此端口。内置 AI 可以关闭，若权限框变灰，可暂时勾选 AI 集成调整权限。
4. 在 Codex 开新对话，必要时重启。选择 QC Review，先问「只核对项目名和权限」，再试「从编码和片段 Memo 里找出需要补问的内容，附编码编号和行号，保持项目不变」。

**沙盒**阻止本插件写回项目。按要求保存的草稿位于用户目录下的 `.qualcoder/codex-proposals`，是明文文件，按项目名查看最近五条，同名副本可能混在一起。QC 设为只读时也无法新增草稿。**完全访问**沿用 QC 共享权限，可通过 QC 修改编码、分类、文本标记和相应 Memo。请先备份项目并保存整理，写入时不要切换项目或权限，项目名检查无法区分同名副本。删除编码和分类前先预览并确认。用完请切回沙盒。

Memo 中从第一处 `#####` 开始的内容为私注。返回 Codex 的材料会进入模型上下文并消耗 Codex 额度。请核对研究授权并尽量去标识化，使用后可关闭外部 MCP。卸载命令见上方英文说明，卸载后草稿仍保留在本机。

### 独立分析 Memo 和证据追溯

试着问「找到关于树荫的论点，分别列出支持和反例，附文件和原文位置。再从反例反查关联的论点。」可按状态或关键词检索，查看历史版本，也可以读已保存的分析图、节点位置、连线方向与理由。请先保存正在编辑的内容。

审查会列出孤立的 Memo、缺少明确支持或没有可见原文路径的论点、已标注的反例，以及引用相同材料的待关联 Memo。按编码找到的原文只是候选材料。每个方向为每个节点返回一条最短路径，最多八步，其他路径可查分析图。完全访问可新增分析 Memo、修改当前编码员的分析 Memo、建立或调整连线。用 Codex 写作时请明确说明需要建立的关联，写回后刷新 QC。

## Checks

Run `python -m unittest discover -s tests` from this folder. Tests use synthetic records. Windows end-to-end tests cover QC Review 1.4.0. The macOS plugin installation has not been tested on hardware.

The tool catalog comes from QualCoder Review 1.4.0. Distributed under the repository's LGPL terms. See LICENSE.txt and GPL-3.0.txt in the archive or repository root.
