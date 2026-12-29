// Interface strings only. Task, AEP, evaluation and log payloads are never
// translated by lookup. Chinese source messages double as the default locale.
"use strict";
const i18n = (() => {
  const EN = Object.freeze({
  "0 项进行中": "0 in progress",
  "AEP + GUI Agent 探索与恢复": "AEP + GUI Agent exploration and recovery",
  "AEP 复用": "AEP reuse",
  "AEP 失败": "AEP failed",
  "AEP 失败次数": "Failed AEP attempts",
  "AEP 库": "AEP Library",
  "AEP 库、成功与失败统计、轨迹和共享磁盘日志不会被删除。": "The AEP library, success and failure statistics, trajectories, and shared disk logs will not be deleted.",
  "AEP 库为空": "The AEP library is empty",
  "AEP 成功": "AEP succeeded",
  "AEP 成功次数": "Successful AEP attempts",
  "AEP 数量": "AEPs",
  "AndroidWorld 未启用": "AndroidWorld is not enabled",
  "Benchmark 执行中": "Benchmark running",
  "Benchmark 批次": "Benchmark run",
  "DEBUG · 全部": "DEBUG · All levels",
  "Demo · 模拟数据": "Demo · Simulated data",
  "Demo 模式：所有设备操作、验证与 AEP 内容均为模拟；实际执行 Runtime 和编译队列，不调用模型、不修改真实 AEP 库。": "Demo mode: device operations, verification and AEP content are simulated. The runtime and compilation queue are active, but no model is called and the real AEP library is unchanged.",
  "Explorer 报告失败": "Explorer reported failure",
  "Explorer 报告成功": "Explorer reported success",
  "Explorer 正在运行": "Explorer is running",
  "Reflector 正在检查": "Reflector is checking",
  "Runtime 未连接": "Runtime disconnected",
  "v{0} · 成功 {1} 次 · 失败 {2} 次": "v{0} · {1} successes · {2} failures",
  "{0} / {1} 已结束 · {2} · {3} · seed {4}": "{0} / {1} finished · {2} · {3} · seed {4}",
  "{0} · Runtime 已连接": "{0} · Runtime connected",
  "{0} · {1} 次测试": "{0} · {1} tests",
  "{0} · {1}/{2} 通过": "{0} · {1}/{2} passed",
  "{0} 安装可选依赖 .[web,androidworld] 后使用 --androidworld，在真实测试模拟器上运行。": "{0} Install the optional dependencies .[web,androidworld] and launch with --androidworld on a dedicated test emulator.",
  "{0} 项不在当前筛选": "{0} outside the current filter",
  "{0} 项进行中": "{0} in progress",
  "{0}：{1}": "{0}: {1}",
  "下载 JSON 结果": "Download JSON results",
  "不可访问": "Unavailable",
  "事件数据": "Event data",
  "仅 AEP": "AEP only",
  "仅 AEP（默认）": "AEP only (default)",
  "仅 GUI Agent": "GUI Agent only",
  "仅 GUI Agent（跳过 AEP 检索与执行）": "GUI Agent only (skip AEP retrieval and execution)",
  "仅显示当前服务会话最近的日志；导出包含缓存中的全部匹配项。更早的日志可在已配置的日志目录中查看。日志可能含敏感信息，分享前请检查。": "Only recent logs from the current server session are displayed. Export includes all matching cached entries. Older logs are in the configured log directory. Review logs for sensitive information before sharing.",
  "仅显示随项目发布的任务模板": "Show only task templates shipped with the project",
  "今天需要完成什么？": "What would you like to do today?",
  "任务": "Tasks",
  "任务 {0}": "Task {0}",
  "任务与评估详情": "Task and evaluation details",
  "任务历史": "Task history",
  "任务失败": "Task failed",
  "任务成功": "Task succeeded",
  "任务执行中": "Task running",
  "任务报告成功": "Task reported success",
  "任务描述": "Task description",
  "任务类别": "Task family",
  "任务计划": "Task plan",
  "任务验证成功": "Task verified successfully",
  "会话中已有 {0} 条被轮转移除": "{0} entries evicted during this session",
  "使用 AndroidWorld 官方任务与评估接口测试 ExecDroid。": "Evaluate ExecDroid using official AndroidWorld tasks and evaluation interfaces.",
  "例如：在日历中添加明天下午 3 点的组会提醒": "e.g. Add a group meeting reminder to my calendar for 3 PM tomorrow",
  "修正 {0}": "Evolve {0}",
  "停止测试": "Stop benchmark",
  "允许探索与恢复": "Allow exploration and recovery",
  "全部日志": "All logs",
  "关于任务执行": "About task execution",
  "关联 ID": "Related ID",
  "关联日志缓存已清理": "Related cached logs cleared",
  "关闭": "Close",
  "关闭评估环境": "Close evaluation environment",
  "内化": "Internalize",
  "内化全部成功探索": "Internalize all successful explorations",
  "准备 AndroidWorld 环境": "Prepare AndroidWorld environment",
  "创建联系人": "Create contact",
  "创建联系人 Alice，电话号码 12345678": "Create a contact named Alice with phone number 12345678",
  "初始化任务": "Initialize task",
  "删除": "Delete",
  "删除此 Benchmark 记录": "Delete this benchmark record",
  "删除此任务记录": "Delete this task record",
  "删除此编译记录": "Delete this compilation record",
  "删除记录": "Delete records",
  "删除记录失败：{0}": "Failed to delete records: {0}",
  "刷新": "Refresh",
  "单个任务 / 测试案例": "Task / test case",
  "历史": "History",
  "参数": "Parameters",
  "取消": "Cancel",
  "取消任务": "Cancel task",
  "另有 {0} 条未展示；导出以当前缓存为准": "{0} additional entries not displayed; export uses the current cache",
  "只能删除已结束的记录": "Only finished records can be deleted",
  "同时删除对应的 Benchmark JSON 报告": "Also delete the corresponding benchmark JSON report",
  "同时清理关联 Web 日志缓存": "Also clear related cached web logs",
  "后台编译": "Background compilation",
  "在日历中添加明天下午 3 点的组会提醒": "Add a group meeting reminder to my calendar for 3 PM tomorrow",
  "填写关联 ID 后筛选日志": "Enter a related ID to filter logs",
  "失败恢复": "Failure recovery",
  "如 executor、driver": "e.g. executor, driver",
  "实时更新": "Live",
  "导出 JSONL": "Export JSONL",
  "已停止": "Stopped",
  "已关闭": "Disabled",
  "已匹配 {0}": "Matched {0}",
  "已发布": "Published",
  "已取消": "Cancelled",
  "已启用": "Enabled",
  "已完成": "Completed",
  "已执行的设备操作不会自动撤销。": "Device actions already performed will not be undone automatically.",
  "已暂停": "Paused",
  "已编译": "Compiled",
  "已跳过": "Skipped",
  "已选 0 项": "0 selected",
  "已选 {0} 项 · {1} 次测试": "{0} selected · {1} tests",
  "已配置": "Configured",
  "应用": "App",
  "应用导航": "App navigation",
  "开始测试": "Start benchmark",
  "异常": "Error",
  "异常 / 无效评估": "Errors / unavailable evaluations",
  "当前显示 {0} 条": "Entries shown: {0}",
  "待执行": "Pending",
  "恢复任务": "Recover task",
  "成功动作 {0}": "Successful actions: {0}",
  "所有已结束的 Benchmark 记录": "all finished benchmark records",
  "所有已结束的任务记录": "all finished task records",
  "所有已结束的编译记录": "all finished compilation records",
  "执行 AEP": "Execute AEP",
  "执行中": "Running",
  "执行任务": "Run task",
  "执行任务 ↗": "Run task ↗",
  "执行模式": "Execution mode",
  "执行进度": "Execution progress",
  "排队中": "Queued",
  "探索任务": "Explore task",
  "探索新任务": "Explore a new task",
  "描述手机任务，复用已有 AEP，或探索新的操作路径。": "Describe a mobile task to reuse an existing AEP or explore a new workflow.",
  "提交任务后，在此查看执行路径。": "Submit a task to see its execution path here.",
  "搜索 AEP": "Search AEPs",
  "搜索任务": "Search tasks",
  "搜索任务名称": "Search by task name",
  "搜索名称、描述或标签": "Search names, descriptions or tags",
  "收起运行事件": "Hide runtime events",
  "整理手机里的待办清单并导出": "Organize and export my phone's to-do list",
  "无": "None",
  "无法获取 Runtime 状态：{0}。正在尝试重新连接。": "Unable to get runtime status: {0}. Reconnecting.",
  "日志": "Logs",
  "日志筛选": "Log filters",
  "日志读取失败：{0}": "Failed to read logs: {0}",
  "暂停": "Pause",
  "暂无任务记录": "No task records",
  "暂无匹配的日志；DEBUG 日志需使用 --log-level DEBUG 启动服务": "No matching logs. Start the server with --log-level DEBUG to see DEBUG entries.",
  "暂无测试记录": "No benchmark records",
  "暂无编译任务": "No compilation jobs",
  "最低等级": "Minimum level",
  "有效评估成功率": "Success rate (valid evaluations)",
  "服务可访问": "Available",
  "服务已断开，请重新连接后再试": "Server disconnected. Reconnect and try again.",
  "服务已重启，显示新会话日志": "Server restarted. Showing logs from the new session.",
  "服务端最多缓存 {0} 条": "Server cache capacity: {0} entries",
  "服务重启中断": "Interrupted by restart",
  "未独立验证": "Not independently verified",
  "未进入执行": "Not executed",
  "未连接": "Disconnected",
  "未通过": "Failed",
  "未通过 {0} · 未执行 {1} · 已取消 {2}": "{0} failed · {1} not run · {2} cancelled",
  "未配置": "Not configured",
  "未配置独立 Reflector 时，任务结果由 Executor / Explorer 报告，不代表额外的目标验证。": "Without an independent Reflector, task results are reported by the Executor or Explorer and do not represent additional goal verification.",
  "未配置（仅 AEP）": "Not configured (AEP only)",
  "本地单设备模式。任务会实际操作已配置的 Android 设备，请确认任务目标。": "Local single-device mode. Tasks perform real actions on the configured Android device. Check your task goal before starting.",
  "本地运行": "Local runtime",
  "本轮全部符合条件的任务": "all eligible tasks in this run",
  "查看": "View",
  "查看可复用的 Workflow AEP、参数和状态约束。": "Browse reusable Workflow AEPs, parameters, and state constraints.",
  "查看当前服务会话中的设备、Runtime、编译与 Benchmark 诊断信息。": "Inspect device, runtime, compilation and benchmark diagnostics for the current server session.",
  "查看日志": "View logs",
  "查看本地 Runtime 的启动配置与任务策略。": "View local runtime configuration and task policies.",
  "查看本次应用会话中的任务状态与执行路径。": "Review task status and execution paths from the application history.",
  "查看本轮日志": "View run logs",
  "查看运行事件": "View runtime events",
  "检索 AEP": "Retrieve AEP",
  "检索 Token：{0}": "Retrieval tokens: {0}",
  "检索 {0} tokens": "Retrieval: {0} tokens",
  "检索失败": "Retrieval failed",
  "模块": "Module",
  "模拟验证": "Simulated verification",
  "正在停止": "Stopping",
  "正在匹配已有程序": "Matching existing programs",
  "正在取消": "Cancelling",
  "正在取消…": "Cancelling…",
  "正在提交…": "Submitting…",
  "正在检查 Benchmark 配置。": "Checking benchmark configuration.",
  "正在读取 AEP 库": "Loading AEP library",
  "正在读取日志…": "Loading logs…",
  "正在连接": "Connecting",
  "正在连接 Runtime": "Connecting to runtime",
  "每次只能在同一设备上执行一个前台任务；后台编译可以与下一任务并行。取消任务不会撤销已发生的手机操作。": "Only one foreground task can run on a device at a time; background compilation may run alongside the next task. Cancelling does not undo actions already performed.",
  "每项重复次数": "Repetitions per task",
  "没有匹配的 AEP": "No matching AEPs",
  "没有匹配的任务": "No matching tasks",
  "测试完成后自动内化成功探索轨迹": "Automatically internalize successful explorations after the run",
  "测试完成后自动进化成功恢复的 AEP": "Automatically evolve successfully recovered AEPs after the run",
  "测试记录": "Benchmark history",
  "测试进度": "Benchmark progress",
  "测试配置": "Benchmark configuration",
  "添加日历事件": "Add calendar event",
  "清理任务": "Clean up task",
  "清空": "Clear",
  "清除已结束": "Clear finished records",
  "状态约束": "State constraints",
  "独立 Reflector": "Independent Reflector",
  "生成新 AEP": "Generate new AEP",
  "界面语言": "Interface language",
  "目标验证 · {0}": "Goal verification · {0}",
  "确定删除{0}？不会撤销手机操作，独立编译记录的日志仍保留。": "Delete {0}? Device actions will not be undone, and logs belonging to separate compilation records will remain.",
  "确定删除{0}？如需保留已保存的 JSON 报告，请取消对应选项。": "Delete {0}? Uncheck the report option to keep saved JSON reports.",
  "确定清除{0}？不会取消编译或删除已生成的 AEP。": "Clear {0}? This will not cancel compilation or delete generated AEPs.",
  "确认内化{0}的完整探索轨迹？将向 AEP 库添加新程序，不覆盖已有 AEP。": "Internalize the complete exploration trajectories for {0}? New programs will be added without overwriting existing AEPs.",
  "确认在专用测试模拟器上运行": "Confirm use of a dedicated test emulator",
  "确认进化{0}对应的 AEP？将根据成功恢复轨迹修正原程序，仅在原版本仍有效时发布更新。": "Evolve the AEPs for {0}? Successful recovery trajectories will refine the original programs. Updates are published only if the original version is still current.",
  "示例任务": "Example tasks",
  "程序执行失败": "Program execution failed",
  "程序报告执行成功": "Program reported success",
  "程序路径": "Script path",
  "等待": "Waiting",
  "等待任务": "Waiting for task",
  "等待刷新剩余日志…": "Waiting to refresh remaining logs…",
  "等待后端": "Waiting for server",
  "等待已有编译任务完成": "Waiting for existing compilation jobs",
  "等待执行": "Queued",
  "等待筛选": "Waiting for filters",
  "等待编译": "Waiting for compilation",
  "等待读取日志": "Waiting for logs",
  "等待连接": "Waiting for connection",
  "筛选": "Filter",
  "结束": "Finished",
  "继续": "Resume",
  "编译中": "Compiling",
  "编译作业": "Compilation job",
  "编译取消": "Compilation cancelled",
  "编译失败": "Compilation failed",
  "自动滚动": "Auto-scroll",
  "自动编译与演化": "Automatic compilation and evolution",
  "自动编译未启用": "Automatic compilation is disabled",
  "范围": "Scope",
  "设备与设置": "Device & Settings",
  "设备使用中": "Device busy",
  "设备标识": "Device serial",
  "设备标识来自启动参数。应用未单独探测 ADB 连通性。修改服务配置后需重新启动。": "The device serial comes from the launch configuration. The web app does not independently check ADB connectivity. Restart the server after changing its configuration.",
  "评估不可用": "Evaluation unavailable",
  "评估目标状态": "Evaluate goal state",
  "该任务": "this task",
  "请求失败 ({0})": "Request failed ({0})",
  "运行事件": "Runtime events",
  "运行异常": "Run error",
  "运行日志": "Runtime Logs",
  "运行日志内容": "Runtime log entries",
  "运行模式": "Runtime mode",
  "运行环境": "Runtime environment",
  "运行：{0}": "Runtime: {0}",
  "返回值": "Return values",
  "这条 Benchmark 记录": "this benchmark record",
  "这条任务记录": "this task record",
  "这条编译记录": "this compilation record",
  "进化": "Evolve",
  "进化全部成功恢复": "Evolve all successful recoveries",
  "连接失败": "Connection failed",
  "连接断开": "Disconnected",
  "选择筛选结果": "Select filtered tasks",
  "选择范围后填写 ID": "Choose a scope, then enter an ID",
  "通过": "Passed",
  "通过 / 有效评估": "Passed / valid evaluations",
  "部分历史记录删除失败，相关记录已保留：{0}": "Some records could not be deleted and were retained: {0}",
  "部分未读取日志已超出缓存范围": "Some unread logs are no longer in the cache",
  "重试进化": "Retry evolution",
  "重试内化": "Retry internalization",
  "随机种子": "Random seed",
  "验证不可用": "Verification unavailable",
  "验证未通过": "Verification failed",
  "验证通过": "Verified",
  "默认不自动内化或进化。仅通过 AndroidWorld 评估且执行成功的轨迹可用于更新；所有更新均在本轮测试结束后进行。任务初始化和清理会修改模拟器数据。": "Automatic internalization and evolution are off by default. Only successful trajectories that pass AndroidWorld evaluation are eligible for updates, which run after the benchmark finishes. Task initialization and cleanup modify emulator data."
});
  const storageKey = "execdroid.interfaceLanguage";
  let language = "zh-CN";
  try {
    if (localStorage.getItem(storageKey) === "en") language = "en";
  } catch (_) { /* Storage may be disabled; in-memory switching still works. */ }

  // Keep a message descriptor instead of a translated string in the DOM
  // binding, so existing results, rows, dialogs and log statuses can switch
  // languages without rerendering or resetting any application state.
  const kind = Symbol("localized message");
  const message = (key, ...args) => ({[kind]: "message", key, args});
  const join = (values, separator) => ({[kind]: "join", values, separator});
  const date = (seconds, timeOnly = false) => ({[kind]: "date", seconds, timeOnly});
  function format(value) {
    if (value?.[kind] === "message") {
      const template = language === "en" && Object.hasOwn(EN, value.key) ? EN[value.key] : value.key;
      return template.replace(/\{(\d+)\}/g, (_, index) => format(value.args[Number(index)]));
    }
    if (value?.[kind] === "join") return value.values.map(format).join(value.separator);
    if (value?.[kind] === "date") {
      const time = new Date(value.seconds * 1000);
      const locale = language === "en" ? "en-GB" : "zh-CN";
      return value.timeOnly ? time.toLocaleTimeString(locale, {hour12: false})
        : time.toLocaleString(locale, {hour12: false});
    }
    return value == null ? "" : String(value);
  }

  const bindings = new WeakMap();
  function bind(element, name, value) {
    const staticAttribute = name === "text" ? "data-i18n" : "data-i18n-" + name;
    element.removeAttribute(staticAttribute);
    let bound = bindings.get(element);
    if (value?.[kind]) {
      if (!bound) {
        bound = new Map();
        bindings.set(element, bound);
        element.setAttribute("data-i18n-bound", "");
      }
      bound.set(name, value);
    } else if (bound) {
      bound.delete(name);
      if (!bound.size) {
        bindings.delete(element);
        element.removeAttribute("data-i18n-bound");
      }
    }
    write(element, name, value);
  }
  function write(element, name, value) {
    const content = format(value);
    if (name === "text") element.textContent = content;
    else element.setAttribute(name, content);
  }
  const staticNames = ["text", "placeholder", "aria-label", "title"];
  function applyLanguage() {
    document.documentElement.lang = language;
    const selector = document.getElementById("interfaceLanguage");
    if (selector) selector.value = language;
    for (const element of document.querySelectorAll(
      "[data-i18n], [data-i18n-placeholder], [data-i18n-aria-label], [data-i18n-title], [data-i18n-bound]"
    )) {
      for (const name of staticNames) {
        const attribute = name === "text" ? "data-i18n" : "data-i18n-" + name;
        if (element.hasAttribute(attribute)) write(element, name, message(element.getAttribute(attribute)));
      }
      for (const [name, value] of bindings.get(element) || []) write(element, name, value);
    }
  }

  function setLanguage(value) {
    language = value === "en" ? "en" : "zh-CN";
    try { localStorage.setItem(storageKey, language); }
    catch (_) { /* The current page remains usable without persistence. */ }
    applyLanguage();
  }

  applyLanguage();
  document.getElementById("interfaceLanguage")?.addEventListener("change", event => {
    setLanguage(event.target.value);
  });
  return {message, join, date, format, text: (element, value) => bind(element, "text", value),
    attr: (element, name, value) => bind(element, name, value)};
})();
const msg = i18n.message;
