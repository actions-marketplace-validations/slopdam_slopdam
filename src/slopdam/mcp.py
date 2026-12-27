# SPDX-License-Identifier: Apache-2.0
"""An MCP server: ``slopdam mcp`` offers ``clean`` and ``check`` to agents and editors.

It speaks the Model Context Protocol over stdio: one JSON-RPC 2.0 message per line on stdin,
one per line on stdout, diagnostics on stderr. Standard library only. Settings come from the
nearest slopdam.toml or [tool.slopdam] in pyproject.toml, as for the CLI, and a tool call's own
arguments win over them.

Client setup, for example in a client's ``mcpServers`` table::

    "slopdam": {"command": "slopdam", "args": ["mcp"]}
"""
from __future__ import annotations

import json
import os
import sys
from typing import Callable, Optional

from . import __version__
from .config import SCOPES, Config, ConfigError, config_from_env, load_config
from .rules import DASH_INLINE, LEVELS, PROFILES, Sanitizer

PROTOCOL_VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")  # newest first
LOG_LEVELS = {"DEBUG": 10, "INFO": 20, "WARNING": 30, "ERROR": 40, "CRITICAL": 50}

PARSE_ERROR, INVALID_REQUEST, METHOD_NOT_FOUND, INVALID_PARAMS = -32700, -32600, -32601, -32602

_OPTIONS = {
    "profile": {"type": "string", "enum": list(PROFILES), "description": "reader: plain text for people (default); dev: grep-friendly, status emoji become [OK] [FAIL] [WARN]"},
    "level": {"type": "string", "enum": list(LEVELS), "description": "basic (default), strong (also filler words and known openers), strict (also reports any non-ASCII symbol)"},
    "dash_inline": {"type": "string", "enum": list(DASH_INLINE), "description": "reader: what a dash between words becomes (default colon)"},
    "disable": {"type": "array", "items": {"type": "string"}, "description": "rule IDs or groups to turn off, such as emoji.status or emoji"},
}
_FINDING = {
    "type": "object",
    "properties": {
        "path": {"type": "string"}, "line": {"type": "integer"}, "col": {"type": "integer"},
        "rule": {"type": "string"}, "text": {"type": "string"}, "fix": {"type": ["string", "null"]},
    },
    "required": ["line", "col", "rule", "text", "fix"],
}
TOOLS = [
    {
        "name": "clean",
        "title": "Clean text",
        "description": "Remove the traces AI tools leave in log messages and console output (em dashes and look-alike "
                       "lines such as the Korean ㅡ, decorative emoji, markdown bold and headings, separator lines, curly "
                       "quotes, invisible characters) and return the cleaned text. Deterministic: the same input "
                       "always gives the same output. URLs, paths, inline code and key=value values are left alone.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "the text to clean, one or more lines"},
                **_OPTIONS,
                "log_level": {"type": "string", "enum": list(LOG_LEVELS), "description": "dev: the log level of the message; a status tag the level already says is dropped"},
            },
            "required": ["text"],
        },
        "outputSchema": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]},
        "annotations": {"readOnlyHint": True, "idempotentHint": True, "openWorldHint": False},
    },
    {
        "name": "check",
        "title": "Check text or files",
        "description": "Find the traces AI tools leave, with the rule ID, position and suggested fix of each, without "
                       "changing anything. Give text, or paths of source files and directories: in source files only "
                       "the strings of log and print calls are checked (scope log-calls), as by `slopdam check`.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "text to check; every line counts unless filename is given"},
                "filename": {"type": "string", "description": "with text: check it as if it were this source file (by extension)"},
                "paths": {"type": "array", "items": {"type": "string"}, "description": "files or directories to check, relative to the server's working directory"},
                "scope": {"type": "string", "enum": list(SCOPES), "description": "for source files: log-calls (default), strings (Python literals), all (every line)"},
                **_OPTIONS,
            },
        },
        "outputSchema": {
            "type": "object",
            "properties": {"findings": {"type": "array", "items": _FINDING}, "count": {"type": "integer"}},
            "required": ["findings", "count"],
        },
        "annotations": {"readOnlyHint": True, "idempotentHint": True, "openWorldHint": False},
    },
]


class ToolError(ValueError):
    """A problem with a tool call's arguments, reported to the model as a tool result with isError."""


def _config(args: dict, defaults: dict) -> Config:
    """The settings file, then the server's command line options, then the call's arguments."""
    try:
        cfg = load_config(defaults.get("config") or config_from_env(), start=".")
    except ConfigError as e:
        raise ToolError(str(e)) from e
    for source in (defaults, args):
        for key in ("profile", "level", "dash_inline", "scope"):
            if source.get(key):
                setattr(cfg, key, source[key])
        cfg.disable = tuple(cfg.disable) + tuple(source.get("disable") or ())
    return cfg


def _check_args(args: dict, schema: dict) -> None:
    props = schema["properties"]
    for key in schema.get("required", []):
        if key not in args:
            raise ToolError(f"missing argument: {key}")
    for key, value in args.items():
        spec = props.get(key)
        if spec is None:
            raise ToolError(f"unknown argument: {key}")
        if spec["type"] == "string" and not isinstance(value, str):
            raise ToolError(f"{key} must be a string")
        if spec["type"] == "array" and not (isinstance(value, list) and all(isinstance(v, str) for v in value)):
            raise ToolError(f"{key} must be a list of strings")
        if "enum" in spec and value not in spec["enum"]:
            raise ToolError(f"{key} must be one of {', '.join(spec['enum'])}")


