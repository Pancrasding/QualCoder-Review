"""External Review tools. Only the desktop app accesses project data."""
from collections import defaultdict, deque
import json
import math
import sqlite3

from .ai_memo import extract_ai_memo, merge_public_memo

STATES = ("open", "developing", "synthesised")
RELATIONS = ("related", "supported_by", "elaborated_by", "contrast", "counterexample", "developed_by")
WRITES = ("analysis_create", "analysis_update", "analysis_link")
STR = {"type": "string"}
OFFSET = {"type": "integer", "minimum": 0}
STATE = dict(STR, enum=list(STATES))
NODE = dict(STR, description="Typed ID, e.g. analysis:1, code:5, cat:2 or excerpt:9 (ctid).")
SCOPE = dict(project=STR, session=dict(STR, description="review_session returned by project_get_status"))
SPECS = {}


def spec(name, description, props, *required):
    SPECS[name] = dict(name=name, description=description, annotations=dict(readOnlyHint=name not in WRITES),
                       inputSchema=dict(type="object", properties=props, required=list(required),
                                        additionalProperties=False))


spec("analysis_list", "Search analytical titles and public memo text, optionally by status. Pages of 25.",
     dict(query=STR, status=STATE, offset=OFFSET))
spec("analysis_read", "Read a node, its incoming and outgoing links, citations and optional memo history.",
     dict(node=NODE, history={"type": "boolean"}, offset=OFFSET), "node")
spec("analysis_graph", "Inspect named map views or the whole graph. Edges read A relation B. Positions are layout only.",
     dict(view=STR, offset=OFFSET))
spec("analysis_trace", "Trace a claim to sources or a source back to claims. Coding paths are candidates, not proof.",
     dict(node=NODE, direction=dict(STR, enum=["forward", "reverse", "both"]),
          depth={"type":"integer","minimum":1,"maximum":8}, offset=OFFSET), "node")
spec("analysis_audit", "Review support, counterexamples, disconnected claims and possible missing links. "
     "Suggestions use shared evidence only and never write.", dict(offset=OFFSET))
spec("analysis_create", "Create one analytical memo for the active coder in Full access.",
     dict(SCOPE, title=STR, memo=STR, status=STATE), "project", "session", "title", "memo")
spec("analysis_update", "Edit your analytical memo after reading its revision. Private text is preserved.",
     dict(SCOPE, node=NODE, revision=OFFSET, title=STR, memo=STR, status=STATE),
     "project", "session", "node", "revision")
spec("analysis_link", "Link A to B, e.g. A supported_by B. To adjust an existing link pass its version. "
     "Omit version for a new pair. Only one link per unordered pair.",
     dict(SCOPE, a=NODE, b=NODE, relation=dict(STR, enum=list(RELATIONS)), reason=STR, version=STR),
     "project", "session", "a", "b", "relation", "reason")


def validate(name, args):
    schema = SPECS[name]["inputSchema"]
    props = schema["properties"]
    if args.keys() - props.keys() or set(schema["required"]) - args.keys():
        raise ValueError("Check tool parameters.")
    for k, v in args.items():
        prop = props[k]
        if type(v) is not {"string":str, "integer":int, "boolean":bool}[prop["type"]]:
            raise ValueError("Invalid parameter type: " + k)
        if type(v) is int and not prop.get("minimum", 0) <= v <= prop.get("maximum", 2**63 - 1):
            raise ValueError("Invalid number.")
        if "enum" in prop and v not in prop["enum"]:
            raise ValueError("Invalid " + k)


def public(value):
    return extract_ai_memo(value or "")


def page(items, offset, size=25):
    chunk = items[offset:offset + size]
    end = offset + len(chunk)
    return dict(rows=chunk, total=len(items), next_offset=end if end < len(items) else None)


def version(row):
    import hashlib
    return hashlib.sha256(json.dumps(row, ensure_ascii=False).encode()).hexdigest()[:20]


