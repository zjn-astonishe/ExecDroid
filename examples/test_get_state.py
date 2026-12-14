#!/usr/bin/env python3
"""
Test script for AndroidDevice.get_state() function.

This script demonstrates how to use and test the get_state function
which retrieves the Android device state including accessibility tree,
formatted text, focused text, and phone state.
"""

import asyncio
import sys
import os
import logging

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from execdroid.device import AndroidDevice
from execdroid.device.android.filters import ConciseFilter, DetailedFilter
from execdroid.device.android.formatters import TreeFormatter, IndexedFormatter


async def test_get_state_basic():
    """
    Basic test for get_state function
    """
    print("="*50)
    print("Testing basic get_state functionality...")
    
    # 创建AndroidDevice实例
    tools = AndroidDevice(vision_enabled=True)
    
    try:
        # 连接到设备
        await tools.connect()
        print("✓ Connected to device")
        
        # 调用get_state
        formatted_text, focused_text, a11y_tree, phone_state = await tools.get_state()
        
        print(f"✓ Got state successfully")
        print(f"  - Formatted text length: {len(formatted_text)}")
        print(f"  - Focused text length: {len(focused_text)}")
        print(f"  - Accessibility tree elements: {len(a11y_tree) if a11y_tree else 0}")
        print(f"  - Phone state keys: {list(phone_state.keys()) if phone_state else []}")
        
        # 显示一些基本信息
        if a11y_tree:
            print(f"  - First few elements in a11y_tree:")
            for i, element in enumerate(a11y_tree[:3]):
                text = element.get('text', 'N/A')
                class_name = element.get('className', 'N/A')
                print(f"    {i+1}. Text: '{text[:50]}...', Class: {class_name}")
        
        return True
        
    except Exception as e:
        print(f"✗ Error occurred: {str(e)}")
        return False


async def test_get_state_with_different_filters():
    """
    Test get_state with different filter configurations
    """
    print("\n" + "="*50)
    print("Testing get_state with different filters...")
    
    # Test with ConciseFilter
    tools_concise = AndroidDevice(tree_filter=ConciseFilter(), vision_enabled=False)
    try:
        await tools_concise.connect()
        formatted_text, focused_text, a11y_tree, phone_state = await tools_concise.get_state()
        print(f"✓ With ConciseFilter - Elements: {len(a11y_tree) if a11y_tree else 0}, Text length: {len(formatted_text)}")
    except Exception as e:
        print(f"✗ ConciseFilter test failed: {str(e)}")
    
    # Test with DetailedFilter
    tools_detailed = AndroidDevice(tree_filter=DetailedFilter(), vision_enabled=False)
    try:
        await tools_detailed.connect()
        formatted_text, focused_text, a11y_tree, phone_state = await tools_detailed.get_state()
        print(f"✓ With DetailedFilter - Elements: {len(a11y_tree) if a11y_tree else 0}, Text length: {len(formatted_text)}")
    except Exception as e:
        print(f"✗ DetailedFilter test failed: {str(e)}")


async def test_get_state_with_different_formatters():
    """
    Test get_state with different formatter configurations
    """
    print("\n" + "="*50)
    print("Testing get_state with different formatters...")
    
    # Test with IndexedFormatter (default)
    tools_indexed = AndroidDevice(tree_formatter=IndexedFormatter(), vision_enabled=True)
    try:
        await tools_indexed.connect()
        formatted_text, focused_text, a11y_tree, phone_state = await tools_indexed.get_state()
        print(f"✓ With IndexedFormatter - Elements: {len(a11y_tree) if a11y_tree else 0}, Text length: {len(formatted_text)}")
    except Exception as e:
        print(f"✗ IndexedFormatter test failed: {str(e)}")
    
    # Note: Other formatters would need to be implemented/tested similarly


async def test_get_state_various_states():
    """
    Test get_state with various state parameters
    """
    print("\n" + "="*50)
    print("Testing get_state with different state parameters...")
    
    tools = AndroidDevice(vision_enabled=True)
    try:
        await tools.connect()
        
        # Test different state options (these depend on what the Portal supports)
        states_to_test = [
            "all_windows_state_simple",
            "all_windows_state_medium",  # This might not exist, testing anyway
            "all_windows_state_full",    # This might not exist, testing anyway
        ]
        
        for state in states_to_test:
            try:
                formatted_text, focused_text, a11y_tree, phone_state = await tools.get_state(state=state)
                print(f"✓ State '{state}' - Elements: {len(a11y_tree) if a11y_tree else 0}, Text: {len(formatted_text)}")
            except Exception as e:
                print(f"✗ State '{state}' failed: {str(e)}")
                
    except Exception as e:
        print(f"✗ State parameter test setup failed: {str(e)}")


async def test_get_state_repeated_calls():
    """
    Test get_state with repeated calls to check consistency
    """
    print("\n" + "="*50)
    print("Testing get_state with repeated calls...")
    
    tools = AndroidDevice(vision_enabled=True)
    try:
        await tools.connect()
        
        for i in range(3):
            formatted_text, focused_text, a11y_tree, phone_state = await tools.get_state()
            print(f"✓ Call {i+1} - Elements: {len(a11y_tree) if a11y_tree else 0}, Text length: {len(formatted_text)}")
            
            # Small delay to allow UI to potentially change
            await asyncio.sleep(0.5)
            
    except Exception as e:
        print(f"✗ Repeated calls test failed: {str(e)}")


async def main():
    """
    Main function to run all tests
    """
    print("Testing AndroidDevice.get_state() function\n")
    
    # Configure logging to see debug info
    logging.basicConfig(level=logging.INFO)
    
    # Run tests
    success = await test_get_state_basic()
    
    if success:
        await test_get_state_with_different_filters()
        await test_get_state_with_different_formatters()
        await test_get_state_various_states()
        await test_get_state_repeated_calls()
        
        print("\n" + "="*50)
        print("Completed all get_state tests!")
        print("Note: Some state parameters might not be valid depending on your Portal implementation.")
    else:
        print("\nBasic test failed, skipping additional tests.")


if __name__ == "__main__":
    asyncio.run(main())