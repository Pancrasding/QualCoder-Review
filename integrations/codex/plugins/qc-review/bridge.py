"""Local Codex stdio bridge. No direct database access or AI calls."""
import json
import sys
import uuid
from pathlib import Path
from http.client import HTTPConnection

PORT = 47363
DRAFTS = Path.home() / ".qualcoder" / "codex-proposals"
READ = {"analysis_list", "analysis_read", "analysis_graph", "analysis_trace", "analysis_audit",
        "project_get_status", "codes_get_tree", "qualcoder_list_resources",
        "qualcoder_read_resource", "codes_preview_delete_category", "codes_preview_delete_code"}
CATALOG = json.loads(Path(__file__).with_name("tools.json").read_text(encoding="utf-8"))
TOOLS = {t["name"]: t for t in CATALOG}
WRITE = set(TOOLS) - READ
OFFLINE = "请打开 QC Review 和项目，在项目 → 设置 → AI 功能中允许外部 MCP 访问。检查本机端口 47363。"


def request(method, params):
    conn = HTTPConnection("127.0.0.1", PORT, timeout=35)
    try:
        data = json.dumps(dict(jsonrpc="2.0", id=1, method=method, params=params))
        conn.request("POST", "/mcp", data, {"Content-Type": "application/json",
            "Accept": "application/json, text/event-stream", "MCP-Protocol-Version": "2025-06-18"})
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError(f"QC HTTP {response.status}. " + OFFLINE)
        if "text/event-stream" in response.getheader("Content-Type", ""):
            for line in response:
                if line.startswith(b"data:"):
                    msg = json.loads(line[5:])
                    if msg.get("id") == 1:
                        break
            else:
                raise ValueError("No response from QC.")
        else:
            msg = json.loads(response.read())
        if "error" in msg:
            raise ValueError(msg["error"].get("message", "QC rejected this request."))
        return msg["result"]
    finally:
        conn.close()


def native(name, args):
    result = request("tools/call", dict(name=name, arguments=args))
    if result.get("isError"):
        raise ValueError(str(result.get("structuredContent") or result.get("content"))[:1000])
    return result.get("structuredContent", result.get("content"))


def status():
    server = request("initialize", dict(protocolVersion="2025-06-18", capabilities={},
                     clientInfo=dict(name="QC Review for Codex", version="1.1.0")))
    if server["serverInfo"]["name"] != "qualcoder-mcp":
        raise ValueError("本机端口未连接 QualCoder，已停止。")
    s = native("project_get_status", {})
    if not s.get("project_name"):
        raise ValueError("请先在 QC 打开项目。")
    return s


def tool(name, desc, props, required=(), read=True):
    return dict(name=name, description=desc, annotations={"readOnlyHint": read},
                inputSchema=dict(type="object", properties=props, required=list(required), additionalProperties=False))


def catalog():
    for name in sorted(READ):
        item = dict(TOOLS[name])
        item["annotations"] = {"readOnlyHint": True}
        if name == "project_get_status":
            item["inputSchema"] = dict(type="object", properties={"include_project_memo":{"type":"boolean", "description":"Include public project memo only when requested."}}, additionalProperties=False)
        yield item
    project = {"type": "string", "description": "Exact active project_name from project_get_status"}
    yield tool("find_codes", "Filter code/category names and public memos locally. Keywords use OR. No excerpt memos.",
               dict(terms={"type":"array","items":{"type":"string"}}, memo_only={"type":"boolean"},
                    offset={"type":"integer","minimum":0}))
    yield tool("find_excerpt_memos", "Search public excerpt memos locally by any keyword. Use next_page until null. No quotes.",
               dict(terms={"type":"array","items":{"type":"string"}}, offset={"type":"integer","minimum":0},
                    cursor={"type":"integer","minimum":0}))
    yield tool("drafts", "List recent local proposals for the active project name. Same-name copies may share drafts.",
               {"project":project}, ["project"])
    yield tool("save_draft", "Save a proposal outside the project. Never applies it. Avoid raw personal data.",
               {"project":project, "proposal":{"type":"string","maxLength":16000}},
               ["project","proposal"], False)
    yield tool("change_schema", "Inspect QC input schema before a full-access edit. Omit operation to list names.",
               {"operation":{"type":"string","enum": sorted(WRITE)}})
    yield tool("apply_change", "WRITE to the open project in Full access only. Explicitly approved changes only. "
               "Read change_schema first. Use preview before deleting a code/category.",
               {"project":project, "operation":{"type":"string","enum": sorted(WRITE)},
                "arguments_json":{"type":"string","description":"JSON object matching change_schema"}},
               ["project","operation","arguments_json"], False)


def excerpt_memos(s, a):
    tree = native("codes_get_tree", {})
    ids = sorted({row["cid"] for row in tree["codes"]})
    terms = [t.casefold().strip() for t in a.get("terms", []) if t.strip()]
    start = max(0,int(a.get("offset",0)))
    cursor = max(0,int(a.get("cursor",0)))
    matches = []
    for page in range(30):
        if start >= len(ids) or len(matches) >= 25:
            break
        path = f"qualcoder://codes/segments/{ids[start]}?strategy=sequential&cursor={cursor}&max_segments=25"
        data = native("qualcoder_read_resource", {"uri":path})
        if isinstance(data,list):
            data = json.loads(data[0]["text"])
        for seg in data["segments"]:
            memo = seg.get("memo") or ""
            if memo.strip() and (not terms or any(t in memo.casefold() for t in terms)):
                matches.append({k:seg.get(k) for k in ("cid","ctid","code_name","fid","source_name",
                                                       "pos0","pos1","line_start","memo")})
        selection = data["selection"]
        if selection["truncated"]:
            new_cursor = int(selection["next_cursor"])
            if new_cursor <= cursor:
                raise ValueError("片段分页未推进，请按编码单独查看。")
            cursor = new_cursor
        else:
            start += 1
            cursor = 0
    if status()["project_name"] != s["project_name"]:
        raise ValueError("已切换项目，请重新检索。")
    return dict(project=s["project_name"], total_codes=len(ids), rows=matches,
                next_page=dict(offset=start,cursor=cursor) if start < len(ids) else None)


