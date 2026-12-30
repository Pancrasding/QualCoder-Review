"""QualCoder 4.0 local extension for text interview review. LGPL-3.0-or-later."""
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from difflib import SequenceMatcher
import sqlite3
import logging
import builtins

# Fixed UI labels only. Never translate text read from the project.
REVIEW_EN = {
    '新建分类…': 'New category…',
    '隐藏分类引用次数': 'Hide category counts',
    '显示分类引用次数': 'Show category counts',
    '适应窗口': 'Fit to window',
    '保存整理': 'Apply changes',
    '取消': 'Cancel',
    '编辑备忘录…': 'Edit memo…',
    '重命名…': 'Rename…',
    '选择编码所属分类': 'Select a category for the code',
    '选择上级分类': 'Select parent category',
    '请核对以下修改。确认保存后，整个项目的编码树都会更新。': 'Review these changes. Applying them updates the code tree across the project.',
    '移到/更换分类…': 'Move to or change category…',
    '设为其他编码的子编码…': 'Make a subcode of…',
    '全项目合并编码…': 'Merge codes across project…',
    '新建子编码…': 'New subcode…',
    '查看原文与媒体…': 'View coded text and media…',
    '按案例查看原文与媒体…': 'View text and media by case…',
    '移到其他分类下…': 'Move under category…',
    '合并到其他分类…': 'Merge into category…',
    '在此分类下新建编码…': 'New code in this category…',
    '在图中显示备忘录': 'Show memo in diagram',
    '删除编码…': 'Delete code…',
    '仅删除分类（保留编码）…': 'Delete category only (keep codes)…',
    '建立编码副本…': 'Duplicate code…',
    ' 个分类已选中': ' categories selected',
    '批量移到/更换分类…': 'Move codes to or change category…',
    '批量设为子编码…': 'Make selected codes subcodes…',
    '批量移到其他分类下…': 'Move categories under…',
    '删除所选编码…': 'Delete selected codes…',
    '仅删除所选分类（保留编码）…': 'Delete selected categories only (keep codes)…',
    ' 个编码和 ': ' codes and ',
    '顶层': 'Top level',
    '移出分类，放到顶层': 'Move out of category to top level',
    '脱离上级编码，放到顶层': 'Detach from parent code',
    '移到顶层': 'Move to top level',
    ' 个编码已选中': ' codes selected',
    '（所有关联标记将一并删除）': '(all associated codings will be deleted)',
    '删除分类\u3000': 'Delete category  ',
    '合并分类\u3000': 'Merge category  ',
    '合并编码\u3000': 'Merge code  ',
    '重命名\u3000': 'Rename  ',
    '修改备忘录\u3000': 'Edit memo  ',
    '新建分类\u3000': 'New category  ',
    '（含全项目原文与媒体标记）': '(including all text and media codings)',
    '删除编码\u3000': 'Delete code  ',
    '上级编码 ': 'parent code ',
    '分类 ': 'category ',
    '上级分类 ': 'parent category ',
    '未归类': 'uncategorised',
    '所属分类 ': 'in category ',
    '建立副本\u3000': 'Duplicate  ',
    '新建编码\u3000': 'New code  ',
    '编码\u3000': 'Code  ',
    '分类\u3000': 'Category  ',
    '新建编码…': 'New code…',
    '编辑': 'Edit',
    '重命名\u3000F2': 'Rename   F2',
    '编辑备忘录\u3000F3': 'Edit memo   F3',
    '排序': 'Sort',
    '升序\u3000F11': 'Ascending   F11',
    '降序\u3000F12': 'Descending   F12',
    '分类在前，名称升序': 'Categories first, name ascending',
    '新建子分类…': 'New subcategory…',
    '展开或收起分支': 'Expand or collapse branch',
    '合并到其他分类\u3000F8': 'Merge into category   F8',
    '移到其他分类下\u3000F6': 'Move under category   F6',
    '删除编码\u3000Del': 'Delete code   Del',
    '更改编码颜色\u3000F5': 'Change code colour   F5',
    '移动编码\u3000F6': 'Move code   F6',
    '批量移动编码\u3000F7': 'Move multiple codes   F7',
    '合并到其他编码\u3000F8': 'Merge into code   F8',
    '查找编码…': 'Find code…',
    '筛选': 'Filter',
    '只标记整个编码，保留原有重要片段': 'Mark this code and keep existing excerpt flags',
    '查看已编码文件': 'View coded files',
    '仅删除分类（保留编码） DEL': 'Delete category only (keep codes)   Del',
    '删除整个分支（含下级编码和标记）…': 'Delete branch with codes and codings…',
    '按名称筛选': 'Filter by name',
    '按颜色筛选': 'Filter by colour',
    '文件': 'File',
    '原始主题色': 'Original code colours',
    '单击编码名或双击图中编码，定位原文': 'Click a code name or double-click a node to locate the excerpt',
    '编码与 Memo': 'Codes and memos',
    '暂无内容': 'No content',
    '输入关键词搜索编码名或 Memo': 'Search code names or memos',
    '查看完整记录': 'View full record',
    '关闭': 'Close',
    '查看上下文': 'View context',
    '在原文中扩大或缩小编码范围': 'Expand or shrink the coded text',
    '选中同一段正文后操作。点彩色标题可查看原文，右键标题保留原功能。': 'Select a passage first. Click a coloured heading for context or right-click for more actions.',
    '复制': 'Copy',
    '导出 ODT': 'Export ODT',
    '对照编码与 Memo': 'Compare codes and memos',
    '搜索目标编码、Memo 或原文，留空显示全部候选': 'Search target codes, memos or excerpts. Clear to see all.',
    '全项目合并到右侧 →': 'Merge across project →',
    '选中一个或多个节点，查看编码或类别 Memo': 'Select nodes to view their memos',
    '★ 重要编码\n': '★ Important code\n',
    '全项目 · 编码自身的 Memo 加上可见文本片段的 Memo。点击查看，F3 编辑编码 Memo。': 'Project code memo and visible excerpt memos. Click to view, F3 to edit the code memo.',
    '文档模式下为当前文件的编码次数。': 'In document mode this counts codings in the current file.',
    '编辑编码 Memo  (F3)': 'Edit code memo (F3)',
    '取消重要编码标记': 'Clear important code flag',
    '★ 标记为重要编码': '★ Mark as important code',
    '暂无 Memo': 'No memo',
    '海蓝': 'Ocean',
    '橙黄': 'Orange',
    '翡翠': 'Emerald',
    '紫罗兰': 'Violet',
    '朱红': 'Vermilion',
    '湖蓝': 'Lake',
    '玫瑰': 'Rose',
    '草绿': 'Grass',
    '金黄': 'Gold',
    '靛蓝': 'Indigo',
    '栗棕': 'Chestnut',
    '薄荷': 'Mint',
    '梅紫': 'Plum',
    '蓝灰': 'Slate',
    '珊瑚': 'Coral',
    '兰紫': 'Orchid',
    '原版主题色 · 右侧多选颜色，左侧选择编码，再点 Apply。颜色会循环分配并影响所有受访者。': 'Select colours on the right, codes on the left, then Apply. Colours cycle across codes for all participants.',
    '受访者配色': 'Participant colours',
    '原版 · 按编码配色': 'Original code colours',
    '灰色分类在本文中没有编码，可将编码移入': 'Grey categories have no codes here. You can move codes into them.',
    '分色表示共用，按 Ctrl 选两个编码可合并': 'Split colours indicate shared codes. Ctrl-select two codes to merge.',
    '全部受访者': 'All participants',
    '多选对比…': 'Compare…',
    '显示全部': 'Show all',
    '直接选择 Case、文件或色系即可加载，不需要先选分支。': 'Select a case, file or colour family to load the diagram.',
    '合并选中编码…': 'Merge selected codes…',
    '选一个编码后搜索目标，或按 Ctrl 选择两个编码。': 'Select a code and search for a target, or Ctrl-select two codes.',
    '仅合并当前范围的片段…': 'Merge excerpts in this scope only…',
    '删除请切换到全部受访者': 'Switch to all participants to delete',
    '查看当前范围的原文…': 'View excerpts in this scope…',
    '当前只筛选显示。改名、编码 Memo、分类与层级修改影响全项目。': 'Filters affect visibility. Names, code memos and hierarchy changes apply across the project.',
    '已保存编码树修改。': 'Code tree saved.',
    '★ 只看重要编码': '★ Important codes only',
    '只看有 Memo 的编码': 'Codes with memos only',
    '同时勾选时须满足两个条件': 'Both filters apply when checked',
    '刷新': 'Refresh',
    '重新读取当前范围，保留缩放和位置': 'Reload scope and retain zoom and position',
    '复制选区': 'Copy selection',
    '全选': 'Select all',
    '文件笔记 · 与 Files 中的 Memo 同步': 'File notes sync with the Files memo',
    '文件笔记…': 'File notes…',
    '选择一个或多个访谈文件': 'Select interview files',
    '应用文件筛选': 'Apply file filter',
    '全部文件': 'All files',
    '跟随当前文件': 'Follow current file',
    '多选…': 'Multiple…',
    '★ 重要': '★ Important',
    '有 Memo': 'Has memo',
    '筛选标有 ★ 的编码。☆ 表示仅有重要片段。': '★ flags a code. ☆ flags only individual excerpts.',
    '编码本身或所选文件中的片段有 Memo。与 ★ 同时勾选时须满足两项。': 'Includes code or selected excerpt memos. Both conditions apply with ★.',
    '重置': 'Reset',
    '显示此编码': 'Show code',
    '清除阻挡该编码的筛选后定位': 'Clear filters hiding this code and locate it',
    '↑上一处': '↑ Prev',
    '上一处原文（全部访谈）': 'Previous excerpt across interviews',
    '↓下一处': '↓ Next',
    '下一处原文（全部访谈）': 'Next excerpt across interviews',
    '搜索编码或分类名称 · Ctrl+F': 'Find codes or categories · Ctrl+F',
    '搜索': 'Search',
    '在当前图中按名称查找，按 Enter 跳到下一项': 'Find names in this diagram. Enter for the next result.',
    '↑ 上一个': '↑ Previous',
    '↓ 下一个': '↓ Next',
    '在当前图中搜索': 'Search this diagram',
    '当前图中没有匹配项，请检查筛选范围': 'No matches here. Check the filters.',
    '展开或收起右栏 · 文件笔记、项目 Memo': 'Toggle sidebar for file notes and project memo',
    '文件笔记': 'File notes',
    '项目 Memo': 'Project memo',
    '编码详情与原文': 'Code details and excerpts',
    '选择编码或分类查看详情，单击原文可跳转到访谈。': 'Select a code or category. Click an excerpt to open the transcript.',
    '同级排序 · 名称按中文拼音，首次出现按文件名和原文位置。↑ 正序，↓ 倒序。': 'Sort siblings by name (Pinyin for Chinese) or first occurrence by file and position. ↑ ascending, ↓ descending.',
    '按当前筛选范围内直接标记的原文段数筛选。至少 2 段包含 2 段，多于 2 段从 3 段开始。': 'Counts direct excerpts in this scope. At least 2 includes 2. More than 2 starts at 3.',
    ' 段': ' excerpts',
    '原文位置已改变，请重新打开。': 'Text moved. Reopen this view.',
    'QC 正在处理其他修改，请先完成并保存。': 'Finish and save pending changes first.',
    '请输入编码名。': 'Enter a code name.',
    '编码已存在，请选择“套用已有编码”。': 'Code exists. Choose Apply existing code.',
    '该片段已不存在。请刷新窗口。': 'Excerpt no longer exists. Refresh this window.',
    '编码已改变，请刷新后再操作。': 'Code changed. Refresh before continuing.',
    '编码和原文位置不一致，已停止保存。请在 Coding → Code text 中核对原文。': 'The coding no longer matches the text. Save stopped. Check Coding → Code text.',
    '没有其他可选项。': 'No other options.',
    '请先选中一段原文。': 'Select text first.',
    '新建编码并标记选区': 'Create a code and mark selection',
    '将选区标记为已有编码': 'Apply an existing code to selection',
    '＋ 新建编码': '＋ New code',
    '套用已有编码': 'Apply existing code',
    '调整原编码范围': 'Resize original coding',
    '已有编码与 Memo': 'Existing codes and memos',
    '原文上下文 · ': 'Context · ',
    '蓝底为当前片段，上下划线表示重叠。悬停查看 Memo，右键任一标记可编辑、调整范围或取消该次编码。': 'Blue marks this excerpt. Lines mark overlaps. Hover for memos or right-click to edit, resize or unmark.',
    '选区': 'Selection',
    '此处': 'Here',
    '请选择一段正文，不能包含标题、Memo 或跨越多个片段。': 'Select text within one excerpt, excluding headings and memos.',
    '   这个窗口仅列出当前查看的编码。': '   This window shows only the current code.',
    '查看上下文并重选': 'Open context and reselect',
    '请选择不同编码。': 'Choose a different code.',
    '左侧为当前编码，右侧从全项目查找。按名称中的相同字词排序，是否同义请结合原文判断。': 'Current code on the left. Project matches on the right are ranked by shared terms. Check the excerpts before merging.',
    '仅改标当前范围 →': 'Recode scope only →',
    '访谈编码树与 Memo  ·  QualCoder': 'Interview codes and memos · QualCoder',
    '全部 Case 和文件': 'All cases and files',
    '搜索编码、Memo、受访者或原文': 'Search codes, memos, participants or excerpts',
    '清除筛选': 'Clear filters',
    '编码树与原文': 'Code tree and excerpts',
    '编辑 Memo': 'Edit memo',
    '重命名': 'Rename',
    '移动到…': 'Move to…',
    '对照与合并…': 'Compare and merge…',
    '查看上下文 / 重选': 'Context / reselect',
    '在当前范围中查看本编码的所有文本片段': 'View all text excerpts for this code in scope',
    '编辑片段 Memo': 'Edit excerpt memo',
    'Memo 汇总': 'Memo summary',
    '定位到编码': 'Locate code',
    'Memo 转新编码…': 'Create code from memo…',
    '选择新上级（全项目）': 'Choose new parent (project-wide)',
    '将 Memo 复制为新编码的定义，并给原片段追加新编码。': 'Copy memo into a new code definition and mark the same passage.',
    '将 Memo 复制为新编码的定义，不自动标记原文。': 'Copy memo into a new code definition without marking text.',
    '保留原 Memo 并创建编码': 'Keep memo and create code',
    '请先打开一个 QualCoder 项目。': 'Open a QualCoder project first.',
    '请先退出原文编辑模式。': 'Exit text editing first.',
    '访谈编码树': 'Interview code tree',
    '★ 重要编码\n☆ 含重要片段': '★ Important code\n☆ Important excerpt',
    '右键编码可标记或取消 ★。☆ 只统计当前范围的重要文本片段。两者都有时显示 ★。': 'Right-click to toggle ★. ☆ counts important excerpts in scope. ★ takes precedence.',
    '访谈编码树与对照…': 'Interview tree and comparison…',
    'Memo 汇总…': 'Memo summary…',
    '请等当前修改保存后再标记。': 'Save changes before marking.',
    '<div>☆ 当前范围有 ': '<div>☆ In scope: ',
    ' 处重要文本片段</div>': ' important excerpts</div>',
    '按 Case 分配': 'Assign by case',
    '按访谈文件分配': 'Assign by interview file',
    '全部色系': 'All colour families',
    '未分配': 'Unassigned',
    '查找受访者或文件': 'Find participant or file',
    '恢复原主题色': 'Restore code colours',
    '停用受访者配色，保留已选的色系': 'Turn off participant colours and keep assignments',
    '自动为未配色的来源分配色系…': 'Assign colours to remaining sources…',
    '保存并启用此配色': 'Save and enable colours',
    '查看此人的编码树': 'View participant code tree',
    '查看同色系': 'View colour family',
    '选择编码查看这位受访者的原文与片段 Memo': 'Select a code for excerpts and memos',
    '自动配色': 'Automatic colours',
    'Change perspective 模拟不同色觉。查看全项目主题色前，可在受访者配色页点击“恢复原主题色”。': 'Change perspective simulates colour vision. Restore code colours under Participant colours to view original colours.',
    '多选对比 · Code organiser': 'Compare participants · Code organiser',
    '按 Case': 'Cases',
    '按访谈文件': 'Interview files',
    '搜索名称或色系，保留已勾选项': 'Find names or colours and keep checked items',
    '勾选搜索结果': 'Check results',
    '清空勾选': 'Clear checks',
    '在图中对比': 'Compare in diagram',
    ' 对比 · ': ' comparison · ',
    '（临时）': ' (temporary)',
    '本文': 'This file',
    '所选范围': 'Selected scope',
    '使用 ': ' uses ',
    ' 个编码，引用 ': ' codes with ',
    ' 次。项目共 ': ' references. Project total: ',
    ' 个编码（含下级）。': ' codes including descendants.',
    '本分类共 ': 'Codes in category: ',
    '筛选整图': 'Filter diagram',
    '对比两条编码 · 选择保留哪一条': 'Compare codes and choose which to keep',
    '选好保留项后，下一步会再次确认合并方向和范围。': 'Confirm merge direction and scope in the next step.',
    '下一步，确认合并…': 'Next, confirm merge…',
    '请先选中一个编码，或按住 Ctrl 选中两个要合并的编码。': 'Select a code or Ctrl-select two codes to merge.',
    '先选要移出的编码，另一个编码将保留': 'Select source first. The other code is kept.',
    '此节点在当前范围没有你标记的直接片段。上级节点只用于保留层级。': 'No direct excerpts by you in this scope. Ancestors show the hierarchy.',
    '请先保存整理图中的修改，再执行合并。': 'Save the diagram before merging.',
    '请选择已保存的编码。': 'Select a saved code.',
    '选择要保留的目标编码': 'Choose target code to keep',
    '请选择已保存的目标编码。': 'Select a saved target.',
    '仅改标「': 'Recode only in “',
    '」中你标记的 ': '” for your ',
    ' 段原文。保留源编码、编码 Memo 及范围外的标记。': ' excerpts. Keep the source, its memo and out-of-scope codings.',
    '所有受访者、编码员和媒体共 ': 'Across participants, coders and media: ',
    ' 处。移除源编码，合并 Memo 并转移下级编码。': ' codings. Remove source code, combine memos and transfer subcodes.',
    '删除编码请切换到全部文件': 'Switch to All files to delete codes',
    '合并分类（全项目）…': 'Merge categories (project-wide)…',
    '当前没有需要保存的修改。': 'No changes to save.',
    '当前筛选下不执行整项删除，请切换到全部受访者。': 'Switch to all participants to delete with filters off.',
    '直接下级归入最近保留的上级分类，无上级时移到顶层。保留编码、子分类、原文标记及其 Memo。保存前自动备份。': 'Direct children move to the nearest retained parent or top level. Codes, subcategories, codings and their memos stay. Backup before saving.',
    '分类合并会将其他受访者在该分类下的编码和子分类一并移到目标分类。': 'Merging also moves codes and subcategories from other participants.',
    '只匹配整条编码的 ★ 标记。☆ 表示仅有重要片段。': 'Only ★ codes match. ☆ marks important excerpts.',
    '编码 Memo 或当前范围内的文本片段 Memo，忽略空白内容。': 'Non-blank code or excerpt memos in scope.',
    '刷新并整理': 'Refresh and arrange',
    '按当前层级重排节点，保留未保存的修改和缩放': 'Arrange by hierarchy. Keep edits and zoom.',
    '编码整理图上次刷新\u3000': 'Refreshed  ',
    '图中有未保存的修改，请先按 Apply 保存。当前视图已保留。': 'Save changes first. The current view is retained.',
    '虚线': 'Dashed',
    '没有符合条件的编码': 'No matching codes',
    ' · 同时满足两项': ' · both filters',
    ' · 新建节点暂时保留': ' · new nodes retained',
    '新建节点暂时保留 · 按 Apply 保存': 'New nodes retained until Apply',
    '只能修改自己标记的片段。': 'Only your own excerpts can be edited.',
    '使用所选范围': 'Use selection',
    '无法写入文件，请检查位置或关闭已打开的文档。': 'Cannot write file. Check the path or close the document.',
    '请先打开一份访谈': 'Open a transcript first',
    '记录这份访谈中的观察、疑问或待核对的想法…': 'Record observations, questions or ideas to check…',
    '与 Manage → Files 的 Memo 同步': 'Synced with Manage → Files memo',
    '保存': 'Save',
    '导出…': 'Export…',
    '重新载入文件笔记': 'Reload file notes',
    '正在记录…': 'Saving…',
    '-笔记': '-notes',
    '导出文件笔记': 'Export file notes',
    'Word (*.docx);;Markdown (*.md);;文本 (*.txt)': 'Word (*.docx);;Markdown (*.md);;Text (*.txt)',
    '请先打开项目。': 'Open a project first.',
    '所选范围内的引用次数，分类合计含下级匹配编码': 'References in scope, including matching descendants for each category',
    '当前文件中的引用次数': 'References in current file',
    '编码本身及所选文件内的片段 Memo。点开查看全部文件中的记录。': 'Code and excerpt memos in selected files. Click for all files.',
    '整理图暂留在原范围，请先保存或放弃图中修改。': 'Diagram scope retained. Save or discard changes first.',
    '全部文件 · 改名、编码 Memo 和分类层级对全项目生效': 'All files · Names, code memos and hierarchy apply project-wide',
    '先在整理图上选中一个编码。': 'Select a code in the diagram.',
    '手动选区 · 已交给原有编码功能': 'Manual selection · native coding active',
    '请先切到 Documents 查看原文。': 'Switch to Documents for the transcript.',
    '所选范围没有该编码的直接引用': 'No direct references in scope',
    '原文位置已变化，未选中。请重新打开访谈。': 'Text moved. Reopen the transcript.',
    '编码位置与原文不一致，请重新核对。': 'Check the coding position against the original text.',
    '当前筛选范围以外的片段': 'Excerpt outside current scope',
    '此编码在当前视图中不可见': 'Code hidden in this view',
    '请先保存整理图中的修改。': 'Save diagram changes first.',
    '搜索编码或分类': 'Find code or category',
    '在当前整理图中搜索名称，Enter 下一项，Shift+Enter 上一项': 'Search diagram names. Enter for next, Shift+Enter for previous.',
    '\u3000H 隐藏或显示工具栏': '  H toggles toolbar',
    '切换编码树和整理图': 'Switch tree / diagram',
    '＋编码': '＋Code',
    '＋分类': '＋Category',
    '复制编码名称': 'Copy code name',
    '暂无': 'None',
    '片段 Memo：': 'Excerpt memo: ',
    '" title="双击编辑，离开输入框自动保存" style="color:': '" title="Double-click to edit. Click outside to save." style="color:',
    '名称 ↑': 'Name ↑',
    '名称 ↓': 'Name ↓',
    '首次出现 ↑': 'First seen ↑',
    '首次出现 ↓': 'First seen ↓',
    '段数不限': 'Any count',
    '恰好': 'Exactly',
    '至少': 'At least',
    '多于': 'More than',
    '输入 Memo，点击外部自动保存。Ctrl+Enter 完成，Esc 取消。': 'Click outside to save. Ctrl+Enter to finish, Esc to cancel.',
    '项目已切换，未保存。': 'Project changed. Memo unsaved.',
    'Memo 已保存': 'Memo saved',
    '搜索分类名称或上级路径': 'Search category name or path',
    '确定': 'OK',
    '请先切换到「全部文件」，再删除分类。': 'Switch to All files before deleting categories.',
    '请先保存整理图的修改。': 'Save diagram changes first.',
    '分类或上级已发生变化，请刷新后核对。': 'Category or parent changed. Refresh and check.',
    '分类已发生变化，请重新选择。': 'Category changed. Reselect it.',
    '分类仍是本次合并的目标，请先保存合并再删除。': 'Category is a merge target. Save the merge first.',
    '仅删除所选分类？': 'Delete selected categories only?',
    '（已有分类）': ' (existing category)',
    '当前分类连接形成循环，请先检查层级。': 'Category cycle detected. Check hierarchy.',
    '分类': 'Category',
    '编码': 'Code',
    '选择副本所属分类': 'Choose category for duplicate',
    '原编码已删除，无法复制标记。请先保存副本，再处理原编码。': 'Source removed. Save the copy before removing the source.',
    '请在同一段原文内重新选择有效文字。': 'Reselect valid text within one excerpt.',
    '目标编码已不存在。': 'Target no longer exists.',
    '这段原文已使用相同编码，没有重复保存。': 'Already coded here. No duplicate saved.',
    '\n\n编码名称': '\n\nCode name',
    '当前编码已不可见或原文有变化，请重新打开。': 'Code hidden or text changed. Reopen.',
    '【当前】': '[Current]',
    '\u3000✓ 已保存': '  ✓ Saved',
    '已保存  ·  ': 'Saved · ',
    '片段': 'Excerpt',
    '请选择目标编码。': 'Choose a target code.',
    '存在与其他 Case 共用的文字，已停止。请先核对 Case 范围。': 'Text shared across cases. Check case boundaries before continuing.',
    '只改标 ': 'Recode only ',
    ' 的 ': ' · ',
    ' 段文字。保留原编码和编码 Memo。': ' excerpts. Keep the source and its memo.',
    '全项目共 ': 'Project total: ',
    ' 处，涉及所有 Case、所有编码员和媒体。合并后移除左侧编码，保留双方 Memo 和下级编码。': ' codings across cases, coders and media. Remove the left code and keep both memos and subcodes.',
    '查看范围': 'Scope',
    '按首次出现': 'First occurrence',
    '按编码次数': 'Coding count',
    '按创建顺序': 'Creation order',
    '按名称': 'Name',
    '按色系': 'Colour family',
    '编码 / 类别': 'Code / category',
    '段数': 'Excerpts',
    'Case 或文件': 'Case or file',
    '引用原文与片段 Memo   ·   双击查看完整上下文': 'Excerpts and memos · Double-click for context',
    '来源': 'Source',
    '原文': 'Excerpt',
    '片段 Memo': 'Excerpt memo',
    '全部类型': 'All types',
    '类别': 'Category',
    '批注': 'Annotation',
    '项目': 'Project',
    '日志': 'Journal',
    '类型': 'Type',
    '所属编码 / 来源': 'Code / source',
    'Memo 内容': 'Memo text',
    '颜色仅标识来源，不改原编码颜色。编码名、层级与编码 Memo 在全项目共享。片段改标可限定范围。': 'Colours identify sources. Names, hierarchy and code memos are shared. Recoding can be scoped.',
    '请先选择编码。': 'Select a code.',
    '当前范围共 ': 'In scope: ',
    ' 个文本片段   ·   树中 ': ' excerpts · ',
    ' 个编码（含上级）   ·   灰色来源表示跨色系或未分配。可在 Coding → Colour scheme 设置。': ' codes including ancestors. Grey indicates mixed or unassigned colours. See Coding → Colour scheme.',
    '取消重要': 'Clear importance',
    '当前范围内没有匹配项': 'No matches in scope',
    '请先选择一个片段。': 'Select an excerpt.',
    '当前查看范围没有此编码的文字。': 'No text for this code in scope.',
    '请选择自己的编码片段。': 'Select your own excerpt.',
    '编辑共享 Memo': 'Edit shared memo',
    '重命名（全项目）': 'Rename across project',
    '   ·   所有 Case 共享': ' · shared across cases',
    ' 条   ·   项目 Memo 和日志在全部范围显示': ' entries · Project memo and journals appear in all scopes',
    '请选择 Memo。': 'Select a memo.',
    '这类 Memo 没有关联的编码节点。': 'No related code for this memo.',
    '\n编码名': '\nCode name',
    '图中有尚未应用的修改，请先按 Apply 保存再整理。': 'Apply pending changes before organising.',
    '请先按 Apply 保存这个新编码。': 'Apply this new code first.',
    '编码 · ': 'Code · ',
    '另有 ': 'More entries: ',
    ' 条。点击 Memo 列查看全部。': '. Click the memo column for all.',
    '点击添加 Memo': 'Click to add a memo',
    '编码 Memo  ': 'Code memo  ',
    '      片段 Memo  ': '      Excerpt memo  ',
    '      全部文件，当前文件优先': '      All files, current file first',
    '未知配色方式': 'Unknown colour mode',
    '受访者 / 文件': 'Participant / file',
    '色系': 'Colour family',
    '编码预览': 'Code preview',
    '全项目来源数': 'Project sources',
    '编码 Memo': 'Code memo',
    '当前显示 · ': 'Showing · ',
    '先选左边一位受访者，再选色系预览并保存。色深只区分编码。多人可用同一色系分组。': 'Select a participant, preview a colour family, then save. Shades distinguish codes. Participants can share a family.',
    '没有符合条件的来源。未建立 Case 时请切换到按访谈文件分配。': 'No sources. Choose files if there are no cases.',
    '该来源尚无已关联的文本编码。文件有编码但 Case 为空时，请按文件查看。': 'No linked text codes. Try file mode if cases are empty.',
    '当前列表中没有未配色的来源。': 'No unassigned sources in this list.',
    '为当前列表中的 ': 'Assign colours to ',
    ' 个未配色来源分配色系，并启用按': ' unassigned sources and enable grouping by ',
    '显示。已分配的颜色会保留。超过 16 个来源时可能重复。': '. Keep existing assignments. Colours may repeat after 16 sources.',
    '来源已发生变化，请重新进入。': 'Source changed. Reopen.',
    '已删除 #': 'Deleted #',
    '勾选要放在同一张图里的受访者。每人一份逐字稿时，也可以按文件对比。': 'Check participants to compare. Compare files for one transcript per participant.',
    '未指定色系的来源会临时配色。共用编码只显示一次，用分色和名称标出来源。': 'Unassigned sources get temporary colours. Shared codes appear once with split colours and labels.',
    '有尚未应用的修改': 'Pending changes',
    '切换筛选将放弃图上尚未应用的修改。\n\n点取消返回原图，可先按 Apply 保存。\n点确定放弃未保存的修改并继续。': 'Changing scope discards pending changes.\n\nCancel to return and apply them first.\nOK to discard them and continue.',
    ' 个编码 · ': ' codes · ',
    ' 次引用\u3000分类〔本文引用数/项目引用数〕含下级，灰色表示本文未用。层级修改全项目生效。': ' references. Category counts include descendants (scope/project). Grey means unused here. Hierarchy applies project-wide.',
    '没有匹配的文本片段。若尚未关联 Case，请直接选择访谈文件。': 'No matching excerpts. Select interview files if cases are unlinked.',
    '当前为原版分支视图。': 'Original branch view.',
    '全部受访者 · 可以选择 Case、文件或色系。': 'All participants · Select case, file or colour family.',
    '保留这条编码': 'Keep this code',
    '仅合并当前范围的片段': 'Merge excerpts in scope only',
    '全项目合并编码（移除源编码）': 'Merge across project and remove source code',
    '待移出的编码在当前范围没有你标记的片段。': 'No excerpts by you for the source in scope.',
    '\n\n合入并保留\u3000': '\n\nMerge into and keep  ',
    '仅合并当前范围': 'Merge in scope',
    '全项目合并': 'Project-wide merge',
    '\n\n确认后先备份数据库，再立即保存合并。': '\n\nConfirmation backs up the database and applies the merge immediately.',
    '仅在全部文件视图中允许删除分类。': 'Delete categories in All files only.',
    '待删除分类也参与了合并，请分开操作。': 'Category also involved in merge. Separate these changes.',
    '项目编码树已发生变化。请重新加载后再编辑。': 'Project code tree changed. Reload before editing.',
    '分类连接无效，已撤销本次保存。': 'Invalid category link. Save rolled back.',
    ' · 虚线跨过已隐藏的上级编码': ' · dashed lines skip hidden parent codes',
    '符合条件的编码共 ': 'Matching codes: ',
    ' 个': ' ',
    '编辑片段 Memo…': 'Edit excerpt memo…',
    '编辑编码 Memo（全项目）…': 'Edit code memo (project-wide)…',
    '调整这条编码的范围…': 'Resize coding…',
    '取消这一次编码…': 'Unmark this excerpt…',
    '调整片段 · ': 'Resize · ',
    '蓝底为本次要调整的片段。拖选新的范围，至少保留一部分原文。': 'The current excerpt is blue. Drag to select a range overlapping part of it.',
    '取消这一次编码': 'Unmark this excerpt',
    '仅修改这一处的片段 Memo': 'Edit this excerpt memo only',
    '编码 Memo · 同一编码的所有引用共用': 'Code memo shared across references',
    '未知操作': 'Unknown action',
    '编码名称已改变，请重新打开。': 'Code name changed. Reopen.',
    '片段已改变，请重新打开。': 'Excerpt changed. Reopen.',
    '已保存': 'Saved',
    '自动保存到文件 Memo': 'Autosaved to file memo',
    '请先打开一份文件。': 'Open a file first.',
    '已导出 · ': 'Exported · ',
    '放弃未保存的笔记': 'Discard unsaved notes',
    '确认放弃草稿？取消后可返回导出。': 'Discard draft? Cancel to go back and export.',
    ' · 匹配 ': ' · matched ',
    ' 个编码，保留上级路径': ' codes plus ancestors',
    '」，请先保存整理或刷新。': '”. Save or refresh first.',
    '尚未保存的整理': 'Unsaved diagram',
    '要放弃图中未保存的修改并重新加载吗？': 'Discard diagram changes and reload?',
    '请先点「保存整理」，或点「刷新」确认放弃图中修改。': 'Apply changes or refresh and confirm discard first.',
    '\n原文位置 [': '\nText range [',
    '这段编码已变化，请重新选择原文。': 'Coding changed. Reselect text.',
    '搜索当前图中的编码或分类': 'Search codes or categories here',
    '上一个匹配项': 'Previous match',
    '下一个匹配项': 'Next match',
    '按 Enter 搜索': 'Enter to search',
    ' 个匹配项 · 点搜索定位': ' matches · Search to locate',
    '无匹配': 'No matches',
    '编码树': 'Code tree',
    '整理图': 'Diagram',
    '核对更改后保存。编码名称与层级对全项目生效。': 'Review and apply changes. Names and hierarchy are shared.',
    '合并': 'Merge',
    '缩放并居中显示整张整理图': 'Fit and centre the diagram',
    '重新排列当前图的节点和连线。保留筛选、缩放及未保存的修改。': 'Arrange nodes and links, keeping filters, zoom and edits.',
    '<br>新编码及其 Memo 将在「保存整理」时一起写入项目。': '<br>Apply changes to save new codes and their memos.',
    '999 段': '999 excerpts',
    '拖到底部收起编码详情': 'Drag to the bottom to collapse details',
    '点击箭头展开编码详情，或向上拖动': 'Click the arrow or drag up to expand details',
    '新编码或 Memo 已发生变化，未覆盖。': 'New code or memo changed. No overwrite.',
    '编码或 Memo 已发生变化，未覆盖已有内容。': 'Code or memo changed. No overwrite.',
    'Memo 已保存，请重新打开编码视图查看更新。': 'Memo saved. Reopen coding view for updates.',
    '已保存的关系图引用此分类，请先处理关系图。': 'A saved graph references this category. Update it first.',
    '上级分类「': 'parent category “',
    '。保留原文标记和下级 Memo。该分类自身的 Memo 会一起删除。确认后立即备份并保存到整个项目。': '. Keep codings and child memos. Delete this category’s memo. Confirm to back up and save immediately across the project.',
    '分类已发生变化，请刷新后再操作。': 'Category changed. Refresh first.',
    '上级分类已不存在，请核对分类层级。': 'Parent gone. Check hierarchy.',
    '」后才会生效。': '” to apply.',
    '分类名称不能为空。请给空白分类改名后再保存。': 'Name any blank categories before saving.',
    '（新建）': ' (new)',
    '已整理视图 · 修改待保存\u3000': 'Arranged · pending changes  ',
    '编码树已发生变化，请先刷新。': 'Code tree changed. Refresh first.',
    '该节点在打开图后发生了变化，请先核对。': 'Node changed since opening. Check before continuing.',
    '建立编码副本': 'Duplicate code',
    '定位已有': 'Locate existing',
    '（副本': ' (copy',
    '归入分类 · 顶层（点击选择）': 'Category · Top level (click to choose)',
    '同时复制全项目的原文及媒体标记（含片段 Memo）': 'Also copy all project text and media codings with excerpt memos',
    '副本保留编码备忘录、颜色和重要标记，不含子编码。之后可独立修改。\n复制标记会增加引用次数。不复制时，可在“全部文件”查看空副本。': 'Copy the memo, colour and importance without subcodes. Copies are independent.\nCopying codings adds references. Empty copies are visible in All files.',
    '建立副本': 'Duplicate',
    '（尚未保存）': ' (pending)',
    '已保存，但其他窗口未能刷新。请重新打开相应窗口。': 'Saved. Reopen other windows for updates.',
    '只能调整自己标记的范围。': 'Resize your own codings only.',
    '所选范围与原编码相同。': 'Range unchanged.',
    '调整范围时请至少保留一部分原编码。': 'Keep part of the original range.',
    '\n原位置  [': '\nOld range [',
    ')\n新位置  [': ')\nNew range [',
    '\n\n保留该片段的 Memo 和重要标记。': '\n\nKeep excerpt memo and importance.',
    ' 条，请点击文字后查看完整记录。</td></tr>': ' more. Click the text to view all.</td></tr>',
    '有 ': 'There are ',
    ' 条标记与原文位置不一致，未显示。请到 Code text 核对。': ' hidden codings with incorrect positions. Check Code text.',
    '暂无编码': 'No codes',
    '编码已变化，请重新打开。': 'Code changed. Reopen.',
    '当前范围没有可改标的片段。': 'No excerpts to recode in scope.',
    '\n\n原文 · ': '\n\nExcerpts · ',
    ' 段\n': ' passages\n',
    '确认改标': 'Confirm recoding',
    '确认全项目合并': 'Confirm project-wide merge',
    '\n\n操作前自动备份数据库。此操作不能在窗口内撤销。': '\n\nAn automatic database backup precedes this action. No in-window undo.',
    '编码树已变动，请刷新。': 'Tree changed. Refresh.',
    '其他窗口已修改配色，请重新打开。': 'Colours changed elsewhere. Reopen.',
    '  Case 需已关联原文；每人一份访谈稿时可直接按文件分配。': '  Cases require linked text. Use file mode for one transcript per person.',
    '  每份文稿作为一个独立来源。': '  Each transcript is a separate source.',
    '临时配色': 'Temporary colour',
    '已选 ': 'Checked ',
    ' 项   ': ' items   ',
    ' 等': ' etc.',
    '项': ' items',
    ' 次引用\u3000分类〔所选引用数/项目引用数〕含下级。名称、Memo、层级为项目共享。': ' references. Counts include descendants (scope/project). Names, memos and hierarchy are shared.',
    '\u3000·\u3000下方只列出所选范围的原文。请选择要保留的编码。': ' · Only excerpts in scope appear below. Choose which code to keep.',
    '编码 Memo\n': 'Code memo\n',
    '原文 · ': 'Excerpts · ',
    '当前图': 'This diagram',
    '其他范围': 'Other scopes',
    '从\u3000': 'From  ',
    '删除分类请切换到全部文件': 'Switch to All files to delete categories',
    '仅删除此分类（保留编码）…': 'Delete this category only (keep codes)…',
    '\n\n仅移除此处的标记、片段 Memo 和片段重要标记。保留原文、编码定义和其他标记。确认后会先备份数据库。': '\n\nRemove this coding, excerpt memo and flag only. Keep text, code and other codings. Confirmation backs up the database.',
    '编码 Memo 已改变，请重新打开。': 'Code memo changed. Reopen.',
    '请选择 .docx、.md 或 .txt 文件。': 'Select a .docx, .md or .txt file.',
    '项目已切换或正在写入，请先导出笔记。': 'Project switched or busy. Export notes first.',
    '已保存\u3000': 'Saved  ',
    '文件笔记 · ': 'File notes · ',
    '未保存 · ': 'Unsaved · ',
    '整理图仍显示「': 'Diagram still shows “',
    '单击编码': 'Click a code',
    '手动选区': 'Manual selection',
    '通过原文定位临时显示此文件': 'File temporarily shown for navigation',
    '暂时固定 · ': 'Pinned temporarily · ',
    '无法打开 ': 'Cannot open ',
    '暂无项目 Memo': 'No project memo',
    ' · 点击定位原文': ' · Click to locate',
    '编码员已更换，未保存。': 'Coder changed. Unsaved.',
    '没有匹配的分类': 'No matching categories',
    '当前范围内没有可选分类': 'No categories available',
    '仅删除分类「': 'Delete category only “',
    '直接下级编码和子分类将移到': 'Direct codes and subcategories move to ',
    '分类的上级关系形成循环，请先检查。': 'Cycle in parent links. Check hierarchy.',
    '」的直接下级 → ': '” direct children → ',
    '分类名称重复「': 'Duplicate category “',
    '\n\n整个项目内的分类名称必须唯一，即使上级不同。请右键其中一个分类改名，再保存整理。未写入项目，图上的修改仍保留。': '\n\nCategory names must be unique across the project, even under different parents. Right-click one to rename, then apply. Edits remain pending.',
    '副本名称': 'Copy name',
    '名称不能重复。编码与分类可以同名。': 'Names must be unique within each type. A code and category can share a name.',
    '归入分类 · ': 'Category · ',
    '<tr><td>另有 ': '<tr><td>Also ',
    '不能合并到自己的下级编码。': 'Cannot merge into a descendant code.',
    '已有保存的关系图引用此编码，为保护图中连线，请先处理关系图。': 'Update saved graphs using this code first.',
    '仅支持改标当前编码员的片段。': 'Only the current coder’s excerpts can be recoded.',
    '重复片段的原文或媒体链接冲突，已取消。': 'Conflicting text or media links for duplicate excerpts. Cancelled.',
    '\n\n编码 Memo\n': '\n\nCode memo\n',
    '编码 Memo  ·  ': 'Code memo · ',
    '类别 Memo  ·  ': 'Category memo · ',
    '\n\n片段 Memo\n': '\n\nExcerpt memo\n',
    '片段已改变。': 'Excerpt changed.',
    '受访者或文件已删除，请刷新。': 'Participant or file deleted. Refresh.',
    ' 个编码': ' codes',
    '有片段同时涉及范围外的 Case。为避免改到其他受访者，未执行合并。请先检查 Case 边界。': 'Excerpt shared with another case outside this scope. Check case boundaries before merging.',
    '类别合并形成循环，未保存。': 'Category merge creates a cycle. Unsaved.',
    '」未保存的草稿。需要保留时请先取消并导出。继续吗？': '”. Cancel to export the draft first. Continue?',
    '文件笔记已被其他窗口修改或文件已删除。草稿仍在，请先导出以免覆盖。': 'File notes changed elsewhere or file deleted. Export your draft first.',
    '已保存，其他窗口重新打开后同步': 'Saved. Reopen other windows to sync.',
    '未保存的上一份草稿 · ': 'Previous unsaved draft · ',
    '覆盖已有文件': 'Overwrite existing file',
    ' 项': ' items',
    '\n草稿保留在输入框中，可复制后按 Esc 取消。': '\nDraft kept in the editor. Copy it before pressing Esc.',
    '\n\n保留其余分类、编码、原文标记及其 Memo。被删分类自身的 Memo 会一起删除。点击「': '\n\nKeep other categories, codes, codings and their memos. The deleted category’s memo is removed. Click “',
    '（原名「': ' (previously “',
    '新建': 'New ',
    '名称': ' name',
    '」已存在': '” already exists',
    '\n位置\u3000': '\nLocation  ',
    '同一项目的': 'Within this project, each ',
    '顶层（不归入分类）': 'Top level (no category)',
    '已有 ': 'Existing ',
    '文件  ·  ': 'File · ',
    '\n\n原文\n': '\n\nExcerpt\n',
    '未知色系': 'Unknown colour family',
    '色系 · ': 'Colour family · ',
    '」合入「': '” into “',
    ' 原文 · ': ' Excerpts · ',
    '上级节点缺失或形成循环，已撤销本次保存。': 'Missing or cyclic parent. Save rolled back.',
    '将放弃「': 'Discard unsaved draft for “',
    '\n片段 Memo  ': '\nExcerpt memo  ',
    '类别  ·  ': 'Category · ',
    '编码  ·  ': 'Code · ',
    '\u3000等 ': '  and others ',
    '\n片段 Memo · ': ' \nExcerpt memo · ',
    '将「': 'Merge “',
    '整理图尚未保存': 'Unsaved diagram',
    '离开将放弃整理图上的修改。取消后可点「保存整理」。': 'Leaving discards diagram edits. Cancel to apply them first.',
}

