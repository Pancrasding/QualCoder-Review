"""Run without opening a real project or contacting a model."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "plugins/qc-review/bridge.py"
spec = importlib.util.spec_from_file_location("bridge", SCRIPT)
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)


class TestBridge(unittest.TestCase):
    def setUp(self):
        self.s = dict(project_name="Demo", ai_permission_level="sandboxed", project_memo="example")
        self.create = dict(project="Demo", operation="codes_create_code",
                           arguments_json=json.dumps({"name": "Shade"}))
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        for target, value in [("DRAFTS", Path(temp.name)), ("PORT", 0)]:
            change = patch.object(bridge, target, value)
            change.start()
            self.addCleanup(change.stop)
        status = patch.object(bridge, "status", side_effect=lambda: self.s.copy())
        status.start()
        self.addCleanup(status.stop)

    def test_discovery_while_offline(self):
        query = dict(id=1, jsonrpc="2.0", method="tools/list", params={})
        out = subprocess.check_output([sys.executable, "-I", "-B", str(SCRIPT)],
                                      input=(json.dumps(query)+"\n").encode(), timeout=10)
        tools = json.loads(out)["result"]["tools"]
        self.assertEqual(len(tools), 17)
        self.assertNotIn("codes_create_code", [t["name"] for t in tools])
        self.assertNotIn("project_memo", bridge.call("project_get_status", {}))

    def test_sandbox(self):
        with patch.object(bridge, "native") as call:
            for op in bridge.WRITE:
                with self.assertRaises(ValueError):
                    bridge.call("apply_change", dict(self.create, operation=op))
                with self.assertRaises(ValueError):
                    bridge.call(op, {"project":"Demo"})
            bridge.call("save_draft", {"project":"Demo", "proposal":"Follow up"})
            self.assertEqual(bridge.call("drafts", {"project":"Demo"})[0]["proposal"], "Follow up")
            call.assert_not_called()

    def test_other_project_and_read_only(self):
        with patch.object(bridge, "native") as call:
            for mode in ["read_only", None, "unknown"]:
                self.s["ai_permission_level"] = mode
                with self.assertRaises(ValueError):
                    bridge.call("apply_change", self.create)
                with self.assertRaises(ValueError):
                    bridge.call("save_draft", dict(project="Demo", proposal="x"))
            self.s["ai_permission_level"] = "full_access"
            with self.assertRaises(ValueError):
                bridge.call("apply_change", dict(self.create, project="Other"))
            call.assert_not_called()
            bridge.call("apply_change", self.create)
            call.assert_called_once_with("codes_create_code", {"name":"Shade"})

    def test_excerpt_search(self):
        def data(name, args):
            if name == "codes_get_tree":
                return {"codes":[{"cid":5}]}
            cursor = int("cursor=1" in args["uri"])
            page = {"segments":[{"ctid":cursor, "memo":"再问" if cursor else "another", "quote":"private"}],
                    "selection":{"truncated":not cursor, "next_cursor":cursor+1}}
            return [{"text":json.dumps(page)}]
        with patch.object(bridge, "native", side_effect=data):
            results = bridge.call("find_excerpt_memos", {"terms":["再问"]})
            self.assertEqual([row["ctid"] for row in results["rows"]], [1])
            self.assertNotIn("quote",results["rows"][0])
            self.assertIsNone(results["next_page"])
