"""Clearly labelled, isolated adapters for previewing the application.

The real runtime and compilation manager run normally. No model, Android
device, real AEP program or actual library data is used or modified.
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

from execdroid.core.aep import AEP
from execdroid.execution.result import ExecutionResult
from execdroid.interfaces import ExplorationResult, VerificationResult
from execdroid.library.metadata import AEPMetadata
from execdroid.runtime import ExecDroidRuntime


class DemoExplorer:
    def __init__(self, root: Path):
        self.root = root

    async def explore(self, query, context=None):
        await asyncio.sleep(1.4)
        trace = self.root / uuid4().hex
        trace.mkdir()
        (trace / "trajectory.json").write_text(json.dumps({"query": query}, ensure_ascii=False))
        return ExplorationResult(True, trace, message="模拟探索完成，未执行真实手机操作")


class DemoReflector:
    async def verify(self, query, result):
        await asyncio.sleep(0.35)
        return VerificationResult(True, details={"mode": "demo"})


class DemoLibrary:
    def __init__(self, root: Path):
        self.scripts_path = root
        self._execution_lock = asyncio.Lock()
        self.explorer = DemoExplorer(root)
        self.aep_executor = SimpleNamespace(clear_history=lambda: None)
        self.aeps = {}
        self.metadata = {}
        self.learned = {}
        self.indexer = SimpleNamespace(
            get_all_aep_metadata=lambda: dict(self.metadata),
            get_aep_metadata=self.metadata.get,
            set_aep_metadata=self.metadata.__setitem__,
        )
        self._add("create_calendar_event", "添加日历事件", "calendar")
        self._add("create_contact", "创建联系人", "contacts")

    def _add(self, name, description, tag):
        aep = AEP(name, description, {}, [], tags={tag}, script_path=f"{name}.py",
                  plan="Demo only: no executable Android program is generated.")
        # A stub exists only to exercise the runtime's recovery context.
        (self.scripts_path / aep.script_path).write_text("# Demo placeholder, never executed\n")
        self.aeps[name] = aep
        self.metadata[name] = AEPMetadata(
            name, {tag}, description, {}, "", aep.script_path
        )

    def get_aep(self, name):
        return self.aeps.get(name)

    def get_aep_version(self, name):
        aep = self.get_aep(name)
        return f"demo:{name}:{aep.version}" if aep else None

    def search_aeps(self, query, rerank_top_k):
        name = self.learned.get(query)
        if name is None:
            if "日历" in query or "calendar" in query.lower():
                name = "create_calendar_event"
            elif "联系人" in query or "contact" in query.lower():
                name = "create_contact"
        return [(self.aeps[name], 1.0)] if name in self.aeps else []

    def build_aep_selector_context(self, candidates):
        return ""

    async def llm_select_aep_and_params(self, *, candidates, context, query):
        await asyncio.sleep(0.45)
        return (candidates[0] if candidates else None), {}, {}

    async def execute_aep(self, name, parameters):
        await asyncio.sleep(1.0)
        success = name != "create_contact" or self.aeps[name].version != "1.0"
        return [ExecutionResult(success, name,
            error=None if success else "模拟 UI 状态变化，触发恢复",
            return_values={"demo": True} if success else None, execution_time=1.0)]

    async def generate_aeps(self, trajectory_path, overwrite=False):
        await asyncio.sleep(2.5)
        query = json.loads((Path(trajectory_path) / "trajectory.json").read_text())["query"]
        async with self._execution_lock:
            if query in self.learned:
                return False
            name = f"demo_workflow_{len(self.aeps) + 1}"
            self._add(name, query, "demo")
            self.learned[query] = name
        return True

    async def correct_aep(self, metadata, *, trajectory_path, base_version):
        await asyncio.sleep(2.5)
        async with self._execution_lock:
            if self.get_aep_version(metadata.name) != base_version:
                return False
            self.aeps[metadata.name].version = "1.1"
        return True

    def export_library(self):
        # The demo has no persistent data.
        pass


def demo_runtime(root: Path, auto_compile: bool = True) -> ExecDroidRuntime:
    return ExecDroidRuntime(DemoLibrary(root), reflector=DemoReflector(), auto_compile=auto_compile)
