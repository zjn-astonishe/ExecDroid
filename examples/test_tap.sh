#!/bin/bash

# 检查 adb
if ! command -v adb &> /dev/null; then
    echo "错误: 未找到 adb 命令，请安装 Android SDK Platform-Tools 并将 adb 加入 PATH。"
    exit 1
fi

# 检查设备连接
if ! adb get-state 1>/dev/null 2>&1; then
    echo "错误: 没有检测到已连接的设备，请确保设备已连接并开启 USB 调试。"
    exit 1
fi

count=100
interval=0.1   # 100毫秒

echo "开始执行 $count 次 adb shell input tap 130 1720（每次间隔 100ms）..."

start_time=$(date +%s%N)

for ((i=1; i<=count; i++)); do
    adb shell input tap 130 1720

    # 如果不是最后一次点击，等待 100ms
    if [ $i -lt $count ]; then
        sleep 0.1
    fi
done

end_time=$(date +%s%N)

# 计算耗时
elapsed_ns=$((end_time - start_time))
elapsed_ms=$((elapsed_ns / 1000000))
average_ms=$((elapsed_ms / count))

# 用 awk 格式化总秒数，保留 3 位小数
elapsed_s=$(awk -v ns="$elapsed_ns" 'BEGIN {printf "%.3f", ns / 1000000000}')

echo "=============================="
echo "总执行次数: $count"
echo "间隔设置: 100 ms"
echo "总耗时: $elapsed_s 秒 (${elapsed_ms} 毫秒)"
echo "平均每次耗时: ${average_ms} 毫秒 (含 tap 执行与间隔)"