def call(name, a):
    if name == "change_schema":
        op = a.get("operation")
        if not op:
            return sorted(WRITE)
        if op not in WRITE:
            raise ValueError("Unknown change.")
        return TOOLS[op]
    s = status()
    active = s["project_name"]
    mode = s.get("ai_permission_level")
    if name == "project_get_status":
        if a.get("include_project_memo") is not True:
            s.pop("project_memo", None)
        return dict(s, codex_mode={"full_access":"full_access","sandboxed":"sandbox"}.get(mode,"read_only"))
    if name in READ:
        if name.startswith("analysis_") and not s.get("review_session"):
            raise ValueError("分析 Memo 和追溯需要 QC Review 1.4.0 或更高版本。")
        return native(name, a)
    if name == "find_excerpt_memos":
        return excerpt_memos(s, a)
    if name == "find_codes":
        tree = native("codes_get_tree", {})
        terms = [t.strip().casefold() for t in a.get("terms",[]) if t.strip()]
        offset = max(0,int(a.get("offset",0)))
        hits = []
        for key in ("categories","codes"):
            for row in tree[key]:
                text = row.get("memo") or ""
                if not a.get("memo_only"):
                    text += "\n" + row["name"]
                if text.strip() and (not terms or any(t in text.casefold() for t in terms)):
                    hits.append({k:row[k] for k in ("cid","catid","name","supercatid","supercid","memo","count") if k in row})
        return dict(project=active, total=len(hits), offset=offset, rows=hits[offset:offset+25])
    if active != a.get("project"):
        raise ValueError("项目不匹配，请重新核对活动项目。")
    if name == "save_draft":
        if mode not in ("sandboxed","full_access"):
            raise ValueError("当前只读。")
        text = a["proposal"].strip()
        if not 0 < len(text) <= 16000:
            raise ValueError("草稿应为 1 到 16000 字。")
        DRAFTS.mkdir(parents=True, exist_ok=True)
        path = DRAFTS / (uuid.uuid4().hex + ".json")
        with path.open("x", encoding="utf8") as f:
            json.dump(dict(project=active, proposal=text), f, ensure_ascii=False)
        return dict(saved=path.name, project_changed=False)
    if name == "drafts":
        rows = []
        for path in sorted(DRAFTS.glob("*.json"),key=lambda p:p.stat().st_mtime,reverse=True):
            if path.is_symlink() or path.stat().st_size > 128000:
                continue
            draft = json.loads(path.read_text(encoding="utf8"))
            if draft.get("project") == active:
                rows.append(dict(id=path.name, proposal=draft["proposal"]))
            if len(rows) == 5:
                break
        return rows
    if name == "apply_change":
        if mode != "full_access":
            raise ValueError("沙盒禁止写入原项目。可使用 save_draft 保存建议。权限只能由用户在 QC 中切换。")
        op = a["operation"]
        if op not in WRITE:
            raise ValueError("Unknown change.")
        params = json.loads(a["arguments_json"])
        if op.startswith("analysis_"):
            if not s.get("review_session") or not isinstance(params,dict) or params.get("session") != s["review_session"]:
                raise ValueError("请使用 QC Review 1.4.0 并重新确认当前项目。")
        spec = TOOLS[op]["inputSchema"]
        if not isinstance(params,dict) or params.keys()-spec["properties"].keys() or set(spec.get("required",[]))-params.keys():
            raise ValueError("参数不符，请先查 change_schema。")
        return native(op,params)
    raise ValueError("Unknown tool.")


def dispatch(method, params):
    if method == "initialize":
        version = params.get("protocolVersion")
        return dict(protocolVersion=version if version in ("2024-11-05","2025-03-26","2025-06-18","2025-11-25") else "2025-06-18",
                    capabilities={"tools":{}}, serverInfo={"name":"qc-review","version":"1.1.0"})
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools":list(catalog())}
    if method == "tools/call":
        try:
            result = call(params["name"],params.get("arguments") or {})
            return {"content":[{"type":"text","text":json.dumps(result,ensure_ascii=False)}]}
        except Exception as exc:
            text = OFFLINE if isinstance(exc, OSError) else str(exc)
            if params.get("name") == "apply_change":
                text += " 核对项目后再继续，切勿自动重试。"
            return {"isError":True,"content":[{"type":"text","text":text}]}
    raise NotImplementedError


if __name__ == "__main__":
    for raw in sys.stdin.buffer:
        msg = {}
        try:
            msg = json.loads(raw)
            if "id" not in msg:
                continue
            out = {"result":dispatch(msg["method"],msg.get("params",{}))}
        except Exception:
            out = {"error":{"code":-32601,"message":"Invalid or unsupported request"}}
        print(json.dumps(dict(out, jsonrpc="2.0", id=msg.get("id") if isinstance(msg,dict) else None)),flush=True)
