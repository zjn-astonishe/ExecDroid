import os
import sys
import asyncio
import time
from pathlib import Path
from tqdm import tqdm
from typing import Dict, Any

# 添加项目根目录到模块搜索路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

# ====== LLM 调用统计（时间 + Token）======
LLM_STATS: Dict[str, Dict[str, Any]] = {}
_active_run = {"key": None}

def _get_stats(key: str) -> Dict[str, Any]:
    return LLM_STATS.setdefault(
        key,
        {
            "total_time": 0.0,
            "llm_time": 0.0,
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
            "llm_calls": 0,
        },
    )

def _extract_usage(resp: Any) -> Dict[str, int]:
    """尽力从 OpenAI 响应里抽取 token 统计，结构缺失时返回 0。"""
    usage = getattr(resp, "usage", None)
    if usage:
        return {
            "prompt_tokens": getattr(usage, "prompt_tokens", 0) or 0,
            "completion_tokens": getattr(usage, "completion_tokens", 0) or 0,
            "total_tokens": getattr(usage, "total_tokens", 0) or 0,
        }

    output = getattr(resp, "output", None)
    if output:
        for item in output:
            usage_obj = getattr(item, "usage", None) or (item.get("usage") if isinstance(item, dict) else None)
            if usage_obj:
                return {
                    "prompt_tokens": getattr(usage_obj, "prompt_tokens", 0) or usage_obj.get("prompt_tokens", 0) or 0,
                    "completion_tokens": getattr(usage_obj, "completion_tokens", 0) or usage_obj.get("completion_tokens", 0) or 0,
                    "total_tokens": getattr(usage_obj, "total_tokens", 0) or usage_obj.get("total_tokens", 0) or 0,
                }

    return {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}

def _record_llm_call(duration: float, resp: Any) -> None:
    key = _active_run["key"]
    if key is None:
        return
    stats = _get_stats(key)
    stats["llm_time"] += duration
    stats["llm_calls"] += 1
    usage = _extract_usage(resp)
    stats["prompt_tokens"] += usage["prompt_tokens"]
    stats["completion_tokens"] += usage["completion_tokens"]
    stats["total_tokens"] += usage["total_tokens"]

try:
    from openai.resources.chat.completions.completions import AsyncCompletions
    from openai.resources.responses.responses import AsyncResponses

    _orig_chat_create = AsyncCompletions.create
    _orig_responses_create = AsyncResponses.create

    async def _instrumented_chat_create(self, *args, **kwargs):
        start = time.perf_counter()
        resp = await _orig_chat_create(self, *args, **kwargs)
        _record_llm_call(time.perf_counter() - start, resp)
        return resp

    async def _instrumented_responses_create(self, *args, **kwargs):
        start = time.perf_counter()
        resp = await _orig_responses_create(self, *args, **kwargs)
        _record_llm_call(time.perf_counter() - start, resp)
        return resp

    AsyncCompletions.create = _instrumented_chat_create
    AsyncResponses.create = _instrumented_responses_create
except Exception:
    # 无法打补丁时，继续运行但不统计 LLM 指标
    pass

from execdroid import AEPLibrary

