"""盟府 MCP 门面用例：工具面行为与「永不回显钥匙」契约。

内核用例见 test_mengfu.py；本文件只测 MCP 门面层。
mcp SDK 缺失时整组跳过（内核保持纯标准库，门面才依赖 mcp>=1.0）。
"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import mcp  # noqa: F401
    HAS_MCP = True
except ImportError:
    HAS_MCP = False


@unittest.skipUnless(HAS_MCP, "mcp SDK not installed; MCP facade tests skipped")
class MengfuMcpFacadeTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.state_path = os.path.join(self._tmp.name, "mengfu_state.json")
        os.environ["MENGFU_STATE"] = self.state_path
        import importlib
        from mcp_server import server
        importlib.reload(server)
        self.server = server

    def tearDown(self):
        self._tmp.cleanup()
        os.environ.pop("MENGFU_STATE", None)

    def test_01_scan_reports_coordinates_only(self):
        secret = "a" * 40
        r = self.server.scan_text("前缀 %s 后缀" % secret)
        self.assertEqual(r["count"], 1)
        f = r["findings"][0]
        self.assertEqual(f["line"], 1)
        self.assertEqual(f["col"], 4)
        self.assertEqual(f["length"], 40)
        self.assertNotIn(secret, json.dumps(r, ensure_ascii=False))

    def test_02_scan_clean_text(self):
        r = self.server.scan_text("普通文本，没有密钥形态片段")
        self.assertEqual(r["count"], 0)

    def test_03_register_and_list(self):
        r = self.server.register_credential(
            "env/TOKEN_PATH", 90, "push", "kernel-file")
        self.assertTrue(r["ok"])
        listing = self.server.list_credentials()
        self.assertEqual(listing["refs"], ["env/TOKEN_PATH"])

    def test_04_register_rejects_key_shaped_ref(self):
        r = self.server.register_credential(
            "a" * 40, 90, "push", "kernel-file")
        self.assertFalse(r["ok"])
        self.assertIn("钥匙", r["error"])

    def test_05_rotation_math(self):
        self.server.register_credential("svc/KEY_A", 90, "sign", "vault")
        r = self.server.check_rotation("svc/KEY_A")
        self.assertTrue(r["ok"])
        self.assertFalse(r["due"])
        self.assertGreater(r["remaining_days"], 89.9)
        # 零轮换期：登记即到期
        self.server.register_credential("svc/KEY_A0", 0, "sign", "vault")
        r0 = self.server.check_rotation("svc/KEY_A0")
        self.assertTrue(r0["ok"])
        self.assertTrue(r0["due"])
        self.assertLessEqual(r0["remaining_days"], 0.0)

    def test_06_rotation_unknown_ref_errors(self):
        r = self.server.check_rotation("nope/MISSING")
        self.assertFalse(r["ok"])

    def test_07_revoke_then_register_rejected(self):
        self.server.register_credential("svc/KEY_B", 30, "read", "file")
        r = self.server.revoke_credential("svc/KEY_B", reason="轮换到期")
        self.assertTrue(r["ok"])
        r2 = self.server.register_credential("svc/KEY_B", 30, "read", "file")
        self.assertFalse(r2["ok"])
        self.assertIn("reissue", r2["error"])

    def test_08_revoke_reason_cannot_be_key_shaped(self):
        self.server.register_credential("svc/KEY_C", 30, "read", "file")
        r = self.server.revoke_credential("svc/KEY_C", reason="b" * 40)
        self.assertFalse(r["ok"])
        self.assertIn("钥匙", r["error"])

    def test_09_audit_intact_after_mutations(self):
        self.server.register_credential("svc/KEY_D", 30, "read", "file")
        self.server.revoke_credential("svc/KEY_D", reason="例行轮换")
        r = self.server.audit_intact()
        self.assertTrue(r["intact"])
        self.assertGreaterEqual(r["events"], 2)
        self.assertEqual(r["last_seq"], r["events"])

    def test_10_state_file_never_contains_key_material(self):
        self.server.register_credential("env/TOKEN_PATH2", 90, "push", "kernel-file")
        raw = open(self.state_path, encoding="utf-8").read()
        data = json.loads(raw)
        self.assertIn("registered", data)
        # 政策册结构上只应有引用名与政策字段
        for item in data["registered"]:
            self.assertNotIn("secret", item)
            self.assertNotIn("key", item)


if __name__ == "__main__":
    unittest.main()
