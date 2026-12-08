# mengfu · Mengfu (The Covenant Vault)

[中文](README.md) | English

Daotong operator spectrum · single-operator repository: `mengfu` and its full test suite. The full spectrum (17 operators + master evolution loop + MCP facade) lives in [daotong-ops main repository](https://github.com/tanbopiao/daotong-ops).

## Name semantics

- Classical origin: the covenant vault — the office that keeps the records of covenants
- Engineering mapping: a key-governance policy layer that never stores real keys

## What is this

A pure-standard-library credential governance policy layer: credentials are registered only as "reference name + governance policy", and the key itself never enters the ledger. It provides rotation due-date checks, revoke-and-reissue, an append-only governance audit trail, and a leak scan that reports locations without ever echoing contents. It keeps a clear ledger of "which key is due for rotation, who touched the policy, and whether any text accidentally hides a secret".

## Classical-to-engineering mapping

| Classical name | Kernel object | Responsibility |
|--------|----------|------|
| Covenant vault | `VaultPolicy` | Registers references and policies only; key-shaped content is always rejected |
| Rotation | `due_for_rotation` | Rotation period counted from registration time; due items are reported, unregistered ones are never silently skipped |
| Revoke / reissue | `revoke / reissue` | Revocations are logged; reissue requires a complete new policy and restarts the clock |
| Audit trail | `audit_trail` | Append-only, sequential `seq`, records action metadata only — never policy values |
| Leak scan | `scan_text` | Locates suspected key fragments in text, reporting line/column/length only, never echoing contents |

## Quick start

```python
from mengfu import VaultPolicy, scan_text

vault = VaultPolicy()
vault.register("env/ATOMGIT_TOKEN_PATH",
               {"rotation_days": 90, "scope": "push", "storage": "kernel-file"})

vault.due_for_rotation("env/ATOMGIT_TOKEN_PATH", as_of=89 * 86400)  # (False, 1.0)
vault.revoke("env/ATOMGIT_TOKEN_PATH", reason="rotation due")
vault.reissue("env/ATOMGIT_TOKEN_PATH",
              {"rotation_days": 90, "scope": "push", "storage": "kernel-file"})

scan_text("a long random string slipped into the config")  # reports location only, never echoes contents
```

Command line:

```bash
python tools/mengfu.py register --ref env/TOKEN_PATH --rotation-days 90 --scope push --storage kernel-file
python tools/mengfu.py rotation --ref env/TOKEN_PATH
python tools/mengfu.py revoke --ref env/TOKEN_PATH --reason rotation-due
python tools/mengfu.py scan --file path/to/scan.py
python tools/mengfu.py audit
```

## MCP facade

Mengfu is also served as an MCP server (stdio); the kernel stays pure standard library, and the facade depends on `mcp>=1.0`:

```json
{
  "mcpServers": {
    "mengfu": {
      "command": "python3",
      "args": ["run_mcp_server.py"],
      "cwd": "<repository root>",
      "env": { "MENGFU_STATE": "/path/to/mengfu_state.json" }
    }
  }
}
```

Tool surface:

| Tool | Responsibility | Contract |
|------|------|------|
| `scan_text` | Leak scan | Reports line/col/length coordinates only, never echoes matched content |
| `register_credential` | Register reference and policy | Key-shaped content (long random strings) is always rejected |
| `check_rotation` | Rotation check | Due items are reported; unregistered ones are never silently skipped |
| `list_credentials` | Registry overview | Returns reference names only, never policy values |
| `revoke_credential` | Revocation with audit trail | The reason must not be key-shaped either; reissue goes through the `reissue` flow |
| `audit_intact` | Audit verification | Sequential `seq` with no broken links; edits or deletions surface on the spot |

Machine-readable metadata is in the root `server.json`. The state ledger is JSON (`MENGFU_STATE`, default `./mengfu_state.json`) and structurally contains only reference names, policy fields and revocation reasons — a key cannot fit into it.

## Design conventions

- Pure standard library, no third-party dependencies.
- The vault never stores real keys: reference names, policy values and revocation reasons that look like keys (random hex/base64 strings of length ≥ 32) are always rejected.
- Revoked references cannot be registered directly; reissue requires `reissue()` with a complete new policy.
- The audit trail is append-only and metadata-only; the leak scan reports coordinates only and never echoes contents.

## Regression

`regression.md` records the twelve regression rules (registration, rotation, revocation, audit, scan and engineering contracts). Run:

```bash
python3 -m unittest discover -s . -p "test_*.py"
```

## License

MIT Licensed

<!-- ECOSYSTEM:START -->
---
**Ecosystem**: this work belongs to the [YUANSHU tool shelf](https://github.com/tanbopiao) (21 MCP servers, auto-aggregated).
Sibling works: [tanze](https://github.com/tanbopiao/tanze) (deep research) · [pialuo](https://github.com/tanbopiao/pialuo) (web extraction) · [wengu](https://github.com/tanbopiao/wengu) (cross-session memory) · [jiwei](https://github.com/tanbopiao/jiwei) (pixel effects) · [constraint-runtime](https://github.com/tanbopiao/constraint-runtime) (constraint governance) · [agent-eval-engine](https://github.com/tanbopiao/agent-eval-engine) (verifiable evaluation) · [all works](https://github.com/tanbopiao)
<!-- ECOSYSTEM:END -->

<!-- PORTAL:START (auto portal links, do not remove) -->

---

<p align="center">
  🌐 <a href="https://www.huodouai.com">Huodou Cloud AIOS · Official site</a> ｜
  🧩 <a href="https://www.modelscope.cn/profile/zongyuanroot">ModelScope profile</a> ｜
  🧭 <a href="https://github.com/tanbopiao#从这里开始--start-here">More works · Portal navigation</a>
</p>

<p align="center"><sub>Portal links auto-appended · append-only, never overwrite · Powered by YUANSHU</sub></p>
<!-- PORTAL:END -->
