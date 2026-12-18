import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from execdroid.interfaces import ExplorationResult, VerificationResult
from execdroid.runtime import ExecDroidRuntime, TaskResult
from benchmarks.androidworld.reflector import AndroidWorldReflector
from benchmarks.androidworld.evaluator import AndroidWorldEvaluator
from test_runtime import FakeExplorer, FakeLibrary


class FakeReflector:
    def __init__(self, *outcomes):
        self.outcomes = iter(outcomes)
        self.calls = []

    async def verify(self, query, result):
        self.calls.append((query, result.route, result.return_values))
        outcome = next(self.outcomes)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


class ReflectorTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.trace = self.folder / "trace"
        self.trace.mkdir()
        (self.trace / "trajectory.json").write_text("{}")

    def library(self, **kwargs):
        return FakeLibrary(self.folder, **kwargs)

    async def test_aep_verified(self):
        lib = self.library(explorer=FakeExplorer(ExplorationResult(True)))
        reflector = FakeReflector(VerificationResult(True))
        events = []
        result = await ExecDroidRuntime(lib, reflector=reflector, on_event=events.append).run("task")
        self.assertTrue(result.success)
        self.assertTrue(result.verified)
        self.assertTrue(result.aep_verification.success)
        self.assertEqual(lib.meta.success_counter, 1)
        self.assertFalse(lib.explorer.calls)
        self.assertEqual([e.event for e in events][-3:], ["verification_started", "verification_completed", "task_completed"])
        json.dumps(result.to_dict())

    async def test_goal_failure_recovery(self):
        exp = FakeExplorer(ExplorationResult(True, self.trace, return_values={"answer": 2}))
        lib = self.library(explorer=exp)
        reflector = FakeReflector(VerificationResult(False, "wrong answer"), VerificationResult(True))
        result = await ExecDroidRuntime(lib, reflector=reflector).run("task")
        self.assertTrue(result.success)
        self.assertTrue(result.aep_result.success)
        self.assertFalse(result.aep_verification.success)
        self.assertTrue(result.exploration_verification.success)
        self.assertTrue(result.verified)
        self.assertEqual(result.route, "recovery")
        self.assertEqual(result.return_values, {"answer": 2})
        self.assertIn("wrong answer", exp.calls[0][1])
        self.assertEqual(lib.meta.failure_counter, 1)
        self.assertEqual(lib.meta.trajectory_path, [str(self.trace)])
        memory = json.loads((self.trace / "memory.json").read_text())
        self.assertIn("wrong answer", memory["results"]["error"])

    async def test_rejected_aep_no_explorer(self):
        lib = self.library()
        result = await ExecDroidRuntime(lib, reflector=FakeReflector(VerificationResult(False))).run("task")
        self.assertFalse(result.success)
        self.assertFalse(result.verified)
        self.assertIsNone(result.return_values)
        self.assertEqual(lib.meta.failure_counter, 1)

    async def test_verifier_exception_no_retry(self):
        lib = self.library(explorer=FakeExplorer(ExplorationResult(True, self.trace)))
        with self.assertLogs("execdroid.runtime", level="ERROR"):
            result = await ExecDroidRuntime(lib, reflector=FakeReflector(RuntimeError("offline"))).run("task")
        self.assertFalse(result.success)
        self.assertIsNone(result.verified)
        self.assertTrue(result.aep_result.success)
        self.assertFalse(lib.explorer.calls)
        self.assertEqual(lib.meta.success_counter + lib.meta.failure_counter, 0)

    async def test_unknown_task_verified(self):
        lib = self.library(selected=False, explorer=FakeExplorer(ExplorationResult(True, self.trace)))
        result = await ExecDroidRuntime(lib, reflector=FakeReflector(VerificationResult(True))).run("task")
        self.assertTrue(result.success)
        self.assertTrue(result.verified)
        self.assertEqual(result.trajectory_path, str(self.trace))

    async def test_unknown_task_rejected(self):
        lib = self.library(selected=False, explorer=FakeExplorer(ExplorationResult(True, self.trace)))
        result = await ExecDroidRuntime(lib, reflector=FakeReflector(VerificationResult(False))).run("task")
        self.assertFalse(result.success)
        self.assertFalse(result.verified)
        self.assertIsNone(result.trajectory_path)
        self.assertEqual(len(lib.explorer.calls), 1)

    async def test_recovery_rejected(self):
        lib = self.library(outcome=False, explorer=FakeExplorer(ExplorationResult(True, self.trace)))
        result = await ExecDroidRuntime(lib, reflector=FakeReflector(VerificationResult(False))).run("task")
        self.assertFalse(result.success)
        self.assertIsNone(result.trajectory_path)
        self.assertFalse((self.trace / "memory.json").exists())
        self.assertEqual(lib.meta.trajectory_path, [])

    async def test_recovery_unavailable(self):
        lib = self.library(outcome=False, explorer=FakeExplorer(ExplorationResult(True, self.trace)))
        result = await ExecDroidRuntime(lib, reflector=FakeReflector(VerificationResult(None, "offline"))).run("task")
        self.assertFalse(result.success)
        self.assertIsNone(result.verified)
        self.assertIsNone(result.trajectory_path)
        self.assertEqual(lib.meta.failure_counter, 1)

    async def test_failed_execution_not_verified(self):
        reflector = FakeReflector()
        result = await ExecDroidRuntime(self.library(outcome=False), reflector=reflector).run("task")
        self.assertFalse(result.success)
        self.assertIsNone(result.verified)
        self.assertFalse(reflector.calls)

    async def test_cancel_verification(self):
        started = asyncio.Event()
        class Blocking:
            async def verify(self, query, result):
                started.set()
                await asyncio.sleep(60)
        lib = self.library()
        task = asyncio.create_task(ExecDroidRuntime(lib, reflector=Blocking()).run("task"))
        await started.wait()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertFalse(lib._execution_lock.locked())

    async def test_invalid_verdict(self):
        lib = self.library(explorer=FakeExplorer(ExplorationResult(True)))
        with self.assertLogs("execdroid.runtime", level="ERROR"):
            result = await ExecDroidRuntime(lib, reflector=FakeReflector(True)).run("task")
        self.assertFalse(result.success)
        self.assertIsNone(result.verified)
        self.assertFalse(lib.explorer.calls)

    async def test_androidworld_adapter(self):
        calls = []
        env = SimpleNamespace(interaction_cache="")
        def evaluate(task, agent, metadata):
            calls.append((task, agent, metadata))
            env.interaction_cache = agent["result_message"]
            return {"success": True, "error": None, "evaluation_score": 1.0}
        evaluator = SimpleNamespace(env=env, evaluate_task=evaluate)
        reflector = AndroidWorldReflector(evaluator, "initialized", {"family": "information_retrieval"})
        result = TaskResult("id", "task", success=True, route="recovery", message="answer")
        verdict = await reflector.verify("task", result)
        self.assertTrue(verdict.success)
        self.assertEqual(calls[0][1]["result_message"], "answer")
        self.assertEqual(env.interaction_cache, "")
        evaluator.evaluate_task = lambda *args: {"success": False, "error": "offline"}
        self.assertIsNone((await reflector.verify("task", result)).success)

    async def test_actual_evaluator_rechecks_new_answer(self):
        evaluator = AndroidWorldEvaluator.__new__(AndroidWorldEvaluator)
        evaluator.env = SimpleNamespace(interaction_cache="")
        evaluator._information_retrieval_base = None
        task = SimpleNamespace(is_successful=lambda env: env.interaction_cache == "correct")
        reflector = AndroidWorldReflector(evaluator, task, {"family": "information_retrieval"})
        with patch("benchmarks.androidworld.evaluator.time.sleep"):
            first = await reflector.verify("task", TaskResult("id", "task", success=True,
                route="aep", return_values={"answer": "wrong"}))
            second = await reflector.verify("task", TaskResult("id", "task", success=True,
                route="recovery", message="correct"))
        self.assertFalse(first.success)
        self.assertTrue(second.success)
        self.assertEqual(evaluator.env.interaction_cache, "")