class Graph:
    """One consistent read snapshot. No migrations or writes on reads."""
    def __init__(self, db):
        self.db = db
        self.nodes = {}
        self.edges = []
        self.views = {}
        self.connected = defaultdict(list)
        self.children = defaultdict(list)
        self.parents = defaultdict(list)
        self.notes = []
        self.ready = self.exists("qc_analysis")
        if self.ready:
            for i, title, memo, state, owner in db.execute(
                    "SELECT id,title,memo,status,owner FROM qc_analysis ORDER BY id"):
                self.notes.append(self.add("analysis", i, title, memo, status=STATES[state], owner=owner))
        for kind, table, pk, title, field in [
                ("cat", "code_cat", "catid", "name", "memo"), ("code", "code_name", "cid", "name", "memo"),
                ("file", "source", "id", "name", "memo"), ("case", "cases", "caseid", "name", "memo"),
                ("project", "project", "rowid", "'Project'", "memo"),
                ("annotation", "annotation_visible", "anid", "'Annotation'", "memo"),
                ("journal", "journal", "jid", "name", "jentry")]:
            if self.exists(table):
                query = f"SELECT {pk},{title},{field} FROM {table}"
                if kind == "journal":
                    if not self.ready:
                        continue
                    query += " WHERE 'journal:' || jid IN (SELECT a FROM qc_relation UNION SELECT b FROM qc_relation)"
                for i, label, body in db.execute(query):
                    self.add(kind, i, label, body)
        for i, parent in db.execute("SELECT catid,supercatid FROM code_cat"):
            self.child(f"cat:{parent}", f"cat:{i}")
        for i, cat, parent in db.execute("SELECT cid,catid,supercid FROM code_name"):
            self.child(f"code:{parent}" if parent else f"cat:{cat}", f"code:{i}")
        for i, cid, fid, start, end, memo, owner in db.execute(
                "SELECT ctid,cid,fid,pos0,pos1,memo,owner FROM code_text_visible ORDER BY ctid"):
            code, file = f"code:{cid}", f"file:{fid}"
            if code in self.nodes and file in self.nodes:
                key = self.add("excerpt", i, self.nodes[code]["title"], memo, code=code, file=file,
                               filename=self.nodes[file]["title"], pos0=start, pos1=end, owner=owner)
                self.child(code, key)
                self.child(file, key)
        if self.ready:
            for row in db.execute("SELECT id,a,b,kind,reason FROM qc_relation ORDER BY id"):
                i, a, b, kind, reason = row
                if a in self.nodes and b in self.nodes:
                    edge = dict(id=i, a=a, b=b, relation=RELATIONS[kind], reason=public(reason), version=version(row))
                    self.edges.append(edge)
                    self.connected[a].append(edge)
                    self.connected[b].append(edge)
            for name, focus, raw in db.execute("SELECT name,focus,positions FROM qc_map ORDER BY name"):
                if focus in self.nodes:
                    points = {k:xy for k,xy in json.loads(raw).items() if k in self.nodes and
                              isinstance(xy,list) and len(xy)==2 and
                              all(type(v) in (int,float) and math.isfinite(v) for v in xy)}
                    self.views[name] = dict(focus=focus, positions=points)

    def exists(self, table):
        return self.db.execute("SELECT 1 FROM sqlite_master WHERE name=?", (table,)).fetchone() is not None

    def add(self, kind, i, title, memo, **extra):
        key = f"{kind}:{i}"
        self.nodes[key] = dict(node=key, title=public(title), memo=public(memo), **extra)
        return key

    def child(self, parent, key):
        if parent in self.nodes:
            self.children[parent].append(key)
            self.parents[key].append(parent)

    def check(self, node):
        if node not in self.nodes:
            raise ValueError("Node not found or hidden. Refresh the project.")
        return self.nodes[node]

    def item(self, key):
        result = self.check(key).copy()
        if key.startswith("excerpt:"):
            quote, line = self.db.execute(
                """SELECT t.seltext, 1+length(substr(s.fulltext,1,t.pos0))
                -length(replace(substr(s.fulltext,1,t.pos0),char(10),''))
                FROM code_text_visible t JOIN source s ON t.fid=s.id WHERE t.ctid=?""",
                (int(key.split(":")[1]),)).fetchone()
            result.update(quote=quote, line_start=line)
        return result

    def revision(self, node):
        return self.db.execute("SELECT coalesce(max(id),0) FROM qc_revision WHERE node=?", (node,)).fetchone()[0]

    def detail(self, key, history, offset):
        result = self.item(key)
        result.update(links=self.connected[key], parents=self.parents[key], children=self.children[key])
        if key in self.notes:
            from .review_note_tools import CITATION
            result["citations"] = []
            for match in CITATION.finditer(result["memo"]):
                label, num, title = match.groups()
                prefix = "code" if label in ("Code", "编码") else "cat"
                target = f"{prefix}:{num}"
                exact = target in self.nodes and self.nodes[target]["title"] == title
                result["citations"].append(dict(text=match.group(), node=target if exact else None))
            result["revision"] = self.revision(key)
            if history:
                rows = self.db.execute("SELECT id,stamp,title,body,status FROM qc_revision "
                                       "WHERE node=? ORDER BY id DESC LIMIT 11 OFFSET ?", (key,offset)).fetchall()
                result["history"] = [dict(id=i, stamp=ts, title=public(t), memo=public(m), status=STATES[s])
                                     for i,ts,t,m,s in rows[:10]]
                result["next_offset"] = offset + 10 if len(rows)>10 else None
        return result

    def graph(self, view, offset):
        if view is not None and view not in self.views:
            raise ValueError("Unknown saved view.")
        current = self.views.get(view)
        if current:
            keys = set(current["positions"]) | {current["focus"]}
        else:
            keys = set(self.notes) | set(self.connected)
        edges = [e for e in self.edges if e["a"] in keys and e["b"] in keys]
        part = page(sorted(keys), offset, 50)
        part["rows"] = [dict(node=k, title=self.nodes[k]["title"]) for k in part["rows"]]
        # Return each edge once, on its source page.
        sources = {x["node"] for x in part["rows"]}
        return dict(part, views=list(self.views), view=current,
                    links=[e for e in edges if e["a"] in sources])

    def walk(self, start, direction, depth):
        """Follow explicit links and typed containment without turning siblings into evidence."""
        self.check(start)
        queue = deque([(start, [])])
        seen = {start}
        while queue:
            key, path = queue.popleft()
            if len(path) >= depth:
                continue
            steps = []
            for edge in self.connected[key]:
                reverse = edge["b"] == key
                if (reverse and direction=="forward") or (not reverse and direction=="reverse"):
                    continue
                other = edge["a"] if reverse else edge["b"]
                steps.append((other, dict(edge, reverse=reverse)))
            if direction != "reverse":
                steps.extend((target,dict(a=key,b=target,relation="contains",reverse=False))
                             for target in self.children[key])
            if direction != "forward":
                steps.extend((target,dict(a=target,b=key,relation="contains",reverse=True))
                             for target in self.parents[key])
            for other, step in steps:
                if other in seen:
                    continue
                seen.add(other)
                route = path + [step]
                yield other, route
                queue.append((other, route))

    def trace(self, node, direction, depth, offset):
        if direction == "both":
            directions = ["forward","reverse"]
        else:
            directions = [direction]
        routes = [(k,p,d) for d in directions for k,p in self.walk(node, d, depth)]
        part = page(routes, offset, 15)
        part["rows"] = [dict(item=self.item(k), path=p, direction=d,
                             candidate=any(step["relation"]=="contains" for step in p))
                        for k,p,d in part["rows"]]
        return dict(part, root=self.item(node), depth=depth,
                    scope="One shortest path per node and direction. Containment is not support.")

    def audit(self, offset):
        def targets(n):
            return {e["b"] for e in self.connected[n] if e["a"]==n and
                    e["b"].split(":")[0] in ("code","excerpt","cat")}
        sets = {n:targets(n) for n in self.notes}
        part = page(self.notes, offset, 15)
        rows = []
        for n in part["rows"]:
            out = [e for e in self.connected[n] if e["a"]==n]
            neighbours = {e["a"] for e in self.connected[n]} | {e["b"] for e in self.connected[n]}
            shared = [dict(node=k,title=self.nodes[k]["title"],via=sorted(sets[k] & sets[n]))
                      for k in self.notes if k != n and k not in neighbours and sets[k] & sets[n]]
            direct = [e["b"] for e in out if e["b"].startswith("excerpt:")]
            supports = [e["b"] for e in out if e["relation"]=="supported_by"]
            challenges = [e["b"] for e in out if e["relation"]=="counterexample"]
            rows.append(dict(node=n,title=self.nodes[n]["title"],direct_excerpts=direct,
                             supported_by=supports, counterexamples=challenges,
                             isolated=not self.connected[n], no_explicit_support=not supports,
                             no_excerpt_path=not any(k.startswith("excerpt:") for k,_ in self.walk(n,"forward",8)),
                             possible_links=shared))
        part["rows"] = rows
        return dict(part,scope="Visible links, paths up to eight hops. Shared references suggest links, not conclusions.")


