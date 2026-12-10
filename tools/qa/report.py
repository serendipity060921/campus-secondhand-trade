"""测试结果的结构化输出（控制台表格 / Markdown / JSON）

为什么单独抽出来：pytest 有 pytest-html，但**自研脚本**与**压测报告**也需要统一口径，
否则每处各写一套 print，最后既不好看也不好归档。
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class CaseResult:
    name: str
    ok: bool
    detail: str = ""
    duration_ms: int | None = None


@dataclass
class SuiteResult:
    suite: str
    cases: list[CaseResult] = field(default_factory=list)
    meta: dict = field(default_factory=dict)

    def add(self, name: str, ok: bool, detail: str = "", duration_ms: int | None = None):
        self.cases.append(CaseResult(name, bool(ok), str(detail), duration_ms))

    @property
    def passed(self) -> int:
        return sum(1 for c in self.cases if c.ok)

    @property
    def total(self) -> int:
        return len(self.cases)

    def console(self) -> str:
        lines = [f"\n  === {self.suite}：通过 {self.passed} / {self.total} ==="]
        for c in self.cases:
            mark = "✓" if c.ok else "✗"
            extra = f"  {c.detail}" if c.detail else ""
            lines.append(f"  {mark} {c.name}{extra}")
        return "\n".join(lines)

    def markdown(self) -> str:
        head = f"### {self.suite}\n\n| 用例 | 结果 | 说明 |\n| --- | :-: | --- |\n"
        rows = "\n".join(
            f"| {c.name} | {'✅' if c.ok else '❌'} | {c.detail or '—'} |" for c in self.cases
        )
        return head + rows + f"\n\n**合计：{self.passed} / {self.total} 通过**\n"

    def to_dict(self) -> dict:
        return {
            "suite": self.suite,
            "passed": self.passed,
            "total": self.total,
            "ok": self.passed == self.total,
            "meta": self.meta,
            "cases": [c.__dict__ for c in self.cases],
        }

    def save(self, path: str | Path) -> Path:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=1), encoding="utf-8")
        return p
