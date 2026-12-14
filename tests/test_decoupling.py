"""Offline checks: no model downloads, network, AndroidWorld or physical device."""
import ast
import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import AsyncMock, Mock, patch

from execdroid import AEPLibrary, AEPExecutor, ExplorationResult
from execdroid.agent.retry_agent import RetryUntilSuccessAgent
from execdroid.device import AndroidDevice
from execdroid.device.android import actions
from execdroid.device.android.setup import DEFAULT_PORTAL_APK, setup_portal
from execdroid.execution.execute_ablation import AEPExecutorAblation
from execdroid.execution.result import ExecutionResult

ROOT = Path(__file__).resolve().parents[1]


def node(text, bounds, children=()):
    return {"text": text, "className": "android.widget.TextView",
            "boundsInScreen": dict(zip(("left", "top", "right", "bottom"), bounds)),
            "children": list(children)}


class DependencyTests(unittest.TestCase):
    def test_import_boundary(self):
        forbidden = {"droidrun", "android_world", "llama_index", "workflows"}
        for source in (ROOT / "execdroid").rglob("*.py"):
            for item in ast.walk(ast.parse(source.read_text(encoding="utf8"))):
                if isinstance(item, ast.Import):
                    self.assertFalse(forbidden.intersection(n.name.split('.')[0] for n in item.names), source)
                elif isinstance(item, ast.ImportFrom) and not item.level:
                    self.assertNotIn((item.module or '').split('.')[0], forbidden, source)

    def test_platform_layout_and_assets(self):
        from execdroid.device.android import AndroidDevice as PlatformAndroidDevice
        self.assertIs(AndroidDevice, PlatformAndroidDevice)
        self.assertEqual(DEFAULT_PORTAL_APK, ROOT / "portal" / "portal.apk")
        self.assertTrue(DEFAULT_PORTAL_APK.is_file())
        self.assertTrue((ROOT / "execdroid/device/ios/.gitkeep").is_file())
        self.assertTrue((ROOT / "benchmarks/androidworld/assets/accessibility_forwarder.apk").is_file())
        self.assertTrue((ROOT / "benchmarks/androidworld/task_sets/supported_tasks.json").is_file())

    def test_executor_injection(self):
        device = AndroidDevice(serial="mock")
        with patch("execdroid.execution.action_executor.ScreenSimilarityComputer"):
            self.assertIs(AEPExecutor(device=device).tools_instance, device)
            self.assertIs(AEPExecutorAblation(device=device).tools_instance, device)
            self.assertIsInstance(AEPExecutor().tools_instance, AndroidDevice)


class DeviceTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.device = AndroidDevice(serial="mock")
        self.device._connected = True
        self.device.wait_for_stable_ui = 0
        self.device.after_sleep_action = 0
        self.device.device = AsyncMock()
        self.device.portal = AsyncMock()
        self.device.portal.input_text.return_value = True
        self.device.portal.take_screenshot.return_value = b"png"
        self.fixture = {
            "all_windows": {"windows": [
                {"isActive": True, "tree": node("root", (0, 0, 200, 400), [node("Save", (20, 30, 100, 90))])},
                {"isActive": False, "tree": node("other", (0, 0, 200, 400), [node("OK", (120, 200, 180, 240))])},
            ]},
            "device_context": {"screen_bounds": {"width": 200, "height": 400}},
            "phone_state": {"currentApp": "demo", "focusedElement": {"text": "abc"}},
        }
        self.device.portal.get_state.side_effect = lambda *args: copy.deepcopy(self.fixture)

    async def test_multiwindow_indices_and_bounds(self):
        _, focused, tree, _ = await self.device.get_state()
        self.device.portal.get_state.assert_awaited_once_with("all_windows_state_simple")
        self.assertEqual(focused, "abc")
        self.assertEqual([(n["index"], n["text"], n["bounds"]) for n in tree],
                         [(1, "root", "0,0,200,400"), (2, "Save", "20,30,100,90"), (3, "OK", "120,200,180,240")])
        self.assertIs(self.device.clickable_elements_cache, tree)
        self.assertEqual(self.device._extract_element_coordinates_by_index(2), (60, 60))

    async def test_gui_actions(self):
        await self.device.get_state()
        await actions.click(2, tools=self.device)
        self.device.device.click.assert_awaited_with(60, 60)
        with patch('asyncio.sleep', new=AsyncMock()):
            self.assertTrue(await actions.long_press(2, tools=self.device))
            self.device.device.swipe.assert_awaited_with(60, 60, 60, 60, 1.0)
            self.assertTrue(await actions.swipe([10, 20], [30, 40], .3, tools=self.device))
            self.device.device.swipe.assert_awaited_with(10, 20, 30, 40, .3)
            await actions.type('abc', 2, clear=True, tools=self.device)
            self.device.portal.input_text.assert_awaited_with('abc', True)
            await actions.system_button('back', tools=self.device)
            self.device.device.keyevent.assert_awaited_with(4)
            self.assertEqual(await actions.wait(.2), 'Waited for 0.2 seconds')
            self.device.device.shell.return_value = 'priority=0\nnet.gsantner.markor/.MainActivity'
            await actions.open_app('Markor', tools=self.device)
            self.device.device.app_start.assert_awaited_with('net.gsantner.markor', '.MainActivity')
            self.assertIn('not found', await actions.open_app('unknown-app', tools=self.device))
        self.assertEqual(await self.device.take_screenshot(), ('PNG', b'png'))

    async def test_explicit_local_portal_setup(self):
        device = AsyncMock()
        device.shell.side_effect = ['other/service', '', '', '', '']
        with TemporaryDirectory() as tmp, patch('execdroid.device.android.setup.adb', new=Mock(device=AsyncMock(return_value=device))), patch('asyncio.sleep', new=AsyncMock()):
            apk = Path(tmp) / 'portal.apk'; apk.write_bytes(b'fake')
            await setup_portal(path=apk, device='mock')
            device.install.assert_awaited_once()
            self.assertFalse(device.install.call_args.kwargs['uninstall'])
            self.assertTrue(any('other/service:com.droidrun.portal/' in str(c.args) for c in device.shell.call_args_list))


class ExplorerTests(unittest.IsolatedAsyncioTestCase):
    async def test_retry_context_and_result(self):
        with TemporaryDirectory() as tmp:
            explorer = Mock(explore=AsyncMock(return_value=ExplorationResult(True, tmp)))
            failure = ExecutionResult(False, 'demo', error='missing element', successful_actions=[{'action_type': 'click'}])
            agent = RetryUntilSuccessAgent('test query', 'def demo(): pass', {'x': 1}, failure, explorer=explorer)
            result = await agent.run()
            self.assertTrue(result.success)
            query, context = explorer.explore.call_args.args
            self.assertEqual(query, 'test query')
            self.assertIn('missing element', context)
            self.assertIn('def demo()', context)
            agent.save_memory(tmp)
            self.assertEqual(json.loads((Path(tmp) / 'memory.json').read_text())['query'], query)

    async def test_library_miss_with_and_without_explorer(self):
        # Bypass model construction; exercise the real routing logic.
        library = AEPLibrary.__new__(AEPLibrary)
        library.search_aeps = Mock(return_value=[])
        library.build_aep_selector_context = Mock(return_value='')
        library.llm_select_aep_and_params = AsyncMock(return_value=(None, {}, {}))
        library.explorer = None
        result, _, _ = await library.execute('missing query')
        self.assertFalse(result.success)
        with TemporaryDirectory() as tmp:
            library.explorer = Mock(explore=AsyncMock(return_value=ExplorationResult(True, tmp)))
            result, _, _ = await library.execute('missing query')
            self.assertFalse(result.success)  # retain AEP-only metric
            self.assertTrue((Path(tmp) / 'memory.json').is_file())
            library.explorer.explore.assert_awaited_once()


if __name__ == '__main__':
    unittest.main()