def ui_text(label):
    return label if getattr(builtins, "_qc_review_lang", "en") == "zh" else REVIEW_EN[label]

if __name__=='research':
    from flags import *
    from colours import *
from PyQt6 import QtCore as C, QtGui as G, QtWidgets as W

ROLE = C.Qt.ItemDataRole.UserRole
PALETTE = ['#b9e4db','#fed8a9','#c6d9fa','#f4c5d4','#dbd2fa','#cde6b9','#f9e29e','#bae4f1']
def normal(s):
    return (s or '').replace('\r\n','\n').replace('\r','\n').replace('\u2029','\n').replace('\u2028','\n').replace('\xa0',' ')
def units(s):
    return len(s.encode('utf-16-le'))//2
def part(s,a,b):
    if a<0 or b<=a or b>units(s):
        raise ValueError(ui_text('原文位置已改变，请重新打开。'))
    return s.encode('utf-16-le')[2*a:2*b].decode('utf-16-le')
def now():
    return datetime.now().strftime('%Y-%m-%d %H:%M:%S')
def rows(db,sql,args=()):
    cur=db.execute(sql,args)
    names=[d[0] for d in cur.description]
    return [dict(zip(names,r)) for r in cur.fetchall()]
def joinmemo(a,b,name):
    if not b or a==b: return a or ''
    return ((a+'\n\n') if a else '')+'〔'+name+'〕\n'+b
def confirm(parent,title,text):
    box=W.QMessageBox(parent)
    box.setWindowTitle(title)
    box.setTextFormat(C.Qt.TextFormat.PlainText)
    box.setText(text)
    box.setStandardButtons(W.QMessageBox.StandardButton.Ok|W.QMessageBox.StandardButton.Cancel)
    box.setDefaultButton(W.QMessageBox.StandardButton.Cancel)
    return box.exec()==W.QMessageBox.StandardButton.Ok
def warn(parent,msg):
    W.QMessageBox.warning(parent,ui_text('编码与 Memo'),str(msg))
def safe(parent,fn):
    try: return fn()
    except Exception as exc:
        logging.getLogger(__name__).warning('Review: %s',type(exc).__name__)
        warn(parent,exc)
def btn(layout,label,fn,tip=''):
    b=W.QPushButton(label)
    b.setAutoDefault(False)
    b.setToolTip(tip)
    b.clicked.connect(lambda checked=False:safe(b.window(),fn))
    layout.addWidget(b)
    return b
def box(parent):
    b=W.QHBoxLayout()
    parent.addLayout(b)
    return b
def reader():
    t=W.QPlainTextEdit()
    t.setReadOnly(True)
    t.setPlaceholderText(ui_text('暂无内容'))
    return t
def label(s):
    l=W.QLabel(s)
    l.setTextFormat(C.Qt.TextFormat.PlainText)
    l.setWordWrap(True)
    return l
def compact(s,n=75):
    s=' '.join((s or '').split())
    return s[:n]+('…' if len(s)>n else '')
def same(r,a,b):
    return (r['pos0'],r['pos1'])==(a,b)
def write(app,tables,fn,backup=False,source=None):
    db=app.conn
    if db.in_transaction: raise ValueError(ui_text('QC 正在处理其他修改，请先完成并保存。'))
    if backup:
        folder=Path(app.project_path)
        dest=folder.parent/(folder.name+'-review-backups')
        dest.mkdir(exist_ok=True)
        out=dest/datetime.now().strftime('before-merge-%Y%m%d-%H%M%S-%f.sqlite')
        con=sqlite3.connect(str(out))
        try: db.backup(con)
        finally: con.close()
    with db:
        db.execute('BEGIN IMMEDIATE')
        result=fn(db)
    app.delete_backup=False
    app.review_revision=getattr(app,'review_revision',0)+1
    if getattr(app,'project_events',None):
        try: app.project_events.emit_table_changes(tables,source=app if source is None else source)
        except Exception:
            logging.getLogger(__name__).exception('Review refresh')
            warn(None,ui_text('已保存，但其他窗口未能刷新。请重新打开相应窗口。'))
    return result

def create_code(db,app,name,memo=''):
    name=name.strip()
    if not name: raise ValueError(ui_text('请输入编码名。'))
    if db.execute('select 1 from code_name where name=?',(name,)).fetchone():
        raise ValueError(ui_text('编码已存在，请选择“套用已有编码”。'))
    return db.execute('insert into code_name(name,memo,owner,date,color) values(?,?,?,?,?)',
        (name,memo,app.settings['codername'],now(),'#b9e4db')).lastrowid

def checked_text(db,row):
    data=rows(db,'select t.*,s.fulltext from code_text t join source s on s.id=t.fid where ctid=?',(row['ctid'],))
    if not data: raise ValueError(ui_text('该片段已不存在。请刷新窗口。'))
    r=data[0]
    if any(r[k]!=row[k] for k in ('cid','fid','pos0','pos1','owner')):
        raise ValueError(ui_text('编码已改变，请刷新后再操作。'))
    text=normal(r['fulltext'])
    if part(text,r['pos0'],r['pos1'])!=normal(r['seltext']):
        raise ValueError(ui_text('编码和原文位置不一致，已停止保存。请在 Coding → Code text 中核对原文。'))
    return r,text

def edit_range(app,row,a,b,selected,mode,name=None,cid=None,memo=''):
    def edit(db):
        r,text=checked_text(db,row)
        actual=part(text,a,b)
        if actual!=normal(selected) or not actual.strip():
            raise ValueError(ui_text('请在同一段原文内重新选择有效文字。'))
        user=app.settings['codername']
        if mode=='resize':
            if r['owner']!=user: raise ValueError(ui_text('只能调整自己标记的范围。'))
            if same(r,a,b): raise ValueError(ui_text('所选范围与原编码相同。'))
            if a>=r['pos1'] or b<=r['pos0']: raise ValueError(ui_text('调整范围时请至少保留一部分原编码。'))
            db.execute('update code_text set pos0=?,pos1=?,seltext=?,date=? where ctid=?',
                       (a,b,actual,now(),r['ctid']))
            return r['cid']
        target=create_code(db,app,name,memo) if mode=='new' else cid
        if not db.execute('select 1 from code_name where cid=?',(target,)).fetchone():
            raise ValueError(ui_text('目标编码已不存在。'))
        db.execute('insert into code_text(cid,fid,pos0,pos1,seltext,owner,date,memo) values(?,?,?,?,?,?,?,?)',
            (target,r['fid'],a,b,actual,user,now(),''))
        return target
    try: return write(app,['code_name','code_text'] if mode=='new' else ['code_text'],edit)
    except sqlite3.IntegrityError:
        raise ValueError(ui_text('这段原文已使用相同编码，没有重复保存。'))

def all_codes(app):
    return rows(app.conn,'select * from code_name order by cid')
def pick(parent,title,choices):
    if not choices: raise ValueError(ui_text('没有其他可选项。'))
    d=W.QDialog(parent)
    d.setWindowTitle(title)
    d.resize(565,470)
    lay=W.QVBoxLayout(d)
    search=W.QLineEdit()
    search.setPlaceholderText(ui_text('输入关键词搜索编码名或 Memo'))
    lay.addWidget(search)
    li=W.QListWidget()
    li.setWordWrap(True)
    lay.addWidget(li)
    for value,name,detail in choices:
        it=W.QListWidgetItem(name+('\n  '+compact(detail,100) if detail else ''))
        it.setData(ROLE,value)
        it.setData(ROLE+1,(name+' '+(detail or '')).casefold())
        li.addItem(it)
    def update(s):
        first=None
        for i in range(li.count()):
            it=li.item(i)
            it.setHidden(s.casefold() not in it.data(ROLE+1))
            if not it.isHidden() and first is None: first=it
        li.setCurrentItem(first)
    search.textChanged.connect(update)
    update('')
    buttons=W.QDialogButtonBox(W.QDialogButtonBox.StandardButton.Ok|W.QDialogButtonBox.StandardButton.Cancel)
    buttons.accepted.connect(d.accept)
    buttons.rejected.connect(d.reject)
    li.itemDoubleClicked.connect(d.accept)
    lay.addWidget(buttons)
    if d.exec() and li.currentItem() and not li.currentItem().isHidden(): return li.currentItem().data(ROLE)
def choose_action(parent,app,row,a,b,selected,mode):
    if not selected.strip(): raise ValueError(ui_text('请先选中一段原文。'))
    name=cid=None
    if mode=='new':
        name,ok=W.QInputDialog.getText(parent,ui_text('新建编码并标记选区'),compact(selected,95)+ui_text('\n\n编码名称'))
        if not ok:return
    if mode=='existing':
        cid=pick(parent,ui_text('将选区标记为已有编码'),[(x['cid'],x['name'],x['memo']) for x in all_codes(app)])
        if cid is None:return
    if mode=='resize' and not confirm(parent,ui_text('调整原编码范围'),
        f"{row['codename']}{ui_text('\n原位置  [')}{row['pos0']}, {row['pos1']}{ui_text(')\n新位置  [')}{a}, {b})\n\n{compact(selected, 190)}{ui_text('\n\n保留该片段的 Memo 和重要标记。')}"):return
    return edit_range(app,row,a,b,selected,mode,name,cid)
def range_buttons(layout,fn):
    for mode,title in [('new',ui_text('＋ 新建编码')),('existing',ui_text('套用已有编码')),('resize',ui_text('调整原编码范围'))]:
        btn(layout,title,lambda m=mode:fn(m))

class ContextText(W.QPlainTextEdit):
    """Read-only transcript. All offsets remain in Qt UTF-16 document units."""
    def __init__(self,app,current,text):
        super().__init__()
        self.setReadOnly(True)
        self.setUndoRedoEnabled(False)
        self.setMouseTracking(True)
        self.reload_marks(app,current,text)

    def reload_marks(self,app,current,text):
        self.setExtraSelections([])
        self.setPlainText(text)
        self.current_id=current['ctid']
        self.records=[]
        self.skipped=0
        palette=SourceColours(app.conn)
        marked=stars(app.conn)
        raw=text.encode('utf-16-le')
        entries=rows(app.conn,'''select t.ctid,t.cid,t.fid,t.pos0,t.pos1,t.seltext,t.owner,t.important,
            t.memo,c.name codename,c.memo codememo,c.color from code_text_visible t
            join code_name c on c.cid=t.cid where t.fid=? order by t.pos0,t.pos1,t.ctid''',(current['fid'],))
        entries.sort(key=lambda r:r['ctid']!=self.current_id)
        for r in entries:
            a,b=r['pos0'],r['pos1']
            if (not isinstance(a,int) or not isinstance(b,int) or not 0<=a<b<=len(raw)//2
                    or raw[a*2:b*2]!=normal(r['seltext']).encode('utf-16-le')):
                self.skipped+=1
                continue
            r['current']=r['ctid']==self.current_id
            r['star']=r['cid'] in marked
            col=G.QColor(palette.colour(r) or r['color'] or '#c4e7d4')
            if not col.isValid():col=G.QColor('#c4e7d4')
            # Keep dark text legible on even the strongest project colours.
            amount=.42 if col.lightnessF()<.58 else .76
            r['shade']='#b8ddff' if r['current'] else G.QColor(*(round(255-(255-v)*amount) for v in col.getRgb()[:3])).name()
            self.records.append(r)
        if not self.records or not self.records[0]['current']:
            raise ValueError(ui_text('当前编码已不可见或原文有变化，请重新打开。'))
        self.paint_ranges()
        cur=self.textCursor()
        cur.setPosition(current['pos0'])
        cur.setPosition(current['pos1'],G.QTextCursor.MoveMode.KeepAnchor)
        self.setTextCursor(cur)

    def paint_ranges(self):
        # Split only at actual endpoints. A nested or identical range never hides another.
        events=defaultdict(list)
        for i,r in enumerate(self.records):
            events[r['pos0']].append((i,True))
            events[r['pos1']].append((i,False))
        self.breaks=sorted(events)
        self.coverage=[]
        active=set()
        selections=[]
        for j,start in enumerate(self.breaks):
            for i,entering in events[start]:
                if entering:active.add(i)
                else:active.discard(i)
            here=[self.records[i] for i in sorted(active)]
            self.coverage.append(here)
            if not here or j+1==len(self.breaks):continue
            end=self.breaks[j+1]
            cur=G.QTextCursor(self.document())
            cur.setPosition(start)
            cur.setPosition(end,G.QTextCursor.MoveMode.KeepAnchor)
            sel=W.QTextEdit.ExtraSelection()
            sel.cursor=cur
            sel.format.setForeground(G.QColor('#122b46'))
            sel.format.setBackground(G.QColor(here[0]['shade']))
            if len(here)>1:
                # Put the overlap rules on the read-only document so they remain
                # visible under Qt's active selection highlight.
                lines=G.QTextCharFormat()
                lines.setFontOverline(True)
                lines.setUnderlineStyle(G.QTextCharFormat.UnderlineStyle.SingleUnderline)
                lines.setUnderlineColor(G.QColor('#9c3974'))
                cur.mergeCharFormat(lines)
            selections.append(sel)
        self.setExtraSelections(selections)
        self.document().setModified(False)

    def at_position(self,pos):
        from bisect import bisect_right
        i=bisect_right(self.breaks,pos)-1
        return self.coverage[i] if i>=0 else []

    def at_point(self,point):
        # cursorForPosition returns the nearest insertion point, including in the
        # blank margin. Test the glyph itself, also on wrapped lines.
        block=self.cursorForPosition(point).block()
        if not block.isValid() or not block.text():return []
        layout=block.layout()
        local=C.QPointF(point)-self.blockBoundingGeometry(block).translated(self.contentOffset()).topLeft()
        for j in range(layout.lineCount()):
            line=layout.lineAt(j)
            if line.naturalTextRect().contains(local):
                ix=line.xToCursor(local.x(),G.QTextLine.CursorPosition.CursorOnCharacter)
                if ix<line.textStart()+line.textLength():return self.at_position(block.position()+ix)
        return []

    def selected_records(self):
        cursor=self.textCursor()
        a,b=cursor.selectionStart(),cursor.selectionEnd()
        if a==b:return self.at_position(a)
        return [r for r in self.records if r['pos0']<b and r['pos1']>a]

    @staticmethod
    def heading(r):
        tags=(ui_text('【当前】') if r['current'] else '')+('★ ' if r['star'] else ('☆ ' if r['important']==1 else ''))
        return tags+r['codename']+'  ('+(r['owner'] or '')+')'

    def hover_text(self,hits):
        if not hits:return ''
        parts=[]
        for r in hits[:5]:
            body=['<b>'+escape(self.heading(r))+'</b>',escape(compact(r['seltext'],95))]
            for key,title in [('memo',ui_text('片段 Memo')),('codememo',ui_text('编码 Memo'))]:
                if (r[key] or '').strip():
                    body.append('<i>'+title+' · '+escape(compact(r[key],130))+'</i>')
            parts.append('<tr><td bgcolor="'+r['shade']+'" style="color:#122b46">'+'<br>'.join(body)+'</td></tr>')
        if len(hits)>5:parts.append(ui_text('<tr><td>另有 ')+str(len(hits)-5)+ui_text(' 条，请点击文字后查看完整记录。</td></tr>'))
        return '<table width="385" cellspacing="1" cellpadding="5">'+''.join(parts)+'</table>'

    def viewportEvent(self,event):
        if event.type()==C.QEvent.Type.ToolTip:
            text=self.hover_text(self.at_point(event.pos()))
            if text:
                W.QToolTip.showText(event.globalPos(),text,self.viewport(),C.QRect(),20000)
            else:
                W.QToolTip.hideText()
                event.ignore()
            return True
        return super().viewportEvent(event)

    def show_records(self):
        hits=self.selected_records()
        if not hits:return
        d=W.QDialog(self.window())
        d.setWindowTitle(ui_text('已有编码与 Memo'))
        d.resize(680,510)
        lay=W.QVBoxLayout(d)
        view=reader()
        blocks=[]
        for r in hits:
            lines=[self.heading(r),normal(r['seltext'])]
            for key,title in [('memo',ui_text('片段 Memo')),('codememo',ui_text('编码 Memo'))]:
                if (r[key] or '').strip():lines.append(title+' · '+r[key])
            blocks.append('\n'.join(lines))
        view.setPlainText('\n\n────────────────────\n\n'.join(blocks))
        lay.addWidget(view)
        btn(lay,ui_text('关闭'),d.accept)
        d.exec()
        d.deleteLater()

def context(parent,app,row):
    r,text=checked_text(app.conn,row)
    d=W.QDialog(parent)
    d.resize(880,650)
    d.setWindowTitle(ui_text('原文上下文 · ')+row['codename'])
    layout=W.QVBoxLayout(d)
    t=ContextText(app,r,text)
    layout.addWidget(label(ui_text('蓝底为当前片段，上下划线表示重叠。悬停查看 Memo，右键任一标记可编辑、调整范围或取消该次编码。')))
    if t.skipped:layout.addWidget(label(f"{ui_text('有 ')}{t.skipped}{ui_text(' 条标记与原文位置不一致，未显示。请到 Code text 核对。')}"))
    layout.addWidget(t,1)
    info=box(layout)
    summary=label('')
    info.addWidget(summary,1)
    details=btn(info,ui_text('查看完整记录'),t.show_records)
    def update_hits():
        hits=t.selected_records()
        names=list(dict.fromkeys(h['codename'] for h in hits))
        what=ui_text('选区') if t.textCursor().hasSelection() else ui_text('此处')
        summary.setText(what+(f"{ui_text('已有 ')}{len(names)}{ui_text(' 个编码 · ')}"+compact('、'.join(names),66) if names else ui_text('暂无编码')))
        details.setEnabled(bool(hits))
    t.selectionChanged.connect(update_hits)
    t.cursorPositionChanged.connect(update_hits)
    update_hits()
    d.result_cid=None
    active=dict(row)
    def right_click(pos):
        hit=context_action(t,app,pos)
        if not hit:return
        target,mode=hit
        if not edit_context_hit(d,app,target,mode):return
        d.result_cid=active['cid']
        if target['ctid']==active['ctid'] and mode=='unmark':
            d.accept()
            return
        fresh=rows(app.conn,'select t.*,c.name codename from code_text_visible t join code_name c on c.cid=t.cid where t.ctid=?',(active['ctid'],))
        if not fresh:
            d.accept()
            return
        active.update(fresh[0])
        scroll=t.verticalScrollBar().value()
        t.reload_marks(app,active,checked_text(app.conn,active)[1])
        t.verticalScrollBar().setValue(scroll)
        update_hits()
        d.setWindowTitle(ui_text('原文上下文 · ')+active['codename']+ui_text('\u3000✓ 已保存'))
    t.setContextMenuPolicy(C.Qt.ContextMenuPolicy.CustomContextMenu)
    t.customContextMenuRequested.connect(lambda pos:safe(d,lambda:right_click(pos)))
    def apply(mode):
        c=t.textCursor()
        cid=choose_action(d,app,active,c.selectionStart(),c.selectionEnd(),normal(c.selectedText()),mode)
        if cid is not None:
            d.result_cid=cid
            d.accept()
    bar=box(layout)
    range_buttons(bar,apply)
    bar.addStretch()
    btn(bar,ui_text('关闭'),d.reject)
    C.QTimer.singleShot(0,t.centerCursor)
    d.exec()
    result=d.result_cid
    d.deleteLater()
    return result

def coded_setup(d):
    d.te.setReadOnly(True)
    d.resize(895,660)
    bar=W.QHBoxLayout()
    d.gridLayout.addLayout(bar,0,0)
    range_buttons(bar,lambda mode:coded_action(d,mode))
    btn(bar,ui_text('查看上下文'),lambda:coded_action(d,'context'),ui_text('在原文中扩大或缩小编码范围'))
    bar.addStretch()
    d.info=label(ui_text('选中同一段正文后操作。点彩色标题可查看原文，右键标题保留原功能。'))
    d.gridLayout.addWidget(d.info,2,0)

def coded_action(d,mode):
    c=d.te.textCursor()
    a,b=c.selectionStart(),c.selectionEnd()
    row=next((r for r in d.text_results if r['body0']<=a and b<=r['body1']),None)
    if not row: raise ValueError(ui_text('请选择一段正文，不能包含标题、Memo 或跨越多个片段。'))
    if mode=='context': target=context(d,d.app,row)
    else:
        offset=row['pos0']-row['body0']
        target=choose_action(d,d.app,row,a+offset,b+offset,normal(c.selectedText()),mode)
    if target is None:return
    pos=d.te.verticalScrollBar().value()
    d.get_coded_segments_all_files()
    d.te.verticalScrollBar().setValue(pos)
    item=d.app.conn.execute('select name from code_name where cid=?',(target,)).fetchone()
    d.info.setText(ui_text('已保存  ·  ')+item[0]+ui_text('   这个窗口仅列出当前查看的编码。'))

def coded_menu(d,pos):
    c=d.te.textCursor()
    if not c.hasSelection():return False
    m=W.QMenu(d)
    for mode,title in [('new',ui_text('新建编码并标记选区')),('existing',ui_text('套用已有编码')),('resize',ui_text('调整原编码范围')),('context',ui_text('查看上下文并重选'))]:
        m.addAction(title,lambda checked=False,k=mode:safe(d,lambda:coded_action(d,k)))
    m.addSeparator()
    m.addAction(ui_text('复制'),d.te.copy)
    m.addAction(ui_text('导出 ODT'),d.export_odt)
    m.exec(d.te.viewport().mapToGlobal(pos))
    return True


from . import review_memos as memos_ui


class Index:
    """Only fully contained segments belong to a case, matching QC's case report."""
    def __init__(self,app):
        db=app.conn
        self.palette=SourceColours(db)
        self.codes={x['cid']:x for x in all_codes(app)}
        self.cats={x['catid']:x for x in rows(db,'select * from code_cat')}
        self.cases={i:(n,m) for i,n,m in db.execute('select caseid,name,memo from cases order by caseid')}
        self.files={i:(n,m) for i,n,m in db.execute('select id,name,memo from source order by id')}
        self.links=defaultdict(list)
        for i,f,a,b in db.execute('select caseid,fid,pos0,pos1 from case_text'):
            if i in self.cases:self.links[f].append((i,a,b))
        self.refs=rows(db,'select t.*,c.name codename,s.name filename from code_text_visible t join code_name c on t.cid=c.cid join source s on s.id=t.fid order by t.fid,t.pos0,t.ctid')
        for r in self.refs:r['cases']=self.cases_for(r)
    def cases_for(self,r):
        return {i for i,a,b in self.links[r['fid']] if a is not None and b is not None and a<=r['pos0'] and r['pos1']<=b}
    def filter(self,scope):
        if not scope:return self.refs
        kind,key=scope
        if multi_scope(scope):
            ids=set(key)
            return [r for r in self.refs if not ids.isdisjoint(self.palette.sources(r,kind[6:]))]
        if kind.startswith('group_'):
            return [r for r in self.refs if key in self.palette.families(r,kind[6:])]
        return [r for r in self.refs if (r['fid']==key if kind=='file' else key in r['cases'])]
    def source(self,r):
        return '、'.join(self.cases[i][0] for i in sorted(r['cases'])) or r['filename']
    def memos(self,db,scope,refs,ancestors):
        out=[]
        group=scope and scope[0].startswith('group_')
        def member(kind,i):
            if multi_scope(scope):return scope[0]=='multi_'+kind and i in scope[1]
            return group and scope[0]=='group_'+kind and self.palette.assigned.get((kind,i))==scope[1]
        def add(kind,where,body,node=None,r=None,key=None,owner=None):
            if body and body.strip():
                out.append(memos_ui.Note(key or node,kind,where,body,node,r,owner))
        for k,code in self.codes.items():
            if not scope or ('code',k) in ancestors:add(ui_text('编码'),code['name'],code['memo'],('code',k))
        for k,cat in self.cats.items():
            if not scope or ('cat',k) in ancestors:add(ui_text('类别'),cat['name'],cat['memo'],('cat',k))
        for r in refs:
            add(ui_text('片段'),r['codename']+' · '+' · '.join(dict.fromkeys([source_title(self,r,scope),r['filename']]))+f" [{r['pos0']}–{r['pos1']}]",r['memo'],('code',r['cid']),r,('excerpt',r['ctid']),r['owner'])
        for i,(n,m) in self.cases.items():
            if not scope or member('case',i) or scope==('case',i) or (scope[0]=='file' and any(j==i for j,_,_ in self.links[scope[1]])):add('Case',n,m,key=('case',i))
        for i,(n,m) in self.files.items():
            if not scope or member('file',i) or scope==('file',i) or (scope[0]=='case' and any(j==scope[1] for j,_,_ in self.links[i])):add(ui_text('文件'),n,m,key=('file',i))
        for r in rows(db,"select anid,owner,fid,pos0,pos1,memo from annotation where coalesce(memo,'')<>''"):
            if not scope or member('file',r['fid']) or any(member('case',i) for i in self.cases_for(r)) or scope==('file',r['fid']) or (scope[0]=='case' and scope[1] in self.cases_for(r)):
                add(ui_text('批注'),self.files.get(r['fid'],('?',))[0]+f" [{r['pos0']}–{r['pos1']}]",r['memo'],key=('annotation',r['anid']),owner=r['owner'])
        if not scope:
            for i,s in db.execute('select rowid,memo from project'):add(ui_text('项目'),ui_text('项目 Memo'),s,key=('project',i))
            for i,n,s,owner in db.execute('select jid,name,jentry,owner from journal'):add(ui_text('日志'),n,s,key=('journal',i),owner=owner)
        return out

def refreshed_range(previous, length):
    """Follow edits to the whole file, but preserve an explicitly loaded slice."""
    start = previous.get('start', 0)
    end = previous.get('end')
    if start == 0 and (end is None or end == previous.get('characters')):
        return 0, length
    start = min(length, max(0, start))
    return start, length if end is None else max(start, min(end, length))


def merge_text_codings(db, old, new, source_name, refs=None):
    """Run within the caller's transaction. Match only the exact coding key."""
    if old == new:
        raise ValueError(ui_text('请选择不同编码。'))
    if refs is None:
        refs = rows(db, 'select * from code_text where cid=?', (old,))
    for ref in refs:
        duplicate = rows(db, 'select * from code_text where cid=? and fid=? and pos0=? and pos1=? and owner=?',
                         (new, ref['fid'], ref['pos0'], ref['pos1'], ref['owner']))
        if not duplicate:
            db.execute('update code_text set cid=? where ctid=?', (new, ref['ctid']))
            continue
        target = duplicate[0]
        if (normal(ref['seltext']) != normal(target['seltext']) or
                (ref['avid'] and target['avid'] and ref['avid'] != target['avid'])):
            raise ValueError(ui_text('重复片段的原文或媒体链接冲突，已取消。'))
        db.execute('update code_text set memo=?, important=?, avid=? where ctid=?',
                   (joinmemo(target['memo'], ref['memo'], source_name),
                    target['important'] or ref['important'], target['avid'] or ref['avid'], target['ctid']))
        memos_ui.A.transfer(db,'excerpt',ref['ctid'],target['ctid'])
        db.execute('delete from code_text where ctid=?', (ref['ctid'],))


def merge(app,index,old,new,local=None):
    if new==old:raise ValueError(ui_text('请选择不同编码。'))
    def apply(db):
        for i in (old,new):
            if rows(db,'select * from code_name where cid=?',(i,))!=[index.codes[i]]:
                raise ValueError(ui_text('编码已变化，请重新打开。'))
        src,dst=index.codes[old],index.codes[new]
        if local is None:
            p=new
            seen=set()
            while p is not None:
                if p==old or p in seen:raise ValueError(ui_text('不能合并到自己的下级编码。'))
                seen.add(p)
                p=index.codes[p]['supercid']
            for table,test in [('gr_cdct_text_item','cid=?'),('gr_cdct_line_item','fromcid=? or tocid=?'),('gr_free_line_item','fromcid=? or tocid=?')]:
                if db.execute('select 1 from '+table+' where '+test,(old,)*test.count('?')).fetchone():
                    raise ValueError(ui_text('已有保存的关系图引用此编码，为保护图中连线，请先处理关系图。'))
            refs=rows(db,'select * from code_text where cid=?',(old,))
        else:
            refs=local
            if not refs:raise ValueError(ui_text('当前范围没有可改标的片段。'))
            for r in refs:
                if r['cid']!=old or r['owner']!=app.settings['codername']:
                    raise ValueError(ui_text('仅支持改标当前编码员的片段。'))
                checked_text(db,r)
        merge_text_codings(db, old, new, src['name'], refs)
        if local is not None:return
        db.execute('update code_name set memo=? where cid=?',(joinmemo(dst['memo'],src['memo'],src['name']),new))
        for table in ('code_image','code_av'):
            db.execute('update '+table+' set cid=? where cid=?',(new,old))
        db.execute('update code_name set supercid=?,catid=null where supercid=?',(new,old))
        transfer(db,old,new)
        db.execute('delete from code_name where cid=?',(old,))
    write(app,['code_name','code_text','code_image','code_av'],apply,backup=True)

def path_parent(index,node):
    k,i=node
    if k=='cat':
        p=index.cats[i]['supercatid']
        if p in index.cats:return ('cat',p)
    else:
        r=index.codes[i]
        if r['supercid'] in index.codes:return ('code',r['supercid'])
        if r['catid'] in index.cats:return ('cat',r['catid'])

def compare(parent,old):
    ix=parent.ix
    s=ix.codes[old]
    d=W.QDialog(parent)
    d.setWindowTitle(ui_text('对照编码与 Memo'))
    d.resize(1080,710)
    lay=W.QVBoxLayout(d)
    lay.addWidget(label(ui_text('左侧为当前编码，右侧从全项目查找。按名称中的相同字词排序，是否同义请结合原文判断。')))
    search=W.QLineEdit()
    search.setPlaceholderText(ui_text('搜索目标编码、Memo 或原文，留空显示全部候选'))
    lay.addWidget(search)
    split=W.QSplitter()
    lay.addWidget(split,1)
    li=W.QListWidget()
    li.setWordWrap(True)
    split.addWidget(li)
    left,right=reader(),reader()
    split.addWidget(left)
    split.addWidget(right)
    split.setSizes([270,390,390])
    by=defaultdict(list)
    for r in ix.refs:by[r['cid']].append(r)
    def show(i,refs):
        c=ix.codes[i]
        return c['name']+ui_text('\n\n编码 Memo\n')+(c['memo'] or '—')+f"{ui_text('\n\n原文 · ')}{len(refs)}{ui_text(' 段\n')}"+'\n\n'.join(
          '〔'+ix.source(r)+' · '+r['filename']+'〕\n'+normal(r['seltext'])+(ui_text('\n片段 Memo  ')+r['memo'] if r['memo'] else '') for r in refs)
    local=[r for r in parent.refs if r['cid']==old]
    left.setPlainText(show(old,local))
    choices=sorted((i for i in ix.codes if i!=old),key=lambda i:-SequenceMatcher(None,s['name'],ix.codes[i]['name']).ratio())
    for i in choices:
        it=W.QListWidgetItem(ix.codes[i]['name']+'  ·  '+str(len(by[i])))
        it.setData(ROLE,i)
        li.addItem(it)
    def select():
        it=li.currentItem()
        right.setPlainText(show(it.data(ROLE),by[it.data(ROLE)]) if it else '')
    def find(q):
        first=None
        for j,i in enumerate(choices):
            item=li.item(j)
            item.setHidden(bool(q) and q.casefold() not in show(i,by[i]).casefold())
            if first is None and not item.isHidden():first=item
        li.setCurrentItem(first)
    li.currentItemChanged.connect(select)
    search.textChanged.connect(find)
    find('')
    def go(scoped):
        if not li.currentItem():raise ValueError(ui_text('请选择目标编码。'))
        k=li.currentItem().data(ROLE)
        scope=parent.scope()
        if scoped and scope[0]=='case' and any(any(i!=scope[1] and a is not None and b is not None and a<r['pos1'] and b>r['pos0'] for i,a,b in ix.links[r['fid']]) for r in local):
            raise ValueError(ui_text('存在与其他 Case 共用的文字，已停止。请先核对 Case 范围。'))
        if scoped:
            msg=f"{ui_text('只改标 ')}{parent.scopebox.currentText()}{ui_text(' 的 ')}{len(local)}{ui_text(' 段文字。保留原编码和编码 Memo。')}"
        else:
            count=sum(parent.app.conn.execute('select count(*) from '+t+' where cid=?',(old,)).fetchone()[0] for t in ['code_text','code_av','code_image'])
            msg=f"{ui_text('全项目共 ')}{count}{ui_text(' 处，涉及所有 Case、所有编码员和媒体。合并后移除左侧编码，保留双方 Memo 和下级编码。')}"
        if not confirm(d,ui_text('确认改标') if scoped else ui_text('确认全项目合并'),s['name']+'  →  '+ix.codes[k]['name']+'\n\n'+msg+ui_text('\n\n操作前自动备份数据库。此操作不能在窗口内撤销。')):return
        merge(parent.app,ix,old,k,local if scoped else None)
        d.accept()
        parent.reload(('code',k))
    actions=box(lay)
    btn(actions,ui_text('取消'),d.reject)
    actions.addStretch()
    if parent.scope() and parent.scope()[0] in ('case','file'):btn(actions,ui_text('仅改标当前范围 →'),lambda:go(True))
    btn(actions,ui_text('全项目合并到右侧 →'),lambda:go(False))
    d.exec()


