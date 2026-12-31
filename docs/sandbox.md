# Local map batches · 本机分析图批次

QC Review 1.4.3 reads a prepared batch from the current user's home directory. The optional Codex 1.1 plugin can inspect project evidence. Installing it or saving a free-text proposal alone does not generate a map. No research data is bundled with the app.

建议批次由分析工作流另行生成。插件 1.1 可检索证据，普通文字草稿不会自动变成图。安装包不含任何研究项目。批次可能包含敏感内容，请按项目数据管理。

| File relative to home / 相对用户目录 | Contents / 用途 |
| --- | --- |
| `.qualcoder/codex-proposals/maps/<batch>.json` | Required questions and references / 追问及证据索引 |
| `.qualcoder/codex-proposals/maps/themes/<batch>.json` | Optional themes and comparisons / 主题和跨访谈对照 |

**Move between computers.** Close QC. Copy the complete project directory, retaining its name. Copy both files above unchanged to the corresponding location on the new computer. Preserve existing batches. Use the same coder. Reopen the map. A changed or inaccessible excerpt may be omitted. A missing or mismatched theme file leaves the main batch usable.

**换机。** 保存整理并关闭 QC。复制完整项目目录，保留原名。在新电脑用户目录下按表中路径放回两个文件，不要覆盖同名批次。用同一编码员重开分析图。编码、原文或 Memo 变动或不可见时，相关证据可能不再显示。主题文件不匹配时仍可读取主批次。

## Schema 1 · 生成批次时使用

Write UTF-8 JSON using a new batch ID such as `20261015-103000`. The top-level object has `schema: 1`, `project` (name without .qda), `batch` (exact file stem), `label` (string), `refs` and `rows`. Use only authorised visible evidence. Keep files private. See the [synthetic test](../tests/test_review_sandbox.py) and [reader](../src/qualcoder/review_sandbox.py).

- `refs` maps each stringified excerpt ID (ctid) to `[one_based_line, digest]`. Compute the digest with `review_sandbox.signature` on the corresponding visible excerpt. Include every endpoint. Never fabricate IDs or digests.
- Each row has an integer `id` (ctid), strings `title`, `body`, `ask`, optional string `theme`, integer `group` (0 answered, 1 partial, 2 contrast or counterexample, 3 open), and `edges` listing `[target_ctid, kind, reason]`. Kinds 0–5 mean related, supported by, elaborated by, contrast, counterexample and developed by.
- Optional theme file fields are `digest` (SHA-256 hex of the exact main JSON bytes), `themes` as `[[theme, [[ctid, short_title], ...]], ...]` and optional `comparisons` as `[[ctid, ctid, reason], ...]`. Comparisons are reading prompts. Only explicit proposal edges are eligible for individual adoption.

总览中的共同片段、同源副本、跨访谈提示帮助对读。请核对两端原文及关系方向，再决定是否逐条采纳。每次另建批次，保留上次判断。
