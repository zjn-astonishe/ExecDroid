"""Start the local mobile-automation application."""
import argparse
import os
import re
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory

import uvicorn

from execdroid.web.server import create_app as build_app
from execdroid.utils.logging import add_logging_arguments, configure_logging, reset_run_logs


def main() -> None:
    parser = argparse.ArgumentParser(description="ExecDroid local web application")
    parser.add_argument("--demo", action="store_true", help="Simulate device/model adapters without modifying AEP data")
    parser.add_argument("--device", default="emulator-5554", help="Android device serial")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--library-root", type=Path, default=Path("output/aeps"))
    parser.add_argument("--explorer", choices=("none", "droidrun"), default="none")
    parser.add_argument("--explorer-config", type=Path, default=Path("config/config.yaml"))
    parser.add_argument("--no-auto-compile", action="store_true")
    parser.add_argument("--androidworld", action="store_true", help="Enable the optional AndroidWorld benchmark page")
    parser.add_argument("--benchmark-results", type=Path,
                        default=Path("output/execdroid_test_results/web"))
    parser.add_argument("--history-dir", type=Path, default=Path("output/web_history"),
                        help="Persistent Web task and compilation history directory")
    add_logging_arguments(parser)
    args = parser.parse_args()
    # Keep both launch paths' existing Uvicorn options. Bind history once;
    # demo runs remain ephemeral even if --history-dir is provided.
    create_app = partial(build_app, history_dir=None if args.demo else args.history_dir)
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")

    if args.androidworld and (args.demo or not re.fullmatch(r"emulator-\d+", args.device)):
        parser.error("--androidworld requires a live emulator-NNNN device")
    def setup_logging():
        try:
            # Reset on service startup, not browser refresh. Even console-only
            # sessions remove old ExecDroid files from the selected log directory.
            reset_run_logs(args.log_dir)
            configure_logging(args.log_level, None if args.no_file_logs else args.log_dir,
                              device_serial="demo" if args.demo else args.device)
        except (OSError, ValueError) as exc:
            parser.error(f"Could not reset/configure logging: {exc}")

    if args.demo:
        setup_logging()
        from execdroid.web.demo import demo_runtime
        with TemporaryDirectory(prefix="execdroid-web-demo-") as folder:
            app = create_app(lambda: demo_runtime(Path(folder), not args.no_auto_compile),
                             device_serial="Demo Android", mode="demo")
            uvicorn.run(app, host="127.0.0.1", port=args.port, workers=1, log_config=None, access_log=False)
        return

    model = os.getenv("EXECDROID_LLM_MODEL")
    api_key = os.getenv("EXECDROID_API_KEY") or os.getenv("OPENAI_API_KEY")
    if not model or not api_key:
        parser.error("Set EXECDROID_LLM_MODEL and EXECDROID_API_KEY (or OPENAI_API_KEY)")
    if args.explorer == "droidrun" and not args.explorer_config.is_file():
        parser.error("--explorer-config does not exist")

    setup_logging()

    def runtime_factory():
        from execdroid.library.library import AEPLibrary
        from execdroid.runtime import ExecDroidRuntime
        explorer = None
        if args.explorer == "droidrun":
            from integrations.droidrun.explorer import DroidRunExplorer
            explorer = DroidRunExplorer(args.explorer_config, device_serial=args.device)
        root = args.library_root
        library = AEPLibrary(
            output_path=str(root), library_path=str(root / "library"),
            documents_path=str(root / "documents"), scripts_path=str(root / "scripts"),
            device_serial=args.device, llm_model=model, llm_api_key=api_key,
            llm_api_base=os.getenv("EXECDROID_API_BASE"), explorer=explorer,
        )
        return ExecDroidRuntime(library, auto_compile=not args.no_auto_compile)

    def benchmark_factory():
        from benchmarks.androidworld.web_adapter import AndroidWorldBackend
        return AndroidWorldBackend(args.device)

    uvicorn.run(create_app(runtime_factory, device_serial=args.device,
                           benchmark_factory=benchmark_factory if args.androidworld else None,
                           benchmark_report_dir=args.benchmark_results),
                host="127.0.0.1", port=args.port, workers=1, log_config=None, access_log=False)


if __name__ == "__main__":
    main()