def table(headers):
    t=W.QTreeWidget()
    t.setHeaderLabels(headers)
    t.setAlternatingRowColors(True)
    t.setUniformRowHeights(True)
    t.setHorizontalScrollMode(W.QAbstractItemView.ScrollMode.ScrollPerPixel)
    t.setSelectionMode(W.QAbstractItemView.SelectionMode.SingleSelection)
    t.setTextElideMode(C.Qt.TextElideMode.ElideRight)
    t.setStyleSheet('QTreeView::item {padding: 5px 1px;} QHeaderView::section {padding:5px;}')
    return t

class Review(W.QDialog):
    def __init__(self,app,parent=None,node=None,tab=0,graph=None,pending=False):
        super().__init__(parent)
        self.app=app
        self.setWindowTitle(ui_text('访谈编码树与 Memo  ·  QualCoder'))
        self.setWindowFlags(self.windowFlags()|C.Qt.WindowType.WindowMaximizeButtonHint)
        self.resize(1320,820)
        root=W.QVBoxLayout(self)
        b=box(root)
        b.addWidget(label(ui_text('查看范围')))
        self.scopebox=W.QComboBox()
        self.scopebox.setMinimumWidth(235)
        self.scopebox.addItem(ui_text('全部 Case 和文件'),None)
        for k,t,idx in [('case','cases','caseid'),('file','source','id')]:
            for i,n in app.conn.execute(f'select {idx},name from {t} order by {idx}'):
                self.scopebox.addItem(('Case  ·  ' if k=='case' else ui_text('文件  ·  '))+n,(k,i))
        colour_groups(self.scopebox,SourceColours(app.conn))
        b.addWidget(self.scopebox)
        self.order=W.QComboBox()
        self.order.addItems([ui_text('按首次出现'),ui_text('按编码次数'),ui_text('按创建顺序'),ui_text('按名称'),ui_text('按色系')])
        b.addWidget(self.order)
        self.search=W.QLineEdit()
        self.search.setPlaceholderText(ui_text('搜索编码、Memo、受访者或原文'))
        self.search.setClearButtonEnabled(True)
        b.addWidget(self.search,1)
        btn(b,ui_text('清除筛选'),self.clear)
        self.tabs=W.QTabWidget()
        root.addWidget(self.tabs,1)
        self.main=W.QWidget()
        self.tabs.addTab(self.main,ui_text('编码树与原文'))
        v=W.QVBoxLayout(self.main)
        self.summary=label('')
        v.addWidget(self.summary)
        split=W.QSplitter()
        v.addWidget(split,1)
        self.tree=table([ui_text('编码 / 类别'),ui_text('段数'),ui_text('Case 或文件'),'Memo'])
        for i,w in enumerate([285,59,132]):self.tree.setColumnWidth(i,w)
        split.addWidget(self.tree)
        right=W.QWidget()
        split.addWidget(right)
        rv=W.QVBoxLayout(right)
        rv.setContentsMargins(6,0,0,0)
        self.title=label('')
        rv.addWidget(self.title)
        self.memo=reader()
        self.memo.setMaximumHeight(130)
        rv.addWidget(self.memo)
        b=box(rv)
        btn(b,ui_text('编辑 Memo'),lambda:self.edit('memo'))
        btn(b,ui_text('重命名'),lambda:self.edit('name'))
        btn(b,ui_text('移动到…'),self.move_node)
        self.compare_btn=btn(b,ui_text('对照与合并…'),lambda:compare(self,self.code_id()))
        self.star_btn=btn(b,ui_text('★ 重要'),self.change_star)
        rv.addWidget(label(ui_text('引用原文与片段 Memo   ·   双击查看完整上下文')))
        self.passages=table([ui_text('来源'),ui_text('原文'),ui_text('片段 Memo')])
        self.passages.setRootIsDecorated(False)
        self.passages.setColumnWidth(0,150)
        self.passages.setColumnWidth(1,278)
        rv.addWidget(self.passages,2)
        self.quote=reader()
        rv.addWidget(self.quote,2)
        b=box(rv)
        btn(b,ui_text('查看上下文 / 重选'),self.open_ref)
        btn(b,'Coded files',self.coded_files,ui_text('在当前范围中查看本编码的所有文本片段'))
        btn(b,ui_text('编辑片段 Memo'),self.edit_ref)
        b.addStretch()
        split.setSizes([650,610])
        self.library=memos_ui.MemoPane(self,graph)
        self.tabs.addTab(self.library,ui_text('Memo 汇总'))
        if pending:
            self.tabs.setTabEnabled(0,False)
        self.tabs.currentChanged.connect(self.switched)
        b=box(root)
        self.hint=label('')
        b.addWidget(self.hint,1)
        btn(b,ui_text('关闭'),self.accept)
        self.tree.currentItemChanged.connect(self.detail)
        self.passages.currentItemChanged.connect(self.preview)
        self.passages.itemDoubleClicked.connect(lambda *_:safe(self,self.open_ref))
        self.reload(node)
        self.scopebox.currentIndexChanged.connect(lambda:self.fill(self.current()))
        self.order.currentIndexChanged.connect(lambda:self.fill(self.current()))
        self.timer=C.QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(lambda:self.library.filter() if self.tabs.currentIndex()==1 else self.fill(self.current()))
        self.search.textChanged.connect(lambda:self.timer.start(160))
        with C.QSignalBlocker(self.tabs):self.tabs.setCurrentIndex(tab)
        self.switched(tab)

    def done(self,result):
        if self.library.flush():
            self.timer.stop()
            super().done(result)

    def switched(self,tab):
        self.order.setVisible(tab==0)
        if tab:
            self.hint.setText(memos_ui.tr('单击 ☆ 标星，双击来源定位。右侧编辑后自动保存。','Click ☆ to star. Double-click a source to locate it. Edits save automatically.')
                              if self.tabs.isTabEnabled(0) else memos_ui.tr('整理图有草稿，保存整理后可转为新编码。','Apply pending changes to enable code creation.'))
        else:
            self.hint.setText(ui_text('颜色仅标识来源，不改原编码颜色。编码名、层级与编码 Memo 在全项目共享。片段改标可限定范围。'))
        if tab==0 and self.isVisible() and hasattr(self,'timer'):
            if not self.library.flush():
                self.tabs.setCurrentIndex(1)
                return
            self.library.changed=False
            self.reload(self.current())

    def clear(self):
        self.search.clear()
        self.library.clear()
        self.scopebox.setCurrentIndex(0)
        self.fill(self.current())
    def scope(self):
        data=self.scopebox.currentData()
        return as_scope(data)
    def current(self):
        it=self.tree.currentItem()
        if it:return tuple(it.data(0,ROLE))
    def code_id(self):
        node=self.current()
        if not node or node[0]!='code':raise ValueError(ui_text('请先选择编码。'))
        return node[1]
    def reload(self,node=None):
        self.ix=Index(self.app)
        self.fill(node)
    def fill(self,node=None):
        if not self.library.flush():return
        if self.library.changed:
            self.ix=Index(self.app)
            self.library.changed=False
        ix=self.ix
        self.stars=stars(self.app.conn)
        self.refs=ix.filter(self.scope())
        shades=ix.palette.by_code(self.refs,self.scope())
        self.groups=defaultdict(list)
        for r in self.refs:self.groups[r['cid']].append(r)
        def include(seq):
            keys=set()
            for k in seq:
                while k and k not in keys:
                    keys.add(k)
                    k=path_parent(ix,k)
            return keys
        pool={('code',i) for i in (self.groups if self.scope() else ix.codes)}
        if not self.scope():pool.update(('cat',i) for i in ix.cats)
        keys=include(pool)
        self.memos=ix.memos(self.app.conn,self.scope(),self.refs,keys)
        self.library.reset(self.memos,ix,keys)
        self.nodes={k:(ix.codes if k[0]=='code' else ix.cats)[k[1]] for k in keys}
        q=self.search.text().strip().casefold()
        if q:
            keys=include([k for k,t in self.nodes.items() if q in (t['name']+' '+(t['memo'] or '')).casefold() or
                (k[0]=='code' and any(q in (r['seltext']+' '+(r['memo'] or '')+' '+ix.source(r)+' '+r['filename']).casefold() for r in self.groups.get(k[1],())))])
        def order(k):
            a=self.nodes[k]
            rr=self.groups.get(k[1],[]) if k[0]=='code' else []
            families={ix.palette.for_ref(r,self.scope()) for r in rr}
            col=next(iter(families)) if len(families)==1 else 'mixed'
            return (k[0],[(rr[0]['fid'],rr[0]['pos0']) if rr else (10**12,0),-len(rr),k[1],a['name'].casefold(),col or '~'][self.order.currentIndex()],k[1])
        self.tree.blockSignals(True)
        self.tree.clear()
        self.items={}
        for k in sorted(keys,key=order):
            t=self.nodes[k]
            rr=self.groups.get(k[1],[]) if k[0]=='code' else []
            labels=list(dict.fromkeys(source_title(ix,r,self.scope()) for r in rr))
            notes=[(r['fid'],r['filename'],r['pos0'],r['memo'],r['owner']) for r in rr if (r.get('memo') or '').strip()]
            mark=k[0]=='code' and k[1] in self.stars
            it=W.QTreeWidgetItem([t['name'],str(len(rr)) if k[0]=='code' else ui_text('类别'),'、'.join(labels),preview(t['memo'],notes)])
            it.setFont(0,font_for(self.tree.font(),it.text(3),mark))
            it.setData(0,ROLE,k)
            it.setToolTip(0,t['name'])
            it.setToolTip(2,'、'.join(labels))
            it.setToolTip(3,tooltip(t['memo'],notes,mark))
            if rr:
                r=rr[0]
                color=shades.get(k[1])
                set_shade(it,0,color)
                set_shade(it,2,color or MIXED)
            if k[0]=='cat':
                f=it.font(0)
                f.setBold(True)
                it.setFont(0,f)
            self.items[k]=it
        for k,it in self.items.items():
            parent=self.items.get(path_parent(ix,k))
            if parent and parent is not it:parent.addChild(it)
            else:self.tree.addTopLevelItem(it)
        self.tree.expandAll()
        self.tree.blockSignals(False)
        item=self.items.get(node) or next((it for k,it in self.items.items() if k[0]=='code' and self.groups.get(k[1])),self.tree.topLevelItem(0))
        self.tree.setCurrentItem(item)
        if item:self.tree.scrollToItem(item)
        else:self.detail()
        self.summary.setText(f"{ui_text('当前范围共 ')}{len(self.refs)}{ui_text(' 个文本片段   ·   树中 ')}{sum((k[0] == 'code' for k in keys))}{ui_text(' 个编码（含上级）   ·   灰色来源表示跨色系或未分配。可在 Coding → Colour scheme 设置。')}")
    def change_star(self):
        cid=self.code_id()
        set_star(self.app,cid,cid not in self.stars)
        self.app.review_revision=getattr(self.app,'review_revision',0)+1
        self.fill(('code',cid))
    def detail(self,*args):
        k=self.current()
        t=self.nodes.get(k)
        self.passages.clear()
        self.quote.clear()
        self.compare_btn.setEnabled(bool(t and k[0]=='code'))
        self.star_btn.setEnabled(self.compare_btn.isEnabled())
        self.star_btn.setText(ui_text('取消重要') if k and k[0]=='code' and k[1] in self.stars else ui_text('★ 重要'))
        self.title.setText((ui_text('编码 Memo  ·  ') if k and k[0]=='code' else ui_text('类别 Memo  ·  '))+t['name'] if t else ui_text('当前范围内没有匹配项'))
        self.memo.setPlainText(t['memo'] or '' if t else '')
        if not k or k[0]!='code':return
        for r in self.groups.get(k[1],[]):
            it=W.QTreeWidgetItem([source_title(self.ix,r,self.scope()),compact(r['seltext']),compact(r['memo'])])
            set_shade(it,0,swatch(self.ix.palette.for_ref(r,self.scope()),r['cid']))
            it.setToolTip(0,r['filename'])
            it.setToolTip(2,r['memo'] or '')
            it.setData(0,ROLE,r)
            self.passages.addTopLevelItem(it)
        self.passages.setCurrentItem(self.passages.topLevelItem(0))
    def ref(self):
        item=self.passages.currentItem()
        if not item:raise ValueError(ui_text('请先选择一个片段。'))
        return item.data(0,ROLE)
    def preview(self,*args):
        if self.passages.currentItem():
            r=self.ref()
            self.quote.setPlainText(f"{r['filename']}   [{r['pos0']}–{r['pos1']}]   {r['owner']}\n\n"+normal(r['seltext'])+ui_text('\n\n片段 Memo\n')+(r['memo'] or '—'))
    def open_ref(self):
        cid=context(self,self.app,self.ref())
        if cid:self.reload(('code',cid))
    def coded_files(self):
        from .code_in_all_files import DialogCodeInAllFiles
        k=self.code_id()
        ids={r['ctid'] for r in self.groups.get(k,[])}
        if not ids:raise ValueError(ui_text('当前查看范围没有此编码的文字。'))
        DialogCodeInAllFiles(self.app,self.ix.codes[k],review_ids=ids)
        self.reload(('code',k))
    def edit_ref(self):
        r=self.ref()
        if r['owner']!=self.app.settings['codername']:raise ValueError(ui_text('请选择自己的编码片段。'))
        m,ok=W.QInputDialog.getMultiLineText(self,ui_text('编辑片段 Memo'),compact(r['seltext']),r['memo'] or '')
        if ok:
            def fn(db):
                if db.execute('update code_text set memo=? where ctid=? and memo is ? and cid=? and owner=?',(m,r['ctid'],r['memo'],r['cid'],r['owner'])).rowcount!=1:raise ValueError(ui_text('片段已改变。'))
            write(self.app,['code_text'],fn)
            self.reload(self.current())
    def update_node(self,changes):
        k,i=self.current()
        t=self.nodes[(k,i)]
        table,key=('code_name','cid') if k=='code' else ('code_cat','catid')
        def fn(db):
            if rows(db,f'select * from {table} where {key}=?',(i,))!=[t]:raise ValueError(ui_text('编码树已变动，请刷新。'))
            db.execute(f'update {table} set '+','.join(col+'=?' for col in changes)+f' where {key}=?',(*changes.values(),i))
        write(self.app,[table],fn)
        self.reload((k,i))
    def edit(self,field):
        t=self.nodes.get(self.current())
        if not t:return
        func=W.QInputDialog.getMultiLineText if field=='memo' else W.QInputDialog.getText
        s,ok=func(self,ui_text('编辑共享 Memo') if field=='memo' else ui_text('重命名（全项目）'),t['name']+ui_text('   ·   所有 Case 共享'),t[field] or '')
        if ok and (s.strip() or field=='memo'):self.update_node({field:s if field=='memo' else s.strip()})
    def move_node(self):
        node=self.current()
        if not node:return
        opts=[('root',ui_text('移到顶层'),'')]
        def possible(k):
            seen=set()
            while k:
                if k==node or k in seen:return False
                seen.add(k)
                k=path_parent(self.ix,k)
            return True
        for typ,items in [('cat',self.ix.cats),('code',self.ix.codes)]:
            if typ=='code' and node[0]=='cat':continue
            opts.extend([(typ+str(i),(ui_text('类别  ·  ') if typ=='cat' else ui_text('编码  ·  '))+t['name'],t['memo']) for i,t in items.items() if possible((typ,i))])
        p=pick(self,ui_text('选择新上级（全项目）'),opts)
        if p is None:return
        cat=int(p[3:]) if p.startswith('cat') else None
        code=int(p[4:]) if p.startswith('code') else None
        self.update_node({'supercatid':cat} if node[0]=='cat' else {'catid':cat,'supercid':code})
    def selected_memo(self):
        if not self.library.flush():raise ValueError(self.library.status.text())
        n=self.library.active
        if not n:raise ValueError(ui_text('请选择 Memo。'))
        return n.kind,n.name,n.text,n.node,n.ref

    def locate(self):
        _,_,_,k,r=self.selected_memo()
        if not k:raise ValueError(ui_text('这类 Memo 没有关联的编码节点。'))
        self.search.clear()
        self.timer.stop()
        self.fill(k)
        self.tabs.setCurrentIndex(0)
        if r:
            for j in range(self.passages.topLevelItemCount()):
                it=self.passages.topLevelItem(j)
                if it.data(0,ROLE)['ctid']==r['ctid']:self.passages.setCurrentItem(it)
    def convert(self):
        _,n,m,k,r=self.selected_memo()
        tip=ui_text('将 Memo 复制为新编码的定义，并给原片段追加新编码。') if r else ui_text('将 Memo 复制为新编码的定义，不自动标记原文。')
        name,ok=W.QInputDialog.getText(self,ui_text('保留原 Memo 并创建编码'),tip+ui_text('\n编码名'),text=compact(m,38))
        if not ok:return
        if r:cid=edit_range(self.app,r,r['pos0'],r['pos1'],r['seltext'],'new',name=name,memo=m)
        else:cid=write(self.app,['code_name'],lambda db:create_code(db,self.app,name,m))
        self.clear()
        self.timer.stop()
        self.reload(('code',cid))
        self.tabs.setCurrentIndex(0)


def launch(window,tab=0,graph=None,memo_key=None,focus_node=None,analyse_key=None,scope_host=None):
    app=window.app
    if not getattr(app,'project_path','') or not getattr(app,'conn',None):
        raise ValueError(ui_text('请先打开一个 QualCoder 项目。'))
    organisers=[o for o in W.QApplication.allWidgets() if getattr(o,'review_graph',False) and o.app is app and o.isVisible()]
    if graph is not None and graph not in organisers:organisers.append(graph)
    pending=any(o.has_unsaved_changes() for o in organisers)
    if pending and not tab:raise ValueError(ui_text('图中有尚未应用的修改，请先按 Apply 保存再整理。'))
    if graph is None and organisers:graph=organisers[0]
    for w in W.QApplication.allWidgets():
        if isinstance(w,FilePad) and w.app is app and not w.flush(True):return
    if any(getattr(w,'edit_mode',False) is True for w in window.findChildren(W.QDialog)):
        raise ValueError(ui_text('请先退出原文编辑模式。'))
    node=None
    for org in organisers:
        for it in org.scene.selectedItems():
            x=getattr(it,'code_or_cat',None)
            if x:node=('code',x['cid']) if x.get('cid') is not None else ('cat',x['catid'])
    rev=getattr(app,'review_revision',0)
    ui=Review(app,window,focus_node or node,tab,graph,pending)
    scope=getattr(graph,'review_scope',None)
    if scope_host is not None:
        scope=code_scope(scope_host)
    def select_scope(target):
        for j in range(ui.scopebox.count()):
            if as_scope(ui.scopebox.itemData(j))==target:
                ui.scopebox.setCurrentIndex(j)
                return
    if multi_scope(scope):
        source=scope_host.review_files if scope_host is not None else graph.review_filter
        ui.scopebox.addItem(source.currentText(),scope)
    if scope:select_scope(scope)
    if memo_key:
        p=ui.library
        # The details pane can include excerpts from other files. Follow their source
        # only if the current case/file selection does not already include the target.
        if memo_key[0]=='excerpt' and (not scope or not any(n.key==memo_key for n in p.results)):
            row=app.conn.execute('SELECT fid FROM code_text_visible WHERE ctid=?',(memo_key[1],)).fetchone()
            if row:select_scope(('file',row[0]))
        if not any(n.key==memo_key for n in p.results):select_scope(None)
        if not p.highlight_memo(memo_key):
            ui.deleteLater()
            raise ValueError(memos_ui.tr('此 Memo 已变更，请刷新后重试。','Memo changed. Refresh and try again.'))
    if analyse_key is not None:
        def start():
            p=ui.library
            k=analyse_key
            if k in p.panel.items:
                p.panel.new(source=p.panel.items[k])
        C.QTimer.singleShot(0,lambda:safe(ui,start))
    ui.exec()
    ui.deleteLater()
    if not pending and rev!=getattr(app,'review_revision',0):
        for view in window.findChildren(W.QWidget):
            if getattr(view,'review_text_tree',False) and view.app is app:style_tree(view)
        for org in organisers:
            if hasattr(org,'_initial_model'):org.review_load(getattr(org,'review_root',None))

def organizer_setup(o):
    o.review_graph=True
    install_scope(o)
    install_stamp(o)
    o.review_draft=OrganiserDraft(o)
    if getattr(o,'review_compact',False):return
    bar=W.QHBoxLayout()
    o.ui.gridLayout.addLayout(bar,3,0)
    if not getattr(o,'review_compact',False):
        btn(bar,ui_text('访谈编码树'),lambda:launch(o.window()))
        memos_ui.add_button(o,bar)
        key=W.QLabel(ui_text('★ 重要编码\n☆ 含重要片段'))
        key.setToolTip(ui_text('右键编码可标记或取消 ★。☆ 只统计当前范围的重要文本片段。两者都有时显示 ★。'))
        bar.addWidget(key)
    memo=reader()
    memo.setMaximumHeight(67)
    memo.setPlaceholderText(ui_text('选中一个或多个节点，查看编码或类别 Memo'))
    bar.addWidget(memo,1)
    def update():
        from PyQt6 import sip
        if sip.isdeleted(memo) or sip.isdeleted(o.scene):return
        parts=[]
        for it in o.scene.selectedItems():
            x=getattr(it,'code_or_cat',None)
            if x:parts.append(graph_text(it))
        memo.setPlainText('\n'.join(parts))
    o.scene.selectionChanged.connect(update)

def main_menu(ui,window):
    def title_changed(title):
        from qualcoder.review_version import TITLE as prefix
        if title.startswith(prefix):return
        project=title.removeprefix('QualCoder').strip()
        import sys
        if sys.platform == 'darwin' and project:
            if title.startswith('QualCoder '):
                window.setWindowTitle(project)
                window.setWindowFilePath(getattr(window.app, 'project_path', ''))
            return
        window.setWindowTitle(prefix+(' · '+project if project else ''))
    window.windowTitleChanged.connect(title_changed)
    title_changed(window.windowTitle())
    from .review_save_as import install as add_save_as
    add_save_as(ui,window)
    notebook_menu(ui,window)
    for i,name in enumerate((ui_text('访谈编码树与对照…'),ui_text('Memo 汇总…'))):
        action=G.QAction(name,window)
        action.triggered.connect(lambda checked=False,n=i:safe(window,lambda:launch(window,n)))
        ui.menuCoding.insertAction(ui.actionCode_organiser,action)
        action.setEnabled(ui.actionCode_organiser.isEnabled())
        ui.actionCode_organiser.changed.connect(lambda a=action:a.setEnabled(ui.actionCode_organiser.isEnabled()))

"""Code-level flags and text memo views for QualCoder Review."""
from collections import defaultdict
from PyQt6 import QtCore as C, QtGui as G, QtWidgets as W
from html import escape

def has_table(db):
    return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='qc_review_star'").fetchone() is not None

def stars(db):
    return {i for i, in db.execute("SELECT cid FROM qc_review_star")} if has_table(db) else set()

def transfer(db,old,new,copy=False):
    if not copy:
        memos_ui.A.transfer(db,'code',old,new)
    # Runs inside the host's merge transaction. Deleted codes never leave stale IDs behind.
    if has_table(db) and old!=new:
        db.execute("INSERT OR IGNORE INTO qc_review_star(cid) SELECT ? FROM qc_review_star WHERE cid=?",(new,old))

def set_star(app,cid,yes):
    db=app.conn
    if db.in_transaction:
        raise ValueError(ui_text('请等当前修改保存后再标记。'))
    with db:
        db.execute('BEGIN IMMEDIATE')
        if not db.execute('SELECT 1 FROM code_name WHERE cid=?',(cid,)).fetchone():
            raise ValueError(ui_text('请先按 Apply 保存这个新编码。'))
        if yes:
            db.execute('CREATE TABLE IF NOT EXISTS qc_review_star(cid INTEGER PRIMARY KEY)')
            db.execute('''CREATE TRIGGER IF NOT EXISTS qc_review_unstar AFTER DELETE ON code_name
                BEGIN DELETE FROM qc_review_star WHERE cid=OLD.cid; END''')
            db.execute('INSERT OR IGNORE INTO qc_review_star(cid) VALUES(?)',(cid,))
        elif has_table(db):
            db.execute('DELETE FROM qc_review_star WHERE cid=?',(cid,))
    app.delete_backup=False

def read_notes(db):
    notes=defaultdict(list)
    for cid,fid,filename,start,body,owner in db.execute("""
        SELECT t.cid,t.fid,s.name,t.pos0,t.memo,t.owner FROM code_text_visible t
        JOIN source s ON s.id=t.fid WHERE t.memo IS NOT NULL AND t.memo<>''
        ORDER BY t.fid,t.pos0,t.ctid"""):
        if body.strip():
            notes[cid].append((fid,filename,start,body,owner))
    return notes

def bits(memo,notes):
    memo=(memo or '').strip()
    res=[ui_text('编码 · ')+memo] if memo else []
    res.extend(f'{file}  [{start}]  {owner}\n{text}' for _,file,start,text,owner in notes)
    return res

def preview(memo,notes):
    n=len(notes)+bool((memo or '').strip())
    if not n:return ''
    body=(memo or '').strip() or notes[0][3]
    return str(n)+' · '+' '.join(body.split())[:96]

def tooltip(memo,notes,star=False):
    head=ui_text('★ 重要编码\n') if star else ''
    s=bits(memo,notes[:4])
    if len(notes)>4:s.append(f"{ui_text('另有 ')}{len(notes) - 4}{ui_text(' 条。点击 Memo 列查看全部。')}")
    plain=head+'\n\n'.join(m[:550]+('…' if len(m)>550 else '') for m in s)
    return '<div>'+escape(plain).replace('\n','<br>')+'</div>' if plain else ''

def font_for(base,italic,bold):
    f=G.QFont(base)
    f.setItalic(bool(italic))
    f.setBold(bool(bold))
    return f

def style_tree(host):
    tree=host.ui.treeWidget
    if tree.columnCount()<4:return
    marks=stars(host.app.conn)
    notes=read_notes(host.app.conn)
    own={r['cid']:r['memo'] or '' for r in host.codes}
    cats={r['catid']:r['memo'] or '' for r in host.categories}
    fileid=(getattr(host,'file_',None) or {}).get('id')
    host.review_notes=notes
    host.review_marks=marks
    host.review_own=own
    host.review_lookup={}
    shades=tree_shades(host)
    header=tree.headerItem()
    header.setToolTip(2,ui_text('全项目 · 编码自身的 Memo 加上可见文本片段的 Memo。点击查看，F3 编辑编码 Memo。'))
    header.setToolTip(3,ui_text('文档模式下为当前文件的编码次数。'))
    iterator=W.QTreeWidgetItemIterator(tree)
    while iterator.value():
        item=iterator.value()
        iterator+=1
        key=item.text(1)
        if key.startswith('cid:'):
            i=int(key[4:])
            memo=own.get(i,'')
            group=notes.get(i,[])
            if fileid is not None and group:
                group.sort(key=lambda x:x[0]!=fileid)
            important=i in marks
            host.review_lookup[i]=item
            # Restore QC's own brushes on file change before applying an overlay.
            default=item.data(0,ROLE+253)
            if default:
                item.setBackground(0,default[0])
                item.setForeground(0,default[1])
                item.setData(0,ROLE+253,None)
            if shades.get(i):
                item.setData(0,ROLE+253,[item.background(0),item.foreground(0)])
                set_shade(item,0,shades[i])
        elif key.startswith('catid:'):
            memo=cats.get(int(key[6:]),'')
            group=[]
            important=False
        else: continue
        item.setFont(0,font_for(tree.font(),memo.strip() or group,important))
        item.setText(2,preview(memo,group))
        item.setToolTip(2,tooltip(memo,group,important) or ui_text('点击添加 Memo'))
    margin=getattr(host,'coding_margin',None)
    if margin:margin.update()
    if hasattr(host,'review_files'):
        visible_tree(host)
        refresh_details(host)

def refresh(host):
    if getattr(host,'review_text_tree',False):
        style_tree(host)

def memo_click(host,item):
    key=item.text(1)
    if not key.startswith('cid:'):
        host.code_tree.add_edit_cat_or_code_memo(item)
        return
    cid=int(key[4:])
    notes=host.review_notes.get(cid,[])
    if not notes:
        host.code_tree.add_edit_cat_or_code_memo(item)
        return
    memo=host.review_own.get(cid,'')
    dlg=W.QDialog(host)
    dlg.setWindowTitle('Memo · '+(item.toolTip(0) or item.text(0)))
    dlg.resize(750,530)
    layout=W.QVBoxLayout(dlg)
    layout.addWidget(W.QLabel(f"{ui_text('编码 Memo  ')}{int(bool(memo.strip()))}{ui_text('      片段 Memo  ')}{len(notes)}{ui_text('      全部文件，当前文件优先')}"))
    text=W.QPlainTextEdit()
    text.setReadOnly(True)
    text.setPlainText('\n\n'.join(bits(memo,notes)))
    layout.addWidget(text)
    bar=W.QHBoxLayout()
    layout.addLayout(bar)
    edit=W.QPushButton(ui_text('编辑编码 Memo  (F3)'))
    edit.clicked.connect(dlg.accept)
    edit.setShortcut(G.QKeySequence('F3'))
    bar.addWidget(edit)
    bar.addStretch()
    close=W.QPushButton(ui_text('关闭'))
    close.clicked.connect(dlg.reject)
    bar.addWidget(close)
    close.setDefault(True)
    if dlg.exec():host.code_tree.add_edit_cat_or_code_memo(item)
    dlg.deleteLater()

def caption(active):
    return ui_text('取消重要编码标记') if active else ui_text('★ 标记为重要编码')

def toggle_tree(host,cid):
    set_star(host.app,cid,cid not in stars(host.app.conn))
    style_tree(host)

def follow(host,code):
    # Never simulate a tree click: QC would apply the selected code to the selection.
    if hasattr(host,'review_nav') and follow_location(host,code):return
    tree=host.ui.treeWidget
    item=host.review_lookup.get(code['cid'])
    if item is None:return
    chain=[]
    p=item
    while p:
        chain.append(p)
        p=p.parent()
    if any(x.isHidden() for x in chain):
        if hasattr(host,'review_files'):clear_tree_scope(host)
        else:host.clear_code_filter()
    for p in reversed(chain[1:]):p.setExpanded(True)
    tree.setCurrentItem(item,0,C.QItemSelectionModel.SelectionFlag.ClearAndSelect)
    tree.scrollToItem(item,W.QAbstractItemView.ScrollHint.PositionAtCenter)
    tree.horizontalScrollBar().setValue(0)
    host.fill_code_label_with_selected_code(navigate=True)

def margin_font(host,base,code):
    i=code.get('cid')
    has_note=bool((getattr(host,'review_own',{}).get(i) or '').strip() or getattr(host,'review_notes',{}).get(i))
    return font_for(base,has_note,i in getattr(host,'review_marks',()))

def graph_index(app):
    app.review_direct=dict(app.conn.execute('select cid,count(*) from code_text_visible group by cid'))
    app.review_graph_sources={}
    app.review_graph_important=dict(app.conn.execute(
        'select cid,count(*) from code_text_visible where important=1 group by cid'))
    graph_palette(app)
    app.review_graph_notes=read_notes(app.conn)
    app.review_graph_stars=stars(app.conn)

def graph_refresh(item):
    graph_index(item.app)
    sc=item.scene()
    if sc:
        if not sc.parent.review_scope:sc.parent.review_scope_notes=item.app.review_graph_notes
        for node in sc.items():
            if getattr(node,'code_or_cat',None):graph_style(node)
        refresh_graph_links(sc)
        review_changed(item)
        sc.selectionChanged.emit()
        sc.update()

def graph_info(item):
    x=item.code_or_cat
    cid=x.get('cid')
    view=getattr(item.scene(),'parent',None)
    notes=getattr(view,'review_scope_notes',getattr(item.app,'review_graph_notes',{})).get(cid,[])
    return (x.get('memo') or '').strip(),notes,cid in getattr(item.app,'review_graph_stars',set())

def graph_style(item):
    memo,notes,mark=graph_info(item)
    n=getattr(item.app,'review_graph_important',{}).get(item.code_or_cat.get('cid'),0)
    symbol='★ ' if mark else ('☆ ' if n else '')
    count=getattr(item.app,'review_direct',{}).get(item.code_or_cat.get('cid'),0)
    changed=getattr(item,'review_symbol','')!=symbol or getattr(item,'review_direct',0)!=count
    item.review_direct=count
    item.review_symbol=symbol
    shade=getattr(item.app,'review_graph_colours',{}).get(item.code_or_cat.get('cid'))
    item.review_fill=shade or item.code_or_cat['color']
    if shade:item.setDefaultTextColor(G.QColor('#132539'))
    category=item.code_or_cat.get('cid') is None
    item.setFont(font_for(item.font(),memo or notes,category or mark))
    item.review_sources=getattr(item.app,'review_graph_sources',{}).get(item.code_or_cat.get('cid'),())
    if changed and hasattr(item,'review_raw_label'):
        item.setPlainText(item.review_raw_label)
    detail='　'.join(f"{name} · {n}{ui_text(' 段')}" for name,shade,n in item.review_sources)
    note=f"{ui_text('<div>☆ 当前范围有 ')}{n}{ui_text(' 处重要文本片段</div>')}" if n else ''
    item.setToolTip(('<b>'+escape(detail)+'</b>' if detail else '')+note+tooltip(memo,notes,mark))
    if category:style_category(item)
    if item.scene():memos_ui.schedule_notes(item.scene().parent)

def graph_text(item):
    memo,notes,mark=graph_info(item)
    content='\n\n'.join(bits(memo,notes)) or ui_text('暂无 Memo')
    return badged(item,item.code_or_cat['name'])+'  ·  '+content

def refresh_graph_links(sc,item=None):
    for link in sc.items():
        if not hasattr(link,'from_widget'):continue
        if item is None or link.from_widget is item or link.to_widget is item:
            link.redraw()
    sc._grow_scene_rect_to_items()

def graph_toggle(item):
    cid=item.code_or_cat['cid']
    set_star(item.app,cid,cid not in stars(item.app.conn))
    item.app.review_graph_stars=stars(item.app.conn)
    graph_style(item)
    sc=item.scene()
    if sc:
        refresh_graph_links(sc,item)
        review_changed(item)
        sc.selectionChanged.emit()
        sc.update()

"""Per-source colour families, kept separate from QualCoder's global code colours."""
from collections import defaultdict
from PyQt6 import QtCore as C, QtWidgets as W, QtGui as G

def translate_colours():
    global FAMILIES, MODE_NAME
    FAMILIES={
        'blue':(ui_text('海蓝'),'#1762c4'), 'orange':(ui_text('橙黄'),'#eb7410'),
        'jade':(ui_text('翡翠'),'#008963'), 'purple':(ui_text('紫罗兰'),'#7b40d4'),
        'red':(ui_text('朱红'),'#d13229'), 'cyan':(ui_text('湖蓝'),'#009fae'),
        'pink':(ui_text('玫瑰'),'#dc3984'), 'olive':(ui_text('草绿'),'#78a414'),
        'gold':(ui_text('金黄'),'#d59b00'), 'indigo':(ui_text('靛蓝'),'#4245bd'),
        'brown':(ui_text('栗棕'),'#96512e'), 'mint':(ui_text('薄荷'),'#15bd84'),
        'berry':(ui_text('梅紫'),'#a61c71'), 'slate':(ui_text('蓝灰'),'#49667d'),
        'coral':(ui_text('珊瑚'),'#fa6353'), 'iris':(ui_text('兰紫'),'#ae4cdb')}
    MODE_NAME={'case':'Case','file':ui_text('文件'),'off':ui_text('原始主题色')}

translate_colours()
MIXED='#e2e7ef'

def swatch(family,cid):
    if family=='mixed':return MIXED
    if family not in FAMILIES:return None
    c=G.QColor(FAMILIES[family][1])
    strength=(.19,.29,.39,.49,.59)[int(cid)%5]
    return G.QColor(*(round(255-(255-v)*strength) for v in c.getRgb()[:3])).name()

def chip(family):
    if family not in FAMILIES:return G.QIcon()
    img=G.QPixmap(76,18)
    img.fill(C.Qt.GlobalColor.transparent)
    painter=G.QPainter(img)
    for i in range(5):
        painter.fillRect(i*15,0,15,18,G.QColor(swatch(family,i)))
    painter.end()
    return G.QIcon(img)

def multi_scope(scope):
    return bool(scope and scope[0] in ('multi_case','multi_file'))

def as_scope(data):
    if multi_scope(data):return (data[0],tuple(data[1]))
    return tuple(data) if data else None