def change(graph, name, args, coder):
    from . import review_analysis as A
    db = graph.db
    if name == "analysis_link":
        a,b = args["a"],args["b"]
        graph.check(a)
        graph.check(b)
        if a == b or not (a in graph.notes or b in graph.notes):
            raise ValueError("Use two distinct nodes including an analytical memo.")
        kind = RELATIONS.index(args["relation"])
        current = next((e for e in graph.connected[a] if b in (e["a"],e["b"])),None)
        if current:
            if args.get("version") != current["version"]:
                raise ValueError("Link exists or changed. Read it and confirm the new direction and reason.")
            original = db.execute("SELECT reason FROM qc_relation WHERE id=?", (current["id"],)).fetchone()[0]
            db.execute("UPDATE qc_relation SET a=?,b=?,kind=?,reason=? WHERE id=?",
                       (a,b,kind,merge_public_memo(original,args["reason"]),current["id"]))
        elif "version" in args:
            raise ValueError("Link no longer exists.")
        else:
            A.connect(db,A.parse(a),[A.parse(b)],kind,public(args["reason"]))
        return dict(a=a,b=b,relation=RELATIONS[kind],updated=bool(current))
    if "title" in args and (not args["title"].strip() or "#####" in args["title"]):
        raise ValueError("Enter a nonempty public title.")
    if name == "analysis_create":
        key = A.create(db,args["title"],STATES.index(args.get("status","open")),coder,text=public(args["memo"]))
        node = A.token(key)
    else:
        node = args["node"]
        item = graph.check(node)
        if node not in graph.notes or item["owner"] != coder:
            raise ValueError("Only the active coder's analytical memo can be edited.")
        if graph.revision(node) != args["revision"]:
            raise ValueError("Memo changed. Read the latest revision first.")
        key = A.parse(node)
        title, body = db.execute("SELECT title,memo FROM qc_analysis WHERE id=?", (key[1],)).fetchone()
        if "title" in args:
            title = merge_public_memo(title, args["title"].strip())
        if "memo" in args:
            body = merge_public_memo(body,args["memo"])
        db.execute("UPDATE qc_analysis SET title=?,memo=?,status=? WHERE id=?",
                   (title,body,
                    STATES.index(args.get("status",item["status"])),key[1]))
    return dict(node=node,revision=graph.revision(node),created=name=="analysis_create")


