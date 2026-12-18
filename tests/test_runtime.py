import asyncio
import json
import logging
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from execdroid.runtime import ExecDroidRuntime
from execdroid.execution.result import ExecutionResult
from execdroid.interfaces import ExplorationResult
from execdroid.library.metadata import AEPMetadata
from execdroid.library.library import AEPLibrary


class FakeExplorer:
    def __init__(self, outcome):
        self.outcome = outcome
        self.calls = []

    async def explore(self, query, context=None):
        self.calls.append((query, context))
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self.outcome


class FakeLibrary:
    execute = AEPLibrary.execute

    def __init__(self, folder, selected=True, outcome=True, explorer=None):
        self.explorer = explorer
        self._execution_lock = asyncio.Lock()
        self.scripts_path = folder
        self.aep_executor = SimpleNamespace(clear_history=lambda: None)
        self.aep = SimpleNamespace(name="demo", script_path="demo.py") if selected else None
        (folder / "demo.py").write_text("def demo(): yield {}")
        self.meta = AEPMetadata("demo", set(), "demo", {}, "", "demo.py")
        self.indexer = SimpleNamespace(
            get_aep_metadata=lambda name: self.meta,
            set_aep_metadata=lambda name, meta: None,
        )
        self.outcome = outcome
        self.active = 0
        self.max_active = 0

    def search_aeps(self, query, rerank_top_k):
        return [(self.aep, 1.0)] if self.aep else []

    def build_aep_selector_context(self, candidates):
        return ""

    async def llm_select_aep_and_params(self, **kwargs):
        return self.aep, {"x": 1}, {"total_tokens": 10}

    async def execute_aep(self, name, parameters):
        self.active += 1
        self.max_active = max(self.max_active, self.active)
        try:
            await asyncio.sleep(0)
            if isinstance(self.outcome, Exception):
                raise self.outcome
            if self.outcome is None:
                return []
            return [ExecutionResult(self.outcome, name, error=None if self.outcome else "failed",
                                    return_values={"answer": 1}, execution_time=1)]
        finally:
            self.active -= 1


class RuntimeTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.trajectory = self.folder / "trace"
        self.trajectory.mkdir()
        (self.trajectory / "trajectory.json").write_text("{}")

    def library(self, **kwargs):
        return FakeLibrary(self.folder, **kwargs)

    async def test_hit(self):
        exp = FakeExplorer(ExplorationResult(True))
        lib = self.library(explorer=exp)
        events = []
        result = await ExecDroidRuntime(lib, on_event=events.append).run("task", task_id="t")
        self.assertTrue(result.success)
        self.assertEqual(result.route, "aep")
        self.assertEqual(result.return_values, {"answer": 1})
        self.assertEqual(lib.meta.success_counter, 1)
        self.assertEqual(exp.calls, [])
        self.assertEqual([e.sequence for e in events], list(range(1, len(events)+1)))
        self.assertEqual(events[-1].event, "task_completed")
        self.assertTrue(all(e.task_id == "t" for e in events))
        self.assertIsNone(result.verified)
        json.dumps(result.to_dict())

    async def test_miss(self):
        exp = FakeExplorer(ExplorationResult(True, self.trajectory, return_values={"answer": 2}, message="done"))
        lib = self.library(selected=False, explorer=exp)
        result = await ExecDroidRuntime(lib).run("task")
        self.assertTrue(result.success)
        self.assertEqual(result.route, "exploration")
        self.assertIsNone(result.aep_result)
        self.assertEqual(result.trajectory_path, str(self.trajectory))
        self.assertEqual(result.return_values, {"answer": 2})
        self.assertEqual(result.message, "done")
        self.assertEqual(exp.calls, [("task", None)])
        self.assertFalse((self.trajectory / "memory.json").exists())
        json.dumps(result.to_dict())

    async def test_recovery(self):
        exp = FakeExplorer(ExplorationResult(True, self.trajectory, return_values={"answer": 2}))
        lib = self.library(outcome=False, explorer=exp)
        result = await ExecDroidRuntime(lib).run("task")
        self.assertTrue(result.success)
        self.assertFalse(result.aep_result.success)
        self.assertEqual(result.route, "recovery")
        self.assertEqual(result.return_values, {"answer": 2})
        self.assertEqual(lib.meta.failure_counter, 1)
        self.assertEqual(lib.meta.trajectory_path, [str(self.trajectory)])
        self.assertIn("SCRIPT INFORMATION", exp.calls[0][1])
        self.assertTrue((self.trajectory / "memory.json").exists())

    async def test_no_explorer(self):
        lib = self.library(outcome=False)
        result = await ExecDroidRuntime(lib).run("task")
        self.assertFalse(result.success)
        self.assertIsNone(result.return_values)
        self.assertEqual(lib.meta.failure_counter, 1)
        self.assertEqual(lib.meta.trajectory_path, [])

    async def test_disabled(self):
        exp = FakeExplorer(ExplorationResult(True))
        lib = self.library(selected=False, explorer=exp)
        result = await ExecDroidRuntime(lib).run("task", enable_exploration=False)
        self.assertFalse(result.success)
        self.assertEqual(exp.calls, [])

    async def test_explorer_exception(self):
        lib = self.library(outcome=False, explorer=FakeExplorer(RuntimeError("offline")))
        result = await ExecDroidRuntime(lib).run("task")
        self.assertFalse(result.success)
        self.assertIn("offline", result.error)
        self.assertEqual(lib.meta.trajectory_path, [])

    async def test_success_without_trace(self):
        lib = self.library(outcome=False, explorer=FakeExplorer(ExplorationResult(True)))
        result = await ExecDroidRuntime(lib).run("task")
        self.assertTrue(result.success)
        self.assertIsNone(result.trajectory_path)
        self.assertEqual(lib.meta.trajectory_path, [])

    async def test_empty_executor(self):
        lib = self.library(outcome=None)
        result = await ExecDroidRuntime(lib).run("task")
        self.assertFalse(result.success)
        self.assertIn("no results", result.error)

    async def test_legacy_recovery(self):
        lib = self.library(outcome=False, explorer=FakeExplorer(ExplorationResult(True, self.trajectory)))
        original, cost, elapsed = await lib.execute("task")
        self.assertFalse(original.success)
        self.assertEqual(cost, {"total_tokens": 10})
        self.assertGreaterEqual(elapsed, 0)
        self.assertEqual(len(lib.explorer.calls), 1)

    async def test_legacy_miss(self):
        lib = self.library(selected=False, explorer=FakeExplorer(ExplorationResult(True)))
        original, _, _ = await lib.execute("task")
        self.assertFalse(original.success)
        self.assertEqual(original.aep_name, "aep_selection")

    async def test_same_library_serialized(self):
        lib = self.library()
        results = await asyncio.gather(ExecDroidRuntime(lib).run("one"),
                                       ExecDroidRuntime(lib).run("two"), lib.execute("three"))
        self.assertEqual(lib.max_active, 1)
        self.assertTrue(results[0].success)
        self.assertTrue(results[1].success)

    async def test_handler_failure(self):
        def fail(event):
            raise RuntimeError("callback")
        result = await ExecDroidRuntime(self.library(), on_event=fail).run("task")
        self.assertTrue(result.success)

    async def test_cancel(self):
        lib = self.library()
        events = []
        async def blocked(*args):
            await asyncio.sleep(60)
        lib.execute_aep = blocked
        task = asyncio.create_task(ExecDroidRuntime(lib, on_event=events.append).run("task"))
        await asyncio.sleep(0)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertFalse(lib._execution_lock.locked())
        self.assertEqual(events[-1].event, "task_cancelled")

    async def test_invalid_input(self):
        with self.assertRaises(ValueError):
            await ExecDroidRuntime(self.library()).run(" ")

    async def test_retrieval_exception(self):
        lib = self.library(explorer=FakeExplorer(ExplorationResult(True)))
        def fail(*args, **kwargs):
            raise RuntimeError("search offline")
        lib.search_aeps = fail
        result = await ExecDroidRuntime(lib).run("task")
        self.assertFalse(result.success)
        self.assertEqual(lib.explorer.calls, [])
        self.assertIn("search offline", result.error)


if __name__ == "__main__":
    unittest.main()