class SourceColours:
    def __init__(self,db):
        self.mode='off'
        self.assigned={}
        self.comparisons={}
        self.links=defaultdict(list)
        if db.execute("select 1 from sqlite_master where type='table' and name='qc_review_colours'").fetchone():
            for kind,key,family in db.execute("select kind,ref,family from qc_review_colours"):
                if kind=='mode' and family in MODE_NAME:self.mode=family
                elif kind in ('case','file') and family in FAMILIES:self.assigned[(kind,key)]=family
        if self.mode=='case':
            for i,f,a,b in db.execute("select caseid,fid,pos0,pos1 from case_text where pos0 is not null and pos1 is not null"):
                self.links[f].append((i,a,b))
    def sources(self,r,mode):
        if mode=='file':return {r['fid']}
        if mode!='case':return set()
        if 'cases' in r:return r['cases']
        return {i for i,a,b in self.links.get(r['fid'],()) if a<=r['pos0'] and r['pos1']<=b}
    def families(self,r,mode):
        return {self.assigned.get((mode,i)) for i in self.sources(r,mode)} or {None}
    def comparison(self,scope):
        if scope not in self.comparisons:
            kind,ids=scope[0][6:],scope[1]
            colors={i:self.assigned.get((kind,i)) for i in ids}
            unused=[f for f in FAMILIES if f not in colors.values()]
            for j,i in enumerate(ids):
                if not colors[i]:colors[i]=unused.pop(0) if unused else list(FAMILIES)[j%len(FAMILIES)]
            self.comparisons[scope]=colors
        return self.comparisons[scope]
    def for_ref(self,r,scope=None):
        if multi_scope(scope):
            colors=self.comparison(scope)
            vals={colors[i] for i in self.sources(r,scope[0][6:]) if i in colors}
            return next(iter(vals)) if len(vals)==1 else 'mixed'
        if scope:
            k,key=scope
            return key if k.startswith('group_') else self.assigned.get(scope)
        vals=self.families(r,self.mode)
        return next(iter(vals)) if len(vals)==1 else 'mixed'
    def by_code(self,refs,scope=None):
        found=defaultdict(set)
        for r in refs:found[r['cid']].add(self.for_ref(r,scope))
        return {cid:swatch(next(iter(v)) if len(v)==1 else 'mixed',cid) for cid,v in found.items()}
    def colour(self,r):
        return swatch(self.for_ref(r),r['cid'])
    def save(self,app,mode,changes):
        if mode not in MODE_NAME:raise ValueError(ui_text('未知配色方式'))
        def apply(db):
            current=SourceColours(db)
            if self.mode!=current.mode or self.assigned!=current.assigned:
                raise ValueError(ui_text('其他窗口已修改配色，请重新打开。'))
            db.execute('CREATE TABLE IF NOT EXISTS qc_review_colours(kind TEXT NOT NULL,ref INTEGER NOT NULL,family TEXT NOT NULL,PRIMARY KEY(kind,ref))')
            for kind,table_name,idcol in [('case','cases','caseid'),('file','source','id')]:
                db.execute(f"""CREATE TRIGGER IF NOT EXISTS qc_review_forget_{kind} AFTER DELETE ON {table_name}
                BEGIN DELETE FROM qc_review_colours WHERE kind='{kind}' AND ref=OLD.{idcol}; END""")
            for (kind,i),family in changes.items():
                sql={'case':'select 1 from cases where caseid=?','file':'select 1 from source where id=?'}[kind]
                if not db.execute(sql,(i,)).fetchone():raise ValueError(ui_text('受访者或文件已删除，请刷新。'))
                if family is None:db.execute('DELETE FROM qc_review_colours WHERE kind=? and ref=?',(kind,i))
                elif family in FAMILIES:db.execute('INSERT OR REPLACE INTO qc_review_colours VALUES(?,?,?)',(kind,i,family))
                else:raise ValueError(ui_text('未知色系'))
            db.execute("INSERT OR REPLACE INTO qc_review_colours VALUES('mode',0,?)",(mode,))
        write(app,['code_name'],apply)
        self.__init__(app.conn)

def colour_groups(box_,palette):
    for kind in ('case','file'):
        used={v for (k,i),v in palette.assigned.items() if k==kind}
        for v in FAMILIES:
            if v in used:box_.addItem(chip(v),MODE_NAME[kind]+ui_text('色系 · ')+FAMILIES[v][0],('group_'+kind,v))
    box_.setIconSize(C.QSize(66,16))

def graph_palette(app):
    p=SourceColours(app.conn)
    app.review_graph_colours={}
    if p.mode!='off':
        refs=rows(app.conn,'select cid,fid,pos0,pos1 from code_text_visible')
        app.review_graph_colours=p.by_code(refs)

def colour_text(host):
    p=SourceColours(host.app.conn)
    host.review_palette=p
    if p.mode!='off':
        for r in host.code_text:
            r['color']=p.colour(r) or r['color']

def colour_item(host,item):
    p=getattr(host,'review_palette',None)
    if p is None:
        p=SourceColours(host.app.conn)
        host.review_palette=p
    if p.mode!='off':
        item['color']=p.colour(item) or item.get('color','#cccccc')

def tree_shades(host):
    p=getattr(host,'review_palette',None)
    if not p or p.mode=='off':return {}
    return p.by_code(getattr(host,'code_text',[]) or [])

def set_shade(it,col,shade):
    if shade:
        it.setBackground(col,G.QColor(shade))
        it.setForeground(col,G.QColor('#132539'))

def source_title(ix,r,scope):
    if multi_scope(scope):
        kind=scope[0][6:]
        src=ix.cases if kind=='case' else ix.files
        return '、'.join(src[i][0] for i in scope[1] if i in ix.palette.sources(r,kind))
    if scope and scope[0]=='case':return ix.cases[scope[1]][0]
    if (scope and scope[0] in ('group_file','file')) or (not scope and ix.palette.mode=='file'):return r['filename']
    if scope and scope[0]=='group_case':
        return '、'.join(ix.cases[i][0] for i in sorted(r['cases']) if ix.palette.assigned.get(('case',i))==scope[1])
    return ix.source(r)

class ColourRow(W.QStyledItemDelegate):
    """Keep the source colour visible while a row is selected."""
    def paint(self,painter,option,index):
        on=option.state & W.QStyle.StateFlag.State_Selected
        if not on:return super().paint(painter,option,index)
        opt=W.QStyleOptionViewItem(option)
        opt.state &= ~(W.QStyle.StateFlag.State_Selected|W.QStyle.StateFlag.State_HasFocus)
        super().paint(painter,opt,index)
        painter.save()
        rect=opt.rect
        pen=G.QColor('#2665ab')
        painter.setPen(pen)
        painter.drawLine(rect.topLeft(),rect.topRight())
        painter.drawLine(rect.bottomLeft(),rect.bottomRight())
        if not index.column():painter.fillRect(rect.left(),rect.top(),4,rect.height(),pen)
        painter.restore()

