# SPDX-License-Identifier: Apache-2.0
"""slopdam mcp: the Model Context Protocol server (src/slopdam/mcp.py)."""
import io
import json
import os
import subprocess
import sys
from pathlib import Path

from slopdam import __version__
from slopdam.mcp import PROTOCOL_VERSIONS, Server, serve

SRC = str(Path(__file__).resolve().parent.parent / "src")


def call(server, name, **arguments):
    r = server.handle({"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": name, "arguments": arguments}})
    return r["result"]


def started(version="2025-06-18"):
    s = Server()
    r = s.handle({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                  "params": {"protocolVersion": version, "capabilities": {}, "clientInfo": {"name": "t", "version": "0"}}})
    return s, r


def test_initialize_agrees_on_a_version():
    _, r = started("2025-06-18")
    assert r["result"]["protocolVersion"] == "2025-06-18"
    assert r["result"]["serverInfo"] == {"name": "slopdam", "title": "slopdam", "version": __version__}
    assert r["result"]["capabilities"]["tools"] == {"listChanged": False}
    _, r = started("1999-01-01")
    assert r["result"]["protocolVersion"] == PROTOCOL_VERSIONS[0]


def test_tools_list():
    s, _ = started()
    tools = s.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})["result"]["tools"]
    assert [t["name"] for t in tools] == ["clean", "check"]
    assert all(t["inputSchema"]["type"] == "object" and t["annotations"]["readOnlyHint"] for t in tools)


def test_clean():
    s, _ = started()
    r = call(s, "clean", text="✅ **Saved** — 3 rows 🎉")
    assert r == {"content": [{"type": "text", "text": "Saved: 3 rows"}], "isError": False,
                 "structuredContent": {"text": "Saved: 3 rows"}}
    assert call(s, "clean", text="✅ **Saved** — 3 rows", profile="dev")["structuredContent"]["text"] == "[OK] Saved - 3 rows"
    assert call(s, "clean", text="❌ Upload failed", profile="dev", log_level="ERROR")["structuredContent"]["text"] == "Upload failed"
    assert call(s, "clean", text="✅ ok", disable=["emoji"])["structuredContent"]["text"] == "✅ ok"


def test_old_protocol_gets_text_only():
    s, _ = started("2024-11-05")
    r = call(s, "clean", text="Done — ok")
    assert r == {"content": [{"type": "text", "text": "Done: ok"}], "isError": False}


def test_check_text_and_files(tmp_path):
    s, _ = started()
    out = call(s, "check", text="Saved — done 🎉")["structuredContent"]
    assert [f["rule"] for f in out["findings"]] == ["dash.run", "emoji.pictograph"] and out["count"] == 2
    assert "path" not in out["findings"][0]
    out = call(s, "check", text='x = "— not a log"\nlog.info("ok ✅")', filename="a.py")["structuredContent"]
    assert [(f["path"], f["line"], f["rule"]) for f in out["findings"]] == [("a.py", 2, "emoji.pictograph")]
    (tmp_path / "app.py").write_text('import logging\nlogging.info("✅ Saved — done")\n', encoding="utf-8")
    cwd = os.getcwd()
    os.chdir(tmp_path)
    try:
        out = call(s, "check", paths=["."])["structuredContent"]
    finally:
        os.chdir(cwd)
    assert out["count"] == 2 and {f["path"] for f in out["findings"]} == {"./app.py"}


def test_clean_check_find_nothing_in_clean_text():
    s, _ = started()
    r = call(s, "check", text="Saved 3 rows")
    assert r["structuredContent"] == {"findings": [], "count": 0} and r["content"][0]["text"] == "No traces found."


def test_bad_arguments_are_tool_errors():
    s, _ = started()
    for args in ({}, {"text": 1}, {"text": "x", "profile": "nope"}, {"text": "x", "colour": "red"}):
        r = call(s, "clean", **args)
        assert r["isError"] is True and r["content"][0]["text"].startswith("slopdam: ")
    assert call(s, "check")["isError"] and call(s, "check", text="x", paths=["."])["isError"]
    assert call(s, "check", paths=["/no/such/dir"])["isError"]


def test_protocol_errors():
    s, _ = started()
    assert s.handle({"jsonrpc": "2.0", "id": 3, "method": "nope"})["error"]["code"] == -32601
    assert s.handle({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "x"}})["error"]["code"] == -32602
    assert s.handle({"id": 5, "method": "ping"})["error"]["code"] == -32600
    assert s.handle({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None
    assert s.handle({"jsonrpc": "2.0", "id": 6, "method": "ping"}) == {"jsonrpc": "2.0", "id": 6, "result": {}}


def test_serve_reads_and_writes_lines():
    lines = [json.dumps({"jsonrpc": "2.0", "id": 1, "method": "ping"}), "", "{bad json",
             json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"})]
    out = io.StringIO()
    serve(stdin=io.StringIO("\n".join(lines) + "\n"), stdout=out)
    replies = [json.loads(l) for l in out.getvalue().splitlines()]
    assert replies == [{"jsonrpc": "2.0", "id": 1, "result": {}},
                       {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}]


def test_server_process_over_stdio():
    msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "0"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "clean", "arguments": {"text": "완료 ㅡ 다음 ✅"}}}]
    env = {**os.environ, "PYTHONPATH": SRC, "PYTHONIOENCODING": "ascii"}  # the server must not depend on the locale
    p = subprocess.run([sys.executable, "-m", "slopdam", "--profile", "dev", "mcp"], input="\n".join(json.dumps(m) for m in msgs) + "\n",
                       capture_output=True, text=True, encoding="utf-8", env=env, timeout=60)
    replies = [json.loads(l) for l in p.stdout.splitlines()]
    assert [r["id"] for r in replies] == [1, 2] and p.stderr == ""
    assert replies[1]["result"]["structuredContent"]["text"] == "완료 - 다음"
