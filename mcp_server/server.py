"""盟府 MCP 服务器（stdio）：凭据治理政策层的 MCP 工具面。

工具面五件：
  scan_text          泄漏体检：只报位置不回显内容（无状态）
  register_credential 登记引用与政策（拒绝钥匙形态内容）
  check_rotation     轮换体检：是否到期＋剩余天数
  list_credentials   在册概览：只回引用名
  revoke_credential  注销引用并留痕
  audit_intact       审计簿完整性核验（seq 连续无断链）

状态：JSON 政策册（环境变量 MENGFU_STATE，默认 ./mengfu_state.json），
册内只有引用名、政策字段与注销理由，结构上放不进钥匙。
依赖：mcp>=1.0（仅本门面需要，内核保持纯标准库）。
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp.server.fastmcp import FastMCP

from mengfu import VaultPolicy, scan_text as _scan_text

STATE_PATH = os.environ.get(
    "MENGFU_STATE", os.path.join(os.getcwd(), "mengfu_state.json"))

mcp = FastMCP("mengfu-credential-vault")


_vault = None


def _load() -> VaultPolicy:
    """进程内持有政策册正本：首次调用从状态册恢复，此后内存续写。

    审计簿随进程累积，audit_intact 才有完整语义；外部手改状态册
    在本进程内不被感知（单服务器持有，勿并行手改）。
    """
    global _vault
    if _vault is None:
        _vault = VaultPolicy()
        if os.path.exists(STATE_PATH):
            with open(STATE_PATH, encoding="utf-8") as f:
                data = json.load(f)
            _vault.restore_state(data)
    return _vault


def _save(vault: VaultPolicy) -> None:
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(vault.export_state(), f, ensure_ascii=False, indent=2)


@mcp.tool()
def scan_text(text: str) -> dict:
    """泄漏体检：找出文本中疑似真实密钥的片段位置。

    只返回 {"line", "col", "length"} 坐标，绝不回显命中内容本身——
    盟府永不转抄钥匙，体检报告同样只给坐标不给内容。
    """
    findings = _scan_text(text)
    return {"findings": findings, "count": len(findings),
            "note": "只报坐标不回显内容；命中处请自行删除或换引用名"}


@mcp.tool()
def register_credential(ref: str, rotation_days: int, scope: str, storage: str) -> dict:
    """登记凭据引用与治理政策（钥匙本身永远不进册）。

    ref 必须是引用名（路径、环境变量名等）；ref 与各字段均不得是
    长随机串形态的疑似真实密钥。已注销的引用须走 reissue 流程，
    本工具拒收直接登记。
    """
    vault = _load()
    try:
        vault.register(ref, {"rotation_days": rotation_days,
                             "scope": scope, "storage": storage})
    except (ValueError, KeyError) as ex:
        return {"ok": False, "error": str(ex)}
    _save(vault)
    return {"ok": True, "ref": ref, "state": STATE_PATH}


@mcp.tool()
def check_rotation(ref: str) -> dict:
    """轮换体检：返回该引用是否到期应轮换及剩余天数。未登记的引用报错不静默。"""
    vault = _load()
    try:
        due, remaining = vault.due_for_rotation(ref)
    except KeyError as ex:
        return {"ok": False, "error": str(ex)}
    return {"ok": True, "ref": ref, "due": due,
            "remaining_days": round(remaining, 2)}


@mcp.tool()
def list_credentials() -> dict:
    """在册概览：只回引用名清单，不回显任何政策值或密钥内容。"""
    vault = _load()
    return {"refs": vault.list_refs(), "count": len(vault.list_refs())}


@mcp.tool()
def revoke_credential(ref: str, reason: str = "") -> dict:
    """注销引用：移入注销册并审计留痕。注销理由同样不得是钥匙形态内容。"""
    vault = _load()
    try:
        vault.revoke(ref, reason=reason)
    except (ValueError, KeyError) as ex:
        return {"ok": False, "error": str(ex)}
    _save(vault)
    return {"ok": True, "ref": ref,
            "note": "重发须凭完整新政策走 reissue 流程"}


@mcp.tool()
def audit_intact() -> dict:
    """审计簿完整性核验：seq 必须从 1 起连续无断链，任何删改当场现形。"""
    vault = _load()
    trail = vault.audit_trail()
    return {"intact": vault.audit_intact(), "events": len(trail),
            "last_seq": trail[-1]["seq"] if trail else 0}


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