class ColourPanel(W.QWidget):
    def __init__(self,app,parent=None):
        super().__init__(parent)
        self.app=app
        self.ix=Index(app)
        self.p=self.ix.palette
        self.active=None
        self.members={'file':defaultdict(list),'case':defaultdict(list)}
        for r in self.ix.refs:
            self.members['file'][r['fid']].append(r)
            for i in r['cases']:self.members['case'][i].append(r)
        layout=W.QVBoxLayout(self)
        layout.setContentsMargins(14,10,14,10)
        header=box(layout)
        self.modebox=W.QComboBox()
        self.modebox.addItem(ui_text('按 Case 分配'),'case')
        self.modebox.addItem(ui_text('按访谈文件分配'),'file')
        initial=self.p.mode if self.p.mode!='off' else ('case' if self.members['case'] else 'file')
        self.modebox.setCurrentIndex(0 if initial=='case' else 1)
        header.addWidget(self.modebox)
        self.filter=W.QComboBox()
        self.filter.setIconSize(C.QSize(68,16))
        self.filter.addItem(ui_text('全部色系'),'all')
        self.filter.addItem(ui_text('未分配'),'none')
        for key,(name,_) in FAMILIES.items():self.filter.addItem(chip(key),name,key)
        header.addWidget(self.filter)
        self.search=W.QLineEdit()
        self.search.setPlaceholderText(ui_text('查找受访者或文件'))
        self.search.setClearButtonEnabled(True)
        header.addWidget(self.search,1)
        self.status=label('')
        header.addWidget(self.status)
        btn(header,ui_text('恢复原主题色'),lambda:self.commit('off',{}),ui_text('停用受访者配色，保留已选的色系'))
        self.help=label('')
        layout.addWidget(self.help)
        split=W.QSplitter()
        layout.addWidget(split,1)
        left=W.QWidget()
        v=W.QVBoxLayout(left)
        v.setContentsMargins(0,4,8,0)
        self.sources=table([ui_text('受访者 / 文件'),ui_text('片段'),ui_text('色系')])
        self.sources.setItemDelegate(ColourRow(self.sources))
        self.sources.setRootIsDecorated(False)
        self.sources.setColumnWidth(0,184)
        self.sources.setColumnWidth(1,60)
        self.sources.setIconSize(C.QSize(57,16))
        v.addWidget(self.sources,1)
        btn(v,ui_text('自动为未配色的来源分配色系…'),self.auto)
        split.addWidget(left)
        right=W.QWidget()
        rv=W.QVBoxLayout(right)
        rv.setContentsMargins(6,4,0,0)
        self.title=label('')
        rv.addWidget(self.title)
        self.picker=W.QComboBox()
        self.picker.setIconSize(C.QSize(76,18))
        self.picker.addItem(ui_text('未分配'),None)
        for key,(name,_) in FAMILIES.items():self.picker.addItem(chip(key),name,key)
        bar=box(rv)
        bar.addWidget(self.picker,1)
        self.save_btn=btn(bar,ui_text('保存并启用此配色'),self.save_one)
        self.view_btn=btn(bar,ui_text('查看此人的编码树'),self.open_source)
        self.group_btn=btn(bar,ui_text('查看同色系'),self.open_group)
        grid=W.QGridLayout()
        grid.setSpacing(5)
        rv.addLayout(grid)
        self.swatches={}
        for n,(key,(name,colour)) in enumerate(FAMILIES.items()):
            choice=W.QPushButton(name)
            choice.setCheckable(True)
            choice.setAutoDefault(False)
            choice.setMinimumHeight(31)
            choice.setStyleSheet("QPushButton {color:#132539; background:"+swatch(key,1)+"; border:1px solid "+swatch(key,3)+"; border-radius:4px;} QPushButton:hover {background:"+swatch(key,2)+";} QPushButton:checked {border:2px solid "+colour+"; background:"+swatch(key,3)+";font-weight:bold;}")
            choice.clicked.connect(lambda _,j=n+1:self.choose_chip(j))
            self.swatches[key]=choice
            grid.addWidget(choice,n//8,n%8)
        self.preview_tree=table([ui_text('编码预览'),ui_text('段数'),ui_text('全项目来源数'),ui_text('编码 Memo')])
        self.preview_tree.setItemDelegate(ColourRow(self.preview_tree))
        self.preview_tree.setRootIsDecorated(False)
        for n,w in enumerate((325,65,130)):self.preview_tree.setColumnWidth(n,w)
        rv.addWidget(self.preview_tree,2)
        self.snip=reader()
        self.snip.setPlaceholderText(ui_text('选择编码查看这位受访者的原文与片段 Memo'))
        rv.addWidget(self.snip,1)
        split.addWidget(right)
        split.setSizes([410,865])
        self.modebox.currentIndexChanged.connect(self.mode_changed)
        self.filter.currentIndexChanged.connect(self.populate)
        self.search.textChanged.connect(self.populate)
        self.sources.currentItemChanged.connect(self.selected)
        self.picker.currentIndexChanged.connect(self.paint_preview)
        self.preview_tree.currentItemChanged.connect(self.show_refs)
        self.populate()
    def mode(self):return self.modebox.currentData()
    def mode_changed(self):
        self.filter.setCurrentIndex(0)
        self.search.clear()
        self.populate()
    def populate(self,*args):
        mode=self.mode()
        self.status.setText(ui_text('当前显示 · ')+MODE_NAME[self.p.mode])
        self.help.setText(ui_text('先选左边一位受访者，再选色系预览并保存。色深只区分编码。多人可用同一色系分组。')+
            (ui_text('  Case 需已关联原文；每人一份访谈稿时可直接按文件分配。') if mode=='case' else ui_text('  每份文稿作为一个独立来源。')))
        items=self.ix.cases if mode=='case' else self.ix.files
        self.counts=defaultdict(set)
        for i,rr in self.members[mode].items():
            for r in rr:self.counts[r['cid']].add(i)
        self.sources.blockSignals(True)
        self.sources.clear()
        choose=None
        query=self.search.text().strip().casefold()
        filtered=self.filter.currentData()
        for i,(name,_) in items.items():
            k=(mode,i)
            family=self.p.assigned.get(k)
            if query not in name.casefold() or filtered not in ['all',family or 'none']:continue
            it=W.QTreeWidgetItem([name,str(len(self.members[mode][i])),FAMILIES[family][0] if family else ui_text('未分配')])
            it.setData(0,ROLE,k)
            it.setToolTip(0,name)
            if family:
                it.setIcon(2,chip(family))
                set_shade(it,0,swatch(family,1))
            self.sources.addTopLevelItem(it)
            if k==self.active:choose=it
        self.sources.blockSignals(False)
        first=choose or self.sources.topLevelItem(0)
        if first:self.sources.setCurrentItem(first)
        else:self.selected()
    def selected(self,*args):
        it=self.sources.currentItem()
        self.active=tuple(it.data(0,ROLE)) if it else None
        family=self.p.assigned.get(self.active)
        self.picker.blockSignals(True)
        self.picker.setCurrentIndex(max(0,self.picker.findData(family)) if family else 0)
        self.picker.blockSignals(False)
        self.title.setText(it.text(0) if it else ui_text('没有符合条件的来源。未建立 Case 时请切换到按访谈文件分配。'))
        for b in [self.picker,self.save_btn,self.view_btn,*self.swatches.values()]:b.setEnabled(bool(it))
        self.group_btn.setEnabled(bool(family))
        self.refs=defaultdict(list)
        self.preview_tree.clear()
        self.snip.clear()
        if not it:
            for choice in self.swatches.values():choice.setChecked(False)
            return
        for r in self.members[self.mode()][self.active[1]]:self.refs[r['cid']].append(r)
        for cid,rr in self.refs.items():
            c=self.ix.codes[cid]
            row=W.QTreeWidgetItem([c['name'],str(len(rr)),str(len(self.counts[cid])),compact(c['memo'])])
            row.setData(0,ROLE,cid)
            row.setToolTip(0,c['name'])
            row.setToolTip(3,c['memo'] or '')
            self.preview_tree.addTopLevelItem(row)
        self.paint_preview()
        self.preview_tree.setCurrentItem(self.preview_tree.topLevelItem(0))
        if not self.refs:self.snip.setPlainText(ui_text('该来源尚无已关联的文本编码。文件有编码但 Case 为空时，请按文件查看。'))
    def choose_chip(self,i):
        self.picker.setCurrentIndex(i)
        self.paint_preview()
    def paint_preview(self,*args):
        family=self.picker.currentData()
        for k,b in self.swatches.items():b.setChecked(k==family)
        self.group_btn.setEnabled(bool(family) and family==self.p.assigned.get(self.active))
        for i in range(self.preview_tree.topLevelItemCount()):
            it=self.preview_tree.topLevelItem(i)
            shade=swatch(family,it.data(0,ROLE))
            if shade:set_shade(it,0,shade)
            else:
                it.setBackground(0,G.QBrush())
                it.setForeground(0,G.QBrush())
    def show_refs(self,*args):
        it=self.preview_tree.currentItem()
        if it:
            self.snip.setPlainText('\n\n'.join(r['filename']+f"  [{r['pos0']}–{r['pos1']}]\n"+normal(r['seltext'])+
                (ui_text('\n片段 Memo · ')+r['memo'] if r['memo'] else '') for r in self.refs[it.data(0,ROLE)]))
    def commit(self,mode,changes):
        self.p.save(self.app,mode,changes)
        self.filter.blockSignals(True)
        self.filter.setCurrentIndex(0)
        self.filter.blockSignals(False)
        self.populate()
    def save_one(self):
        if self.active:self.commit(self.mode(),{self.active:self.picker.currentData()})
    def auto(self):
        mode=self.mode()
        pending=[tuple(self.sources.topLevelItem(i).data(0,ROLE)) for i in range(self.sources.topLevelItemCount())]
        pending=[k for k in pending if k not in self.p.assigned]
        if not pending:raise ValueError(ui_text('当前列表中没有未配色的来源。'))
        used={v for (k,i),v in self.p.assigned.items() if k==mode}
        seq=[v for v in FAMILIES if v not in used]+[v for v in FAMILIES if v in used]
        if confirm(self,ui_text('自动配色'),f"{ui_text('为当前列表中的 ')}{len(pending)}{ui_text(' 个未配色来源分配色系，并启用按')}{MODE_NAME[mode]}{ui_text('显示。已分配的颜色会保留。超过 16 个来源时可能重复。')}"):
            self.commit(mode,{k:seq[i%len(seq)] for i,k in enumerate(pending)})
    def open_source(self):
        if self.active:self.open_review(self.active)
    def open_group(self):
        key=self.p.assigned.get(self.active)
        if key:self.open_review(('group_'+self.mode(),key))
    def open_review(self,scope):
        dlg=Review(self.app,self)
        for i in range(dlg.scopebox.count()):
            if tuple(dlg.scopebox.itemData(i) or ())==scope:
                dlg.scopebox.setCurrentIndex(i)
                break
        else:raise ValueError(ui_text('来源已发生变化，请重新进入。'))
        rev=getattr(self.app,'review_revision',0)
        dlg.exec()
        dlg.deleteLater()
        if rev!=getattr(self.app,'review_revision',0):
            self.ix=Index(self.app)
            self.p=self.ix.palette
            self.members={'file':defaultdict(list),'case':defaultdict(list)}
            for r in self.ix.refs:
                self.members['file'][r['fid']].append(r)
                for i in r['cases']:self.members['case'][i].append(r)
            self.populate()
            host=self.parent_scheme
            host.get_codes_and_categories()
            host.fill_tree()

def setup_colours(host):
    ui=host.ui
    native=W.QWidget()
    v=W.QVBoxLayout(native)
    v.setContentsMargins(0,0,0,0)
    for w in [ui.groupBox_2,ui.groupBox]:
        ui.gridLayout.removeWidget(w)
        v.addWidget(w)
    ui.label.setText(ui_text('原版主题色 · 右侧多选颜色，左侧选择编码，再点 Apply。颜色会循环分配并影响所有受访者。'))
    v.addWidget(label(ui_text('Change perspective 模拟不同色觉。查看全项目主题色前，可在受访者配色页点击“恢复原主题色”。')))
    tabs=W.QTabWidget()
    host.review_panel=ColourPanel(host.app,tabs)
    host.review_panel.parent_scheme=host
    tabs.addTab(host.review_panel,ui_text('受访者配色'))
    tabs.addTab(native,ui_text('原版 · 按编码配色'))
    ui.gridLayout.addWidget(tabs,0,0,4,1)

"""Source filtering on the editable Code organiser canvas."""
from collections import defaultdict
from PyQt6 import QtWidgets as W, QtCore as C
import re

def short_source(kind,name):
    if kind=='file':
        name=re.sub(r'(?i)[ _-]*transcript$', '', Path(name).stem) or name
    return compact(name,16)

def source_labels(ix,scope):
    kind=scope[0][6:]
    data=ix.cases if kind=='case' else ix.files
    labels={i:short_source(kind,data[i][0]) if i in data else f"{ui_text('已删除 #')}{i}" for i in scope[1]}
    dupes={v for v in labels.values() if list(labels.values()).count(v)>1}
    return {i:(f'{v} #{i}' if v in dupes else v) for i,v in labels.items()}

class SourcePicker(W.QDialog):
    def __init__(self,o):
        super().__init__(o)
        self.setWindowTitle(ui_text('多选对比 · Code organiser'))
        self.resize(570,525)
        self.ix=Index(o.app)
        self.chosen={'case':set(),'file':set()}
        scope=o.review_scope
        kind='case' if any(r['cases'] for r in self.ix.refs) else 'file'
        if scope:
            kind=scope[0].split('_')[-1]
            if multi_scope(scope):self.chosen[kind].update(scope[1])
            elif scope[0].startswith('group_'):
                self.chosen[kind].update(i for (k,i),f in self.ix.palette.assigned.items() if k==kind and f==scope[1])
            else:self.chosen[kind].add(scope[1])
        lay=W.QVBoxLayout(self)
        lay.addWidget(label(ui_text('勾选要放在同一张图里的受访者。每人一份逐字稿时，也可以按文件对比。')))
        row=box(lay)
        self.mode=W.QComboBox()
        self.mode.addItem(ui_text('按 Case'),'case')
        self.mode.addItem(ui_text('按访谈文件'),'file')
        self.mode.setCurrentIndex(0 if kind=='case' else 1)
        row.addWidget(self.mode)
        self.search=W.QLineEdit()
        self.search.setPlaceholderText(ui_text('搜索名称或色系，保留已勾选项'))
        self.search.setClearButtonEnabled(True)
        row.addWidget(self.search,1)
        self.items=W.QListWidget()
        self.items.setIconSize(C.QSize(67,18))
        self.items.setSpacing(2)
        self.items.setAlternatingRowColors(True)
        lay.addWidget(self.items,1)
        row=box(lay)
        btn(row,ui_text('勾选搜索结果'),lambda:self.select_rows(True))
        btn(row,ui_text('清空勾选'),lambda:self.select_rows(False))
        row.addStretch()
        self.status=label('')
        lay.addWidget(self.status)
        lay.addWidget(label(ui_text('未指定色系的来源会临时配色。共用编码只显示一次，用分色和名称标出来源。')))
        row=box(lay)
        row.addStretch()
        btn(row,ui_text('取消'),self.reject)
        self.ok=btn(row,ui_text('在图中对比'),self.accept)
        self.mode.currentIndexChanged.connect(self.populate)
        self.search.textChanged.connect(self.narrow)
        self.items.itemChanged.connect(self.update_count)
        self.populate()
    def populate(self):
        k=self.mode.currentData()
        src=self.ix.cases if k=='case' else self.ix.files
        counts=defaultdict(set)
        for r in self.ix.refs:
            for i in self.ix.palette.sources(r,k):counts[i].add(r['cid'])
        with C.QSignalBlocker(self.items):
            self.items.clear()
            for i in sorted(src,key=lambda i:[(0,int(t)) if t.isdigit() else (1,t.casefold()) for t in re.split(r'([0-9]+)',src[i][0])]):
                family=self.ix.palette.assigned.get((k,i))
                col=FAMILIES[family][0] if family else ui_text('临时配色')
                it=W.QListWidgetItem(chip(family),f" {src[i][0]}    ·    {col}    ·    {len(counts[i])}{ui_text(' 个编码')}")
                it.setData(ROLE,i)
                it.setData(ROLE+1,(src[i][0]+' '+col).casefold())
                it.setCheckState(C.Qt.CheckState.Checked if i in self.chosen[k] else C.Qt.CheckState.Unchecked)
                self.items.addItem(it)
        self.search.clear()
        self.update_count()
    def narrow(self,s):
        for j in range(self.items.count()):
            it=self.items.item(j)
            it.setHidden(s.strip().casefold() not in it.data(ROLE+1))
    def select_rows(self,yes):
        with C.QSignalBlocker(self.items):
            for j in range(self.items.count()):
                it=self.items.item(j)
                if not yes or not it.isHidden():it.setCheckState(C.Qt.CheckState.Checked if yes else C.Qt.CheckState.Unchecked)
        self.update_count()
    def update_count(self):
        k=self.mode.currentData()
        ids=tuple(it.data(ROLE) for it in (self.items.item(j) for j in range(self.items.count())) if it.checkState()==C.Qt.CheckState.Checked)
        self.chosen[k]=set(ids)
        self.result_scope=('multi_'+k,ids)
        names=source_labels(self.ix,self.result_scope)
        self.status.setText(f"{ui_text('已选 ')}{len(ids)}{ui_text(' 项   ')}"+compact('、'.join(names.values()),72))
        self.ok.setEnabled(bool(ids))

def choose_comparison(o):
    picker=SourcePicker(o)
    try:
        if not picker.exec():return
        scope=picker.result_scope
        labels=source_labels(picker.ix,scope)
    finally:picker.deleteLater()
    if scope==o.review_scope:return
    combo=o.review_filter
    old=o.review_scope_index
    title=MODE_NAME[scope[0][6:]]+ui_text(' 对比 · ')+compact(' + '.join(labels.values()),35)
    with C.QSignalBlocker(combo):
        combo.addItem(title,scope)
        j=combo.count()-1
        combo.setItemData(j,'、'.join(labels.values()),C.Qt.ItemDataRole.ToolTipRole)
    switch_canvas(o,j)
    with C.QSignalBlocker(combo):
        if o.review_scope_index==old:combo.removeItem(j)
        else:
            for i in range(j-1,-1,-1):
                if multi_scope(combo.itemData(i)):combo.removeItem(i)
            o.review_scope_index=combo.currentIndex()

def compare_sources(o,ix,refs):
    scope=o.review_scope
    kind,ids=scope[0][6:],scope[1]
    labels=source_labels(ix,scope)
    colors=ix.palette.comparison(scope)
    counts=defaultdict(lambda:defaultdict(int))
    for r in refs:
        for i in ix.palette.sources(r,kind):
            if i in colors:counts[r['cid']][i]+=1
    legend=[]
    for i in ids:
        col,hexcolor=FAMILIES[colors[i]]
        temp='' if (kind,i) in ix.palette.assigned else ui_text('（临时）')
        legend.append(f'<span style="color:{hexcolor}">■</span> <b>{escape(labels[i])}</b> {col}{temp}')
    hint=ui_text('灰色分类在本文中没有编码，可将编码移入') if single_file(scope) else ui_text('分色表示共用，按 Ctrl 选两个编码可合并')
    o.review_legend.setText('　 '.join(legend[:8])+(ui_text('\u3000等 ')+str(len(ids))+ui_text(' 项') if len(ids)>8 else '')+'　 ·　'+hint)
    o.review_legend.setToolTip('<br>'.join(legend))
    o.review_legend.show()
    for cid,people in counts.items():
        entries=[(labels[i],swatch(colors[i],cid),people[i]) for i in ids if i in people]
        o.app.review_graph_sources[cid]=entries
        o.app.review_graph_colours[cid]=entries[0][1]

def prefix_sources(entries):
    if not entries:return ''
    return '〔'+' · '.join(n for n,_,_ in entries[:4])+(f"{ui_text(' 等')}{len(entries)}{ui_text('项')}" if len(entries)>4 else '')+'〕 '

def badged(item,text):
    suffix=getattr(item,'review_category_label','')
    if suffix and text:
        name=item.code_or_cat['name']
        if text.startswith(name):return name+suffix+text[len(name):]
        return text+suffix
    cid=item.code_or_cat.get('cid')
    graph=getattr(item.scene(),'parent',None)
    if cid is not None and text and getattr(graph,'show_code_counts',True):
        counts=graph.review_counts if getattr(graph,'review_scope',None) else getattr(graph,'review_project_counts',{})
        count=counts.get(cid,getattr(item,'review_direct',0)) if graph is None else counts.get(cid,0)
        first,sep,rest=text.partition('\n')
        text=first+memos_ui.tr(f' [{count} 段]',f' [{count}]')+sep+rest
    return getattr(item,'review_symbol','')+prefix_sources(getattr(item,'review_sources',()))+text

def single_file(scope):
    return bool(scope and (scope[0]=='file' or (scope[0]=='multi_file' and len(scope[1])==1)))

def category_totals(o,items):
    # Overlay pending links on the complete project, including hidden code descendants.
    ix=o.review_ix
    codes=dict(ix.codes) if ix else {}
    cats=dict(ix.cats) if ix else {}
    redirects={}
    for x in items:
        if x['cid'] is None:
            cats[x['catid']]=x
            if x.get('merged_into_catid') is not None:redirects[x['catid']]=x['merged_into_catid']
        elif x['name'] and not x.get('delete'):codes[x['cid']]=x
        elif x.get('delete') or not x.get('name'):
            codes.pop(x.get('original_cid'), None)
    totals=defaultdict(lambda:[0,0,0,0])
    for cid,code in codes.items():
        seen=set()
        while code and code.get('catid') is None and code.get('supercid') is not None:
            parent=code['supercid']
            if parent in seen:break
            seen.add(parent)
            code=codes.get(parent)
        cat=code.get('catid') if code else None
        seen.clear()
        n=o.review_counts.get(cid,0)
        while cat in cats and cat not in seen:
            seen.add(cat)
            if cat in redirects:
                cat=redirects[cat]
                continue
            stats=totals[cat]
            stats[0]+=int(n>0)
            stats[1]+=1
            stats[2]+=n
            stats[3]+=o.review_project_counts.get(cid,0)
            cat=cats[cat].get('supercatid')
    return totals

def style_category(item):
    stats=getattr(item,'review_category_stats',None)
    if stats is None:return
    used, total, refs, project_refs, scoped, file_only, show_counts = stats
    count = f'{refs}/{project_refs}' if scoped else str(project_refs)
    item.review_category_label = f' 〔{count}〕' if show_counts else ''
    detail = memos_ui.tr(f'全项目含下级共 {total} 个编码，{project_refs} 处文本引用。',
                         f'Project including descendants: {total} codes, {project_refs} text references.')
    if scoped:
        detail = memos_ui.tr(f'当前范围使用 {used} 个编码，{refs} 处文本引用。 ',
                             f'In scope: {used} codes, {refs} text references. ') + detail
    muted=file_only and not used
    item.review_fill='#e4e6e9' if muted else '#ffffff'
    item.setDefaultTextColor(G.QColor('#606976' if muted else '#152233'))
    item.setToolTip('<div>'+escape(detail)+'</div>'+item.toolTip())

def refresh_categories(scene,items):
    o=scene.parent
    if not getattr(o,'review_graph',False):return
    totals=category_totals(o,items)
    nodes=[t for t in scene.items() if getattr(t,'code_or_cat',None) and t.code_or_cat.get('name')]
    for t in nodes:
        x=t.code_or_cat
        if x['cid'] is not None:continue
        stats=(*totals[x['catid']],bool(o.review_scope),single_file(o.review_scope),o.show_frequencies)
        if stats==getattr(t,'review_category_stats',None):continue
        t.review_category_stats=stats
        graph_style(t)
        t.set_text()
    if o.review_initial_spacing:
        # Leave room for the count before drawing the first set of links. Keep manual positions thereafter.
        o.review_initial_spacing=False
        columns=defaultdict(list)
        for t in nodes:columns[t.x()].append(t)
        left=0
        for x,group in sorted(columns.items()):
            pos=max(x,left)
            for t in group:
                t.setX(pos)
                t.code_or_cat['x']=pos
            left=pos+max((t.boundingRect().width()+42 for t in group if t.code_or_cat['cid'] is None),default=120)

def canvas_brush(item):
    parts=getattr(item,'review_sources',())
    if len(parts)<2:return G.QBrush(G.QColor(item.review_fill))
    rect=item.boundingRect()
    grad=G.QLinearGradient(rect.topLeft(),rect.topRight())
    for j,(_,shade,_) in enumerate(parts):
        grad.setColorAt(j/len(parts),G.QColor(shade))
        grad.setColorAt((j+0.99999)/len(parts),G.QColor(shade))
    return G.QBrush(grad)

def install_scope(o):
    o.review_initial_spacing=False
    o.review_scope=None
    o.review_counts={}
    o.review_project_counts={}
    o.review_scope_index=0
    o.review_ctids={}
    o.review_ix=None
    # Retain the original graphics view and its handlers.
    layout=o.ui.gridLayout
    layout.removeWidget(o.ui.graphicsView)
    layout.addWidget(o.ui.graphicsView,2,0)
    strip=W.QHBoxLayout()
    panel=W.QVBoxLayout()
    if getattr(o,'review_compact',False):
        hidden=W.QWidget(o)
        hidden.setLayout(panel)
        hidden.hide()
    else:layout.addLayout(panel,1,0)
    panel.addLayout(strip)
    o.review_legend=label('')
    o.review_legend.setTextFormat(C.Qt.TextFormat.RichText)
    panel.addWidget(o.review_legend)
    o.review_legend.hide()
    strip.addWidget(label(ui_text('筛选整图')))
    menu=W.QComboBox()
    o.review_filter=menu
    menu.setMinimumWidth(235)
    menu.setMaximumWidth(480)
    menu.setMaxVisibleItems(20)
    menu.addItem(ui_text('全部受访者'),None)
    db=o.app.conn
    p=SourceColours(db)
    for kind,table_name,idcol in [('case','cases','caseid'),('file','source','id')]:
        for num,name in db.execute(f'select {idcol},name from {table_name} order by name collate nocase'):
            menu.addItem(chip(p.assigned.get((kind,num))),MODE_NAME[kind]+' · '+name,(kind,num))
    colour_groups(menu,p)
    strip.addWidget(menu)
    o.review_compare_btn=btn(strip,ui_text('多选对比…'),lambda:choose_comparison(o))
    btn(strip,ui_text('显示全部'),lambda:switch_canvas(o,0,True))
    setup_view(o,panel)
    o.review_info=label(ui_text('直接选择 Case、文件或色系即可加载，不需要先选分支。'))
    strip.addWidget(o.review_info,1)
    o.review_merge_btn=btn(strip,ui_text('合并选中编码…'),lambda:canvas_selection(o),ui_text('选一个编码后搜索目标，或按 Ctrl 选择两个编码。'))
    o.review_merge_btn.hide()
    menu.currentIndexChanged.connect(lambda i:safe(o,lambda:switch_canvas(o,i)))

def switch_canvas(o,i,reset=False):
    if i<0:return
    combo=o.review_filter
    with C.QSignalBlocker(combo):combo.setCurrentIndex(o.review_scope_index)
    if o.has_unsaved_changes():
        if not confirm(o,ui_text('有尚未应用的修改'),ui_text('切换筛选将放弃图上尚未应用的修改。\n\n点取消返回原图，可先按 Apply 保存。\n点确定放弃未保存的修改并继续。')):return
        o.review_draft.forget()
    with C.QSignalBlocker(combo):combo.setCurrentIndex(i)
    if reset:
        o.review_categories_only.setChecked(False)
        reset_order(o)
        with C.QSignalBlocker(o.review_star_only):o.review_star_only.setChecked(False)
        with C.QSignalBlocker(o.review_memo_only):o.review_memo_only.setCurrentIndex(0)
        o.review_pins.clear()
    o.review_scope_index=i
    o.review_scope=as_scope(combo.itemData(i))
    o.review_load(None)

def scope_index(o):
    ix=Index(o.app)
    o.review_project_counts = dict(o.app.conn.execute('SELECT cid,count(*) FROM code_text_visible GROUP BY cid'))
    scope=o.review_scope
    refs=ix.filter(scope)
    ids=defaultdict(set)
    important=defaultdict(int)
    notes=defaultdict(list)
    for r in refs:
        ids[r['cid']].add(r['ctid'])
        if r.get('important')==1:important[r['cid']]+=1
        if (r['memo'] or '').strip():
            file=r['filename']
            if scope[0]=='multi_case':file=source_title(ix,r,scope)+' · '+file
            notes[r['cid']].append((r['fid'],file,r['pos0'],r['memo'],r['owner']))
    o.review_ix=ix
    o.review_ctids=ids
    o.review_counts={cid:len(s) for cid,s in ids.items()}
    o.app.review_direct=o.review_counts
    o.app.review_graph_important=important
    o.review_scope_notes=notes
    o.app.review_graph_notes=notes
    o.app.review_graph_stars=stars(o.app.conn)
    o.app.review_graph_colours=ix.palette.by_code(refs,scope)
    o.app.review_graph_sources={}
    if multi_scope(scope):compare_sources(o,ix,refs)
    if single_file(scope):
        o.review_info.setText(f"{len(ids)}{ui_text(' 个编码 · ')}{len(refs)}{ui_text(' 次引用\u3000分类〔本文引用数/项目引用数〕含下级，灰色表示本文未用。层级修改全项目生效。')}")
    else:
        o.review_info.setText((f"{len(ids)}{ui_text(' 个编码 · ')}{len(refs)}{ui_text(' 次引用\u3000分类〔所选引用数/项目引用数〕含下级。名称、Memo、层级为项目共享。')}"
            if refs else ui_text('没有匹配的文本片段。若尚未关联 Case，请直接选择访谈文件。')))
    return ix

def filter_canvas(o,items):
    scope=o.review_scope
    if not scope:
        o.review_project_counts = dict(o.app.conn.execute('SELECT cid,count(*) FROM code_text_visible GROUP BY cid'))
    o.review_extra=set()
    o.review_initial_spacing=True
    o.review_legend.hide()
    o.ui.pushButton_selectbranch.setEnabled(not scope)
    o.ui.pushButton_import_codebook.setEnabled(not scope)
    o.review_merge_btn.setVisible(bool(scope))
    if not scope:
        o.review_ix=Index(o.app) if getattr(o,'review_compact',False) else None
        o.review_ctids={}
        o.review_counts={}
        o.review_info.setText(ui_text('当前为原版分支视图。') if o.review_root else ui_text('全部受访者 · 可以选择 Case、文件或色系。'))
        return
    ix=scope_index(o)
    keep={('cat',i) for i in ix.cats} if single_file(scope) else set()
    for node in [('code',cid) for cid in o.review_ctids]+list(o.review_pins):
        while node and node not in keep:
            keep.add(node)
            node=path_parent(ix,node)
    # Keep project-wide uncoded entries available for an exact-zero search
    # without reloading or dropping a diagram draft.
    normal_nodes=keep.copy()
    for cid in ix.codes.keys()-o.review_project_counts.keys():
        node=('code',cid)
        while node and node not in keep:
            keep.add(node)
            node=path_parent(ix,node)
    o.review_extra=keep-normal_nodes
    items[:]=[x for x in items if (('code',x['cid']) if x['cid'] is not None else ('cat',x['catid'])) in keep]
    if multi_scope(scope):
        for x in items:
            if x['cid'] is not None and x['cid'] not in o.review_ctids:
                o.app.review_graph_colours[x['cid']]='#edf0f3'

def graph_item_scope(item):
    return getattr(getattr(item.scene(),'parent',None),'review_scope',None)

def selection_ids(o):
    return [t.code_or_cat['cid'] for t in o.scene.selectedItems() if getattr(t,'code_or_cat',None) and t.code_or_cat.get('cid') is not None]

class PairReview(W.QDialog):
    def __init__(self,o,ids):
        super().__init__(o)
        self.setWindowTitle(ui_text('对比两条编码 · 选择保留哪一条'))
        self.resize(1000,580)
        self.ids=sorted(ids,key=lambda i:(prefix_sources(o.app.review_graph_sources.get(i)),i))
        self.ix=o.review_ix
        scope=o.review_scope
        self.refs=defaultdict(list)
        for r in self.ix.filter(scope):
            if r['cid'] in ids:self.refs[r['cid']].append(r)
        lay=W.QVBoxLayout(self)
        lay.addWidget(label(o.review_filter.currentText()+ui_text('\u3000·\u3000下方只列出所选范围的原文。请选择要保留的编码。')))
        split=W.QSplitter()
        lay.addWidget(split,1)
        self.choices=W.QButtonGroup(self)
        for j,i in enumerate(self.ids):
            column=W.QWidget()
            col=W.QVBoxLayout(column)
            entries=o.app.review_graph_sources.get(i,[])
            c=self.ix.codes[i]
            title=label(prefix_sources(entries)+c['name'])
            title.setStyleSheet('background:'+ (entries[0][1] if len(entries)==1 else MIXED)+';color:#132539;padding:8px;font-weight:bold;')
            col.addWidget(title)
            text=reader()
            parts=[ui_text('编码 Memo\n')+(c['memo'] or '—'),f"{ui_text('原文 · ')}{len(self.refs[i])}{ui_text(' 段')}"]
            for r in self.refs[i]:
                origin=source_title(self.ix,r,scope)
                if scope[0]=='multi_case':origin+=' · '+r['filename']
                parts.append('〔'+origin+'〕\n'+normal(r['seltext'])+(ui_text('\n片段 Memo · ')+r['memo'] if r['memo'] else ''))
            text.setPlainText('\n\n'.join(parts))
            col.addWidget(text,1)
            choice=W.QRadioButton(ui_text('保留这条编码'))
            self.choices.addButton(choice,j)
            col.addWidget(choice)
            split.addWidget(column)
        split.setSizes([480,480])
        self.direction=label(ui_text('选好保留项后，下一步会再次确认合并方向和范围。'))
        lay.addWidget(self.direction)
        bar=box(lay)
        self.mode=W.QComboBox()
        self.mode.addItems([ui_text('仅合并当前范围的片段'),ui_text('全项目合并编码（移除源编码）')])
        bar.addWidget(self.mode)
        bar.addStretch()
        btn(bar,ui_text('取消'),self.reject)
        self.next_btn=btn(bar,ui_text('下一步，确认合并…'),self.accept)
        self.next_btn.setEnabled(False)
        self.choices.idClicked.connect(self.refresh)
        self.mode.currentIndexChanged.connect(self.refresh)
        self.owner=o.app.settings['codername']
    def refresh(self):
        j=self.choices.checkedId()
        if j<0:return
        self.target=self.ids[j]
        self.start=self.ids[1-j]
        self.local=self.mode.currentIndex()==0
        ok=not self.local or any(r['owner']==self.owner for r in self.refs[self.start])
        self.next_btn.setEnabled(ok)
        self.direction.setText((ui_text('将「')+self.ix.codes[self.start]['name']+ui_text('」合入「')+self.ix.codes[self.target]['name']+'」') if ok else ui_text('待移出的编码在当前范围没有你标记的片段。'))

def canvas_selection(o):
    ids=selection_ids(o)
    if not 1<=len(ids)<=2:raise ValueError(ui_text('请先选中一个编码，或按住 Ctrl 选中两个要合并的编码。'))
    start=ids[0]
    target=None
    if len(ids)==2 and multi_scope(o.review_scope):
        if o.has_unsaved_changes():raise ValueError(ui_text('请先保存整理图中的修改，再执行合并。'))
        dialog=PairReview(o,ids)
        try:
            if dialog.exec():canvas_merge(o,dialog.start,dialog.local,dialog.target)
        finally:dialog.deleteLater()
        return
    if len(ids)==2:
        start=pick(o,ui_text('先选要移出的编码，另一个编码将保留'),[(i,prefix_sources(o.app.review_graph_sources.get(i))+o.review_ix.codes[i]['name'],o.review_ix.codes[i]['memo']) for i in ids if i in o.review_ix.codes])
        if start is None:return
        target=next(i for i in ids if i!=start)
    menu=W.QMenu(o)
    local=menu.addAction(ui_text('仅合并当前范围的片段…'))
    local.setEnabled(bool(o.review_scope))
    whole=menu.addAction(ui_text('全项目合并编码…'))
    action=menu.exec(G.QCursor.pos())
    if action:canvas_merge(o,start,action==local,target)

def local_graph_refs(ix,scope,cid,owner):
    refs=[r for r in ix.filter(scope) if r['cid']==cid and r['owner']==owner]
    if not refs:raise ValueError(ui_text('此节点在当前范围没有你标记的直接片段。上级节点只用于保留层级。'))
    kind,key=scope
    if kind in ('case','group_case','multi_case'):
        for r in refs:
            for i,a,b in ix.links[r['fid']]:
                if kind=='multi_case':allowed=i in key
                else:allowed=i==key if kind=='case' else ix.palette.assigned.get(('case',i))==key
                if not allowed and a is not None and b is not None and a<r['pos1'] and b>r['pos0']:
                    raise ValueError(ui_text('有片段同时涉及范围外的 Case。为避免改到其他受访者，未执行合并。请先检查 Case 边界。'))
    return refs

def canvas_merge(o,cid,local,target=None):
    if o.has_unsaved_changes():raise ValueError(ui_text('请先保存整理图中的修改，再执行合并。'))
    ix=Index(o.app)
    if cid not in ix.codes:raise ValueError(ui_text('请选择已保存的编码。'))
    refs=local_graph_refs(ix,o.review_scope,cid,o.app.settings['codername']) if local else None
    if target is None:
        opts=[]
        for i,c in ix.codes.items():
            if i!=cid:
                tag=ui_text('当前图') if ('code',i) in o._initial_model else ui_text('其他范围')
                opts.append((i,tag+' · '+prefix_sources(o.app.review_graph_sources.get(i))+c['name'],c['memo']))
        opts.sort(key=lambda x:(('code',x[0]) not in o._initial_model,x[1]))
        target=pick(o,ui_text('选择要保留的目标编码'),opts)
    if target is None:return
    if target not in ix.codes:raise ValueError(ui_text('请选择已保存的目标编码。'))
    caption_=ix.codes[cid]['name']+'  →  '+ix.codes[target]['name']
    if multi_scope(o.review_scope):
        visible=ix.filter(o.review_scope)
        def example(i):
            lines=[prefix_sources(o.app.review_graph_sources.get(i))+ix.codes[i]['name']]
            if ix.codes[i]['memo']:lines.append('Memo · '+compact(ix.codes[i]['memo'],90))
            sample=next((r for r in (refs if local and i==cid else visible) if r['cid']==i),None)
            if sample:lines.append(source_title(ix,sample,o.review_scope)+ui_text(' 原文 · ')+compact(sample['seltext'],100))
            return '\n'.join(lines)
        caption_=ui_text('从\u3000')+example(cid)+ui_text('\n\n合入并保留\u3000')+example(target)
    if local:
        info=f"{ui_text('仅改标「')}{o.review_filter.currentText()}{ui_text('」中你标记的 ')}{len(refs)}{ui_text(' 段原文。保留源编码、编码 Memo 及范围外的标记。')}"
    else:
        n=sum(o.app.conn.execute('select count(*) from '+t+' where cid=?',(cid,)).fetchone()[0] for t in ('code_text','code_av','code_image'))
        info=f"{ui_text('所有受访者、编码员和媒体共 ')}{n}{ui_text(' 处。移除源编码，合并 Memo 并转移下级编码。')}"
    if not confirm(o,ui_text('仅合并当前范围') if local else ui_text('全项目合并'),caption_+'\n\n'+info+ui_text('\n\n确认后先备份数据库，再立即保存合并。')):return
    merge(o.app,ix,cid,target,refs)
    # A scene item can still be handling its own right-click event.
    def redraw():
        from PyQt6 import sip
        if not sip.isdeleted(o):
            o.review_load(None)
            for t in o.scene.items():
                if getattr(t,'code_or_cat',None) and t.code_or_cat.get('cid')==target:
                    t.setSelected(True)
                    break
    C.QTimer.singleShot(0,redraw)

def canvas_menu(item,menu,global_action,category_action,delete_action,coded_action,case_action):
    if getattr(item.scene().parent,'review_compact',False):
        if item.code_or_cat['cid'] is None:
            delete_action.setEnabled(not graph_item_scope(item))
            delete_action.setText(ui_text('删除分类请切换到全部文件') if graph_item_scope(item) else ui_text('仅删除此分类（保留编码）…'))
            if category_action:category_action.setText(ui_text('合并分类（全项目）…'))
            return None
        delete_action.setEnabled(not graph_item_scope(item))
        delete_action.setText(ui_text('删除编码…'))
        if global_action:global_action.setText(ui_text('全项目合并编码…'))
    if not graph_item_scope(item):return None
    delete_action.setEnabled(False)
    delete_action.setText(ui_text('删除编码请切换到全部文件') if getattr(item.scene().parent,'review_compact',False)
                          else ui_text('删除请切换到全部受访者'))
    if category_action:
        category_action.setText(ui_text('合并分类（全项目）…'))
        return None
    global_action.setText(ui_text('全项目合并编码…'))
    local=G.QAction(ui_text('仅合并当前范围的片段…'),menu)
    menu.insertAction(global_action,local)
    ids=item.scene().parent.review_ctids.get(item.code_or_cat['cid'])
    local.setEnabled(bool(ids))
    case_action.setVisible(False)
    coded_action.setText(ui_text('查看当前范围的原文…'))
    coded_action.setEnabled(bool(ids))
    return local

def filtered_refs(item,dialog):
    o=item.scene().parent
    cid=item.code_or_cat['cid']
    ids=o.review_ctids.get(cid)
    if not ids:return
    dialog(item.app,item.code_or_cat,review_ids=set(ids))
    if not o.has_unsaved_changes():
        C.QTimer.singleShot(0,lambda:o.review_load(None))
    else:
        scope_index(o)
        refresh_categories(o.scene,[t.code_or_cat for t in o.scene.items() if getattr(t,'code_or_cat',None)])
        for t in o.scene.items():
            if getattr(t,'code_or_cat',None):
                graph_style(t)
                t.set_text()
        review_changed(item)
        o.scene.selectionChanged.emit()

def code_mark_counts(db, ids):
    return {cid: sum(db.execute(f'SELECT count(*) FROM {table} WHERE cid=?', (cid,)).fetchone()[0]
                     for table in ('code_text', 'code_image', 'code_av')) for cid in ids if cid > 0}


def code_removal_notice(counts):
    total = sum(counts.values())
    return memos_ui.tr(
        f'全项目共 {total} 处标记（含其他编码员和媒体）。保存整理时将先备份，再删除所选编码、对应标记、'
        '备忘录和相关连线。保留源文件和分析备忘录正文。未选中的子编码将上移到最近保留的上级，或移到顶层。',
        f'{total} codings across all coders and media. Apply backs up the database, then removes the selected '
        'codes, their codings, memos and links. Source files and analytical memo text are kept. Surviving '
        'subcodes move to the nearest remaining parent or the top level.')


def remove_codes(source, selected, model):
    """Stage a deletion, including the parent changes for surviving subcodes."""
    scene = source.scene()
    o = scene.parent
    if not selected or o.review_scope:
        return
    codes = {x['cid']: x for x in model if x.get('cid') is not None and not x.get('delete')}
    removed = {t.code_or_cat['cid'] for t in selected}
    if model is not o.review_model or not removed <= codes.keys():
        raise ValueError(ui_text('项目编码树已发生变化。请重新加载后再编辑。'))
    counts = code_mark_counts(o.app.conn, removed)
    names = '\n'.join('• ' + codes[i]['name'] for i in sorted(removed))
    if not confirm(o, ui_text('删除编码…'), names + '\n\n' + code_removal_notice(counts)):
        return
    moves = []
    for cid, child in codes.items():
        parent = child.get('supercid')
        if cid in removed or parent not in removed:
            continue
        seen = set()
        while parent in removed:
            if parent in seen:
                raise ValueError(ui_text('上级节点缺失或形成循环，已撤销本次保存。'))
            seen.add(parent)
            ancestor = codes[parent]
            parent = ancestor.get('supercid')
        category = ancestor.get('catid') if parent is None else None
        moves.append((child, parent, category))
    for child, parent, category in moves:
        child.update(supercid=parent, catid=category, supercatid=category)
    for t in selected:
        cid = t.code_or_cat['cid']
        codes[cid]['delete'] = True
        if cid < 0:
            model.remove(codes[cid])
        t.setSelected(False)
        t.hide()
    source.refresh_after_multi()
    refresh_categories(scene, model)
    memos_ui.schedule_notes(o)
    refresh_find(o)
    if getattr(o, 'review_workspace', None):
        inline_status(o.review_workspace)


def delete_marked_codes(db, counts):
    """Run inside Apply after copying any markings and lifting descendants."""
    if code_mark_counts(db, counts) != counts:
        raise ValueError(memos_ui.tr('编码标记数量已变化，请重新核对后保存。',
                                    'Coding counts changed. Review the changes and apply again.'))
    for cid in counts:
        db.execute('DELETE FROM code_text WHERE cid=?', (cid,))
        db.execute('UPDATE code_text SET avid=NULL WHERE avid IN (SELECT avid FROM code_av WHERE cid=?)', (cid,))
        db.execute('DELETE FROM code_av WHERE cid=?', (cid,))
        db.execute('DELETE FROM code_image WHERE cid=?', (cid,))
        db.execute('DELETE FROM gr_cdct_text_item WHERE cid=?', (cid,))
        db.execute('DELETE FROM gr_cdct_line_item WHERE fromcid=? OR tocid=?', (cid, cid))
        db.execute('DELETE FROM gr_free_line_item WHERE fromcid=? OR tocid=?', (cid, cid))
        db.execute('DELETE FROM code_name WHERE cid=?', (cid,))
    recent = db.execute('SELECT recently_used_codes FROM project').fetchone()
    if recent and recent[0]:
        deleted = {str(cid) for cid in counts}
        keep = [part for part in recent[0].split() if part not in deleted]
        db.execute('UPDATE project SET recently_used_codes=?', (' '.join(keep),))


def check_organiser_snapshot(ix,live,items):
    """Additions from Code Text are independent. Never overwrite a changed baseline row."""
    for old,new in ((ix.codes,live.codes),(ix.cats,live.cats)):
        for key,before in old.items():
            if new.get(key)!=before:
                raise ValueError(memos_ui.tr(
                    f"「{before['name']}」也在整理图外被修改或删除。未写入任何修改，草稿已保留。请先核对该条目。",
                    f"“{before['name']}” changed or was removed outside the organiser. Nothing applied. Draft retained."))
    names={x['name'].strip():i for i,x in live.codes.items()}
    for row in items:
        cid=row.get('cid')
        if cid is None or row.get('delete'):continue
        name=row['name'].strip()
        if name in names and names[name]!=cid and names[name] not in ix.codes:
            raise ValueError(memos_ui.tr(f'原文中新建了同名编码「{name}」。请修改图中的名称后再保存。',
                                         f'A new code named “{name}” exists in the text. Rename the diagram entry first.'))


def apply_filtered(o,items):
    changes=o.build_pending_changes()
    if not changes:
        o.review_info.setText(ui_text('当前没有需要保存的修改。'))
        return
    ix=o.review_ix
    cats={m['original_catid']:m for m in items if m['original_cid'] is None}
    codes={m['original_cid']:m for m in items if m['original_cid'] is not None}
    merges={i:t['merged_into_catid'] for i,t in cats.items() if t.get('merged_into_catid') is not None}
    removed={i for i,t in cats.items() if t.get('delete') and t.get('deleted_category')}
    if removed:
        if o.review_scope or not getattr(o,'review_compact',False):
            raise ValueError(ui_text('仅在全部文件视图中允许删除分类。'))
        if removed.intersection(merges) or removed.intersection(merges.values()):
            raise ValueError(ui_text('待删除分类也参与了合并，请分开操作。'))
        merges.update({i:cats[i].get('review_parent') for i in removed})
    deleted = {cid for cid, code in codes.items() if code.get('delete')}
    if deleted and (o.review_scope or not getattr(o, 'review_compact', False)):
        raise ValueError(ui_text('删除编码请切换到全部文件'))
    if any(not t['name'] for t in codes.values()) or any(t.get('delete') and i not in merges for i,t in cats.items()):
        raise ValueError(ui_text('当前筛选下不执行整项删除，请切换到全部受访者。'))
    notes=[ui_text('当前只筛选显示。改名、编码 Memo、分类与层级修改影响全项目。')]
    counts = code_mark_counts(o.app.conn, deleted)
    if deleted:
        notes.insert(0, code_removal_notice(counts))
        codes = {cid: code for cid, code in codes.items() if cid not in deleted}
    if removed:notes.append(ui_text('直接下级归入最近保留的上级分类，无上级时移到顶层。保留编码、子分类、原文标记及其 Memo。保存前自动备份。'))
    if set(merges)-removed:notes.append(ui_text('分类合并会将其他受访者在该分类下的编码和子分类一并移到目标分类。'))
    category_plan(o.app.conn,items,True)
    if not o.confirm_changes_dialog(notes+changes):return
    def save(db):
        # Validate the loaded snapshot before changing the shared hierarchy.
        live=Index(o.app)
        check_organiser_snapshot(ix,live,items)
        final,displace=category_plan(db,items,True)
        stage_categories(db,displace)
        newcats={}
        newcodes={}
        for i,t in cats.items():
            if i<0 and i not in merges:
                newcats[i]=db.execute('insert into code_cat(name,memo,owner,date) values(?,?,?,?)',
                    (final[i][0],t['memo'],t['owner'],t['date'])).lastrowid
        for i,t in codes.items():
            if i<0:
                newcodes[i]=db.execute('insert into code_name(name,memo,owner,date,color) values(?,?,?,?,?)',
                    (t['name'].strip(),t['memo'],t['owner'],t['date'],t['color'])).lastrowid
                copy_markings(db,t.get('review_clone'),newcodes[i],t.get('review_refs'))
        def resolved(i):
            seen=set()
            while i in merges:
                if i in seen:raise ValueError(ui_text('类别合并形成循环，未保存。'))
                seen.add(i)
                i=merges[i]
            return newcats.get(i,i)
        for i in merges:
            if i<0:continue
            target=resolved(i)
            check_category_graphs(db,i)
            db.execute('update code_cat set supercatid=? where supercatid=?',(target,i))
            db.execute('update code_name set catid=? where catid=?',(target,i))
            memos_ui.A.transfer(db,'cat',i,target)
            db.execute('delete from code_cat where catid=?',(i,))
        for i,t in cats.items():
            if i in merges:continue
            old=o._initial_model.get(('cat',i))
            if old and all(old[f]==t[f] for f in ('name','memo','supercatid')):continue
            db.execute('update code_cat set name=?,memo=?,supercatid=? where catid=?',
                       (final[i][0],t['memo'],resolved(t['supercatid']),resolved(i)))
        for i,t in codes.items():
            old=o._initial_model.get(('code',i))
            if old and all(old[f]==t[f] for f in ('name','memo','catid','supercid')):continue
            name=ix.codes[i]['name'] if old and t['name']==old['name'] else t['name'].strip()
            parent=newcodes.get(t.get('supercid'),t.get('supercid'))
            cat=resolved(t['catid'])
            db.execute('update code_name set name=?,memo=?,catid=?,supercid=? where cid=?',
                       (name,t['memo'],cat,None if cat is not None else parent,newcodes.get(i,i)))
        if counts:
            delete_marked_codes(db, counts)
        for table,field,par in [('code_cat','catid','supercatid'),('code_name','cid','supercid')]:
            links=dict(db.execute(f'select {field},{par} from {table}'))
            for i in links:
                path=set()
                while i is not None:
                    if i in path or i not in links:raise ValueError(ui_text('上级节点缺失或形成循环，已撤销本次保存。'))
                    path.add(i)
                    i=links[i]
        if db.execute('select 1 from code_name where catid not in (select catid from code_cat)').fetchone():
            raise ValueError(ui_text('分类连接无效，已撤销本次保存。'))
        stamp=now()
        title='Code organiser '+stamp
        serial=1
        while db.execute('select 1 from journal where name=?',(title,)).fetchone():
            serial+=1
            title=f'Code organiser {stamp} ({serial})'
        db.execute('insert into journal(name,jentry,owner,date) values(?,?,?,?)',
            (title,o.review_filter.currentText()+'\n'+'\n'.join(changes),o.app.settings['codername'],stamp))
        return {**{('cat',i):('cat',v) for i,v in newcats.items()},**{('code',i):('code',v) for i,v in newcodes.items()}}
    copied=any(t.get('review_refs') for t in codes.values())
    tables=['code_name','code_cat']+(['code_text','code_av','code_image'] if copied or counts else [])
    o.review_remap=write(o.app,tables,save,backup=copied or bool(merges) or getattr(o,'review_compact',False))
    last=getattr(o,'review_last_category',None)
    if last is not None:o.review_last_category=o.review_remap.get(('cat',last),('cat',last))[1]
    o.review_draft.forget()
    o.parent_text_edit.append(ui_text('已保存编码树修改。'))
    o.review_load(None)

"""Code organiser display filters, viewport and new-node placement."""
def setup_view(o,panel):
    o.review_generation=0
    o.review_last_key=None
    o.review_pins=set()
    o.review_remap={}
    row=box(panel)
    if not getattr(o,'review_compact',False):order_controls(o,row)
    o.review_categories_only = W.QCheckBox(memos_ui.tr('只看分类', 'Categories only'))
    o.review_categories_only.setToolTip(memos_ui.tr('临时隐藏编码，按层级整理分类', 'Hide codes and arrange categories by hierarchy'))
    o.review_categories_only.toggled.connect(lambda checked: safe(o, lambda: toggle_categories(o, checked)))
    o.review_category_view = None
    row.addWidget(o.review_categories_only)
    o.review_star_only=W.QCheckBox(ui_text('★ 只看重要编码'))
    o.review_memo_only=memos_ui.memo_filter()
    o.review_star_only.setToolTip(ui_text('只匹配整条编码的 ★ 标记。☆ 表示仅有重要片段。'))
    row.addWidget(o.review_star_only)
    row.addWidget(o.review_memo_only)
    o.review_star_only.toggled.connect(lambda _:safe(o,lambda:change_lens(o)))
    o.review_memo_only.currentIndexChanged.connect(lambda _:safe(o,lambda:change_lens(o)))
    o.review_match=W.QLabel(memos_ui.tr('筛选条件同时生效','All filters apply together'))
    row.addWidget(o.review_match,1)
    o.review_refresh_btn=btn(row,ui_text('刷新'),lambda:manual_refresh(o),ui_text('重新读取当前范围，保留缩放和位置'))
    o.review_refresh_btn.setShortcut(G.QKeySequence('F5'))
    if not getattr(o,'review_compact',False):
        o.review_tidy_btn=btn(row,ui_text('刷新并整理'),lambda:refresh_and_tidy(o),ui_text('按当前层级重排节点，保留未保存的修改和缩放'))
    setup_find(o,panel)

def view_nodes(o):
    return [t for t in o.scene.items() if getattr(t,'code_or_cat',None)
            and t.code_or_cat.get('name') and not t.code_or_cat.get('delete')]

def node_key(t):
    x=t.code_or_cat
    return ('code',x['cid']) if x['cid'] is not None else ('cat',x.get('insert_id',x['catid']))

def visible_bounds(o):
    bounds=C.QRectF()
    for t in view_nodes(o):
        if t.isVisible():bounds=bounds.united(t.sceneBoundingRect())
    return bounds

def snapshot(o):
    v=o.ui.graphicsView
    viewport=v.viewport()
    center=C.QPointF(viewport.width()/2.,viewport.height()/2.)
    return (G.QTransform(v.transform()),v.viewportTransform().inverted()[0].map(center))

def put_view(o,state,focus=False):
    v=o.ui.graphicsView
    matrix,center=state
    if v.transform()!=matrix:v.setTransform(matrix)
    half_w=v.viewport().width()/max(0.001,2*matrix.m11())
    half_h=v.viewport().height()/max(0.001,2*matrix.m22())
    def rect():
        return C.QRectF(center.x()-half_w,center.y()-half_h,half_w*2,half_h*2)
    if focus:
        targets=[t for t in view_nodes(o) if t.isVisible() and t.code_or_cat['cid'] is not None]
        if not targets:targets=[t for t in view_nodes(o) if t.isVisible()]
        window=rect()
        if targets and not any(window.intersects(t.sceneBoundingRect()) for t in targets):
            nearby=min(targets,key=lambda t:(t.sceneBoundingRect().center()-center).manhattanLength())
            center=nearby.sceneBoundingRect().center()
    full=o.scene.sceneRect().united(rect().adjusted(-10,-10,10,10))
    o.scene.setSceneRect(full)
    v.centerOn(center)

def move_node(t,p):
    t.setPos(p)
    t.code_or_cat.update(x=p.x(),y=p.y())

def stamped(o):
    o.review_stamp.setText(ui_text('编码整理图上次刷新\u3000')+C.QTime.currentTime().toString('HH:mm:ss'))
    o.review_clock.sync()

def before_redraw(o,root):
    o.review_generation+=1
    key=(o.review_scope,root)
    same=key==o.review_last_key
    previous=snapshot(o) if o.review_last_key is not None else None
    positions={}
    if same:
        for t in view_nodes(o):
            k=node_key(t)
            k=o.review_remap.get(k,k)
            if k[1]<0:continue
            if getattr(t,'review_new',False):o.review_pins.add(k)
            positions[k]=(t.pos(),getattr(t,'review_unfiltered_pos',None),t.isSelected())
    else:o.review_pins.clear()
    o.review_remap={}
    o.review_last_key=key
    return previous,positions,same

def after_redraw(o,previous):
    state,positions,same=previous
    for t in view_nodes(o):
        record=positions.get(node_key(t))
        if record:
            point,base,selected=record
            move_node(t,point)
            if base is not None:t.review_unfiltered_pos=base
            if selected:t.setSelected(True)
    apply_lens(o,pack=not same)
    o.review_draft.initialise()
    if state is None:o.fit_and_center_view()
    else:put_view(o,state,focus=not same)
    stamped(o)
    if getattr(o,'review_workspace',None):inline_status(o.review_workspace)

def manual_refresh(o):
    if o.has_unsaved_changes():
        raise ValueError(ui_text('图中有未保存的修改，请先按 Apply 保存。当前视图已保留。'))
    o.review_load(getattr(o,'review_root',None))

def toggle_categories(o, checked):
    if o.review_last_key is None and not o.has_unsaved_changes():
        o.review_load(None)
        return
    o._cancel_connection()
    if checked:
        o.review_category_view = (o.review_last_key, snapshot(o), {node_key(t): t.pos() for t in view_nodes(o)})
        apply_lens(o, relink=True)
        tidy_nodes(o)
        o.fit_and_center_view()
    else:
        previous = o.review_category_view
        o.review_category_view = None
        if previous and previous[0] == o.review_last_key:
            for t in view_nodes(o):
                point = previous[2].get(node_key(t))
                if point is not None:
                    move_node(t, point)
            apply_lens(o, relink=True)
            put_view(o, previous[1])
        else:
            apply_lens(o, pack=True, relink=True)
            o.fit_and_center_view()


def change_lens(o):
    if o.review_last_key is None and not o.has_unsaved_changes():
        o.review_load(None)
        return
    state=snapshot(o)
    o.review_pins.clear()
    o._cancel_connection()
    apply_lens(o,pack=True,relink=True)
    put_view(o,state,focus=True)
    stamped(o)

def skipped_links(scene,link_type):
    """An indirect path is visual only. Parent IDs remain unchanged."""
    o=scene.parent
    if not getattr(o,'review_graph',False):return
    o.review_link_type=link_type
    if not (o.review_star_only.isChecked() or o.review_memo_only.currentIndex() or count_rule(o)[0]):return
    nodes={node_key(t):t for t in view_nodes(o)}
    linked=False
    for (kind,i),child in nodes.items():
        if kind!='code' or not child.isVisible():continue
        p=nodes.get(('code',child.code_or_cat.get('supercid')))
        skipped=set()
        while p is not None and not p.isVisible() and p not in skipped:
            skipped.add(p)
            x=p.code_or_cat
            p=nodes.get(('code',x.get('supercid'))) if x.get('supercid') is not None else nodes.get(('cat',x.get('catid')))
        if skipped and p is not None and p.isVisible() and p is not child:
            line=link_type(p,child,color=scene._link_color())
            line.review_indirect=True
            line.redraw()
            scene.addItem(line)
            linked=True
    if linked and ui_text('虚线') not in o.review_match.text():
        o.review_match.setText(o.review_match.text()+ui_text(' · 虚线跨过已隐藏的上级编码'))

def apply_lens(o,pack=False,relink=False):
    star=o.review_star_only.isChecked()
    memo=o.review_memo_only.currentIndex()
    rule=count_rule(o)
    active=star or memo or rule[0]
    nodes={node_key(t):t for t in view_nodes(o)}
    for (kind,i),t in nodes.items():
        if kind=='code' and getattr(t,'review_badge_state',None)!=o.show_code_counts:
            t.review_badge_state=o.show_code_counts
            t.set_text()
    matches=set()
    keep=set()
    if active:
        for key,t in nodes.items():
            kind,i=key
            if i<0 or key in o.review_pins:keep.add(key)
            if kind!='code':continue
            if o.review_scope and i not in o.review_ctids and not (rule==(1,0) and i not in o.review_project_counts):continue
            own,notes,important=graph_info(t)
            if not count_pass(rule,(o.review_counts if o.review_scope else o.app.review_direct).get(i,0)):continue
            if star and not important:continue
            if not memos_ui.matches_memo(memo,own,notes):continue
            matches.add(key)
        keep.update(matches)
        # Keep category context without adding unmatched parent codes to the results.
        for key in list(keep):
            seen=set()
            while key in nodes and key not in seen:
                seen.add(key)
                x=nodes[key].code_or_cat
                if key[0]=='code' and x.get('supercid') is not None:
                    key=('code',x['supercid'])
                else:
                    i=x.get('catid') if key[0]=='code' else x.get('supercatid')
                    if i is None:break
                    key=('cat',i)
                    keep.add(key)
        msg=(f"{ui_text('符合条件的编码共 ')}{len(matches)}{ui_text(' 个')}" if matches else ui_text('没有符合条件的编码'))
        if star and memo:msg+=ui_text(' · 同时满足两项')
        if any((i<0 or (kind,i) in o.review_pins) and (kind,i) not in matches for kind,i in nodes):
            msg+=ui_text(' · 新建节点暂时保留')
        o.review_match.setText(msg)
    else:o.review_match.setText(memos_ui.tr('筛选条件同时生效','All filters apply together'))
    visible=[]
    for key,t in nodes.items():
        if pack and hasattr(t,'review_unfiltered_pos'):
            move_node(t,t.review_unfiltered_pos)
            del t.review_unfiltered_pos
        show=((not active and (key not in o.review_extra or key in o.review_pins)) or key in keep) and (key[0]=='cat' or not o.review_categories_only.isChecked())
        if t.isVisible()!=show:t.setVisible(show)
        if show:visible.append(t)
    order=order_owner(o).review_order.currentIndex()
    if pack and (active or getattr(o,'review_base_order',None)!=(o.review_last_key,order)):
        y=10.
        if not active:o.review_base_order=(o.review_last_key,order)
        for t in sorted_nodes(o,visible):
            if node_key(t)[1]<0 or node_key(t) in o.review_pins:continue
            if active:t.review_unfiltered_pos=t.pos()
            move_node(t,C.QPointF(t.x(),y))
            y+=max(28.,t.boundingRect().height()+5)
    if relink:
        o.scene.remove_links()
        o.scene.create_links()
    elif active and hasattr(o,'review_link_type'):
        for line in o.scene.items():
            if getattr(line,'review_indirect',False):o.scene.removeItem(line)
        skipped_links(o.scene,o.review_link_type)
    for line in o.scene.items():
        if hasattr(line,'from_widget'):
            show=line.from_widget.isVisible() and line.to_widget.isVisible()
            line.setVisible(show)
            if show:line.redraw()
    if pack and (getattr(o,'review_tidy',False) or o.review_categories_only.isChecked()):tidy_nodes(o)
    else:o.scene._grow_scene_rect_to_items()
    o.scene.update()
    refresh_find(o)
    memos_ui.schedule_notes(o)

def review_changed(t):
    scene=t.scene()
    o=getattr(scene,'parent',None)
    if not getattr(o,'review_graph',False):return
    memos_ui.schedule_notes(o)
    if getattr(o,'review_workspace',None):refresh_details(o.review_workspace)
    if o.review_star_only.isChecked() or o.review_memo_only.currentIndex() or count_rule(o)[0]:
        state=snapshot(o)
        apply_lens(o,relink=True)
        put_view(o,state)
    stamped(o)

def place_new(o,t,items):
    if t.code_or_cat.get('cid') is not None:
        o.review_categories_only.setChecked(False)
    state=snapshot(o)
    v=o.ui.graphicsView
    o.review_generation+=1
    o._cancel_connection()
    o.scene.addItem(t)
    t.review_new=True
    refresh_categories(o.scene,items)
    frame=v.mapToScene(v.viewport().rect()).boundingRect()
    size=t.boundingRect()
    center=frame.center()-size.center()
    upper=frame.topLeft()+C.QPointF(18,18)
    if size.width()>frame.width()-36:center.setX(upper.x())
    occupied=[n.sceneBoundingRect().adjusted(-6,-6,6,6) for n in view_nodes(o) if n is not t and n.isVisible()]
    candidates=[center,upper]
    for j in range(1,10):
        for base in (center,upper):
            for sign in (1,-1):
                candidates.append(base+C.QPointF(0,sign*j*(size.height()+9)))
    point=next((p for p in candidates if frame.contains(p) and p.y()+size.height()<frame.bottom()
                and not any(r.intersects(size.translated(p)) for r in occupied)),center)
    move_node(t,point)
    o.scene.clearSelection()
    t.setSelected(True)
    o.scene._grow_scene_rect_to_items()
    put_view(o,state)
    if o.review_star_only.isChecked() or o.review_memo_only.currentIndex():
        o.review_match.setText(ui_text('新建节点暂时保留 · 按 Apply 保存'))
    refresh_find(o)
    v.setFocus()

"""Target existing assignments by ctid, including coincident spans."""
def context_action(t,app,pos):
    hits=t.at_point(pos)
    menu=W.QMenu(t)
    actions={}
    for r in hits:
        title=compact(t.heading(r),70).replace('&','&&')+f"  [{r['pos0']}–{r['pos1']}]"
        if len(hits)>1:
            sub=menu.addMenu(title)
        else:
            sub=menu
            sub.addAction(title).setEnabled(False)
        if len(hits)>1:sub.addAction(compact(r['seltext'],60)).setEnabled(False)
        for key,name in [('memo',ui_text('编辑片段 Memo…')),('codememo',ui_text('编辑编码 Memo（全项目）…')),('resize',ui_text('调整这条编码的范围…')),('unmark',ui_text('取消这一次编码…'))]:
            action=sub.addAction(name)
            action.setEnabled(key=='codememo' or r['owner']==app.settings['codername'])
            actions[action]=(r,key)
    if hits:menu.addSeparator()
    copy=menu.addAction(ui_text('复制选区'))
    copy.setEnabled(t.textCursor().hasSelection())
    select=menu.addAction(ui_text('全选'))
    try:
        chosen=menu.exec(t.viewport().mapToGlobal(pos))
        if chosen==copy:t.copy()
        if chosen==select:t.selectAll()
        return actions.get(chosen)
    finally:menu.deleteLater()

def edit_context_hit(parent,app,r,mode):
    if mode!='codememo' and r['owner']!=app.settings['codername']:
        raise ValueError(ui_text('只能修改自己标记的片段。'))
    current,text=checked_text(app.conn,r)
    if mode=='resize':
        d=W.QDialog(parent)
        d.resize(860,565)
        d.setWindowTitle(ui_text('调整片段 · ')+r['codename'])
        layout=W.QVBoxLayout(d)
        layout.addWidget(label(ui_text('蓝底为本次要调整的片段。拖选新的范围，至少保留一部分原文。')))
        t=ContextText(app,r,text)
        layout.addWidget(t,1)
        def change():
            c=t.textCursor()
            result=choose_action(d,app,r,c.selectionStart(),c.selectionEnd(),normal(c.selectedText()),'resize')
            if result is not None:d.accept()
        bar=box(layout)
        bar.addStretch()
        btn(bar,ui_text('取消'),d.reject)
        btn(bar,ui_text('使用所选范围'),change)
        C.QTimer.singleShot(0,t.centerCursor)
        ok=d.exec()
        d.deleteLater()
        return bool(ok)
    if mode=='unmark':
        if not confirm(parent,ui_text('取消这一次编码'),r['codename']+'\n\n'+compact(r['seltext'],200)+ui_text('\n\n仅移除此处的标记、片段 Memo 和片段重要标记。保留原文、编码定义和其他标记。确认后会先备份数据库。')):return False
    elif mode in ('memo','codememo'):
        title=ui_text('仅修改这一处的片段 Memo') if mode=='memo' else ui_text('编码 Memo · 同一编码的所有引用共用')
        val,ok=W.QInputDialog.getMultiLineText(parent,title,r['codename']+'\n'+compact(r['seltext'],90),r[mode] or '')
        if not ok or val==(r[mode] or ''):return False
    else:raise ValueError(ui_text('未知操作'))
    def store(db):
        live,_=checked_text(db,r)
        code=db.execute('select name,memo from code_name where cid=?',(r['cid'],)).fetchone()
        if not code or code[0]!=r['codename']:raise ValueError(ui_text('编码名称已改变，请重新打开。'))
        if mode=='codememo':
            if code[1]!=r['codememo']:raise ValueError(ui_text('编码 Memo 已改变，请重新打开。'))
            db.execute('update code_name set memo=? where cid=?',(val,r['cid']))
            return
        if live['owner']!=app.settings['codername'] or any(live[k]!=r[k] for k in ('memo','important')):
            raise ValueError(ui_text('片段已改变，请重新打开。'))
        if mode=='unmark':db.execute('delete from code_text where ctid=?',(r['ctid'],))
        else:db.execute('update code_text set memo=? where ctid=?',(val,r['ctid']))
    write(app,['code_name' if mode=='codememo' else 'code_text'],store,backup=mode=='unmark')
    return True

"""One notebook per source, shared with Manage Files."""
def export_note(path,title,body,markdown=False):
    import io,zipfile
    path=Path(path)
    kind=path.suffix.lower()
    if kind=='.txt':data=body.encode('utf-8-sig')
    elif kind=='.md':data=('# '+title.replace('\n',' ')+'\n\n'+body+'\n').encode('utf-8')
    elif kind=='.docx':
        buf=io.BytesIO()
        def paragraph(line,heading=False):
            fmt='<w:rPr><w:b/><w:sz w:val="30"/></w:rPr>' if heading else ''
            value=escape(''.join(ch for ch in line if ch=='\t' or ord(ch)>=32),quote=False)
            value=value.replace('\t','</w:t><w:tab/><w:t xml:space="preserve">')
            return '<w:p><w:r>'+fmt+'<w:t xml:space="preserve">'+value+'</w:t></w:r></w:p>'
        if markdown:
            from .review_note_tools import word_paragraph
            doc=paragraph(title,True)+''.join(word_paragraph(line) for line in body.split('\n'))
        else:
            doc=paragraph(title,True)+''.join(paragraph(line) for line in body.split('\n'))
        with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
            z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
            z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
            z.writestr('word/document.xml','<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'+doc+'<w:sectPr/></w:body></w:document>')
        data=buf.getvalue()
    else:raise ValueError(ui_text('请选择 .docx、.md 或 .txt 文件。'))
    save=C.QSaveFile(str(path))
    if not save.open(C.QIODevice.OpenModeFlag.WriteOnly) or save.write(data)!=len(data) or not save.commit():
        raise ValueError(ui_text('无法写入文件，请检查位置或关闭已打开的文档。'))

def note_sync(app,fid,body,writer):
    for obj in W.QApplication.allWidgets():
        if getattr(obj,'app',None) is not app:continue
        if getattr(obj,'review_text_tree',False):
            for f in (getattr(obj,'files',[]) or [])+[getattr(obj,'file_',None)]:
                if f and f['id']==fid:f['memo']=body
            pad=getattr(obj,'review_pad',None)
            if pad and pad!=writer and pad.fid==fid and pad.requested==fid:pad.open_file(fid)
        if type(obj).__name__=='DialogManageFiles' and hasattr(obj,'ui'):
            table=obj.ui.tableWidget
            with C.QSignalBlocker(table):
                for j,rec in enumerate(obj.source):
                    if rec['id']!=fid:continue
                    rec['memo']=body
                    cell=table.item(j,obj.MEMO_COLUMN)
                    if cell and table.item(j,obj.NAME_COLUMN) and table.item(j,obj.NAME_COLUMN).text()==rec['name']:
                        cell.setText('Memo' if body else '')
                        cell.setToolTip(body)

def flush_side(host):
    return all(pad.flush(True) for pad in (getattr(host,'review_pad',None),getattr(host,'review_project',None))
               if isinstance(pad,FilePad))


def project_pads(app):
    return [w for w in W.QApplication.allWidgets() if isinstance(w,FilePad)
            and w.project and w.app is app and w.conn is app.conn]


def refresh_project(app,writer=None):
    for pad in project_pads(app):
        if pad is not writer:
            pad.open_project()


class FilePad(W.QWidget):
    def __init__(self,app,project=False):
        super().__init__()
        self.app=app
        self.conn=app.conn
        self.project=project
        self.fid=None
        self.requested=None
        self.original=''
        self.name=''
        self.loading=False
        layout=W.QVBoxLayout(self)
        layout.setContentsMargins(6,6,6,5)
        self.title=label(ui_text('请先打开一份访谈'))
        layout.addWidget(self.title)
        self.editor=W.QPlainTextEdit()
        self.editor.setPlaceholderText(ui_text('记录这份访谈中的观察、疑问或待核对的想法…'))
        self.editor.setEnabled(False)
        from .review_note_tools import NoteToolbar
        self.state=label(ui_text('与 Manage → Files 的 Memo 同步'))
        self.tools=NoteToolbar(self, app, self.editor, self.state)
        layout.addWidget(self.tools)
        layout.setSpacing(3)
        if project:
            self.editor.setPlaceholderText(memos_ui.tr('记录研究问题、方法和跨访谈的发现…','Record questions, methods and observations across interviews…'))
            self.title.setText(memos_ui.tr('AI 可使用 ##### 之前的内容','AI may use the text before #####'))
            self.title.setToolTip(memos_ui.tr('未插入分隔线时，AI 功能可使用整篇项目 Memo。导出包含全文。','Without the marker, AI features can use the whole project memo. Exports include all text.'))
        layout.addWidget(self.editor,1)
        layout.addWidget(self.state)
        actions=box(layout)
        btn(actions,ui_text('保存'),self.save_now)
        btn(actions,ui_text('导出…'),self.export)
        btn(actions,memos_ui.tr('＋ 分析','＋ Analyse'),self.analyse)
        self.reload_title=memos_ui.tr('重新载入项目 Memo','Reload project memo') if project else ui_text('重新载入文件笔记')
        self.restore=btn(layout,self.reload_title,self.reload_note)
        self.restore.hide()
        self.timer=C.QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(550)
        self.timer.timeout.connect(self.flush)
        self.editor.textChanged.connect(self.pending)
        self.editor.installEventFilter(self)
        if project:self.open_project()

    def eventFilter(self,obj,event):
        if obj is self.editor and event.type()==C.QEvent.Type.FocusOut and self.timer.isActive():self.flush()
        return super().eventFilter(obj,event)
    def analyse(self):
        if self.fid is not None and self.flush(True):
            key=('project' if self.project else 'file',self.fid)
            launch(self.window() if hasattr(self.window(),'app') else self,1,analyse_key=key)

    def save_now(self):
        if self.flush(True) and not self.restore.isHidden():
            self.open_file(self.requested)
    def reload_note(self):
        if self.editor.toPlainText()!=self.original and not confirm(self,self.reload_title,ui_text('将放弃「')+self.name+ui_text('」未保存的草稿。需要保留时请先取消并导出。继续吗？')):return
        self.editor.setPlainText(self.original)
        self.open_file(self.requested)
    def pending(self):
        if self.loading:return
        self.state.setText(ui_text('正在记录…'))
        self.timer.start()
    def flush(self,notify=False):
        self.timer.stop()
        if self.fid is None:return True
        value=self.editor.toPlainText()
        if value==self.original:
            self.state.setText(ui_text('已保存'))
            return True
        try:
            db=self.conn
            if self.app.conn is not db or db.in_transaction:raise ValueError(ui_text('项目已切换或正在写入，请先导出笔记。'))
            with db:
                db.execute("BEGIN IMMEDIATE")
                memos_ui.A.ensure(db)
                sql=("update project set memo=? where rowid=? and coalesce(memo,'')=?" if self.project
                     else "update source set memo=? where id=? and coalesce(memo,'')=?")
                if db.execute(sql,(value,self.fid,self.base)).rowcount!=1:
                    raise ValueError(memos_ui.tr('项目 Memo 已在其他窗口修改。请先导出当前草稿。','Project memo changed elsewhere. Export this draft before reloading.') if self.project else ui_text('文件笔记已被其他窗口修改或文件已删除。草稿仍在，请先导出以免覆盖。'))
            self.original=self.base=value
            self.app.delete_backup=False
            self.state.setText(ui_text('已保存\u3000')+C.QTime.currentTime().toString('HH:mm:ss'))
            try:
                if self.project:refresh_project(self.app,self)
                else:note_sync(self.app,self.fid,value,self)
            except Exception:self.state.setText(ui_text('已保存，其他窗口重新打开后同步'))
            return True
        except Exception as err:
            self.restore.show()
            self.state.setText(ui_text('未保存 · ')+str(err))
            if notify:warn(self,err)
            return False
    def open_project(self):
        if self.app.conn is not self.conn or not self.conn:return False
        row=self.conn.execute('SELECT rowid FROM project LIMIT 1').fetchone()
        return self.open_file(row[0] if row else None)

    def open_file(self,fid):
        self.requested=fid
        if not self.flush():
            if self.fid!=fid:
                self.title.setText(ui_text('未保存的上一份草稿 · ')+self.name)
                self.editor.setReadOnly(True)
            return False
        self.editor.setReadOnly(False)
        self.restore.hide()
        if self.project:
            row=self.conn.execute("SELECT ?,coalesce(memo,'') FROM project WHERE rowid=?",(ui_text('项目 Memo'),fid)).fetchone()
        else:
            row=self.conn.execute("select name,coalesce(memo,'') from source where id=?",(fid,)).fetchone() if fid is not None else None
        if row and self.fid==fid and row==(self.name,self.base):
            if not self.project:self.title.setText(ui_text('文件笔记 · ')+self.name)
            return True
        self.fid=fid if row else None
        self.name,self.base=row or ('','')
        self.loading=True
        self.editor.setPlainText(self.base)
        self.original=self.editor.toPlainText()
        self.loading=False
        if self.project:
            self.state.setText(memos_ui.tr('自动保存到项目 Memo','Autosave to project memo'))
        else:
            self.title.setText(ui_text('文件笔记 · ')+self.name if row else ui_text('请先打开一份访谈'))
            self.title.setToolTip(self.name)
            self.state.setText(ui_text('自动保存到文件 Memo') if row else '')
        self.editor.setEnabled(bool(row))
        self.tools.set_note(('project' if self.project else 'file', fid) if row else None)
        return True
    def export(self):
        if self.fid is None:raise ValueError(ui_text('请先打开一份文件。'))
        base=re.sub(r'[\\/:*?"<>|]','_',Path(self.name).stem)+ui_text('-笔记')
        if self.project:
            base=Path(getattr(self.app,'project_name','') or 'QualCoder').stem+'-'+self.name
        title=memos_ui.tr('导出项目 Memo','Export project memo') if self.project else ui_text('导出文件笔记')
        path,fmt=W.QFileDialog.getSaveFileName(self,title,base,ui_text('Word (*.docx);;Markdown (*.md);;文本 (*.txt)'))
        if not path:return
        if not Path(path).suffix:
            path+=('.docx' if 'docx' in fmt else '.md' if '.md' in fmt else '.txt')
            if Path(path).exists() and not confirm(self,ui_text('覆盖已有文件'),path):return
        export_note(path,self.name,self.editor.toPlainText(),markdown=True)
        self.state.setText(ui_text('已导出 · ')+Path(path).name)

def manage_notebooks(window):
    app=window.app
    if not getattr(app,'conn',None):raise ValueError(ui_text('请先打开项目。'))
    d=W.QDialog(window)
    d.resize(890,590)
    d.app=app
    d.setWindowTitle(ui_text('文件笔记 · 与 Files 中的 Memo 同步'))
    lay=W.QVBoxLayout(d)
    split=W.QSplitter()
    lay.addWidget(split)
    files=W.QListWidget()
    split.addWidget(files)
    pad=FilePad(app)
    split.addWidget(pad)
    split.setSizes([295,570])
    for i,name,memo in app.conn.execute("select id,name,memo from source where fulltext is not null order by name collate nocase"):
        it=W.QListWidgetItem(('●  ' if (memo or '').strip() else '    ')+name)
        it.setData(ROLE,i)
        it.setToolTip(memo or '')
        files.addItem(it)
    def change(it,previous):
        if not it:return
        if not pad.open_file(it.data(ROLE)):
            with C.QSignalBlocker(files):files.setCurrentItem(previous)
            pad.requested=pad.fid
            pad.editor.setReadOnly(False)
            pad.title.setText(ui_text('未保存 · ')+pad.name)
            return
        if previous:
            n,m=app.conn.execute('select name,memo from source where id=?',(previous.data(ROLE),)).fetchone()
            previous.setText(('●  ' if (m or '').strip() else '    ')+n)
            previous.setToolTip(m or '')
    files.currentItemChanged.connect(change)
    files.setCurrentRow(0)
    btn(lay,ui_text('关闭'),d.accept)
    while True:
        d.exec()
        if pad.flush(True) or confirm(d,ui_text('放弃未保存的笔记'),ui_text('确认放弃草稿？取消后可返回导出。')):break
    d.deleteLater()

def notebook_menu(ui,window):
    action=G.QAction(ui_text('文件笔记…'),window)
    action.triggered.connect(lambda checked=False:safe(window,lambda:manage_notebooks(window)))
    ui.menuFiles_and_Cases.insertAction(ui.actionManage_files,action)
    action.setEnabled(ui.actionManage_files.isEnabled())
    ui.actionManage_files.changed.connect(lambda:action.setEnabled(ui.actionManage_files.isEnabled()))
    if hasattr(window,'confirm_leave_unsaved'):
        old=window.confirm_leave_unsaved
        def guard(tab_widgets=None):
            if tab_widgets is None or ui.tab_coding in tab_widgets:
                for host in ui.tab_coding.findChildren(W.QWidget):
                    if not getattr(host,'review_text_tree',False):continue
                    if not flush_side(host):return False
                    graph=getattr(host,'review_inline',None)
                    if graph and graph.has_unsaved_changes() and not confirm(window,ui_text('整理图尚未保存'),ui_text('离开将放弃整理图上的修改。取消后可点「保存整理」。')):return False
            return old(tab_widgets)
        window.confirm_leave_unsaved=guard

"""Compact organizer alongside the original Code text transcript."""
def code_scope(h):
    scope=as_scope(h.review_files.currentData())
    if scope==('current',0):
        if getattr(h,'review_pin',None) is not None:return ('file',h.review_pin)
        return ('file',h.file_['id']) if h.file_ else ('file',-1)
    return scope

def visible_tree(h):
    if not hasattr(h,'review_files'):return
    tree=h.ui.treeWidget
    scope=code_scope(h)
    important=h.review_important.isChecked()
    memo=h.review_memo.currentIndex()
    names=getattr(h,'show_codes_like_filter','').casefold()
    rule=count_rule(h)
    active=bool(scope or important or memo or rule[0])
    if not hasattr(h,'review_order'):return
    if not active and not h.review_filtered:
        with C.QSignalBlocker(tree):sort_code_tree(h,scoped_stats(h,scope)[1] if h.review_order.currentIndex()>=2 else {})
        return
    h.review_filtered=active
    ids=set()
    counts,first=scoped_stats(h,scope)
    empty_search=rule==(1,0)
    if empty_search:counts,_=scoped_stats(h,None)
    if scope:
        ids={scope[1]} if scope[0]=='file' else set(scope[1])
    lookup={c['cid']:c['name'] for c in h.codes}
    keep=set()
    group_counts=defaultdict(int)
    total=0
    with C.QSignalBlocker(tree):
        for cid,it in h.review_lookup.items():
            notes=h.review_notes.get(cid,[])
            if scope:notes=[n for n in notes if n[0] in ids]
            own=h.review_own.get(cid,'')
            star=cid in h.review_marks
            if scope:
                it.setText(2,preview(own,notes))
                it.setToolTip(2,tooltip(own,notes,star) or ui_text('点击添加 Memo'))
                it.setFont(0,font_for(tree.font(),own.strip() or notes,star))
            if scope or rule[0]:it.setText(3,str(counts.get(cid,0)))
            if not count_pass(rule,counts.get(cid,0)):continue
            if (scope and not empty_search and cid not in counts) or (important and not star) or not memos_ui.matches_memo(memo,own,notes):continue
            if names and names not in lookup.get(cid,'').casefold():continue
            total+=1
            while it:
                keep.add(it.text(1))
                if (scope or rule[0]) and it.text(1).startswith('catid:'):group_counts[it.text(1)]+=counts[cid]
                it=it.parent()
        iterator=W.QTreeWidgetItemIterator(tree)
        while iterator.value():
            it=iterator.value()
            iterator+=1
            k=it.text(1)
            category=k.startswith('catid:')
            emptycat=category and not (memo or important or names or rule[0]) and (not scope or single_file(scope))
            it.setHidden(k not in keep and not emptycat)
            if category and (scope or rule[0]):it.setText(3,str(group_counts[k]))
        if tree.currentItem() and tree.currentItem().isHidden():tree.setCurrentItem(None)
        sort_code_tree(h,first)
    h.review_files.setToolTip(h.review_files.currentText()+f"{ui_text(' · 匹配 ')}{total}{ui_text(' 个编码，保留上级路径')}")
    tree.headerItem().setToolTip(3,ui_text('所选范围内的引用次数，分类合计含下级匹配编码') if scope or rule[0] else ui_text('当前文件中的引用次数'))
    if scope:tree.headerItem().setToolTip(2,ui_text('编码本身及所选文件内的片段 Memo。点开查看全部文件中的记录。'))

def note_file_changed(h):
    if not hasattr(h,'review_pad'):return
    if hasattr(h,'review_nav') and not h.review_jumping:
        release_pin(h)
        clear_hits(h)
    fid=(h.file_ or {}).get('id')
    h.review_pad.open_file(fid)
    if h.review_files.currentIndex()==1 and not h.review_jumping:sync_inline(h)

def release_pin(h):
    if getattr(h,'review_pin',None) is not None:
        h.review_pin=None
        h.review_files.setItemText(1,ui_text('跟随当前文件'))

def select_scope(h):
    release_pin(h)
    change_tree_scope(h)

def focus_split(h):
    split=h.ui.splitter
    a,b,c=split.sizes()
    total=a+b+c
    note=min(c,int(total*.21))
    left=int((total-note)*.49)
    split.setSizes([left,total-note-left,note])
    height=sum(h.ui.leftsplitter.sizes())
    h.ui.leftsplitter.setSizes([min(155,height//5),max(200,height*4//5)])

def expand_note(h):
    h.review_tabs.setCurrentIndex(0)
    left,mid,right=h.ui.splitter.sizes()
    if right<60:
        width=max(220,int((mid+left)*.22))
        h.ui.splitter.setSizes([min(left,int((mid+left)*.38)),max(300,mid+left-max(230,min(left,int((mid+left)*.38)))-width),width])
    h.review_pad.editor.setFocus()

def pick_files(h):
    h.review_scope=code_scope(h)
    picker=SourcePicker(h)
    picker.mode.setCurrentIndex(1)
    picker.mode.hide()
    picker.setWindowTitle(ui_text('选择一个或多个访谈文件'))
    picker.ok.setText(ui_text('应用文件筛选'))
    try:
        if not picker.exec():return
        scope=picker.result_scope
        names=source_labels(picker.ix,scope)
    finally:picker.deleteLater()
    if len(scope[1])==1:scope=('file',scope[1][0])
    menu=h.review_files
    for i in range(menu.count()):
        if as_scope(menu.itemData(i))==scope:
            menu.setCurrentIndex(i)
            return
    menu.addItem(' + '.join(names.values()),scope)
    menu.setCurrentIndex(menu.count()-1)

def sync_inline(h,force=False):
    g=h.review_inline
    if not g or h.review_stack.currentWidget()!=g:return
    scope=code_scope(h)
    if g.has_unsaved_changes() and (force or g.review_scope!=scope):
        warn(h,ui_text('整理图暂留在原范围，请先保存或放弃图中修改。'))
        return
    if force or g.review_last_key is None or g.review_scope!=scope:
        combo=g.review_filter
        with C.QSignalBlocker(combo):
            combo.clear()
            combo.addItem(h.review_files.currentText(),scope)
        g.review_scope_index=0
        g.review_scope=scope
        with C.QSignalBlocker(g.review_star_only):g.review_star_only.setChecked(h.review_important.isChecked())
        with C.QSignalBlocker(g.review_memo_only):g.review_memo_only.setCurrentIndex(h.review_memo.currentIndex())
        g.review_load(None)
    else:
        g.review_star_only.setChecked(h.review_important.isChecked())
        g.review_memo_only.setCurrentIndex(h.review_memo.currentIndex())
    inline_status(h)

def inline_status(h):
    g=h.review_inline
    if g and h.review_stack.currentWidget()==g:
        filtered=g.review_star_only.isChecked() or g.review_memo_only.currentIndex() or count_rule(g)[0]
        title=g.review_match.text() if filtered else g.review_info.text()
        if not g.review_scope and not filtered:
            title=ui_text('全部文件 · 改名、编码 Memo 和分类层级对全项目生效')
        if g.review_scope!=code_scope(h):title=ui_text('整理图仍显示「')+g.review_filter.currentText()+ui_text('」，请先保存整理或刷新。')
        h.review_files.setToolTip(escape(title)+'<br>'+g.review_legend.text())
        refresh_details(h)

def change_tree_scope(h):
    clear_hits(h)
    h.review_filtered=True
    h.fill_code_counts_in_tree()
    sync_inline(h)

def clear_tree_scope(h):
    if active_graph(h):
        h.review_inline.review_categories_only.setChecked(False)
    release_pin(h)
    was_count=count_rule(h)[0]
    reset_order(h)
    for w in (h.review_important,h.review_memo,h.review_files):
        with C.QSignalBlocker(w):
            if isinstance(w,W.QCheckBox):w.setChecked(False)
            else:w.setCurrentIndex(0)
    h.clear_code_filter()
    change_tree_scope(h)
    if was_count and active_graph(h):change_lens(h.review_inline)

def inline_dirty(h):
    g=h.review_inline
    return g and g.has_unsaved_changes()

def reload_inline(h):
    if inline_dirty(h) and not confirm(h,ui_text('尚未保存的整理'),ui_text('要放弃图中未保存的修改并重新加载吗？')):return
    h.review_inline.review_draft.forget()
    h.review_inline._initial_model={}
    h.review_inline._changes_applied=True
    sync_inline(h,True)

def switch_workbench(h,graph_cls=None):
    if h.review_stack.currentWidget()==h.review_inline:
        if inline_dirty(h):
            raise ValueError(ui_text('请先点「保存整理」，或点「刷新」确认放弃图中修改。'))
        h.review_stack.setCurrentWidget(h.ui.treeWidget)
        h.review_actions.setCurrentIndex(0)
        view_layout(h,False)
        h.update_dialog_codes_and_categories([])
        refresh_details(h)
        return
    if getattr(h,'edit_mode',False):raise ValueError(ui_text('请先退出原文编辑模式。'))
    if h.review_inline is None:
        if graph_cls is None:from .review_organiser import CodeOrganiser as graph_cls
        g=graph_cls(h.app,h.parent_textEdit)
        g.setParent(h.review_stack,C.Qt.WindowType.Widget)
        g.ui.groupBox_header.hide()
        g.ui.gridLayout.setContentsMargins(0,0,0,0)
        g.review_workspace=h
        h.review_inline_line.addWidget(g.review_categories_only)
        g.review_categories_only.show()
        memos_ui.add_button(g,h.review_inline_line)
        setup_find(g,h.review_inline_line,True)
        g.scene.selectionChanged.connect(lambda:refresh_details(h))
        h.review_stack.addWidget(g)
        h.review_inline=g
    h.review_stack.setCurrentWidget(h.review_inline)
    h.review_actions.setCurrentIndex(1)
    view_layout(h,True)
    sync_inline(h,True)

def add_tree_node(h,category):
    if h.review_stack.currentWidget()==h.review_inline:
        g=h.review_inline
        (g.create_category if category else g.create_code)()
        inline_status(h)
        return
    before=set(h.review_lookup)
    old={c['catid'] for c in h.categories}
    current=h.ui.treeWidget.currentItem()
    key=current.text(1) if current else ''
    parent=int(key[6:]) if key.startswith('catid:') else None
    if category:h.code_tree.add_category(parent)
    else:h.code_tree.add_code(parent)
    added=({c['catid'] for c in h.categories}-old) if category else set(h.review_lookup)-before
    if not added:return
    k=('catid:' if category else 'cid:')+str(next(iter(added)))
    tree=h.ui.treeWidget
    found=tree.findItems(k,C.Qt.MatchFlag.MatchExactly|C.Qt.MatchFlag.MatchRecursive,1)
    if found:
        it=found[0]
        parent=it
        while parent:
            parent.setHidden(False)
            parent.setExpanded(True)
            parent=parent.parent()
        tree.setCurrentItem(it)
        tree.scrollToItem(it)

def locate_inline(h):
    g=h.review_inline
    ids=selection_ids(g)
    if len(ids)!=1:raise ValueError(ui_text('先在整理图上选中一个编码。'))
    jump_code(h,ids[0],1 if h.review_hit_cid==ids[0] else 0)

def inline_save(h):
    g=h.review_inline
    g.apply_model_changes()
    if not g.has_unsaved_changes():
        sync_inline(h)
        inline_status(h)

def start_workspace(h):
    u=h.ui
    setup_header(h)
    left=u.leftsplitter
    saved=left.sizes()
    wrap=W.QWidget()
    tree=left.replaceWidget(1,wrap)
    lay=W.QVBoxLayout(wrap)
    lay.setContentsMargins(0,0,0,0)
    lay.setSpacing(4)
    h.review_inline=None
    h.review_filtered=False
    line=box(lay)
    line.setSpacing(3)
    menu=W.QComboBox()
    h.review_files=menu
    menu.setMinimumContentsLength(4)
    menu.setSizeAdjustPolicy(W.QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
    menu.addItem(ui_text('全部文件'),None)
    menu.addItem(ui_text('跟随当前文件'),('current',0))
    for i,name in h.app.conn.execute("select id,name from source where fulltext is not null order by name collate nocase"):
        menu.addItem(name,('file',i))
    line.addWidget(menu,1)
    btn(line,ui_text('多选…'),lambda:pick_files(h))
    order_controls(h,line)
    h.review_important=W.QCheckBox(ui_text('★ 重要'))
    h.review_memo=memos_ui.memo_filter()
    h.review_important.setToolTip(ui_text('筛选标有 ★ 的编码。☆ 表示仅有重要片段。'))
    line.addWidget(h.review_important)
    line.addWidget(h.review_memo)
    h.review_important.toggled.connect(lambda _:safe(h,lambda:change_tree_scope(h)))
    h.review_memo.currentIndexChanged.connect(lambda _:safe(h,lambda:change_tree_scope(h)))
    btn(line,ui_text('重置'),lambda:clear_tree_scope(h))
    for i in range(line.count()):
        w=line.itemAt(i).widget()
        if isinstance(w,W.QPushButton):w.setFixedWidth(w.fontMetrics().horizontalAdvance(w.text())+18)
    stack=W.QStackedWidget()
    h.review_stack=stack
    stack.addWidget(tree)
    setup_actions(h,lay)
    lay.addWidget(stack,1)
    setup_side(h)
    left.setSizes(saved[:2] if min(saved[:2])>30 else [155,625])
    menu.currentIndexChanged.connect(lambda i:safe(h,lambda:select_scope(h)))
    menu.activated.connect(lambda i:safe(h,lambda:select_scope(h)) if getattr(h,'review_pin',None) is not None else None)
    u.lineEdit_code_filter.textChanged.connect(lambda s:safe(h,lambda:visible_tree(h)))
    note_file_changed(h)
    visible_tree(h)
    h.review_ui=WorkspaceKeys(h)

"""Read-only citation navigation and name search. Never turn navigation into a new marking."""

def setup_hits(h,layout):
    h.review_hit_bar=W.QWidget()
    layout.addWidget(h.review_hit_bar)
    bar=W.QHBoxLayout(h.review_hit_bar)
    bar.setContentsMargins(0,0,0,0)
    h.review_nav=W.QLabel()
    h.review_nav.setTextFormat(C.Qt.TextFormat.PlainText)
    bar.setSpacing(3)
    h.review_nav.setAlignment(C.Qt.AlignmentFlag.AlignCenter)
    h.review_nav.setMinimumWidth(h.review_nav.fontMetrics().horizontalAdvance('99/99')+4)
    h.review_nav.setSizePolicy(W.QSizePolicy.Policy.Ignored,W.QSizePolicy.Policy.Fixed)
    bar.addWidget(h.review_nav,1)
    h.review_reveal=btn(bar,ui_text('显示此编码'),lambda:reveal_hit(h),ui_text('清除阻挡该编码的筛选后定位'))
    h.review_reveal.hide()
    h.review_up=btn(bar,ui_text('↑上一处'),lambda:jump_code(h,h.review_hit_cid,-1),ui_text('上一处原文（全部访谈）'))
    h.review_down=btn(bar,ui_text('↓下一处'),lambda:jump_code(h,h.review_hit_cid,1),ui_text('下一处原文（全部访谈）'))
    for button in (h.review_up,h.review_down):
        button.setFixedWidth(button.fontMetrics().horizontalAdvance(button.text())+14)
    h.review_jumping=False
    h.review_auto=None
    h.review_pressed=None
    clear_hits(h)
    h.ui.plainTextEdit.selectionChanged.connect(lambda:setattr(h,'review_auto',None))
    h.ui.treeWidget.itemClicked.connect(lambda it,col:safe(h,lambda:click_code(h,it,col)))

def clear_hits(h,msg=None):
    if msg is None:msg=ui_text('单击编码名或双击图中编码，定位原文')
    h.review_hit_bar.setVisible(not msg.startswith(ui_text('单击编码')) and not msg.startswith(ui_text('手动选区')))
    g=active_graph(h)
    if g and g.review_target is not None:
        g.review_target=None
        g.ui.graphicsView.viewport().update()
    h.review_hit_cid=None
    h.review_hit_id=None
    h.review_nav.setText(msg)
    h.review_nav.setToolTip(msg)
    h.review_up.setEnabled(False)
    h.review_down.setEnabled(False)
    h.review_reveal.hide()

def span(h):
    c=h.ui.plainTextEdit.textCursor()
    return ((h.file_ or {}).get('id'),c.selectionStart(),c.selectionEnd())

def press_code(h,item,col):
    h.review_pressed=None
    if col not in (0,3):return
    key=item.text(1)
    if not hasattr(h,'review_nav') or not key.startswith('cid:') or h.ui.tabWidget.currentIndex()!=0:
        if col==0:h.fill_code_label_with_selected_code()
        return
    right=W.QApplication.mouseButtons() & C.Qt.MouseButton.RightButton
    manual=h.ui.plainTextEdit.textCursor().hasSelection() and span(h)!=h.review_auto
    if col==0 and manual and not right:
        clear_hits(h,ui_text('手动选区 · 已交给原有编码功能'))
        h.fill_code_label_with_selected_code()
        return
    h.fill_code_label_with_selected_code(navigate=True)
    if not right:h.review_pressed=key

def click_code(h,item,col):
    pressed=h.review_pressed
    h.review_pressed=None
    if col in (0,3) and pressed and pressed==item.text(1):
        jump_code(h,int(pressed[4:]))

def active_graph(h):
    g=h.review_inline
    return g if g and h.review_stack.currentWidget()==g else None

def hit_list(h,cid):
    return [r[:6] for r in excerpt_rows(h,cid)]

def record_hit(h,cid,hits,idx):
    ref=hits[idx]
    g=active_graph(h)
    if g:
        g.review_target=('code',cid)
        g.ui.graphicsView.viewport().update()
    h.review_hit_cid=cid
    h.review_hit_id=ref[0]
    h.review_auto=span(h)
    msg=f'{idx+1} / {len(hits)}　{ref[4]} · {ref[5]}'
    h.review_hit_bar.setVisible(len(hits)>1)
    h.review_nav.setText(f'{idx+1}/{len(hits)}')
    h.review_nav.setMinimumWidth(h.review_nav.fontMetrics().horizontalAdvance(h.review_nav.text())+8)
    h.review_nav.setToolTip(msg+f"{ui_text('\n原文位置 [')}{ref[2]}–{ref[3]}]")
    h.review_reveal.hide()
    h.review_up.setEnabled(len(hits)>1)
    h.review_down.setEnabled(len(hits)>1)

def jump_code(h,cid,step=0,target_ctid=None):
    if cid is None:return
    if getattr(h,'edit_mode',False):raise ValueError(ui_text('请先退出原文编辑模式。'))
    if h.ui.tabWidget.currentIndex()!=0:raise ValueError(ui_text('请先切到 Documents 查看原文。'))
    hits=hit_list(h,cid)
    if not hits:
        clear_hits(h,ui_text('所选范围没有该编码的直接引用'))
        return
    current=(h.file_ or {}).get('id')
    graph=active_graph(h)
    scope=graph.review_scope if graph else code_scope(h)
    allowed=({scope[1]} if scope[0]=='file' else set(scope[1])) if scope else None
    candidates=[i for i,r in enumerate(hits) if allowed is None or r[1] in allowed]
    idx=next((i for i in candidates if hits[i][1]==current),candidates[0] if candidates else 0)
    if target_ctid is not None:
        idx=next((i for i,r in enumerate(hits) if r[0]==target_ctid),None)
        if idx is None:
            refresh_details(h)
            raise ValueError(ui_text('这段编码已变化，请重新选择原文。'))
    elif step and h.review_hit_cid==cid:
        prev=next((i for i,r in enumerate(hits) if r[0]==h.review_hit_id),None)
        if prev is not None:idx=(prev+step)%len(hits)
    ctid,fid,a,b,name,_=hits[idx]
    edit=h.ui.plainTextEdit
    start=(h.file_ or {}).get('start',0)
    if current!=fid or a<start or b-start>=edit.document().characterCount():
        f=next((f for f in h.files if f['id']==fid),None)
        if not h.review_pad.flush(True):return
        if not f:
            # Keep the independent Documents filter intact, including its sort order.
            f=next((x for x in h.app.get_text_filenames([fid]) if x['id']==fid),None)
            if not f:raise ValueError(ui_text('无法打开 ')+name)
            with C.QSignalBlocker(h.ui.listWidget):
                h.files.append(f)
                item=W.QListWidgetItem(f['name'],h.ui.listWidget)
                item.setToolTip(ui_text('通过原文定位临时显示此文件'))
        full=h.app.conn.execute('select length(fulltext) from source where id=?',(fid,)).fetchone()[0]
        if current!=fid and current is not None and h.review_files.currentIndex()==1 and getattr(h,'review_pin',None) is None:
            h.review_pin=current
            h.review_files.setItemText(1,ui_text('暂时固定 · ')+h.file_['name'])
        h.review_jumping=True
        try:
            f.update(start=0,end=full,start_line=1)
            h.load_file(f)
        finally:
            h.review_jumping=False
            if (h.file_ or {}).get('id')==getattr(h,'review_pin',None):release_pin(h)
        if not h.file_ or h.file_['id']!=fid:raise ValueError(ui_text('无法打开 ')+name)
        start=h.file_['start']
    if not (0<=a-start<b-start<edit.document().characterCount()):
        raise ValueError(ui_text('原文位置已变化，未选中。请重新打开访谈。'))
    c=edit.textCursor()
    c.setPosition(b-start)
    c.setPosition(a-start,G.QTextCursor.MoveMode.KeepAnchor)
    raw=h.app.conn.execute('select seltext from code_text_visible where ctid=? and fid=? and cid=? and pos0=? and pos1=?',(ctid,fid,cid,a,b)).fetchone()
    if not raw or normal(raw[0])!=normal(c.selectedText()):
        raise ValueError(ui_text('编码位置与原文不一致，请重新核对。'))
    edit.setTextCursor(c)
    edit.setFocus()
    edit.centerCursor()
    record_hit(h,cid,hits,idx)

def follow_location(h,code):
    cid=code['cid']
    h.review_auto=span(h)
    hits=hit_list(h,cid)
    idx=next((i for i,r in enumerate(hits) if r[0]==code.get('ctid')),None)
    if idx is not None:record_hit(h,cid,hits,idx)
    else:clear_hits(h,ui_text('当前筛选范围以外的片段'))
    g=active_graph(h)
    node=next((t for t in view_nodes(g) if t.isVisible() and node_key(t)==('code',cid)),None) if g else h.review_lookup.get(cid)
    if node is None or (not g and node.isHidden()):
        h.review_hit_bar.show()
        h.review_nav.setText(ui_text('此编码在当前视图中不可见'))
        h.review_pending_code=dict(code)
        h.review_reveal.show()
        return True
    if not g:return False
    g.scene.clearSelection()
    node.setSelected(True)
    show_node(g,node)
    return True

def reveal_hit(h):
    if inline_dirty(h):raise ValueError(ui_text('请先保存整理图中的修改。'))
    code=h.review_pending_code
    clear_tree_scope(h)
    follow(h,code)

def show_node(o,t):
    v=o.ui.graphicsView
    o.review_target=node_key(t)
    rect=t.sceneBoundingRect()
    if v.transform().m11()<.7:v.resetTransform()
    point=rect.center()
    half=v.viewport().width()/(2*max(.01,v.transform().m11()))
    if rect.width()>half*2:point.setX(rect.left()+half-12)
    v.centerOn(point)
    v.viewport().update()

def paint_location(t,painter):
    if not t.scene() or getattr(t.scene().parent,'review_target',None)!=node_key(t):return
    painter.save()
    painter.setBrush(C.Qt.BrushStyle.NoBrush)
    for color,width in [('#fff7d0',5),('#dc4800',3)]:
        pen=G.QPen(G.QColor(color))
        pen.setCosmetic(True)
        pen.setWidth(width)
        painter.setPen(pen)
        painter.drawRect(t.boundingRect().adjusted(2,2,-2,-2))
    painter.restore()

def setup_find(o,panel,inline=False):
    o.review_target=None
    if getattr(o,'review_compact',False) and not inline:return
    row=panel if inline else box(panel)
    field=W.QLineEdit()
    o.review_query=field
    field.setPlaceholderText(ui_text('搜索编码或分类名称 · Ctrl+F'))
    field.setClearButtonEnabled(True)
    field.setMinimumWidth(110 if inline else 155)
    field.setMaximumWidth(400)
    row.addWidget(field,1)
    o.review_find=btn(row,ui_text('搜索'),lambda:find_node(o,0,True),ui_text('在当前图中按名称查找，按 Enter 跳到下一项'))
    o.review_prev=btn(row,ui_text('↑ 上一个'),lambda:find_node(o,-1,True))
    o.review_next=btn(row,ui_text('↓ 下一个'),lambda:find_node(o,1,True))
    o.review_result=W.QLabel(ui_text('在当前图中搜索'))
    o.review_result.setTextFormat(C.Qt.TextFormat.PlainText)
    o.review_result.setMinimumWidth(60 if inline else 75)
    o.review_result.setSizePolicy(W.QSizePolicy.Policy.Ignored,W.QSizePolicy.Policy.Fixed)
    row.addWidget(o.review_result,0 if inline else 2)
    if inline:
        field.setPlaceholderText(ui_text('搜索编码或分类'))
        field.setToolTip(ui_text('在当前整理图中搜索名称，Enter 下一项，Shift+Enter 上一项'))
        for b,title,tip in [(o.review_find,ui_text('搜索'),ui_text('搜索当前图中的编码或分类')),(o.review_prev,'↑',ui_text('上一个匹配项')),(o.review_next,'↓',ui_text('下一个匹配项'))]:
            b.setText(title)
            b.setToolTip(tip)
            b.setFixedWidth(b.fontMetrics().horizontalAdvance(title)+16)
        row.addStretch()
    def focus():
        field.setFocus()
        field.selectAll()
    hot=G.QShortcut(G.QKeySequence('Ctrl+F'),o)
    o.review_shortcut=hot
    hot.setContext(C.Qt.ShortcutContext.WidgetWithChildrenShortcut)
    hot.activated.connect(focus)
    field.returnPressed.connect(lambda:safe(o,lambda:find_node(o,-1 if W.QApplication.keyboardModifiers() & C.Qt.KeyboardModifier.ShiftModifier else 1,True)))
    field.textChanged.connect(lambda _:reset_find(o))
    reset_find(o)

def refresh_find(o):
    if hasattr(o,'review_query') and o.review_query.text().strip():find_node(o)

def reset_find(o):
    o.review_target=None
    o.ui.graphicsView.viewport().update()
    if hasattr(o,'review_query'):
        o.review_prev.setEnabled(False)
        o.review_next.setEnabled(False)
        o.review_result.setText(ui_text('按 Enter 搜索') if o.review_query.text().strip() else ui_text('在当前图中搜索'))
        o.review_result.setToolTip('')
        if getattr(o,'review_compact',False):
            o.review_result.setText('')
            o.review_result.hide()

def find_node(o,step=0,move=False):
    query=o.review_query.text().strip().casefold()
    if not query:
        reset_find(o)
        if move:o.review_query.setFocus()
        return
    if move and o.review_last_key is None and not view_nodes(o) and not o.has_unsaved_changes():
        o.review_load(None)
    hits=sorted((t for t in view_nodes(o) if t.isVisible() and query in t.code_or_cat['name'].casefold()),
                key=lambda t:(t.y(),t.x(),node_key(t)))
    prev=next((i for i,t in enumerate(hits) if node_key(t)==o.review_target),None)
    o.review_prev.setEnabled(len(hits)>1)
    o.review_next.setEnabled(len(hits)>1)
    if not hits:
        o.review_target=None
        msg=ui_text('当前图中没有匹配项，请检查筛选范围')
    elif not move and prev is None:
        o.review_target=None
        msg=f"{len(hits)}{ui_text(' 个匹配项 · 点搜索定位')}"
    else:
        i=(prev+step)%len(hits) if prev is not None else (len(hits)-1 if step<0 else 0)
        t=hits[i]
        if move:
            o.review_generation+=1
            show_node(o,t)
        typ=ui_text('编码') if node_key(t)[0]=='code' else ui_text('分类')
        msg=f"{i+1} / {len(hits)}　{typ} · {t.code_or_cat['name']}"
    o.review_result.setText(msg)
    if getattr(o,'review_compact',False):
        o.review_result.setText(ui_text('无匹配') if not hits else (f"{len(hits)}{ui_text(' 项')}" if not move and prev is None else f'{i+1}/{len(hits)}'))
        o.review_result.show()
    o.review_result.setToolTip(msg)
    o.ui.graphicsView.viewport().update()

"""Compact Code text workspace. The organiser and source editor retain their native controls."""

class GraphClock(C.QObject):
    def __init__(self,o):
        super().__init__(o)
        self.o=o
        self.bar=None
        self.stamp=W.QLabel(o)
        self.stamp.hide()
        self.stamp.setAttribute(C.Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        o.installEventFilter(self)
    def eventFilter(self,obj,event):
        typ=event.type()
        if obj==self.o and typ==C.QEvent.Type.Hide:
            self.stamp.hide()
        elif typ in (C.QEvent.Type.Show,C.QEvent.Type.Resize,C.QEvent.Type.LayoutRequest):
            self.sync()
        return False
    def sync(self):
        from PyQt6 import sip
        if sip.isdeleted(self.o) or sip.isdeleted(self.stamp):return
        if not self.o.isVisible() or not self.stamp.text():
            self.stamp.hide()
            return
        win=self.o.window()
        if not isinstance(win,W.QMainWindow):return
        bar=win.statusBar()
        if self.bar!=bar:
            self.bar=bar
            self.stamp.setParent(bar)
            self.o.destroyed.connect(self.stamp.deleteLater)
            bar.installEventFilter(self)
            bar.messageChanged.connect(self.sync)
        x=8
        if bar.currentMessage():x+=bar.fontMetrics().horizontalAdvance(bar.currentMessage())+15
        for w in bar.findChildren(W.QWidget,options=C.Qt.FindChildOption.FindDirectChildrenOnly):
            if w!=self.stamp and w.isVisible() and w.x()<x+15 and not isinstance(w,W.QSizeGrip):
                x=max(x,w.geometry().right()+16)
        self.stamp.adjustSize()
        self.stamp.move(x,max(0,(bar.height()-self.stamp.height())//2))
        self.stamp.setVisible(x+self.stamp.width()<bar.width()-18)
        self.stamp.raise_()

def install_stamp(o):
    o.review_clock=GraphClock(o)
    o.review_stamp=o.review_clock.stamp

def setup_header(h):
    u=h.ui
    host=u.groupBox
    u.line.hide()
    host.setFixedHeight(35)
    outer=W.QHBoxLayout(host)
    outer.setContentsMargins(0,0,0,0)
    scroll=W.QScrollArea()
    scroll.setFrameShape(W.QFrame.Shape.NoFrame)
    scroll.setVerticalScrollBarPolicy(C.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    scroll.setWidgetResizable(True)
    outer.addWidget(scroll)
    content=W.QWidget()
    line=W.QHBoxLayout(content)
    line.setSpacing(3)
    line.setContentsMargins(1,0,1,0)
    groups=['widget_coder','pushButton_annotate pushButton_show_annotations pushButton_coding_memo pushButton_show_memos pushButton_mark_speakers pushButton_default_new_code_color pushButton_font pushButton_right_side_pane',
            'label_search_regex lineEdit_search checkBox_search_case label_search_case_sensitive checkBox_search_all_files label_search_all_files pushButton_previous pushButton_next label_search_totals',
            'pushButton_auto_code pushButton_auto_code_frag_this_file pushButton_auto_code_surround pushButton_auto_code_undo checkBox_auto_regex',
            'pushButton_edit pushButton_undo_edit label_exports comboBox_export','pushButton_help pushButton_delete_all_codes']
    for i,group in enumerate(groups):
        if i:
            sep=W.QFrame()
            sep.setFrameShape(W.QFrame.Shape.VLine)
            sep.setFixedSize(9,20)
            line.addWidget(sep)
        for name in group.split():
            w=getattr(u,name)
            hidden=w.isHidden()
            width=w.width()
            if name=='widget_coder':width=156
            if name=='lineEdit_search':width=160
            if name=='checkBox_auto_regex':width=w.sizeHint().width()+4
            if name=='label_search_totals':width=72
            w.setFixedSize(width,min(w.height(),30))
            line.addWidget(w)
            w.setVisible(not hidden)
    line.addStretch()
    scroll.setWidget(content)
    h.review_header=scroll
    h.review_header_line=line
    u.pushButton_right_side_pane.setToolTip(ui_text('展开或收起右栏 · 文件笔记、项目 Memo'))
    u.pushButton_help.setToolTip(u.pushButton_help.toolTip()+ui_text('\u3000H 隐藏或显示工具栏'))

class WorkspaceKeys(C.QObject):
    def __init__(self,h):
        super().__init__(h)
        self.h=h
        self.resize_timer=C.QTimer(self)
        self.resize_timer.setSingleShot(True)
        self.resize_timer.timeout.connect(self.fit_tree)
        self.initial=C.QTimer(self)
        self.initial.setSingleShot(True)
        self.initial.timeout.connect(self.arrange)
        self.ready=False
        W.QApplication.instance().installEventFilter(self)
        self.fit()
        if h.isVisible():self.initial.start(0)
        self.resize_timer.start(0)
    def arrange(self):
        h=self.h
        u=h.ui
        if self.ready or not h.isVisible():return
        w=sum(u.splitter.sizes())
        height=sum(u.leftsplitter.sizes())
        if w<600 or height<220:return
        self.ready=True
        view_layout(h,bool(active_graph(h)))
        self.resize_timer.start(0)
    def fit_tree(self):
        from PyQt6 import sip
        tree=self.h.ui.treeWidget
        if sip.isdeleted(tree) or not tree.isVisible():return
        width=tree.viewport().width()-2
        if width<290:return
        widths=[tree.columnWidth(i) for i in (0,2,3)]
        if sum(widths)<=width and widths!=getattr(self,'last_fit',None):return
        count=max(tree.fontMetrics().horizontalAdvance('Count')+18,60)
        memo=min(max(tree.columnWidth(2),int(width*.23)),int(width*.28))
        previous=getattr(tree,'_qc_restoring_tree_widths',False)
        tree._qc_restoring_tree_widths=True
        try:
            for i,n in [(0,width-count-memo),(2,memo),(3,count)]:tree.setColumnWidth(i,n)
            self.last_fit=[tree.columnWidth(i) for i in (0,2,3)]
        finally:tree._qc_restoring_tree_widths=previous
    def fit(self):
        h=self.h
        box=h.ui.groupBox
        extra=h.review_header.horizontalScrollBar().sizeHint().height() if box.width()<h.review_header_line.minimumSize().width()+4 else 0
        box.setFixedHeight(35+extra)
    def eventFilter(self,obj,event):
        typ=event.type()
        h=self.h
        if not self.ready and obj==h.ui.splitter and typ in (C.QEvent.Type.Resize,C.QEvent.Type.Show):
            self.initial.start(0)
        if typ in (C.QEvent.Type.Resize,C.QEvent.Type.Show) and obj==h.ui.groupBox:
            self.fit()
        if typ in (C.QEvent.Type.Resize,C.QEvent.Type.Show) and obj==h.ui.treeWidget:
            self.resize_timer.start(0)
        if typ not in (C.QEvent.Type.KeyPress,C.QEvent.Type.ShortcutOverride):return False
        if event.key()!=C.Qt.Key.Key_H or event.modifiers()!=C.Qt.KeyboardModifier.NoModifier:return False
        if not isinstance(obj,W.QWidget) or (obj!=h and not h.isAncestorOf(obj)):return False
        if obj.window()!=h.window() or not h.isVisible() or getattr(h,'edit_mode',False):return False
        if isinstance(obj,(W.QLineEdit,W.QAbstractSpinBox,W.QComboBox)):return False
        if isinstance(obj,(W.QPlainTextEdit,W.QTextEdit)) and not obj.isReadOnly():return False
        if typ==C.QEvent.Type.KeyPress and not event.isAutoRepeat():
            h.ui.groupBox.setHidden(not h.ui.groupBox.isHidden())
        event.accept()
        return True

def setup_actions(h,layout):
    u=h.ui
    h.review_actions=stack=W.QStackedWidget()
    bottom=box(layout)
    bottom.setSpacing(3)
    bottom.addWidget(stack,1)
    for graph in (False,True):
        bar=W.QToolBar()
        bar.setMovable(False)
        bar.setFloatable(False)
        bar.setToolButtonStyle(C.Qt.ToolButtonStyle.ToolButtonTextOnly)
        bar.setStyleSheet('QToolBar{border:0;spacing:2px} QToolButton{padding:3px 2px;border:1px solid palette(mid);border-radius:3px;} QToolButton:hover{background:palette(midlight)}')
        if graph:
            page=W.QWidget()
            stack.addWidget(page)
            line=h.review_inline_line=W.QHBoxLayout(page)
            line.setContentsMargins(0,0,0,0)
            line.setSpacing(3)
            bar.setSizePolicy(W.QSizePolicy.Policy.Preferred,W.QSizePolicy.Policy.Fixed)
            line.addWidget(bar)
        else:stack.addWidget(bar)
        def action(text,fn,tip=''):
            a=bar.addAction(text)
            a.setToolTip(tip or text)
            a.triggered.connect(lambda checked=False:safe(h,fn))
            return a
        action(ui_text('编码树') if graph else ui_text('整理图'),lambda:switch_workbench(h),ui_text('切换编码树和整理图'))
        action(ui_text('＋编码'),lambda:add_tree_node(h,False))
        action(ui_text('＋分类'),lambda:add_tree_node(h,True))
        if graph:
            action(ui_text('保存整理'),lambda:inline_save(h),ui_text('核对更改后保存。编码名称与层级对全项目生效。'))
            action(ui_text('合并'),lambda:canvas_selection(h.review_inline))
            action(ui_text('适应窗口'),lambda:h.review_inline.fit_and_center_view(),ui_text('缩放并居中显示整张整理图'))
            action(ui_text('刷新'),lambda:reload_inline(h))
            h.review_tidy_action=action(ui_text('刷新并整理'),lambda:refresh_and_tidy(h.review_inline),ui_text('重新排列当前图的节点和连线。保留筛选、缩放及未保存的修改。'))
        else:
            u.groupBox_coding_buttons.setFixedWidth(max(x.geometry().right()+3 for x in u.groupBox_coding_buttons.findChildren(W.QWidget)))
            native=bar.addWidget(u.groupBox_coding_buttons)
            native.setVisible(True)
    stack.setFixedHeight(max(32,stack.sizeHint().height()))
    stack.setCurrentIndex(0)
    setup_hits(h,bottom)

def setup_side(h):
    u=h.ui
    sizes=u.splitter.sizes()
    pane=W.QWidget()
    pane.setMinimumWidth(220)
    old=u.splitter.replaceWidget(2,pane)
    side=W.QVBoxLayout(pane)
    side.setContentsMargins(0,0,0,0)
    side.setSpacing(4)
    tabs=h.review_tabs=W.QTabWidget()
    tabs.setStyleSheet('QTabBar::tab {padding:5px 7px;}')
    side.addWidget(tabs,1)
    h.review_pad=FilePad(h.app)
    tabs.addTab(h.review_pad,ui_text('文件笔记'))
    old.setParent(pane)
    old.hide()
    h.review_project=FilePad(h.app,project=True)
    tabs.addTab(h.review_project,ui_text('项目 Memo'))
    def show_project(i):
        previous=h.review_pad if i==1 else h.review_project
        if not previous.flush(True):
            with C.QSignalBlocker(tabs):tabs.setCurrentWidget(previous)
            return
        if i==1:h.review_project.open_project()
    tabs.currentChanged.connect(show_project)
    mid=h.review_center=DetailSplit(C.Qt.Orientation.Vertical)
    text=u.splitter.replaceWidget(1,mid)
    mid.addWidget(text)
    panel=h.review_details=DetailBrowser(h)
    panel.setOpenLinks(False)
    panel.setOpenExternalLinks(False)
    panel.setAccessibleName(ui_text('编码详情与原文'))
    panel.setPlaceholderText(ui_text('选择编码或分类查看详情，单击原文可跳转到访谈。'))
    panel.document().setDocumentMargin(8)
    panel.anchorClicked.connect(lambda url:safe(h,lambda:open_excerpt(h,url)))
    mid.addWidget(panel)
    mid.setCollapsible(0,False)
    mid.setCollapsible(1,True)
    mid.splitterMoved.connect(mid.handle_state)
    mid.setStretchFactor(0,1)
    mid.setStretchFactor(1,0)
    u.splitter.setSizes(sizes if sizes[2]>0 else [680,840,380])
    u.treeWidget.itemSelectionChanged.connect(lambda:refresh_details(h))
    u.treeWidget.currentItemChanged.connect(lambda *_:refresh_details(h))
    refresh_details(h)

def code_name_for(h,cid):
    return next((c['name'] for c in h.codes if c['cid']==cid),'')

def copy_code_action(menu,name,choice=False):
    action=menu.addAction(name.replace('&','&&') if choice else ui_text('复制编码名称'))
    action.setProperty('review_copy',True)
    action.setEnabled(bool(name))
    action.triggered.connect(lambda checked=False:W.QApplication.clipboard().setText(name))
    return action

def copy_codes_at(menu,h,pos):
    ids={r['cid'] for r in h.code_text if r['pos0']<=pos<r['pos1']}
    names=sorted(c['name'] for c in h.codes if c['cid'] in ids)
    sub=menu.addMenu(ui_text('复制编码名称')) if len(names)>1 else menu
    for name in names:copy_code_action(sub,name,sub!=menu)

def excerpt_rows(h,cid):
    """One link per visible coding. A shared case range must not duplicate a reference."""
    db=h.app.conn
    links=defaultdict(list)
    for fid,a,b,caseid,name in db.execute('''select l.fid,l.pos0,l.pos1,c.caseid,c.name
            from case_text l join cases c on c.caseid=l.caseid
            where l.pos0 is not null and l.pos1 is not null'''):
        links[fid].append((a,b,caseid,name))
    def natural(name):
        return tuple(int(x) if i%2 else x.casefold() for i,x in enumerate(re.split(r'(\d+)',name)))
    result=[]
    for row in db.execute('''select t.ctid,t.fid,t.pos0,t.pos1,s.name,c.name,t.seltext,t.memo,t.owner
            from code_text_visible t join source s on s.id=t.fid join code_name c on c.cid=t.cid
            where t.cid=? and s.fulltext is not null''',(cid,)):
        _,fid,start,end,filename=row[:5]
        group=tuple(sorted({(i,name) for a,b,i,name in links[fid] if a<=start and end<=b}))
        label='、'.join(name for i,name in group) or filename
        result.append((*row,group,label))
    return sorted(result,key=lambda r:(natural(r[10]),r[9],natural(r[4]),r[1],r[2],r[3],r[0]))

def open_excerpt(h,url):
    parent=re.fullmatch(r'parent:(cat|code)/(-?\d+)',url.toString())
    if parent:
        graph=active_graph(h)
        if graph:
            key=(parent[1],int(parent[2]))
            # Keep the original detail and text selection, including all other breadcrumbs.
            with C.QSignalBlocker(graph.scene):
                reveal_name(graph,key,graph.review_model)
        return
    match=re.fullmatch(r'ref:(\d+)/(\d+)',url.toString())
    if match:jump_code(h,int(match[1]),target_ctid=int(match[2]))

def refresh_details(h):
    from PyQt6 import sip
    if sip.isdeleted(h) or not hasattr(h,'review_details') or sip.isdeleted(h.review_details) or h.review_jumping:return
    db=h.app.conn
    if not db:return
    try:db.in_transaction
    except sqlite3.ProgrammingError:return
    graph=active_graph(h)
    info=[]
    if graph:
        if sip.isdeleted(graph.scene):return
        for t in graph.scene.selectedItems():
            x=getattr(t,'code_or_cat',None)
            if x:info.append((x.get('cid'),x['name'],x.get('memo')))
    else:
        t=h.ui.treeWidget.currentItem()
        if t and not t.isHidden():
            key=t.text(1)
            if key.startswith('cid:'):
                cid=int(key[4:])
                info.append((cid,code_name_for(h,cid),h.review_own.get(cid)))
            elif key.startswith('catid:'):
                info.extend((None,x['name'],x.get('memo')) for x in h.categories if x['catid']==int(key[6:]))
    panel=h.review_details
    dark=panel.palette().base().color().lightness()<128
    ink,muted=('#96d3ff','#b5bfca') if dark else ('#145c91','#536375')
    def fmt(s):
        return escape(s or '').replace('\n','<br>')
    panel.targets={}
    panel.summary_targets={}
    paths=name_index(h.app,graph.review_model if graph else []) if info else {}
    def memo(cid,ctid,s,ref=None):
        key=f'note:{cid}/{ctid}'
        panel.targets[key]=(cid,ctid,s or '',ref)
        if (s or '').strip():
            panel.summary_targets[key]=(('code',cid),('excerpt',ctid) if ctid else ('code',cid),s)
        text=fmt((s or '').strip()) or ui_text('暂无')
        prefix=ui_text('片段 Memo：') if ctid else '<b>Memo：</b>'
        colour=muted if ctid else panel.palette().text().color().name()
        return f'''<a href="{key}{ui_text('" title="双击编辑，离开输入框自动保存" style="color:')}{colour};text-decoration:none">{prefix}{text}</a>'''
    out=[]
    for cid,name,note in info:
        if out:out.append('<hr>')
        heading='Code' if cid is not None else 'Category'
        line=memo(cid,0,note) if cid is not None else '<b>Memo：</b>'+(fmt(note) or ui_text('暂无'))
        if cid is None and (note or '').strip():
            cat=next((k for k,x in paths.items() if k[0]=='cat' and x['name']==name),None)
            if cat:
                anchor=f'cat-note:{cat[1]}'
                panel.summary_targets[anchor]=(cat,cat,note)
                line=f'<a href="{anchor}" style="color:{muted};text-decoration:none">{line}</a>'
        out.append(f'<b>{heading}：</b>{fmt(name)}<br>')
        if cid is not None:
            parent=model_parent(paths.get(('code',cid),{}))
            separator=f'&nbsp; <b style="color:{ink}">&gt;&gt;</b> &nbsp;'
            crumbs=[]
            for k in path_keys(paths,parent):
                title=fmt(paths[k]['name'].strip())
                if graph:
                    title=f'<a href="parent:{k[0]}/{k[1]}" style="color:{ink}">{title}</a>'
                crumbs.append(title)
            trail=separator.join(crumbs) or ui_text('暂无')
            label=memos_ui.tr('隶属','Parent')
            out.append(f'<span style="color:{muted}"><b>{label}：</b>{trail}</span><br>')
        out.append(line)
        if cid is None:continue
        if cid<0:
            out.append(ui_text('<br>新编码及其 Memo 将在「保存整理」时一起写入项目。'))
            continue
        refs=excerpt_rows(h,cid)
        count=str(len(refs))+ui_text(' 段') if refs else ui_text('暂无')
        out.append(f'<p style="margin:7px 0 0"><b>Excerpts：</b>{count}</p>')
        last=None
        for n,(ctid,fid,a,b,filename,_,quote,remark,owner,group,label) in enumerate(refs,1):
            key=group or fid
            if key!=last:
                out.append(f'<p style="margin:6px 0 0;color:{muted}"><b>{fmt(label)}</b></p>')
                last=key
            source=fmt(filename)+' · ' if group else ''
            title=escape(f"{filename} · {owner}{ui_text(' · 点击定位原文')}")
            out.append(f'<p style="margin:3px 0 6px"><a href="ref:{cid}/{ctid}" title="{title}" style="color:{ink};text-decoration:none">{n} · {source}{fmt(quote)}</a>'
                       f'<br>{memo(cid,ctid,remark,(fid,a,b,owner,quote))}</p>')
    html=''.join(out)
    if getattr(panel,'last_html',None)!=html:
        selection=tuple(cid for cid,_,_ in info)
        top=panel.verticalScrollBar().value() if getattr(panel,'last_selection',None)==selection else 0
        panel.last_selection=selection
        panel.last_html=html
        panel.setHtml(html)
        panel.verticalScrollBar().setValue(top)
    if info and h.review_hit_cid is not None and not any(cid==h.review_hit_cid for cid,_,_ in info):
        clear_hits(h)

"""Display order and direct excerpt counts shared by both views."""
class RankedItem(W.QTreeWidgetItem):
    def __lt__(self,other):
        tree=self.treeWidget()
        if tree and tree.sortColumn()==0 and hasattr(self,'review_rank') and hasattr(other,'review_rank'):
            return self.review_rank<other.review_rank
        return super().__lt__(other)

def order_owner(o):
    return getattr(o,'review_workspace',o)

def count_rule(o):
    host=order_owner(o)
    if not hasattr(host,'review_compare'):return (0,1)
    return host.review_compare.currentIndex(),host.review_limit.value()

def count_pass(rule,n):
    op,k=rule
    return (True,n==k,n>=k,n>k)[op]

def order_controls(h,line):
    order=h.review_order=W.QComboBox()
    order.addItems([ui_text('名称 ↑'),ui_text('名称 ↓'),ui_text('首次出现 ↑'),ui_text('首次出现 ↓')])
    order.setToolTip(ui_text('同级排序 · 名称按中文拼音，首次出现按文件名和原文位置。↑ 正序，↓ 倒序。'))
    op=h.review_compare=W.QComboBox()
    op.addItems([ui_text('段数不限'),ui_text('恰好'),ui_text('至少'),ui_text('多于')])
    op.setToolTip(ui_text('按当前筛选范围内直接标记的原文段数筛选。至少 2 段包含 2 段，多于 2 段从 3 段开始。'))
    n=h.review_limit=W.QSpinBox()
    n.setRange(0,9999999)
    n.setValue(1)
    n.setToolTip(memos_ui.tr('恰好 0 段查找全项目没有文本引用的编码。','Exactly 0 finds codes with no text references anywhere in the project.'))
    n.setSuffix(ui_text(' 段'))
    n.setKeyboardTracking(False)
    n.setFixedWidth(n.fontMetrics().horizontalAdvance(ui_text('999 段'))+26)
    n.hide()
    for control in (order,op,n):line.addWidget(control)
    def changed():
        n.setVisible(op.currentIndex()!=0)
        n.setFixedWidth(n.fontMetrics().horizontalAdvance(str(max(n.value(),99))+ui_text(' 段'))+27)
        if hasattr(h,'review_files'):
            clear_hits(h)
            h.review_filtered=True
            h.fill_code_counts_in_tree()
            graph=active_graph(h)
        else:graph=h
        if graph:
            change_lens(graph)
            if hasattr(h,'review_files'):inline_status(h)
    op.currentIndexChanged.connect(lambda _:safe(h,changed))
    n.valueChanged.connect(lambda _:safe(h,changed))
    order.currentIndexChanged.connect(lambda _:safe(h,changed))

def reset_order(h):
    for w in (h.review_compare,h.review_limit):
        with C.QSignalBlocker(w):
            if w==h.review_compare:w.setCurrentIndex(0)
            else:w.setValue(1)
    h.review_limit.hide()

def scoped_stats(h,scope):
    ids=None if not scope else {scope[1]} if scope[0]=='file' else set(scope[1])
    stats=defaultdict(int)
    first={}
    def natural(s):
        return tuple(int(x) if i%2 else x.casefold() for i,x in enumerate(re.split(r'(\d+)',s)))
    for cid,fid,name,n,pos in h.app.conn.execute('''select t.cid,t.fid,s.name,count(*),min(t.pos0)
            from code_text_visible t join source s on s.id=t.fid group by t.cid,t.fid'''):
        if ids is not None and fid not in ids:continue
        stats[cid]+=n
        key=(natural(name),fid,pos)
        first[cid]=min(first.get(cid,key),key)
    return stats,first

def node_ranks(nodes,first,order):
    # Use earliest descendant for a category. A code's position is its own first reference.
    collator=C.QCollator(C.QLocale('zh_CN'))
    collator.setNumericMode(True)
    collator.setCaseSensitivity(C.Qt.CaseSensitivity.CaseInsensitive)
    keys={}
    for key,(name,parent) in nodes.items():
        if key[0]!='code' or key[1] not in first:continue
        pos=first[key[1]]
        keys[key]=pos
        seen={key}
        while parent in nodes and parent not in seen:
            seen.add(parent)
            if parent[0]=='cat':keys[parent]=min(keys.get(parent,pos),pos)
            parent=nodes[parent][1]
    names=sorted(nodes,key=lambda k:(collator.sortKey(nodes[k][0]),k),reverse=bool(order%2))
    if order>=2:
        names=sorted((k for k in names if k in keys),key=keys.get,reverse=order==3)+[k for k in names if k not in keys]
    return {key:i for i,key in enumerate(names)}

def sort_code_tree(h,first):
    tree=h.ui.treeWidget
    items={}
    nodes={}
    def key(t):
        kind,i=t.text(1).split(':',1)
        return ('code' if kind=='cid' else 'cat',int(i))
    it=W.QTreeWidgetItemIterator(tree)
    while it.value():
        t=it.value()
        it+=1
        if not t.text(1).startswith(('cid:','catid:')):continue
        k=key(t)
        items[k]=t
        nodes[k]=(t.text(0),key(t.parent()) if t.parent() else None)
    ranks=node_ranks(nodes,first,h.review_order.currentIndex())
    for k,t in items.items():t.review_rank=ranks[k]
    tree.sortItems(0,C.Qt.SortOrder.AscendingOrder)

def sorted_nodes(o,visible):
    host=order_owner(o)
    order=host.review_order.currentIndex()
    entries={}
    by_key={node_key(t):t for t in visible}
    for k,t in by_key.items():
        x=t.code_or_cat
        if k[0]=='cat':parent=('cat',x.get('supercatid'))
        elif x.get('supercid') is not None:parent=('code',x['supercid'])
        else:parent=('cat',x.get('catid'))
        entries[k]=(x['name'],parent)
    first={}
    if order>=2:
        if not o.review_scope or o.review_scope[0] in ('file','multi_file'):
            _,first=scoped_stats(host,o.review_scope)
        else:
            for r in o.review_ix.filter(o.review_scope):
                pos=(tuple(int(x) if i%2 else x.casefold() for i,x in enumerate(re.split(r'(\d+)',r['filename']))),r['fid'],r['pos0'])
                cid=r['cid']
                first[cid]=min(pos,first.get(cid,pos))
    ranks=node_ranks(entries,first,order)
    groups=defaultdict(list)
    for k in sorted(entries,key=ranks.get):
        parent=entries[k][1]
        groups[parent if parent in entries else None].append(k)
    seen=set()
    result=[]
    todo=list(reversed(groups[None]))
    while todo:
        k=todo.pop()
        if k in seen:continue
        seen.add(k)
        result.append(by_key[k])
        todo.extend(reversed(groups[k]))
    return result+[t for k,t in by_key.items() if k not in seen]

"""Code text layouts and in-place editing of code and excerpt notes."""
class DetailHandle(W.QSplitterHandle):
    def paintEvent(self,event):
        if self.splitter().sizes()[-1]:
            super().paintEvent(event)
            return
        p=G.QPainter(self)
        p.setRenderHint(G.QPainter.RenderHint.Antialiasing)
        x=self.width()//2
        p.setPen(C.Qt.PenStyle.NoPen)
        p.setBrush(self.palette().midlight())
        p.drawRoundedRect(x-28,0,56,self.height(),6,6)
        p.setPen(G.QPen(self.palette().text(),2))
        p.drawLine(x-6,11,x,5)
        p.drawLine(x,5,x+6,11)
        p.end()
    def mousePressEvent(self,event):
        if event.button()==C.Qt.MouseButton.LeftButton and not self.splitter().sizes()[-1] and abs(event.position().x()-self.width()/2)<32:
            self.splitter().expand()
            event.accept()
            return
        super().mousePressEvent(event)

class DetailSplit(W.QSplitter):
    def createHandle(self):
        return DetailHandle(self.orientation(),self)
    def handle_state(self,*args):
        last=self.sizes()[-1]
        if last:self.expanded_height=last
        self.setHandleWidth(5 if last else 17)
        self.handle(1).setToolTip(ui_text('拖到底部收起编码详情') if last else ui_text('点击箭头展开编码详情，或向上拖动'))
        self.handle(1).update()
    def expand(self):
        total=self.height()-5
        height=min(getattr(self,'expanded_height',210),int(total*.6))
        self.setSizes([total-height,height])
        self.handle_state()

def view_layout(h,graph):
    u=h.ui
    mid=h.review_center
    if not hasattr(h,'review_sizes'):h.review_sizes={}
    if hasattr(h,'review_mode') and h.review_mode!=graph:
        h.review_sizes[h.review_mode]=(u.splitter.sizes(),u.leftsplitter.sizes(),mid.sizes()[-1])
    h.review_mode=graph
    width=sum(u.splitter.sizes())
    height=sum(u.leftsplitter.sizes())
    if graph in h.review_sizes:
        cols,rows_,detail=h.review_sizes[graph]
    else:
        right=max(225,int(width*.145))
        if h.review_sizes:right=u.splitter.sizes()[2]
        left=max(575,int(width*.50 if graph else width*.26))
        left=min(left,max(350,width-right-400))
        cols=[left,max(1,width-left-right),right]
        top=max(135,int(height*(.17 if graph else .28)))
        rows_=[top,max(1,height-top)]
        detail=max(165,int(mid.height()*.17)) if graph else 0
    u.splitter.setSizes(cols)
    u.leftsplitter.setSizes(rows_)
    mid.setSizes([max(1,mid.height()-detail-5),detail])
    mid.handle_state()
    h.right_pane_size=cols[2] or max(230,int(width*.145))
    if hasattr(h,'review_ui'):h.review_ui.resize_timer.start(0)

class MemoInput(W.QPlainTextEdit):
    def __init__(self,panel):
        super().__init__(panel.viewport())
        self.panel=panel
        self.hide()
        self.setTabChangesFocus(True)
        self.setPlaceholderText(ui_text('输入 Memo，点击外部自动保存。Ctrl+Enter 完成，Esc 取消。'))
        self.setToolTip(self.placeholderText())
        self.busy=False
    def keyPressEvent(self,e):
        if e.key()==C.Qt.Key.Key_Escape:
            self.hide()
            return
        if e.key() in (C.Qt.Key.Key_Enter,C.Qt.Key.Key_Return) and e.modifiers() & C.Qt.KeyboardModifier.ControlModifier:
            self.finish()
            return
        super().keyPressEvent(e)
    def focusOutEvent(self,e):
        super().focusOutEvent(e)
        if e.reason()!=C.Qt.FocusReason.PopupFocusReason:self.finish()
    def finish(self):
        if self.busy or self.isHidden():return
        self.busy=True
        try:
            value=self.toPlainText()
            if value!=self.original:
                store_detail(self,value)
            self.hide()
        except Exception as exc:
            warn(self.panel,str(exc)+ui_text('\n草稿保留在输入框中，可复制后按 Esc 取消。'))
            self.setFocus()
        finally:self.busy=False

class DetailBrowser(W.QTextBrowser):
    def __init__(self,h):
        super().__init__()
        self.host=h
        self.editor=MemoInput(self)
        self.targets={}
        self.summary_targets={}
    def contextMenuEvent(self,event):
        target=self.summary_targets.get(self.anchorAt(event.pos()))
        if not target:
            return super().contextMenuEvent(event)
        node,key,body=target
        menu=self.createStandardContextMenu(event.pos())
        first=next(iter(menu.actions()),None)
        action=memos_ui.summary_action(menu,self.host,node,[(key,body,False)],active_graph(self.host))
        menu.insertAction(first,action)
        menu.exec(event.globalPos())
        menu.deleteLater()
    def mouseDoubleClickEvent(self,event):
        target=self.targets.get(self.anchorAt(event.position().toPoint()))
        if target and event.button()==C.Qt.MouseButton.LeftButton:
            event.accept()
            safe(self,lambda:self.begin_note(target,event.position().toPoint()))
            return
        super().mouseDoubleClickEvent(event)
    def begin_note(self,target,pt):
        h=self.host
        if getattr(h,'edit_mode',False):raise ValueError(ui_text('请先退出原文编辑模式。'))
        cid,ctid,value,ref=target
        if ctid and ref[3]!=h.app.settings['codername']:raise ValueError(ui_text('只能修改自己标记的片段。'))
        e=self.editor
        if not e.isHidden():return
        e.conn=h.app.conn
        e.target=target
        e.original=value
        e.baseline=value
        g=active_graph(h)
        if not ctid and g:
            e.baseline=(g._initial_model.get(('code',cid),{}).get('memo') or '')
        height=min(118,self.viewport().height())
        e.setGeometry(3,max(0,min(pt.y()-14,self.viewport().height()-height)),self.viewport().width()-6,height)
        e.setPlainText(value)
        e.moveCursor(G.QTextCursor.MoveOperation.End)
        e.show()
        e.raise_()
        e.setFocus()

def store_detail(editor,value):
    h=editor.panel.host
    cid,ctid,_,ref=editor.target
    if h.app.conn is not editor.conn:raise ValueError(ui_text('项目已切换，未保存。'))
    if cid<0:
        g=active_graph(h)
        node=next((t for t in view_nodes(g) if node_key(t)==('code',cid)),None) if g else None
        if not node or (node.code_or_cat.get('memo') or '')!=editor.original:
            raise ValueError(ui_text('新编码或 Memo 已发生变化，未覆盖。'))
        node.code_or_cat['memo']=value
        graph_style(node)
        refresh_details(h)
        return
    def save(db):
        if ctid:
            fid,a,b,owner,quote=ref
            if owner!=h.app.settings['codername']:raise ValueError(ui_text('编码员已更换，未保存。'))
            changed=db.execute("""update code_text set memo=? where ctid=? and cid=? and fid=?
                and pos0=? and pos1=? and owner=? and seltext=? and coalesce(memo,'')=?""",
                (value,ctid,cid,fid,a,b,owner,quote,editor.baseline))
        else:
            changed=db.execute("update code_name set memo=? where cid=? and coalesce(memo,'')=?",
                               (value,cid,editor.baseline))
        if changed.rowcount!=1:raise ValueError(ui_text('编码或 Memo 已发生变化，未覆盖已有内容。'))
    write(h.app,['code_text' if ctid else 'code_name'],save,source=h)
    editor.original=editor.baseline=value
    editor.hide()
    try:
        sync_detail(h,cid,ctid,value)
        W.QToolTip.showText(editor.panel.mapToGlobal(C.QPoint(12,4)),ui_text('Memo 已保存'),editor.panel,C.QRect(),1100)
    except Exception:
        logging.getLogger(__name__).exception('Memo saved but display update failed')
        warn(h,ui_text('Memo 已保存，请重新打开编码视图查看更新。'))

def sync_detail(h,cid,ctid,value):
    # Keep pending moves and renames. Advance only the stored memo in the edit snapshot.
    if not ctid:
        for code in h.codes:
            if code['cid']==cid:code['memo']=value
    else:
        for r in getattr(h,'code_text',[]):
            if r.get('ctid')==ctid:r['memo']=value
    g=h.review_inline
    if g and getattr(g,'review_ix',None):
        ix=g.review_ix
        if not ctid and cid in ix.codes:
            ix.codes[cid]['memo']=value
            old=g._initial_model.get(('code',cid))
            if old:old['memo']=value
            baseline=g.review_catalog.get(('code',cid))
            if baseline is not None:
                baseline.update(memo=value,original_memo=value)
                if g.review_draft.ready:g.review_draft.base=draft_base(g)
        if ctid:
            for r in ix.refs:
                if r['ctid']==ctid:r['memo']=value
            notes=read_notes(h.app.conn).get(cid,[])
            if g.review_scope:
                fids={g.review_scope[1]} if g.review_scope[0]=='file' else set(g.review_scope[1])
                notes=[r for r in notes if r[0] in fids]
            g.review_scope_notes[cid]=notes
            h.app.review_graph_notes[cid]=notes
        for t in view_nodes(g):
            if node_key(t)!=('code',cid):continue
            if not ctid:t.code_or_cat.update(memo=value,original_memo=value)
            graph_style(t)
            for link in g.scene.items():
                if getattr(link,'from_widget',None)==t or getattr(link,'to_widget',None)==t:link.redraw()
        if g.review_memo_only.currentIndex():
            state=snapshot(g)
            apply_lens(g,relink=True)
            put_view(g,state)
        g.scene.update()
        g.review_draft.flush()
        memos_ui.schedule_notes(g)
    style_tree(h)
    refresh_details(h)

"""Search the eligible, live category list without changing organiser state."""
class CategorySearch(W.QDialog):
    def __init__(self,parent,choices,title):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(570,405)
        self.choices=choices
        self.remember=parent if title==ui_text('选择编码所属分类') else None
        self.recent=getattr(self.remember,'review_last_category',None)
        self.search=W.QLineEdit()
        self.search.setPlaceholderText(ui_text('搜索分类名称或上级路径'))
        self.search.setClearButtonEnabled(True)
        self.search.installEventFilter(self)
        self.results=W.QListWidget()
        self.results.setAlternatingRowColors(True)
        self.results.setWordWrap(True)
        self.total=W.QLabel()
        self.buttons=W.QDialogButtonBox(W.QDialogButtonBox.StandardButton.Ok|W.QDialogButtonBox.StandardButton.Cancel)
        self.ok=self.buttons.button(W.QDialogButtonBox.StandardButton.Ok)
        self.ok.setText(ui_text('确定'))
        self.buttons.button(W.QDialogButtonBox.StandardButton.Cancel).setText(ui_text('取消'))
        self.ok.setDefault(True)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        self.results.itemDoubleClicked.connect(self.accept)
        layout=W.QVBoxLayout(self)
        layout.addWidget(self.results,1)
        bottom=box(layout)
        bottom.addWidget(self.search,1)
        bottom.addWidget(self.total)
        bottom.addWidget(self.buttons)
        lookup={c['catid']:c for c in choices}
        self.paths=[]
        for c in choices:
            path=[]
            node=c
            seen=set()
            while node and node['catid'] not in seen:
                path.append(node['name'])
                seen.add(node['catid'])
                node=lookup.get(node.get('supercatid'))
            self.paths.append(' › '.join(reversed(path)))
        self.search.textChanged.connect(self.find)
        self.find('')
        self.search.setFocus()
    def find(self,query):
        terms=query.casefold().split()
        self.results.clear()
        indices=[i for i,path in enumerate(self.paths) if all(t in path.casefold() for t in terms)]
        indices.sort(key=lambda i:not all(t in self.choices[i]['name'].casefold() for t in terms))
        if not terms and self.recent is not None:
            indices.sort(key=lambda i:self.choices[i]['catid']!=self.recent)
        for i in indices:
            recent=self.choices[i]['catid']==self.recent and self.recent is not None
            item=W.QListWidgetItem((memos_ui.tr('上次选择 · ','Last used · ') if recent else '')+self.paths[i])
            item.setData(C.Qt.ItemDataRole.UserRole,i)
            self.results.addItem(item)
        self.total.setText(f'{len(indices)} / {len(self.choices)}')
        self.ok.setEnabled(bool(indices))
        if indices:self.results.setCurrentRow(0)
        else:
            empty=W.QListWidgetItem(ui_text('没有匹配的分类') if self.choices else ui_text('当前范围内没有可选分类'))
            empty.setFlags(C.Qt.ItemFlag.NoItemFlags)
            self.results.addItem(empty)
    def eventFilter(self,obj,event):
        if obj==self.search and event.type()==C.QEvent.Type.KeyPress and event.key() in (C.Qt.Key.Key_Up,C.Qt.Key.Key_Down):
            if self.ok.isEnabled():
                step=1 if event.key()==C.Qt.Key.Key_Down else -1
                self.results.setCurrentRow(max(0,min(self.results.count()-1,self.results.currentRow()+step)))
            return True
        return super().eventFilter(obj,event)
    def get_selected(self):
        item=self.results.currentItem()
        if item and self.ok.isEnabled():
            return self.choices[item.data(C.Qt.ItemDataRole.UserRole)]
    def accept(self):
        selected=self.get_selected()
        if selected is not None:
            if self.remember is not None:self.remember.review_last_category=selected['catid']
            super().accept()

"""Safe category changes and layout actions shared by both organisers."""

def check_category_graphs(db,i):
    for table,where in [('gr_cdct_text_item','catid=?'),('gr_cdct_line_item','fromcatid=? or tocatid=?'),('gr_free_line_item','fromcatid=? or tocatid=?')]:
        if db.execute('select 1 from '+table+' where '+where,(i,)*where.count('?')).fetchone():
            raise ValueError(ui_text('已保存的关系图引用此分类，请先处理关系图。'))

def remove_tree_category(controller,item):
    h=controller.host
    if code_scope(h):raise ValueError(ui_text('请先切换到「全部文件」，再删除分类。'))
    if inline_dirty(h):raise ValueError(ui_text('请先保存整理图的修改。'))
    i=int(item.text(1).split(':')[1])
    query='select c.name,c.supercatid,p.name from code_cat c left join code_cat p on p.catid=c.supercatid where c.catid=?'
    row=h.app.conn.execute(query,(i,)).fetchone()
    if not row or row[1]==i or (row[1] is not None and row[2] is None):
        raise ValueError(ui_text('分类或上级已发生变化，请刷新后核对。'))
    name,parent,parent_name=row
    target=ui_text('顶层') if parent is None else ui_text('上级分类「')+parent_name+'」'
    if not confirm(h,ui_text('仅删除分类「')+name+'」？',ui_text('直接下级编码和子分类将移到')+target+ui_text('。保留原文标记和下级 Memo。该分类自身的 Memo 会一起删除。确认后立即备份并保存到整个项目。')):return
    def save(db):
        if db.execute(query,(i,)).fetchone()!=row:raise ValueError(ui_text('分类已发生变化，请刷新后再操作。'))
        check_category_graphs(db,i)
        db.execute('update code_cat set supercatid=? where supercatid=?',(parent,i))
        db.execute('update code_name set catid=? where catid=?',(parent,i))
        db.execute('delete from code_cat where catid=?',(i,))
    tables=['code_cat','code_name']
    write(h.app,tables,save,backup=True,source=h)
    controller.codes_changed.emit(tables)

def remove_categories(source,selected,model):
    scene=source.scene()
    o=scene.parent
    if o.review_scope or not selected:return
    cats={t['catid']:t for t in model if t.get('cid') is None}
    removed={t.code_or_cat['catid'] for t in selected}
    if not removed<=cats.keys() or any(cats[i].get('delete') for i in removed):
        raise ValueError(ui_text('分类已发生变化，请重新选择。'))
    if any(t.get('merged_into_catid') in removed for t in cats.values()):
        raise ValueError(ui_text('分类仍是本次合并的目标，请先保存合并再删除。'))
    def parent(i):
        seen=set()
        while i in removed:
            if i in seen:raise ValueError(ui_text('分类的上级关系形成循环，请先检查。'))
            seen.add(i)
            i=cats[i].get('supercatid')
        return i
    parents={i:parent(i) for i in removed}
    def destination(i):
        if i is None:return ui_text('顶层')
        if i in cats:return ui_text('上级分类「')+cats[i]['name']+'」'
        row=o.app.conn.execute('select name from code_cat where catid=?',(i,)).fetchone()
        if not row:raise ValueError(ui_text('上级分类已不存在，请核对分类层级。'))
        return ui_text('上级分类「')+row[0]+'」'
    prompt='\n'.join('「'+cats[i]['name']+ui_text('」的直接下级 → ')+destination(parents[i]) for i in sorted(removed))
    button=ui_text('保存整理') if getattr(o,'review_compact',False) else 'Apply'
    if not confirm(o,ui_text('仅删除所选分类？'),prompt+ui_text('\n\n保留其余分类、编码、原文标记及其 Memo。被删分类自身的 Memo 会一起删除。点击「')+button+ui_text('」后才会生效。')):return
    for x in model:
        if x.get('cid') is not None:
            if x.get('catid') in removed:
                x['catid']=parents[x['catid']]
                x['supercatid']=x['catid']
        elif x.get('supercatid') in removed:
            x['supercatid']=parents[x['supercatid']]
        if x.get('review_parent') in removed:x['review_parent']=parents[x['review_parent']]
    for t in selected:
        i=t.code_or_cat['catid']
        cats[i].update(delete=True,deleted_category=True,review_parent=parents[i])
        if i<0:model.remove(cats[i])
        t.setSelected(False)
        t.hide()
    source.refresh_after_multi()
    if getattr(o,'review_workspace',None):inline_status(o.review_workspace)

def category_plan(db,items,trim=False):
    """Validate the final project-wide set, including categories outside the current view."""
    live={i:(n,p) for i,n,p in db.execute('select catid,name,supercatid from code_cat')}
    final=dict(live)
    for t in items:
        if t.get('cid') is not None:continue
        i=t['catid']
        if t.get('delete') or t.get('merged_into_catid') is not None:
            final.pop(i,None)
            continue
        name=t['name']
        if not name.strip():raise ValueError(ui_text('分类名称不能为空。请给空白分类改名后再保存。'))
        if trim and (i not in live or name!=live[i][0]):name=name.strip()
        final[i]=(name,t.get('supercatid'))
    def path(k):
        chain=[]
        seen=set()
        i=k
        while i in final and i not in seen:
            seen.add(i)
            name,i=final[i]
            chain.append(name)
        text=' › '.join(reversed(chain))
        if k<0:return text+ui_text('（新建）')
        if k in live and final[k][0]!=live[k][0]:return text+ui_text('（原名「')+live[k][0]+'」）'
        return text+ui_text('（已有分类）')
    names={}
    for i,(name,p) in final.items():
        if name in names:
            raise ValueError(f"{ui_text('分类名称重复「')}{name}」\n\n{path(names[name])}\n{path(i)}{ui_text('\n\n整个项目内的分类名称必须唯一，即使上级不同。请右键其中一个分类改名，再保存整理。未写入项目，图上的修改仍保留。')}")
        names[name]=i
    # Vacate only names being reused by another ID. All changes share one transaction.
    displace=[i for i,(name,_) in live.items() if name in names and names[name]!=i]
    return final,displace

def stage_categories(db,ids):
    for i in ids:
        db.execute("update code_cat set name='__qc_pending_'||hex(randomblob(16)) where catid=?",(i,))

def tidy_nodes(o):
    """Pack sibling subtrees in display order, leaving a clear lane for each parent."""
    visible=[t for t in view_nodes(o) if t.isVisible()]
    if not visible:return
    ordered=sorted_nodes(o,visible)
    nodes={node_key(t):t for t in ordered}
    parents={}
    lines=[]
    for edge in o.scene.items():
        if not hasattr(edge,'from_widget') or not edge.isVisible():continue
        a,b=node_key(edge.from_widget),node_key(edge.to_widget)
        if a in nodes and b in nodes:
            parents[b]=a
            lines.append(edge)
    children=defaultdict(list)
    for k in nodes:children[parents.get(k)].append(k)
    stack=[(k,False) for k in reversed(children[None])]
    heights={}
    seen=set()
    while stack:
        k,done=stack.pop()
        if done:
            group=children[k]
            child_h=sum(heights[i] for i in group)+max(0,len(group)-1)*10
            heights[k]=max(nodes[k].sceneBoundingRect().height(),child_h)
            continue
        if k in seen:raise ValueError(ui_text('当前分类连接形成循环，请先检查层级。'))
        seen.add(k)
        stack.append((k,True))
        stack.extend((i,False) for i in reversed(children[k]))
    if len(heights)!=len(nodes):raise ValueError(ui_text('当前分类连接形成循环，请先检查层级。'))
    todo=[]
    y=20.
    for k in children[None]:
        todo.append((k,20.,y))
        y+=heights[k]+24
    while todo:
        k,x,y=todo.pop()
        t=nodes[k]
        rect=t.boundingRect()
        move_node(t,C.QPointF(x-rect.left(),y+(heights[k]-rect.height())/2-rect.top()))
        if hasattr(t,'review_unfiltered_pos'):del t.review_unfiltered_pos
        child_y=y
        for i in children[k]:
            todo.append((i,x+rect.width()+84,child_y))
            child_y+=heights[i]+10
    for line in lines:line.redraw()
    bounds=visible_bounds(o).adjusted(-120,-120,120,120)
    o.scene.setSceneRect(bounds)
    o.scene.scene_width=bounds.width()
    o.scene.scene_height=bounds.height()
    o._sync_connection_handles()
    o.scene.update()
    memos_ui.schedule_notes(o)

def refresh_and_tidy(o):
    """Retain the in-memory graph when the user has pending edits."""
    state=snapshot(o)
    nodes=[t for t in view_nodes(o) if t.isVisible()]
    anchor=None
    if nodes:
        closest=min(nodes,key=lambda t:(not t.isSelected(),(t.sceneBoundingRect().center()-state[1]).manhattanLength()))
        anchor=node_key(closest)
    dirty=o.has_unsaved_changes()
    if not dirty:o.review_load(getattr(o,'review_root',None))
    o.review_generation+=1
    o._cancel_connection()
    o.review_tidy=True
    apply_lens(o,relink=True)
    tidy_nodes(o)
    by_key={node_key(t):t for t in view_nodes(o) if t.isVisible()}
    if anchor in by_key:
        rect=by_key[anchor].sceneBoundingRect()
        center=rect.center()
        half=o.ui.graphicsView.viewport().width()/(2*max(.01,state[0].m11()))
        if rect.width()>2*half:center.setX(rect.left()+half-12)
        state=(state[0],center)
    put_view(o,state,focus=True)
    stamped(o)
    if getattr(o,'review_workspace',None):inline_status(o.review_workspace)
    if dirty:o.review_stamp.setText(ui_text('已整理视图 · 修改待保存\u3000')+C.QTime.currentTime().toString('HH:mm:ss'))

def elbow_endpoints(link,left,right):
    scene=link.from_widget.scene()
    if not scene or not getattr(scene.parent,'review_tidy',False) or right.left()-left.right()<42:return None
    return C.QPointF(left.right(),left.center().y()),C.QPointF(right.left(),right.center().y())

def paint_elbow(link,painter):
    line=link.line()
    a,b=line.p1(),line.p2()
    x=a.x()+min(36.,(b.x()-a.x())*.5)
    painter.save()
    painter.setRenderHint(G.QPainter.RenderHint.Antialiasing)
    painter.setPen(link.pen())
    painter.setBrush(C.Qt.BrushStyle.NoBrush)
    painter.drawPolyline(G.QPolygonF([a,C.QPointF(x,a.y()),C.QPointF(x,b.y()),b]))
    painter.restore()

"""Names are unique within a type. Use IDs for navigation even across pending edits."""

def model_key(x):
    return ('code',x['cid']) if x.get('cid') is not None else ('cat',x['catid'])

def model_parent(x):
    if x.get('cid') is None:return ('cat',x.get('supercatid'))
    if x.get('supercid') is not None:return ('code',x['supercid'])
    return ('cat',x.get('catid'))

def child_labels(catalog,items):
    rows=dict(catalog)
    rows.update((model_key(x),x) for x in items)
    labels=defaultdict(list)
    for key,x in rows.items():
        parent=model_parent(x)
        seen={key}
        while parent in rows and parent not in seen:
            labels[parent].append(x['name'])
            seen.add(parent)
            parent=model_parent(rows[parent])
    return labels

def name_index(app,items):
    rows={}
    for i,n,p in app.conn.execute('select catid,name,supercatid from code_cat'):
        rows['cat',i]=dict(catid=i,name=n,supercatid=p)
    for i,n,p,c in app.conn.execute('select cid,name,supercid,catid from code_name'):
        rows['code',i]=dict(cid=i,name=n,supercid=p,catid=c)
    for x in items:
        k=model_key(x)
        if not x.get('name') or x.get('delete') or x.get('merged_into_catid') is not None:
            rows.pop((k[0],x.get('original_cid' if k[0]=='code' else 'original_catid',k[1])),None)
        else:rows[k]=x
    return rows

def path_keys(rows,key):
    names=[]
    seen=set()
    while key in rows and key not in seen:
        seen.add(key)
        x=rows[key]
        names.append(key)
        if key[0]=='cat':key=('cat',x.get('supercatid'))
        elif x.get('supercid') is not None:key=('code',x['supercid'])
        else:key=('cat',x.get('catid'))
    return reversed(names)

def name_path(rows,key):
    return ' › '.join(rows[k]['name'].strip() for k in path_keys(rows,key))

def reveal_name(host,key,items=None):
    if items is None:
        tree=host.tree
        token=('catid:' if key[0]=='cat' else 'cid:')+str(key[1])
        found=tree.findItems(token,C.Qt.MatchFlag.MatchExactly|C.Qt.MatchFlag.MatchRecursive,1)
        if not found:raise ValueError(ui_text('编码树已发生变化，请先刷新。'))
        t=found[0]
        parent=t
        while parent:
            parent.setHidden(False)
            parent.setExpanded(True)
            parent=parent.parent()
        tree.clearSelection()
        tree.setCurrentItem(t)
        tree.scrollToItem(t,W.QAbstractItemView.ScrollHint.PositionAtCenter)
        tree.setFocus()
        return
    o=host
    nodes={node_key(t):t for t in view_nodes(o)}
    # Nodes outside a branch or multi-file selection were omitted from the canvas.
    # Bring in just this path using the original snapshot, without replacing pending work.
    missing=[]
    k=key
    while k not in nodes and k[1] is not None:
        x=o.review_catalog.get(k)
        if not x or k in missing:raise ValueError(ui_text('该节点在打开图后发生了变化，请先核对。'))
        missing.append(k)
        if k[0]=='cat':k=('cat',x.get('supercatid'))
        elif x.get('supercid') is not None:k=('code',x['supercid'])
        else:k=('cat',x.get('catid'))
    for k in reversed(missing):
        x=dict(o.review_catalog[k])
        x.update(x=10,y=10,child_names=[])
        items.append(x)
        o._initial_model[k]={field:x.get(field) for field in ('name','memo','catid','supercatid','supercid')}
        t=o.review_item_class(o.app,x)
        nodes[k]=t
        place_new(o,t,items)
        t.review_new=False
    o.review_pins.update(missing)
    o.review_pins.add(key)
    if missing or not nodes[key].isVisible():apply_lens(o,relink=True)
    o.review_generation+=1
    o.scene.clearSelection()
    nodes[key].setSelected(True)
    show_node(o,nodes[key])
    o.ui.graphicsView.setFocus()

class NamePrompt(W.QDialog):
    def __init__(self,host,kind,items=None,current=None,clone=None):
        super().__init__(host if items is not None else host.tree)
        self.host,self.items,self.kind,self.current=host,items,kind,current
        self.ui=self
        self.dest=None
        self.source=clone
        self.key=model_key(current) if current is not None else None
        self.typ=ui_text('分类') if kind=='cat' else ui_text('编码')
        self.setWindowTitle(ui_text('建立编码副本') if clone else (ui_text('重命名') if current is not None else ui_text('新建'))+self.typ)
        self.setMinimumWidth(500)
        layout=W.QVBoxLayout(self)
        layout.addWidget(label(ui_text('副本名称') if clone else self.typ+ui_text('名称')))
        self.lineEdit=W.QLineEdit()
        self.lineEdit.setClearButtonEnabled(True)
        layout.addWidget(self.lineEdit)
        self.message=label('')
        self.message.setTextInteractionFlags(C.Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.message)
        self.jump=W.QPushButton(ui_text('定位已有')+self.typ)
        self.jump.setAutoDefault(False)
        self.jump.clicked.connect(lambda:safe(self,self.locate))
        layout.addWidget(self.jump,0,C.Qt.AlignmentFlag.AlignLeft)
        self.reload_names()
        # Search the cached names only. No SQL on keystrokes.
        if not clone:
            self.suggest=W.QCompleter(sorted(self.names,key=str.casefold),self.lineEdit)
            self.suggest.setCaseSensitivity(C.Qt.CaseSensitivity.CaseInsensitive)
            self.suggest.setFilterMode(C.Qt.MatchFlag.MatchContains)
            self.suggest.setMaxVisibleItems(7)
            self.lineEdit.setCompleter(self.suggest)
        if clone:
            base=clone['name'].strip()+ui_text('（副本')
            n=1
            candidate=base+'）'
            while candidate in self.names:
                n+=1
                candidate=base+str(n)+'）'
            self.lineEdit.setText(candidate)
            self.target=btn(layout,ui_text('归入分类 · 顶层（点击选择）'),self.choose)
            self.refs=W.QCheckBox(ui_text('同时复制全项目的原文及媒体标记（含片段 Memo）'))
            self.refs.setEnabled(clone['cid']>0)
            self.refs.setChecked(self.refs.isEnabled())
            layout.addWidget(self.refs)
            self.notes=label(ui_text('副本保留编码备忘录、颜色和重要标记，不含子编码。之后可独立修改。\n复制标记会增加引用次数。不复制时，可在“全部文件”查看空副本。'))
            layout.addWidget(self.notes)
        self.buttons=W.QDialogButtonBox(W.QDialogButtonBox.StandardButton.Ok|W.QDialogButtonBox.StandardButton.Cancel)
        self.ok=self.buttons.button(W.QDialogButtonBox.StandardButton.Ok)
        self.ok.setText(ui_text('建立副本') if clone else ui_text('确定'))
        self.ok.setDefault(True)
        self.buttons.button(W.QDialogButtonBox.StandardButton.Cancel).setText(ui_text('取消'))
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        self.lineEdit.textChanged.connect(self.validate_name)
        self.validate_name()
        self.lineEdit.setFocus()
        self.lineEdit.selectAll()
    def showEvent(self,event):
        super().showEvent(event)
        self.fit_labels()
    def fit_labels(self):
        for w in [self.message,getattr(self,'notes',None)]:
            if w:
                width=max(320,self.width()-42)
                # QLabel.heightForWidth honours the previous minimum. Measure afresh.
                w.setMinimumHeight(0)
                w.setMinimumHeight(max(w.heightForWidth(width),w.fontMetrics().lineSpacing()*2)+6)
        self.layout().activate()
        self.resize(self.width(),self.layout().minimumSize().height()+8)
    def reload_names(self):
        self.index=name_index(self.host.app,self.items or [])
        self.names={x['name'].strip():k for k,x in self.index.items() if k[0]==self.kind and k!=self.key}
    def validate_name(self,*_):
        name=self.lineEdit.text().strip()
        self.hit=self.names.get(name)
        self.ok.setEnabled(bool(name) and not self.hit)
        self.jump.setVisible(bool(self.hit))
        self.message.setStyleSheet('color:#ce531a;font-weight:bold' if self.hit else '')
        if self.hit:
            pending=ui_text('（尚未保存）') if self.hit[1]<0 else ''
            self.message.setText(f"{self.typ}「{name}{ui_text('」已存在')}{pending}{ui_text('\n位置\u3000')}"+name_path(self.index,self.hit))
        else:self.message.setText(ui_text('同一项目的')+self.typ+ui_text('名称不能重复。编码与分类可以同名。'))
        if self.isVisible():self.fit_labels()
    def choose(self):
        choices=[dict(catid=None,name=ui_text('顶层（不归入分类）'))]+[x for k,x in self.index.items() if k[0]=='cat']
        d=CategorySearch(self,choices,ui_text('选择副本所属分类'))
        if d.exec():
            self.dest=d.get_selected()['catid']
            path=name_path(self.index,('cat',self.dest)) if self.dest is not None else ui_text('顶层')
            self.target.setText(ui_text('归入分类 · ')+compact(path,30))
            self.target.setToolTip(path)
    def locate(self):
        if self.hit:
            reveal_name(self.host,self.hit,self.items)
            self.reject()
    def accept(self):
        self.reload_names()
        self.validate_name()
        if self.ok.isEnabled():super().accept()
    def get_new_name(self):
        return self.lineEdit.text().strip() if self.result()==W.QDialog.DialogCode.Accepted else None

def copy_markings(db,source,dest,include):
    if not source or source<0:return
    transfer(db,source,dest,copy=True)
    if not include:return
    if not db.execute('select 1 from code_name where cid=?',(source,)).fetchone():
        raise ValueError(ui_text('原编码已删除，无法复制标记。请先保存副本，再处理原编码。'))
    # Remap references to copied audio/video ranges, retaining unrelated links.
    av={}
    for table,pk in [('code_av','avid'),('code_image','imid'),('code_text','ctid')]:
        cols=[r[1] for r in db.execute('pragma table_info('+table+')') if r[1]!=pk]
        if not cols:continue
        fields=','.join('"'+s.replace('"','""')+'"' for s in cols)
        query='insert into '+table+'('+fields+') values('+','.join('?' for _ in cols)+')'
        for row in db.execute('select '+pk+','+fields+' from '+table+' where cid=? order by '+pk,(source,)).fetchall():
            data=dict(zip(cols,row[1:]))
            data['cid']=dest
            if table=='code_text' and data.get('avid') in av:data['avid']=av[data['avid']]
            new=db.execute(query,tuple(data.values())).lastrowid
            if table=='code_av':av[row[0]]=new

def duplicate_code(host,source,items=None):
    dialog=NamePrompt(host,'code',items,clone=source)
    if not dialog.exec():return
    name=dialog.get_new_name()
    cid=source['cid']
    include=dialog.refs.isChecked()
    catid=dialog.dest
    if items is not None:
        if catid is not None and not any(node_key(t)==('cat',catid) for t in view_nodes(host)):
            reveal_name(host,('cat',catid),items)
        x=host._new_code_entry(name,source.get('memo') or '',catid=catid,color=source['color'])
        x.update(review_clone=cid,review_refs=include)
        items.append(x)
        place_new(host,host.review_item_class(host.app,x),items)
        host._lock_branch_selection()
        apply_lens(host,relink=True)
        return
    def save(db):
        i=create_code(db,host.app,name,source.get('memo') or '')
        db.execute('update code_name set catid=?,color=? where cid=?',(catid,source['color'],i))
        copy_markings(db,cid,i,include)
        return i
    tables=['code_name']+(['code_text','code_image','code_av'] if include else [])
    i=write(host.app,tables,save,backup=True,source=host.host)
    host.codes_changed.emit(tables)
    reveal_name(host,('code',i))

def text_summary_action(menu,h,cid,ctid=None):
    notes=[]
    own=h.review_own.get(cid)
    if (own or '').strip() and not ctid and h.review_memo.currentIndex()!=memos_ui.EXCERPT_MEMO:
        notes.append((('code',cid),own,False))
    if not notes:
        scope=code_scope(h)
        ids=({scope[1]} if scope[0]=='file' else set(scope[1])) if scope else None
        notes=[(('excerpt',r[0]),r[7],False) for r in excerpt_rows(h,cid)
               if (r[0]==ctid if ctid else ids is None or r[1] in ids) and (r[7] or '').strip()]
    return memos_ui.summary_action(menu,h,('code',cid),notes)


def order_node_menu(menu,actions):
    # Keep the original QActions and callbacks while grouping by intent.
    item=actions.get('self')
    if item is not None:
        g=item.scene().parent
        node=node_key(item)
        own,_,_=graph_info(item)
        if node[0]=='code' and g.review_memo_only.currentIndex()==memos_ui.EXCERPT_MEMO:
            own=''
        notes=[(node,own,False)] if own else []
        if not notes and node[0]=='code' and node[1]>0:
            notes=[(('excerpt',r['ctid']),r['memo'],False) for r in memos_ui.excerpts(g)[node[1]]]
        actions['memo_summary']=memos_ui.summary_action(menu,g,node,notes,g)
    actions['copy_name']=next((a for a in menu.actions() if a.property('review_copy')),None)
    if actions.get('copy_name'):actions['copy_name'].setText(memos_ui.tr('复制名称到剪贴板','Copy name to clipboard'))
    if actions.get('duplicate_action'):actions['duplicate_action'].setText(memos_ui.tr('创建独立编码副本…','Create independent copy…'))
    if actions.get('memo_action') and item is not None:
        actions['memo_action'].setText(memos_ui.tr('编辑编码 Memo…','Edit code memo…') if node[0]=='code' else memos_ui.tr('编辑分类 Memo…','Edit category memo…'))
    groups=[
        ['link_code_to_category_action','link_category_under_category_action','link_code_under_code_action',
         'remove_code_from_category_action','remove_code_from_parent_code_action','remove_category_from_category_action',
         'add_sub_code_action','add_code_action'],
        ['local_merge','merge_code_into_code_action','merge_category_into_category_action'],
        ['coded_action','case_action','memo_summary','show_memo_action','copy_name','star_action',
         'duplicate_action','rename_action','memo_action'],
        ['delete_action']]
    ordered=[[actions.get(k) for k in group if actions.get(k) and actions[k].isVisible()] for group in groups]
    for a in menu.actions():menu.removeAction(a)
    for group in ordered:
        if not group:continue
        if menu.actions():menu.addSeparator()
        for a in group:menu.addAction(a)

"""Local, atomic organiser drafts. No SQL writes or transcript content."""
import hashlib
import json
import os
import time

def draft_id(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True).encode()).hexdigest()

def draft_base(o,limits=None):
    return draft_id(sorted((kind,i,x.get('name'),x.get('memo'),x.get('catid'),x.get('supercatid'),
                            x.get('supercid'),x.get('color')) for (kind,i),x in o.review_catalog.items()
                           if limits is None or i<=limits[kind]))

def draft_limits(o):
    return {kind:max((i for k,i in o.review_catalog if k==kind),default=0) for kind in ('code','cat')}

def draft_compatible(o,data):
    if data['base']==draft_base(o):return True
    # Compare the entire old tree. Only later additions can be left out of the check.
    limits=data.get('limits')
    if limits is not None:return data['base']==draft_base(o,limits)
    # Previous versions only recorded the digest. Try recent appended codes,
    # requiring the same exact digest before accepting a legacy draft.
    limits=draft_limits(o)
    for i in sorted((i for k,i in o.review_catalog if k=='code'),reverse=True)[:64]:
        limits['code']=i-1
        if data['base']==draft_base(o,limits):return True
    return False

def draft_key(x):
    return ('code',x['original_cid']) if x.get('original_cid') is not None else ('cat',x['original_catid'])

def draft_fields(x):
    keep=('cid','catid','supercid','supercatid','name','memo','owner','date','color','delete',
          'original_cid','original_catid','original_name','original_supercid','original_supercatid',
          'original_memo','deleted_category','merged_into_catid','review_parent','review_clone','review_refs')
    return {k:x[k] for k in keep if k in x}

def draft_text(o,en,zh):
    return zh if o.app.settings.get('language','en')=='zh' else en

class OrganiserDraft(C.QObject):
    def __init__(self,o):
        super().__init__(o)
        self.o=o
        self.key=None
        self.ready=False
        self.last=None
        self.busy=False
        self.disabled=False
        self.timer=C.QTimer(self)
        self.timer.setInterval(1200)
        self.timer.timeout.connect(self.flush)
        self.timer.start()
        o.installEventFilter(self)
        W.QApplication.instance().aboutToQuit.connect(self.flush)
    def eventFilter(self,obj,event):
        if event.type()==C.QEvent.Type.Hide:self.flush()
        return False
    def initialise(self):
        o=self.o
        who=o.app.settings.get('codername','default')
        project=getattr(o.app,'project_path','')
        if not project:return
        key=draft_id([os.path.normcase(str(Path(project).resolve())),who,bool(getattr(o,'review_compact',False))])
        if self.key!=key:
            self.key=key
            self.folder=Path(o.app.confighome if hasattr(o.app,'confighome') else Path(project).parent)/'review-drafts-v1'
            self.path=self.folder/(key+'.json')
            self.last=None
            self.disabled=False
            self.checked=False
        self.ready=True
        if o.review_last_key is None:
            codes,categories=o.app.get_codes_categories()
            o.review_catalog={model_key(x):x for x in categories+codes}
        self.base=draft_base(o)
        if not self.checked and not self.busy:
            self.checked=True
            if self.path.exists():C.QTimer.singleShot(0,self.offer)
    def status(self,en,zh):
        o=self.o
        o.review_stamp.setText(draft_text(o,en,zh)+'  '+C.QTime.currentTime().toString('HH:mm:ss'))
        o.review_clock.sync()
    def forget(self):
        if not self.ready:return
        try:
            if self.last and self.path.exists() and draft_id(self.read())==self.last:
                self.path.unlink()
            self.last=None
        except Exception:self.status('Saved, but check local draft','已保存，请核对本机草稿')
    def flush(self):
        if self.busy or not self.ready or self.disabled:return
        o=self.o
        try:
            if not o.has_unsaved_changes():
                if self.last:self.forget()
                return
            edits=[]
            for item in o.review_model:
                key=draft_key(item)
                old=o.review_catalog.get(key)
                if old is None or draft_fields(item)!=draft_fields(old):edits.append(draft_fields(item))
            if not edits:return
            z,c=snapshot(o)
            host=order_owner(o)
            payload={'v':1,'key':self.key,'base':self.base,'scope':o.review_scope,'limits':draft_limits(o),
                     'scope_label':o.review_filter.currentText(),'root':getattr(o,'review_root',None),
                     'changes':edits,'positions':[[*node_key(t),t.x(),t.y()] for t in view_nodes(o)],
                     'view':[z.m11(),c.x(),c.y()],'rule':count_rule(o),
                     'order':host.review_order.currentIndex(),'star':o.review_star_only.isChecked(),
                     'memo':bool(o.review_memo_only.currentIndex()),'memo_mode':o.review_memo_only.currentIndex(),
                     'tidy':getattr(o,'review_tidy',False)}
            current=draft_id(payload)
            if self.last==current and self.path.is_file():return
            self.folder.mkdir(mode=0o777 if os.name=='nt' else 0o700,parents=True,exist_ok=True)
            guard=C.QLockFile(str(self.path)+'.lock')
            if not guard.tryLock(50):raise OSError('Draft folder busy or not writable')
            try:
                if self.path.exists() and draft_id(self.read())!=self.last:
                    self.disabled=True
                    self.status('Another draft exists · autosave paused','有其他草稿 · 已暂停自动保存')
                    return
                f=C.QSaveFile(str(self.path))
                data=json.dumps(payload,ensure_ascii=False).encode()
                if not f.open(C.QIODevice.OpenModeFlag.WriteOnly):raise OSError(f.errorString())
                if os.name!='nt':f.setPermissions(C.QFileDevice.Permission.ReadOwner|C.QFileDevice.Permission.WriteOwner)
                if f.write(data)!=len(data) or not f.commit():raise OSError(f.errorString())
                self.last=current
            finally:guard.unlock()
            self.status('Local draft · not applied','已存本机草稿 · 未写入项目')
        except (RuntimeError,AttributeError,OSError,ValueError,TypeError,KeyError,IndexError) as exc:
            logging.getLogger(__name__).warning('Draft: %s',type(exc).__name__)
            try:self.status('Draft save failed · apply manually','草稿保存失败 · 请手动保存整理')
            except (RuntimeError,AttributeError):pass
    def read(self):
        data=json.loads(self.path.read_text('utf8'))
        if data['key']!=self.key or data['v']!=1 or not data['changes']:raise ValueError('Invalid draft')
        return data
    def archive(self):
        target=self.path.with_suffix('.'+str(time.time_ns())+'.bak')
        self.path.rename(target)
        self.last=None
        return target
    def offer(self):
        from PyQt6 import sip
        o=self.o
        if sip.isdeleted(o) or not self.path.is_file():return
        self.busy=True
        tr=lambda a,b:draft_text(o,a,b)
        try:
            data=self.read()
            if o.review_last_key is None:o.review_load(None)
            if not draft_compatible(o,data) or o.has_unsaved_changes():
                dest=self.archive()
                warn(o,tr('The code tree changed. Draft kept separately. No edits applied.','编码树已改变，旧草稿已单独保留，未覆盖现有工作。')+'\n'+str(dest))
                return
            d=W.QMessageBox(o)
            d.setWindowTitle(tr('Recover local draft','恢复整理图草稿'))
            d.setTextFormat(C.Qt.TextFormat.PlainText)
            when=time.strftime('%Y-%m-%d %H:%M:%S',time.localtime(self.path.stat().st_mtime))
            d.setText(f"{Path(o.app.project_path).name} · {data['scope_label']}\n{when}  ·  {len(data['changes'])} "+
                      tr('changed nodes\nRecover to the canvas? Only Apply saves to the project.',
                         '个节点有改动\n恢复到整理图吗？点击“保存整理”后才写入项目。'))
            yes=d.addButton(tr('Recover draft','恢复草稿'),W.QMessageBox.ButtonRole.AcceptRole)
            no=d.addButton(tr('Set aside','另存旧草稿'),W.QMessageBox.ButtonRole.DestructiveRole)
            later=d.addButton(tr('Later','下次再问'),W.QMessageBox.ButtonRole.RejectRole)
            d.setDefaultButton(yes)
            d.exec()
            if d.clickedButton()==yes:
                self.recover(data)
            elif d.clickedButton()==no:self.archive()
            else:
                self.disabled=True
                self.status('Draft pending · autosave paused','草稿待恢复 · 已暂停自动保存')
        except Exception as exc:
            self.disabled=True
            warn(o,tr('Cannot restore draft. Kept at','草稿未能恢复，已保留在')+' '+str(self.path)+'\n'+str(exc))
        finally:self.busy=False
    def recover(self,data):
        o=self.o
        if not draft_compatible(o,data) or o.has_unsaved_changes():raise ValueError('Code tree changed')
        scope=as_scope(data['scope'])
        root=data['root']
        if isinstance(root,list):root=tuple(root)
        host=order_owner(o)
        def select(menu):
            with C.QSignalBlocker(menu):
                pos=next((i for i in range(menu.count()) if as_scope(menu.itemData(i))==scope),-1)
                if pos<0:
                    menu.addItem(data['scope_label'],scope)
                    pos=menu.count()-1
                menu.setCurrentIndex(pos)
            return pos
        if host!=o:
            select(host.review_files)
            host.review_filtered=True
            host.review_pin=None
        o.review_scope_index=select(o.review_filter)
        o.review_scope=scope
        mode=data.get('memo_mode',int(data['memo']))
        for w,value in [(o.review_star_only,data['star']),(o.review_memo_only,mode),
                        (host.review_order,data['order']),(host.review_compare,data['rule'][0]),
                        (host.review_limit,data['rule'][1])]+([] if host==o else [(host.review_important,data['star']),(host.review_memo,mode)]):
            with C.QSignalBlocker(w):
                if isinstance(w,W.QComboBox):w.setCurrentIndex(value)
                elif isinstance(w,W.QSpinBox):w.setValue(value)
                else:w.setChecked(value)
        o.review_load(root)
        if not draft_compatible(o,data):raise ValueError('Code tree changed')
        positions={(k,i):(x,y) for k,i,x,y in data['positions']}
        pending={draft_key(x):x for x in data['changes']}
        rows={draft_key(x):x for x in o.review_model}
        for k in positions:
            if k not in rows and k in o.review_catalog:
                rows[k]=dict(o.review_catalog[k])
                o.review_pins.add(k)
        for k,x in pending.items():
            if k[1]>=0 and k not in o.review_catalog:raise ValueError('Unknown item')
            rows[k]=dict(x)
        for k in rows.keys()-o._initial_model.keys():
            if k in o.review_catalog:
                o._initial_model[k]={f:o.review_catalog[k].get(f) for f in ('name','memo','catid','supercatid','supercid')}
        o.review_model[:]=list(rows.values())
        o.review_generation+=1
        o.review_tidy=data['tidy']
        o._cancel_connection()
        with C.QSignalBlocker(o.scene):
            o.scene.clear()
            for k,x in rows.items():
                if not x.get('name') or x.get('delete'):continue
                x['x'],x['y']=positions.get(k,(10,10))
                x.setdefault('child_names',[])
                node=o.review_item_class(o.app,x)
                o.scene.addItem(node)
                if k[1]<0:node.review_new=True
        apply_lens(o,relink=True)
        o.scene.update_scene_bounds()
        z,x,y=data['view']
        put_view(o,(G.QTransform().scale(z,z),C.QPointF(x,y)))
        self.last=draft_id(data)
        if host!=o:inline_status(host)
        self.status('Draft recovered · not applied','草稿已恢复 · 未写入项目')
