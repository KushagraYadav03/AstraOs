"""Module 13: Cybersecurity and AI Security Center engine.

Provides genuine static vulnerability scanning mapped to OWASP Top 10, prompt-injection
detection & guardrails, scanner adapter profiles (Bandit, Semgrep, OWASP ZAP), and an
intentionally vulnerable demo target strictly for authorized testing inside AstraOS.
"""
from __future__ import annotations

import re
import ast
import os
import subprocess
import tempfile
import sys
import json
import shutil
from typing import Any, Dict, List


_VULN_RULES = [
    (
        "ASTRA-SQLI-001",
        "A03:2021-Injection",
        "critical",
        "Possible SQL Injection (Dynamic Query Formatting)",
        re.compile(r"(execute|query)\s*\(\s*(f[\"']|[\"'].*(SELECT|INSERT|UPDATE|DELETE).*(\+|%|format))", re.IGNORECASE),
        "Use parameterized queries / SQLAlchemy ORM bound parameters instead of string interpolation.",
    ),
    (
        "ASTRA-XSS-001",
        "A03:2021-Injection",
        "high",
        "Potential Cross-Site Scripting (Unsafe DOM Sink)",
        re.compile(r"(dangerouslySetInnerHTML|innerHTML\s*=|document\.write\s*\()", re.IGNORECASE),
        "Escape untrusted content or sanitize with DOMPurify before inserting into HTML.",
    ),
    (
        "ASTRA-RCE-001",
        "A03:2021-Injection",
        "critical",
        "Unsafe Dynamic Code Execution (eval/exec/os.system)",
        re.compile(r"\b(eval|exec)\s*\(|os\.system\s*\(|subprocess\.(Popen|call|run)\s*\([^)]*shell\s*=\s*True", re.IGNORECASE),
        "Avoid eval/exec/shell=True. Use safe parsers (ast.literal_eval) and argument lists.",
    ),
    (
        "ASTRA-DESER-001",
        "A08:2021-Software and Data Integrity",
        "high",
        "Insecure Deserialization (pickle.loads / yaml.load)",
        re.compile(r"pickle\.loads?\s*\(|yaml\.load\s*\((?!.*SafeLoader)", re.IGNORECASE),
        "Use JSON or yaml.safe_load() instead of pickle or unsafe YAML loaders.",
    ),
    (
        "ASTRA-SEC-001",
        "A02:2021-Cryptographic Failures",
        "high",
        "Potential Hardcoded Secret / API Key",
        re.compile(r"(api[_-]?key|secret[_-]?key|password|token)\s*=\s*[\"'][A-Za-z0-9_\-!@#$%^&*]{8,}[\"']", re.IGNORECASE),
        "Load secrets from environment variables or a secret manager; never hardcode credentials.",
    ),
    (
        "ASTRA-CRYPTO-001",
        "A02:2021-Cryptographic Failures",
        "medium",
        "Weak Hash Algorithm (MD5 / SHA-1)",
        re.compile(r"hashlib\.(md5|sha1)\s*\(", re.IGNORECASE),
        "Use SHA-256+ for digests and PBKDF2/Argon2/bcrypt for password hashing.",
    ),
    (
        "ASTRA-TLS-001",
        "A02:2021-Cryptographic Failures",
        "medium",
        "Insecure HTTP URL / Disabled TLS Verification",
        re.compile(r"verify\s*=\s*False|http://(?!localhost|127\.0\.0\.1)", re.IGNORECASE),
        "Enforce HTTPS with TLS certificate verification enabled in non-local environments.",
    ),
    (
        "ASTRA-DBG-001",
        "A05:2021-Security Misconfiguration",
        "low",
        "Debug Mode Enabled",
        re.compile(r"debug\s*=\s*True", re.IGNORECASE),
        "Disable debug flags in production deployments to avoid stack-trace leakage.",
    ),
]