async def main():
    """
    ExecDroid AEP 生成示例
    
    此示例展示如何：
    1. 从轨迹数据生成技能（Composite、Workflow、Reasoning）
    2. 使用 AEPLibrary 管理和组织技能
    3. 批量处理多个轨迹目录
    4. 导出技能库
    """

    # ========== LLM 配置 ==========
    # 本地模型配置（取消注释以使用）
    # llm_api_key = ""
    # llm_api_base = ""
    # llm_model = ""

    # 云端模型配置（阿里云通义千问）
    llm_api_key = ""
    llm_api_base = ""
    llm_model = ""

    # ========== 路径配置 ==========
    # trajectories_base_dir = "output/templates"  # 轨迹数据目录
    trajectories_base_dir = "output/trajectory"  # 轨迹数据目录
    aeps_output_dir = "output/aeps"            # 技能输出目录

    print("\n" + "="*80)
    print("EXECDROID - AEP GENERATION FROM TRAJECTORIES")
    print("="*80)
    print(f"📂 Trajectories directory: {trajectories_base_dir}")
    print(f"💾 AEPs output directory: {aeps_output_dir}")
    print(f"🤖 LLM Model: {llm_model}")
    print("="*80 + "\n")

    # ========== 检查轨迹目录 ==========
    base_path = Path(trajectories_base_dir)
    if not base_path.exists():
        print(f"❌ Error: Trajectories directory not found: {trajectories_base_dir}", file=sys.stderr)
        sys.exit(1)

    # ========== 创建 AEPLibrary 实例 ==========
    print("📚 Initializing AEPLibrary...")
    aep_library = AEPLibrary(
        output_path=aeps_output_dir,
        library_path=aeps_output_dir + "/library",
        documents_path=aeps_output_dir + "/documents",
        scripts_path=aeps_output_dir + "/scripts",
        llm_api_key=llm_api_key,
        llm_api_base=llm_api_base,
        llm_model=llm_model
    )
    print(f"✅ AEPLibrary initialized with {len(aep_library)} existing aeps\n")

    # ========== 获取所有轨迹子目录 ==========
    trajectory_dirs = [d for d in base_path.iterdir() if d.is_dir()]
    
    # 可选：仅处理特定轨迹（用于测试）
    # trajectory_dirs = [Path("output/templates/20260409_152727_6a0fa87b")]
    # trajectory_dirs = [Path("output/templates/20260403_152215_fbd114a0")]
    trajectory_dirs = [Path("output/templates/20260407_164007_f19266ae")]
    
    if not trajectory_dirs:
        print("⚠️  No trajectory directories found!")
        sys.exit(0)

    print(f"📊 Found {len(trajectory_dirs)} trajectory directories to process\n")

    # ========== 批量处理轨迹生成技能 ==========
    print("🔄 Starting batch aep generation...\n")
    
    # 创建进度条
    pbar = tqdm(
        sorted(trajectory_dirs),
        desc="Processing trajectories",
        unit="trajectory",
        ncols=100,
        colour='green'
    )

    success_count = 0
    failure_count = 0
    
    for trajectory_dir in pbar:
        pbar.set_postfix_str(f"Current: {trajectory_dir.name[:20]}...")
        run_key = trajectory_dir.name
        _active_run["key"] = run_key
        run_stats = _get_stats(run_key)
        start_time = time.perf_counter()
        
        try:
            # 使用 AEPLibrary 的 generate_aeps 方法
            # 该方法会自动处理技能唯一性和命名冲突
            success = await aep_library.generate_aeps(
                trajectory_path=str(trajectory_dir),
                overwrite=False  # 不覆盖已存在的技能
            )
            
            if success:
                success_count += 1
                tqdm.write(f"  ✅ Successfully processed: {trajectory_dir.name}")
            else:
                failure_count += 1
                tqdm.write(f"  ❌ Failed to process: {trajectory_dir.name}")
                
        except Exception as e:
            failure_count += 1
            tqdm.write(f"  ❌ Error processing {trajectory_dir.name}: {str(e)}")
        finally:
            run_stats["total_time"] += time.perf_counter() - start_time
            _active_run["key"] = None

    # ========== 生成总结 ==========
    print("\n" + "="*80)
    print("AEP GENERATION SUMMARY")
    print("="*80)
    print(f"✅ Successfully processed: {success_count} trajectories")
    print(f"❌ Failed: {failure_count} trajectories")
    print(f"📊 Total processed: {success_count + failure_count} trajectories")
    print()
    print(f"📚 Total aeps in library: {len(aep_library)}")
    print(f"   🔸 Composite aeps: {len(aep_library.get_composite_aeps())}")
    print(f"   🔶 Workflow aeps: {len(aep_library.get_workflow_aeps())}")
    print(f"   🧠 Reasoning aeps: {len(aep_library.get_reasoning_aeps())}")

    # ========== 时间 & Token 统计 ==========
    if LLM_STATS:
        print("\n" + "="*80)
        print("GENERATION TIMING & TOKEN STATS")
        print("="*80)
        total_llm_time = sum(s["llm_time"] for s in LLM_STATS.values())
        total_prompt = sum(s["prompt_tokens"] for s in LLM_STATS.values())
        total_completion = sum(s["completion_tokens"] for s in LLM_STATS.values())
        total_tokens = sum(s["total_tokens"] for s in LLM_STATS.values())

        for name, stats in LLM_STATS.items():
            print(f"- {name}")
            print(f"    Total time: {stats['total_time']:.2f}s")
            print(f"    LLM time:   {stats['llm_time']:.2f}s over {stats['llm_calls']} calls")
            print(
                f"    Tokens -> prompt: {stats['prompt_tokens']}, "
                f"completion: {stats['completion_tokens']}, total: {stats['total_tokens']}"
            )

        print("\nOverall LLM totals:")
        print(f"  Time: {total_llm_time:.2f}s")
        print(f"  Tokens -> prompt: {total_prompt}, completion: {total_completion}, total: {total_tokens}")
    
    # ========== 导出技能库 ==========
    print("\n📦 Exporting aep library...")
    aep_library.export_library()
    print(f"💾 Library exported to: {aep_library.library_path}")
    
    # ========== 显示详细统计 ==========
    print("\n" + "="*80)
    print("LIBRARY STATISTICS")
    print("="*80)
    stats = aep_library.get_hierarchy_stats()
    
    print(f"Total aeps: {stats['total_aeps']}")
    print(f"\nHierarchy breakdown:")
    for level, count in stats['by_level'].items():
        print(f"  {level}: {count}")
    
    if stats['by_app']:
        print(f"\nBy application:")
        for category, apps in stats['by_app'].items():
            if apps:
                print(f"  {category}:")
                for app, count in sorted(apps.items()):
                    print(f"    - {app}: {count}")
    
    if stats['by_tag']:
        print(f"\nTop tags:")
        sorted_tags = sorted(stats['by_tag'].items(), key=lambda x: x[1], reverse=True)[:10]
        for tag, count in sorted_tags:
            print(f"  - {tag}: {count}")
    
    print("="*80)

if __name__ == "__main__":
    asyncio.run(main())
