# QualCoder Review 1.4.3 user guide

[简体中文](README.zh-CN.md) · [Downloads and release notes](https://github.com/Pancrasding/QualCoder-Review/releases) · [Original QualCoder manual](https://qualcoder.org/) · [Report an issue](https://github.com/Pancrasding/QualCoder-Review/issues)

This guide supplements the QualCoder 4.0 manual. It follows an interview project from initial coding to cross-participant comparison. A **code** is a label you define. A **coding** is one application of that label to material. An excerpt is the text marked in a particular coding.

## 1. Set up the application

- **Windows x64** — Extract the entire ZIP and open QualCoder-Review.exe. Keep the _internal folder beside it. Drag the title or unused menu space to move the window. Double-click the title to maximise or restore. Set the environment variable `QUALCODER_NATIVE_FRAME=1` before launching if you need the standard Windows frame.
- **macOS** — Download the arm64 archive for Apple silicon. Extract it, move the .app to Applications and use the system menu bar at the top of the screen. See the release notes for signing and test coverage.
- **Language** — A fresh installation starts in English. Choose **Project → Settings → Language**, select English or 简体中文 and restart. Version 1.1 keeps settings from Review 17 and 18. Some untranslated upstream prompts appear in English. Changing language leaves your research material intact.
- **Projects** — Use Project to create a project or open an existing .qda folder. Windows shows the project name in the title bar. Hover over a shortened title for its full name. Mac uses the native window title.
- **Save Project As** — Apply pending diagram edits first. Choose **Project → Save Project As** (Ctrl+Shift+S on Windows or ⌘⇧S on Mac). Enter the new name and choose a parent folder. The app checks the copy and opens it, keeping the original. If the destination already exists, close it before confirming replacement. The previous destination is renamed with a `-before-<timestamp>` suffix. External media remain linked to their original locations. Back them up separately.

## 2. Try a small interview project

![Selecting a code in the tree highlights the passage in the transcript.](images/code-text-tree-en.png)

*Selecting a code in the tree highlights the passage in the transcript.*

Use two invented interview files. In I1, write “I cycle to class and take the bus when it rains.” In I2, write “On rainy days I take a bus to campus.” Import both in **Manage → Files**, open **Coding → Code text** and select I1.

1. Click **＋Category** in the code tree and create “Daily travel”. Select that category, then **＋Code** to add “Taking the bus in rain”.
2. Select the relevant phrase in I1 and use the coding menu to mark it with that code. Open I2 and reuse the code, or create a more specific code for later comparison.
3. Click a tree code to locate its highlighted text. Use the previous and next buttons for multiple hits. Click a margin label to locate the corresponding node. Right-click to copy its name into your notes.
4. The code tree leaves more space for reading. **Diagram** initially uses about half the workspace. Drag the dividers to customise each view during the session. Press H to toggle the toolbar outside input fields.
5. Use the up arrow below the transcript to open details. Drag the divider down to collapse. Click an excerpt to open its file and highlight the text.

One code can cover many passages and one passage can have several codes. The tree count reflects references in scope. The diagram shows a bracketed count beside codes with multiple references.

## 3. Keep decisions alongside the data

| What to record | Where to write it | Scope |
| --- | --- | --- |
| Concept definition, inclusion and exclusion criteria | Code memo in the details pane | Shared across the project |
| Why this particular passage matters | Excerpt memo directly below the quotation | One coding |
| Questions about this interview | File notes on the right | Current file, shared with its memo in Manage |
| Project description | Project memo in the sidebar or Project menu | Shared throughout the project |
| Decisions over time | Journals in Manage | Separate entries |

Double-click a memo, including **None**, to edit. Click outside the editor or press Ctrl+Enter to save. Esc cancels the edit. Details for existing codes save directly. A new, pending code carries its memo into **Apply changes**. File notes autosave and also have a Save button. Export them as Word, Markdown or plain text. Reopen them from **Manage → File notes**.

Both sidebar tabs support editing, autosave, manual save, export and starting an analysis. Search saved **Code** or **Category** entries and insert one or more. Ctrl+click a citation to browse its excerpts. Insert citations again after renaming. **Quote** lists coded excerpts for the current file or the whole project, depending on the tab. **Ref** selects imported references. **Date** inserts a timestamp. **Aa** offers Markdown formatting and a private note marker for project memos.

AI features can use text before the first `#####` in the project memo, or the full memo if no marker exists. Exports contain the entire memo, including the private section. Review before sharing.

In **View context**, blue marks the current excerpt. Hover over other highlights to inspect codes and memos. Right-click an overlap and choose the coding before editing a memo, resizing or unmarking. Keep some original text when resizing. Unmarking removes the selected coding, its excerpt memo and flag while retaining the text and code definition. You can change your own excerpts only.

## 4. Compare participants

![Compare the two fictional interviews by selecting Riverside detour in the diagram.](images/code-text-diagram-en.png)

*Compare the two fictional interviews by selecting Riverside detour in the diagram.*

Open **Coding → Colour scheme**. Assign colours by file for one transcript per participant. For several participants per file or several transcripts per participant, first create cases in **Manage → Cases** and link their text ranges.

- Assign different colour families to I1 and I2 and save. Participants can share a family for visual grouping. Shades distinguish codes without implying rank. Automatic colours may repeat beyond 16 sources.
- The original palette changes code colours across the project. Choose colours on the right in order, select codes on the left and apply. Colours cycle. Use **Restore code colours** to return to this display.
- In Code text, switch to **Diagram** and choose **Multiple…** to check both files. Shared codes appear once with split colours and labels. Double-click an I2 code while reading I1 to open its passage without resetting the comparison, position or zoom. For case and colour-family comparisons use the standalone **Coding → Code organiser**.
- **Follow current file** limits the view to your active document. Grey categories have no matches here and remain available as destinations. A category count of 2/5 means two text codings in scope out of five in the project, including descendants.

## 5. Find and filter

| Control | Behaviour |
| --- | --- |
| ★ Important | Right-click to flag the whole code. ☆ means the code only contains important excerpts. The ★ filter requires a whole-code flag. |
| Memo filter | Choose All codes, Either memo, Code memo or Excerpt memo. Excerpt memos follow the current scope. Codes with both types match either individual filter. Other filters still apply. |
| Count | Uses direct text references in scope. Exactly 2 matches two, At least 2 includes two, More than 2 starts at three. |
| Sort | Orders siblings by name or first occurrence, ascending or descending. First occurrence uses file and text position. |
| Search | Find codes and categories in the current diagram. Use arrows, Enter or Shift+Enter. Check your scope and reset filters if a known item is missing. |

Use **Interview tree and comparison** or **Memo summary** for broader searches across quotations and notes.

### Memo summary and sticky notes

Choose **Coding → Memo summary** or select **Memo** in either diagram. Filter by participant or file, type, category including descendants, and code. Type part of a name to find a category or code. Ctrl+F searches memo text, sources and linked excerpts.

- Click ☆ to star an individual memo. Stars are per coder and project, independent of code and excerpt importance. Apply new nodes before starring their memos.
- Edit on the right. Edits save after about 700 ms of inactivity, when changing rows or on close. Existing memos save to the project. Draft memos stay in the diagram until you apply changes. Copy unsaved edits before discarding them if another editor has changed the memo.
- Double-click a source or choose **Show in diagram** to locate its code or category. Without an active diagram, use the comparison tree. Project memos and journals appear in the unfiltered scope.
- Sticky notes start off. Use the arrow next to **Memo** and choose **Show memo notes**. One preview per node favours starred memos. +2 means two more. Hover for full text or double-click to edit.

### Analytical memos, links and maps

Use the toolbar in **Memo summary** or double-click a node in the **Memo map** to edit it. An analytical memo can quote coded passages from across the project. File and case notes use their own scope. Ctrl+click a code or category citation to choose its excerpts. Summary edits autosave. In the map editor, select **OK** to save or **Cancel** to discard changes.

**Automatic links** — Insert a code, category or coded text excerpt with the toolbar in an analytical memo. Saving creates one **Related** link per item. Existing directions, relations and reasons are preserved. Double-click the line to change the relation. Editing or deleting saved citation text keeps the link. Right-click to unlink it.

**Complete links** — In Memo summary, open **More** and choose the current analysis or all your analyses. **Complete links** in the map checks only the central analysis. This recognises formatted code, category and excerpt citations, skipping existing links and ambiguous matches. Running it can restore a previously removed link if the citation is still in the text. Use **＋ Link** for ordinary prose.

**Show in memo summary** — Right-click a code or category with a memo, a sticky note or a memo in the detail pane. The summary highlights the target row alongside all other entries in the current case or file selection. An excerpt outside the selection or opened from All files takes you to its source file. A code memo describes the code across sources. An excerpt memo describes a specific coding. For a sticky note with several memos, choose the entry by type and preview.

**Categories only** — Hide codes temporarily while arranging categories. Clear the checkbox to return to the full view. Apply hierarchy edits as usual. Right-click the background to toggle category reference counts. Totals include text codings under descendants. A filtered view shows the current scope and project total together. Hover for distinct code counts. **Parent** in the detail pane shows the path through categories and parent codes. Click any level to highlight it in the diagram without scrolling the transcript.

Right-click the background to toggle **Show code excerpt counts**. **Exactly 0** finds codes without text references anywhere in the project. Check for media codings before deleting them.

1. A **file note** stays with one transcript. Select **＋ Analyse** beneath it to start a separate question linked to that file. No text is moved. In **Memo summary**, use **＋ Analysis** for an independent memo, or **More → Start analysis from this item** to retain a reference to the current item. Give it a unique title and choose Open, Developing or Synthesised. Edit the title or state in **More**.
2. Use **＋ Link**. Search across the project and select one or more memos, categories, codes, files or coded text excerpts. An excerpt needs no prior memo. For a claim, choose **Supported by** to add evidence. Use **Counterexample** for material challenging the claim. Use **Related**, **Elaborated by**, **Contrast** or **Developed by** for other connections. Reverse the direction if starting with evidence. Add a short reason. One relation per pair, editable from either side. Apply organiser drafts first.
3. Expand **Links**, hover for the reason, double-click to follow and use **Back** to return. Following links clears the summary filters, leaving the underlying code diagram unchanged. Right-click to edit or unlink. Use **More → Read excerpt in context** for a passage. Links reference the current source and do not duplicate codings.
4. **Memo map** starts with the current item and direct links. Select a card and choose **Expand** to follow another step. Scroll to zoom, drag cards to move, drag the background to pan. Double-click a card to edit (confirm with OK), or a line to edit its relationship. Right-click a card to hide it or read an excerpt. Hiding a card leaves the link intact. **Arrange** resets positions. **Save view** stores the visible items and their positions under a project-specific name. Reopen with **Open view**. Text and links are live. Save layout changes manually before leaving. Use **Export PNG** to share a static image.
5. **More** exports a memo with direct evidence, direct counterexamples only, or the entire connected trail in Word, Markdown or text. The trail follows both directions and includes each reachable memo once. Exports can include other interviews, names and verbatim passages outside the current filter. Review them before sharing.
6. **More → Revision history** shows earlier text saved after history was enabled. Restoring text creates a new edit. Titles and statuses can be reviewed, but only body text is restored. History does not undo links, layout changes or deletion. Authors edit their own analytical notes. Deleting an analysis removes its history, links and centred views while retaining source notes.

Back up the entire closed project folder before upgrading. Review adds project tables on first use. Earlier text can remain in history after an edit. Restrict access to project copies accordingly. Review-specific data may be lost in exchanges with other tools. Keep the original project alongside any exports.

![Memo summary with linked excerpts](images/code-text-memos-en.png)

[Try the fictional riverside example](memo-example.md)

## 6. Organise and apply changes

> From 1.1.2 the tree and both diagrams keep distinct memos and the important flag when merging text codes on the same span, file and coder. Partially overlapping spans stay separate. Back up your project before a merge. This fix cannot restore previously discarded notes.

**Refresh and arrange** redraws links by hierarchy while keeping pending edits, filters and zoom. **Fit to window** scales the entire diagram. **Refresh** rereads the project and may ask to discard changes. Use Refresh and arrange to tidy a crowded canvas.

- **Move** — Right-click a node and search for a destination category by name or parent path. The last choice appears first. When creating a category or code, type part of a name to see existing entries. Names are unique project-wide within each type. A code and category may share a name. Use **Locate existing** in a duplicate warning to find the original.
- **Duplicate** — A code has one direct parent. Use **Create independent copy** to choose a new name and category. A copy retains the memo, colour and importance, excluding subcodes. For saved codes, all project text and media codings and their excerpt memos are copied by default. This increases reference counts. Clear the checkbox to copy just the code definition. The two codes then evolve independently. Consider a memo for alternative interpretations that should leave counts unchanged.
- **Delete a code** — In the Code text diagram, choose **All files** and right-click a code or selection. Check the project-wide coding count and confirm to stage the deletion. Applying changes backs up the database before removing the codes, their codings, memos and links. Source files and analytical memo text are retained. Surviving subcodes move to the nearest remaining parent or the top level.
- **Delete a category** — Select All files and clear filters. Delete category only moves direct children up to the nearest retained ancestor or to the top level. The deleted category’s own memo is removed. Check the confirmation carefully before deleting an entire branch.
- **Merge** — Apply pending edits first. Select one code and search for a target or Ctrl-select two codes. Confirm the code to keep. A scoped merge reassigns your excerpts in scope and retains the source definition and outside references. Check overlapping case boundaries first. A project-wide merge affects all coders and media, transfers children and removes the source. Back up before confirming an immediate merge.
- **Apply changes** — Check the preview for moves, renames, additions and deletions. Filters limit visibility. Definitions and hierarchy are project-wide. Cancel the preview to keep working on the diagram.

You can create codes in the transcript while arranging the diagram and save both. If existing entries were edited or removed elsewhere, keep the draft and check the conflict before continuing.

## 7. Recover after an interruption

The organiser checks for pending code-tree edits roughly every 1.2 seconds. Look for the local draft status. Panning and zooming alone do not create a draft. Changes since the last successful check may be lost.

1. Use the same computer account, coder, project path and organiser entry point. The embedded and standalone organisers keep separate drafts.
2. Check the scope and timestamp in the prompt. **Recover draft** restores the pending canvas. Review it, then **Apply changes** to write to the project. Successful application clears the draft.
3. **Later** retains the file and pauses autosave for this session. **Set aside** archives it. If the original entries cannot be verified, the application keeps the old draft separate to avoid overwriting newer work.
4. If recovery fails, copy the draft and the entire project before troubleshooting. Keep the path in the warning. A draft cannot replace the project database.

Drafts are local plain-text files in `~/.qualcoder/review-drafts-v1`. They can contain sensitive names and memos. The draft protects pending organiser edits. File notes, existing memo edits in details, source markings, importance flags and explicitly confirmed immediate merges follow separate save rules.

## 8. Check results and maintain your project

ChatGPT sign-in defaults to GPT-6.3 Astra with high reasoning for analysis and GPT-6.2 Sol for quick tasks. Access depends on your account. Test with fictional material before using research data.

Use Code retrieval to check excerpts, then frequencies, coding matrices and co-occurrences to examine patterns. Check coder, scope and copied references before interpreting counts. Counts of codings do not count unique participants. See the [original manual](https://qualcoder.org/) for PDFs, images, audiovisual coding, journals, attributes, reporting and REFI-QDA exchange.

Keep projects, exports and drafts in approved storage. Some merge and delete operations write a database snapshot to a sibling folder named `Project.qda-review-backups`. Back up the whole project and linked media regularly. AI features are optional. Check your data permissions before sending interview content to external services.

For a bug report include your version, OS, language, entry point, filters and steps to reproduce. Use invented examples and redact names, paths and access keys.

## [Codex 1.1](../integrations/codex/README.md)

### Analytical memos and evidence

Try “Find the claim about shaded paths. Show supporting and conflicting passages with source locations, then trace the counterexample back to my claims.” Search by status or text, inspect revisions, and review saved maps with link directions and reasons. A map is read as data, including saved positions. Unsaved edits are unavailable.

The audit flags isolated notes, missing explicit support, missing paths to visible excerpts, recorded counterexamples and potential links via shared references. A coding or shared reference alone proves nothing. Trace returns one shortest route per node per direction, up to eight steps. Check alternative links on the map. Full access can create an analytical memo, revise the active coder's notes and create or update a relation. Request links explicitly when drafting in Codex. Refresh QC after changes.

### Review follow-up questions (1.4.3)

1. Select a memo in **Coding → Memo summary** and open **Memo map**. A matching [local batch](sandbox.md) adds **Project links** and **AI sandbox** tabs. Opening a map does not call a model or generate proposals.
2. Use 关联总览 (overview) to filter one batch by interview, theme or response type. Enable 跨访谈对照 for comparisons between interviews. A shared excerpt can lead to different interpretations.
3. Select a question, then a linked card. Inspect the code, memo and 原文上下文 (source context). Two people may take the same riverside detour for different reasons.
4. 复制建议 copies text. 手动采纳此线 lets you revise the relation and reason. Confirming writes one attributed link. Existing links, duplicate spans and stale evidence are protected. These review controls are currently in Chinese.

Code labels use `[2]` for two text excerpts in scope. Save pending changes and close the project before copying the entire `.qda` directory. Transfer local batches separately.