def execute(server, name, args):
    validate(name,args)
    write = name in WRITES
    app = server.app
    original = app.conn
    def guard():
        if original is None or app.conn is not original:
            raise ValueError("The active project changed.")
        if write:
            if server._current_ai_permissions() != server.AI_PERMISSION_FULL_ACCESS:
                raise ValueError("Full access is required.")
            if args["session"] != server.review_session or args["project"] != server._tool_project_get_status()["project_name"]:
                raise ValueError("Project changed. Read project_get_status before editing.")
    guard()
    db = server._connect()
    try:
        if not write:
            db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        graph = Graph(db)
        off = args.get("offset",0)
        if write:
            result = change(graph,name,args,app.settings["codername"])
        elif name == "analysis_list":
            query = args.get("query","").casefold()
            result = page([n for k in graph.notes if (n:=graph.nodes[k]) and
                           n["status"] == args.get("status",n["status"]) and
                           query in (n["title"]+"\n"+n["memo"]).casefold()],off)
        elif name == "analysis_read":
            result = graph.detail(args["node"],args.get("history",False),off)
        elif name == "analysis_graph":
            result = graph.graph(args.get("view"),off)
        elif name == "analysis_trace":
            result = graph.trace(args["node"],args.get("direction","both"),args.get("depth",4),off)
        else:
            result = graph.audit(off)
        guard()
        db.commit()
        if write:
            app.delete_backup = False
        return dict(result,tool=name)
    except sqlite3.IntegrityError as err:
        raise ValueError("Duplicate title or link. Refresh the graph first.") from err
    finally:
        db.close()