def _sanitizer(cfg: Config) -> Sanitizer:
    return Sanitizer(cfg.profile, cfg.level, disable=cfg.disable, dash_inline=cfg.dash_inline)


def tool_clean(args: dict, defaults: dict) -> dict:
    s = _sanitizer(_config(args, defaults))
    return {"text": s.clean(args["text"], LOG_LEVELS.get(args.get("log_level")))}


def tool_check(args: dict, defaults: dict) -> dict:
    from .cli import _hits, _read, iter_files  # the same file walking and scopes as `slopdam check`

    if ("text" in args) == ("paths" in args):
        raise ToolError("give either text or paths")
    cfg = _config(args, defaults)
    s = _sanitizer(cfg)
    found = []
    if "text" in args:
        name = args.get("filename", "")
        scope = cfg.scope if name else "all"
        found += [(name or None, *h) for h in _hits(name or "<text>", args["text"], s, scope)]
    else:
        for path in args["paths"]:
            if not os.path.exists(path):
                raise ToolError(f"no such file or directory: {path}")
        for path in iter_files(args["paths"], cfg):
            text = _read(path)
            if text is not None:
                found += [(path, *h) for h in _hits(path, text, s, cfg.scope)]
    findings = []
    for path, line, col, rule, text, fix in found:
        item = {"line": line, "col": col, "rule": rule, "text": text, "fix": fix}
        if path is not None:
            item = {"path": path, **item}
        findings.append(item)
    return {"findings": findings, "count": len(findings)}


HANDLERS: dict = {"clean": tool_clean, "check": tool_check}


def _summary(name: str, out: dict) -> str:
    if name == "clean":
        return out["text"]
    if not out["findings"]:
        return "No traces found."
    lines = []
    for f in out["findings"]:
        where = f"{f['path']}:" if "path" in f else ""
        fix = "report only" if f["fix"] is None else f"-> {f['fix']!r}"
        lines.append(f"{where}{f['line']}:{f['col']}: {f['rule']} {f['text']!r} {fix}")
    return "\n".join(lines + [f"{out['count']} finding(s)"])


class Server:
    def __init__(self, defaults: Optional[dict] = None) -> None:
        self.version = PROTOCOL_VERSIONS[0]
        self.defaults = defaults or {}  # options given to `slopdam mcp` itself

    def handle(self, message) -> Optional[dict]:
        """One incoming message; the response, or None for a notification."""
        if not isinstance(message, dict) or message.get("jsonrpc") != "2.0" or not isinstance(message.get("method"), str):
            return _error(message.get("id") if isinstance(message, dict) else None, INVALID_REQUEST, "invalid request")
        method, params, mid = message["method"], message.get("params") or {}, message.get("id")
        if "id" not in message:
            return None  # notifications (initialized, cancelled) need no answer
        method_fn: Optional[Callable] = {
            "initialize": self.initialize,
            "ping": lambda p: {},
            "tools/list": lambda p: {"tools": TOOLS},
            "tools/call": self.call,
        }.get(method)
        if method_fn is None:
            return _error(mid, METHOD_NOT_FOUND, f"method not found: {method}")
        if not isinstance(params, dict):
            return _error(mid, INVALID_PARAMS, "params must be an object")
        try:
            return {"jsonrpc": "2.0", "id": mid, "result": method_fn(params)}
        except LookupError as e:
            return _error(mid, INVALID_PARAMS, str(e.args[0]) if e.args else "invalid params")

    def initialize(self, params: dict) -> dict:
        asked = params.get("protocolVersion")
        self.version = asked if asked in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[0]
        return {
            "protocolVersion": self.version,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "slopdam", "title": "slopdam", "version": __version__},
            "instructions": "Use clean to remove AI traces (em dashes, emoji, markdown, curly quotes) from text "
                            "before it goes into a log message, console output or commit message, and check to find "
                            "them in source files without changing anything.",
        }

    def call(self, params: dict) -> dict:
        name, args = params.get("name"), params.get("arguments") or {}
        tool = next((t for t in TOOLS if t["name"] == name), None)
        if tool is None:
            raise LookupError(f"unknown tool: {name}")
        if not isinstance(args, dict):
            raise LookupError("arguments must be an object")
        try:
            _check_args(args, tool["inputSchema"])
            out = HANDLERS[name](args, self.defaults)
        except ToolError as e:
            return {"content": [{"type": "text", "text": f"slopdam: {e}"}], "isError": True}
        result = {"content": [{"type": "text", "text": _summary(name, out)}], "isError": False}
        if self.version >= "2025-06-18":  # structured results arrived in that revision
            result["structuredContent"] = out
        return result


def _error(mid, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": message}}


def serve(defaults: Optional[dict] = None, stdin=None, stdout=None) -> int:
    if stdin is None:
        for stream in (sys.stdin, sys.stdout):  # the protocol is UTF-8 whatever the locale says
            if hasattr(stream, "reconfigure"):
                stream.reconfigure(encoding="utf-8")
    stdin = stdin or sys.stdin
    stdout = stdout or sys.stdout
    server = Server(defaults)
    for line in stdin:
        if not line.strip():
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            response = _error(None, PARSE_ERROR, "parse error")
        else:
            response = server.handle(message)
        if response is not None:
            stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            stdout.flush()
    return 0
