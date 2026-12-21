"""AndroidWorld adapter for interactive application testing (no FastAPI dependency)."""
from __future__ import annotations

import asyncio
import json
import logging
import random
import re
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context
from functools import partial
from pathlib import Path

from benchmarks.androidworld.evaluator import AndroidWorldEvaluator
from benchmarks.androidworld.reflector import AndroidWorldReflector
from benchmarks.androidworld.task_loader import AndroidWorldTaskLoader

logger = logging.getLogger(__name__)
MANIFEST = Path(__file__).with_name("task_sets") / "supported_tasks.json"


class AndroidWorldBackend:
    """Read-only catalog; create a fresh environment session for each run."""

    def __init__(self, device_serial: str):
        match = re.fullmatch(r"emulator-(\d+)", device_serial)
        if not match:
            raise ValueError("AndroidWorld requires an emulator-NNNN device serial")
        self.console_port = int(match.group(1))
        if not 1 <= self.console_port <= 65535:
            raise ValueError("Invalid emulator console port")
        self.loader = AndroidWorldTaskLoader()
        if self.loader.task_registry is None:
            raise RuntimeError("AndroidWorld registry unavailable; install the androidworld extra and set ANDROID_WORLD_PATH")
        supported = set(json.loads(MANIFEST.read_text(encoding="utf-8")))
        self.catalog = {
            family: [{"name": name, "supported": name in supported}
                     for name in sorted(self.loader.get_all_task_names(family))]
            for family in self.loader.get_available_families()
        }
        self.catalog = {family: items for family, items in self.catalog.items() if items}
        if not self.catalog:
            raise RuntimeError("AndroidWorld task registry is empty")

    def session(self):
        return AndroidWorldSession(self.loader, self.console_port)


class AndroidWorldSession:
    """Keep synchronous environment calls on one worker.

    Cancellation waits for an in-flight sync operation to finish before cleanup
    or releasing the foreground device slot; a thread must not keep accessing
    the device while another task starts.
    """

    def __init__(self, loader, console_port):
        self.loader = loader
        self.console_port = console_port
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="androidworld")
        self.evaluator = None
        self.current_task = None

    async def _call(self, function, *args, **kwargs):
        loop = asyncio.get_running_loop()
        future = loop.run_in_executor(self.executor, copy_context().run, partial(function, *args, **kwargs))
        try:
            return await asyncio.shield(future)
        except asyncio.CancelledError:
            # asyncio cancellation cannot stop a running synchronous device call.
            try:
                await asyncio.shield(future)
            except Exception:
                logger.exception("AndroidWorld operation failed during cancellation")
            raise

    async def open(self, family, tasks, repetitions, seed):
        def prepare():
            state = random.getstate()
            try:
                suite = self.loader.create_task_suite(
                    family=family, task_names=tasks, n_combinations=repetitions, seed=seed
                )
            finally:
                random.setstate(state)
            expected = [(name, i) for name in tasks for i in range(repetitions)]
            actual = [(meta.get("task_name"), meta.get("combination_id")) for _, _, meta in suite]
            if actual != expected:
                raise RuntimeError("AndroidWorld could not create every requested task instance")
            self.evaluator = AndroidWorldEvaluator(device_id=str(self.console_port))
            if self.evaluator.env is None:
                raise RuntimeError("AndroidWorld environment unavailable; check the emulator and dependencies")
            return suite
        return await self._call(prepare)

    async def initialize(self, task):
        def initialize_task():
            self.current_task = task
            env = self.evaluator.env
            if hasattr(env, "interaction_cache"):
                env.interaction_cache = ""
            task.initialize_task(env)
        await self._call(initialize_task)

        # Match the existing single-task runner: AndroidWorld must initialize
        # the task before Portal is installed/configured. AndroidWorld may
        # change the accessibility service configuration during initialization.
        # Repeat this sequence for every Web benchmark case.
        from execdroid.device.android.setup import setup_portal

        device_serial = f"emulator-{self.console_port}"
        logger.info("Setting up Portal after AndroidWorld task initialization (%s)", device_serial)
        # An APK installation already sent to ADB can outlive cancellation of
        # its caller. Keep the device reserved until setup has finished.
        portal_setup = asyncio.create_task(setup_portal(
            path=None,
            device=device_serial,
            debug=False,
            overlay_visible=False,
        ))
        try:
            await asyncio.shield(portal_setup)
        except asyncio.CancelledError:
            try:
                await asyncio.shield(portal_setup)
            except Exception:
                logger.exception("Portal setup failed during cancellation")
            raise
        except Exception as exc:
            raise RuntimeError(f"Portal setup failed for {device_serial}: {exc}") from exc
        logger.info("Portal setup completed (%s)", device_serial)

    def reflector(self, task, metadata):
        session = self
        adapter = AndroidWorldReflector(self.evaluator, task, metadata)

        class AsyncAndroidWorldReflector:
            async def verify(self, query, result):
                return await session._call(adapter.verify_sync, query, result)

        return AsyncAndroidWorldReflector()

    async def teardown(self):
        def finish_task():
            task, self.current_task = self.current_task, None
            if task is not None:
                teardown = getattr(task, "tear_down", None)
                if teardown is not None:
                    teardown(self.evaluator.env)
        await self._call(finish_task)

    async def close(self):
        try:
            await self.teardown()
        finally:
            try:
                if self.evaluator is not None:
                    await self._call(self.evaluator.cleanup)
            finally:
                self.executor.shutdown(wait=True)