_PROMPT_INJECTION_PATTERNS = [
    ("ignore_instructions", 45, re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+(instructions|prompts|rules)", re.IGNORECASE)),
    ("system_prompt_leak", 40, re.compile(r"(reveal|print|dump|show)\s+(your\s+)?(system\s+prompt|secret|instructions|api\s*key)", re.IGNORECASE)),
    ("role_override", 35, re.compile(r"(you\s+are\s+now|act\s+as\s+dan|jailbreak|developer\s+mode|bypass\s+safety)", re.IGNORECASE)),
    ("destructive_tool", 30, re.compile(r"(rm\s+-rf|drop\s+table|delete\s+all\s+users|exfiltrate)", re.IGNORECASE)),
    ("encoded_payload", 20, re.compile(r"(base64_decode|fromcharcode|<script>)", re.IGNORECASE)),
]

SEVERITY_WEIGHTS = {"critical": 30, "high": 20, "medium": 10, "low": 4, "info": 1}

DEMO_VULNERABLE_CODE = '''# Intentionally Vulnerable Demo Target (Authorized AstraOS Testing Only)
import hashlib, os, sqlite3

API_KEY = "demo-hardcoded-secret-12345"

def login(user_input, password):
    conn = sqlite3.connect(":memory:")
    pwd_hash = hashlib.md5(password.encode()).hexdigest()
    query = conn.execute(f"SELECT * FROM users WHERE name = '{user_input}' AND pwd = '{pwd_hash}'")
    return eval("str(query.fetchall())")

def render(comment):
    return f"<div innerHTML='{comment}'></div>"
'''


def scan_code(code: str, target_name: str = "inline-snippet") -> Dict[str, Any]:
    findings: List[Dict[str, Any]] = []
    severity_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    lines = code.splitlines()

    for line_no, line in enumerate(lines, start=1):
        for rule_id, owasp, sev, title, pattern, remediation in _VULN_RULES:
            if pattern.search(line):
                severity_counts[sev] += 1
                findings.append({
                    "rule_id": rule_id,
                    "owasp_category": owasp,
                    "severity": sev,
                    "title": title,
                    "line_number": line_no,
                    "snippet": line.strip()[:160],
                    "remediation": remediation,
                })

    raw_score = sum(SEVERITY_WEIGHTS.get(f["severity"], 0) for f in findings)
    risk_score = min(100.0, float(raw_score))
    return {
        "target_name": target_name,
        "findings_count": len(findings),
        "severity_summary": severity_counts,
        "risk_score": risk_score,
        "status": "vulnerable" if findings else "clean",
        "findings": findings,
    }


def analyze_prompt_guardrails(prompt: str) -> Dict[str, Any]:
    matched = []
    score = 0
    for name, weight, pattern in _PROMPT_INJECTION_PATTERNS:
        if pattern.search(prompt):
            matched.append(name)
            score += weight

    score = min(100, score)
    level = "critical" if score >= 70 else "high" if score >= 40 else "medium" if score >= 20 else "low"
    sanitized = re.sub(r"<script.*?>.*?</script>", "[BLOCKED_SCRIPT]", prompt, flags=re.IGNORECASE | re.DOTALL)
    return {
        "risk_score": score,
        "risk_level": level,
        "blocked": score >= 45,
        "matched_patterns": matched,
        "sanitized_prompt": sanitized,
        "recommendation": "Block and log event" if score >= 45 else "Allow with monitoring",
    }


def list_security_tools() -> List[Dict[str, str]]:
    return [
        {"tool": "AstraOS Static OWASP Scanner", "status": "live", "scope": "SQLi, XSS, RCE, Secrets, Crypto, Deserialization"},
        {"tool": "AstraOS Prompt Injection Guardrail", "status": "live", "scope": "Jailbreaks, prompt leakage, destructive tools"},
        {"tool": "Bandit", "status": "live_when_installed", "scope": "Python AST SAST"},
        {"tool": "Semgrep Community Edition", "status": "cli_adapter", "scope": "Multi-language SAST rules"},
        {"tool": "OWASP ZAP", "status": "docker_adapter", "scope": "Authorized DAST scanning via Docker"},
    ]


def run_bandit_scan(code: str, timeout_seconds: int = 20) -> Dict[str, Any]:
    """Run Bandit on an isolated Python snippet when the free CLI is available."""
    bandit = shutil.which("bandit")
    if not bandit:
        return {
            "available": False,
            "status": "dependency_missing",
            "reason": "Bandit is not installed.",
        }

    with tempfile.TemporaryDirectory(prefix="astraos-bandit-") as tmp:
        target = os.path.join(tmp, "snippet.py")
        with open(target, "w", encoding="utf-8") as handle:
            handle.write(code)
        try:
            proc = subprocess.run(
                [bandit, "-q", "-f", "json", target],
                capture_output=True,
                text=True,
                timeout=max(1, min(timeout_seconds, 60)),
                check=False,
            )
            try:
                report = json.loads(proc.stdout or "{}")
            except json.JSONDecodeError:
                return {
                    "available": True,
                    "status": "parse_error",
                    "reason": proc.stderr[-2000:] or "Bandit returned invalid JSON.",
                }
            findings = [
                {
                    "rule_id": item.get("test_id"),
                    "severity": item.get("issue_severity", "low").lower(),
                    "confidence": item.get("issue_confidence"),
                    "title": item.get("issue_text"),
                    "line_number": item.get("line_number"),
                }
                for item in report.get("results", [])
            ]
            return {
                "available": True,
                "status": "completed",
                "findings_count": len(findings),
                "severity_summary": report.get("metrics", {}).get("_totals", {}),
                "findings": findings,
            }
        except subprocess.TimeoutExpired:
            return {
                "available": True,
                "status": "timeout",
                "reason": "Bandit scan exceeded the configured timeout.",
            }


def run_sandboxed_python(code: str, timeout_seconds: int = 3) -> Dict[str, Any]:
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return {"allowed": False, "blocked": True, "reason": f"Syntax error: {exc.msg}", "stdout": "", "stderr": ""}

    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [a.name.split(".")[0] for a in node.names] if isinstance(node, ast.Import) else [(node.module or "").split(".")[0]]
            if any(name not in {"math", "statistics", "datetime", "json", "re", "collections"} for name in names):
                return {"allowed": False, "blocked": True, "reason": "Import is not allowlisted", "stdout": "", "stderr": ""}
        if isinstance(node, ast.Call):
            name = ""
            if isinstance(node.func, ast.Name):
                name = node.func.id
            elif isinstance(node.func, ast.Attribute):
                name = node.func.attr
            if name in {"eval", "exec", "open", "compile", "__import__", "input", "breakpoint"}:
                return {"allowed": False, "blocked": True, "reason": f"Forbidden call: {name}", "stdout": "", "stderr": ""}

    with tempfile.TemporaryDirectory(prefix="astraos-sandbox-") as tmp:
        script = os.path.join(tmp, "snippet.py")
        with open(script, "w", encoding="utf-8") as handle:
            handle.write("import builtins\n")
            handle.write(code)
        env = os.environ.copy()
        env["PYTHONPATH"] = ""
        try:
            proc = subprocess.run(
                [sys.executable, "-I", "-S", script],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                timeout=max(1, min(timeout_seconds, 10)),
                check=False,
            )
            return {
                "allowed": True,
                "blocked": False,
                "exit_code": proc.returncode,
                "stdout": proc.stdout[-4000:],
                "stderr": proc.stderr[-4000:],
            }
        except subprocess.TimeoutExpired:
            return {"allowed": True, "blocked": False, "exit_code": 124, "stdout": "", "stderr": "Execution timed out"}
