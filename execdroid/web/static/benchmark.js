// AndroidWorld is optional. No simulated evaluations are shown in Demo.
(() => {
  "use strict";
  const fields = {
    queued: "等待执行", running: "执行中", cancelling: "正在停止", completed: "已完成",
    failed: "运行异常", cancelled: "已停止", interrupted: "服务重启中断", passed: "通过", unavailable: "评估不可用", error: "异常"
  };
  const phases = {
    queued: "等待执行", waiting_for_compiler: "等待已有编译任务完成",
    setup: "准备 AndroidWorld 环境", initialize: "初始化任务", execute: "执行任务",
    evaluate: "评估目标状态", teardown: "清理任务", cleanup: "关闭评估环境", finished: "结束"
  };
  const caseLabels = {...fields, failed: "未通过"};
  const modeLabels = {aep_only: "仅 AEP", aep_with_explorer: "AEP + GUI Agent", gui_agent_only: "仅 GUI Agent"};
  const compilationLabels = {queued: "等待编译", running: "编译中", succeeded: "已编译",
    failed: "编译失败", skipped: "已跳过", cancelled: "编译取消", interrupted: "服务重启中断"};
  let compilePosting = false, compileButtons = [];
  const benchmarkActive = new Set(["queued", "running", "cancelling"]);
  let catalog = null, latestState = null, online = false, loading = false, posting = false;
  let selected = new Set(), runId = null, run = null, requestVersion = 0;
  let previousSignature = "", historyKey = "", polling = false;

  function visibleTasks() {
    const family = catalog?.families[$("benchmarkFamily").value] || [];
    const query = $("benchmarkSearch").value.trim().toLowerCase();
    return family.filter(task => (!$("benchmarkSupported").checked || task.supported)
      && task.name.toLowerCase().includes(query));
  }

  function updateButtons() {
    const busy = !!latestState?.active_task_id || !!latestState?.benchmark?.active_run_id;
    const repeats = Number($("benchmarkRepetitions").value);
    const seed = Number($("benchmarkSeed").value);
    const count = selected.size * repeats;
    const valid = Number.isInteger(repeats) && repeats >= 1 && repeats <= 5
      && Number.isInteger(seed) && seed >= 0 && seed <= 4294967295;
    const hidden = selected.size - visibleTasks().filter(task => selected.has(task.name)).length;
    setText("benchmarkSelected", "已选 " + selected.size + " 项 · " + (valid ? count : "—") + " 次测试"
      + (hidden > 0 ? " · " + hidden + " 项不在当前筛选" : ""));
    const mode = $("benchmarkMode");
    for (const option of mode.options) {
      option.disabled = option.value !== "aep_only" && !latestState?.explorer_enabled;
    }
    const requiresExplorer = mode.value !== "aep_only";
    $("benchmarkStart").disabled = !online || !catalog?.available || busy || posting
      || !valid || !selected.size || count > catalog?.max_cases || !$("benchmarkConfirm").checked
      || (requiresExplorer && !latestState?.explorer_enabled);
    $("benchmarkStart").textContent = posting ? "正在提交…" : busy ? "设备使用中" : "开始测试";
    mode.disabled = posting || busy;
    const canQueue = online && !busy && !compilePosting && !!latestState?.auto_compile && !!run?.finished_at;
    const compileAll = $("benchmarkCompileAll");
    compileAll.hidden = !run?.finished_at || !run?.compilable_cases;
    compileAll.disabled = !canQueue || !run?.compilable_cases;
    for (const button of compileButtons) button.disabled = !canQueue;
    $("benchmarkCancel").hidden = !run || latestState?.benchmark?.active_run_id !== run.run_id;
    $("benchmarkCancel").disabled = !online || run?.status === "cancelling" || !benchmarkActive.has(run?.status);
  }

  function renderTasks() {
    const root = $("benchmarkTasks");
    root.replaceChildren();
    const tasks = visibleTasks();
    if (!tasks.length) root.append(node("p", "empty", "没有匹配的任务"));
    for (const task of tasks) {
      const label = node("label");
      const checkbox = node("input");
      checkbox.type = "checkbox";
      checkbox.checked = selected.has(task.name);
      checkbox.addEventListener("change", () => {
        if (checkbox.checked) selected.add(task.name); else selected.delete(task.name);
        updateButtons();
      });
      label.append(checkbox, node("span", "", task.name));
      root.append(label);
    }
    updateButtons();
  }

  window.loadBenchmarkCatalog = async () => {
    if (!online || loading || catalog?.available) return;
    loading = true;
    try {
      catalog = await api("/api/benchmark/catalog");
      $("benchmarkForm").hidden = !catalog.available;
      $("benchmarkNotice").hidden = catalog.available;
      if (!catalog.available) {
        setText("benchmarkNotice", (catalog.reason || "AndroidWorld 未启用")
          + " 安装可选依赖 .[web,androidworld] 后使用 --androidworld，在真实测试模拟器上运行。");
        return;
      }
      const select = $("benchmarkFamily");
      select.replaceChildren();
      for (const [family, items] of Object.entries(catalog.families)) {
        const option = node("option", "", family + " (" + items.length + ")");
        option.value = family;
        select.append(option);
      }
      if (catalog.families.android_world) select.value = "android_world";
      selected.clear();
      renderTasks();
    } catch (error) {
      setText("benchmarkNotice", error.message);
      $("benchmarkNotice").hidden = false;
    } finally {
      loading = false;
      updateButtons();
    }
  };

  $("benchmarkFamily").addEventListener("change", () => { selected.clear(); renderTasks(); });
  $("benchmarkSupported").addEventListener("change", renderTasks);
  $("benchmarkSearch").addEventListener("input", renderTasks);
  $("benchmarkSelectAll").addEventListener("click", () => {
    for (const task of visibleTasks()) selected.add(task.name);
    renderTasks();
  });
  $("benchmarkClear").addEventListener("click", () => { selected.clear(); renderTasks(); });
  for (const id of ["benchmarkRepetitions", "benchmarkSeed", "benchmarkConfirm", "benchmarkMode"]) {
    $(id).addEventListener("input", updateButtons);
    $(id).addEventListener("change", updateButtons);
  }

  $("benchmarkForm").addEventListener("submit", async event => {
    event.preventDefault();
    if ($("benchmarkStart").disabled) return;
    posting = true; updateButtons(); showAlert("");
    try {
      const response = await api("/api/benchmark/runs", "POST", {
        family: $("benchmarkFamily").value,
        tasks: [...selected],
        repetitions: Number($("benchmarkRepetitions").value),
        seed: Number($("benchmarkSeed").value),
        enable_exploration: $("benchmarkMode").value !== "aep_only",
        gui_agent_only: $("benchmarkMode").value === "gui_agent_only",
        confirm_reset: $("benchmarkConfirm").checked
      });
      latestState.benchmark.active_run_id = response.run_id;
      updateControls();
      await selectRun(response.run_id);
    } catch (error) { showAlert(error.message); }
    finally { posting = false; updateButtons(); }
  });

  $("benchmarkLogs").addEventListener("click", () => {
    if (runId) window.openLogView?.("run", runId);
  });

  $("benchmarkCancel").addEventListener("click", async () => {
    if (!runId) return;
    try {
      $("benchmarkCancel").disabled = true;
      await api("/api/benchmark/runs/" + encodeURIComponent(runId) + "/cancel", "POST", {});
      await fetchRun(runId);
    } catch (error) { showAlert(error.message); updateButtons(); }
  });

  function runRemovable(item) {
    return item.run_id !== latestState?.benchmark?.active_run_id
      && item.finished_at != null && !benchmarkActive.has(item.status) && !item.pending_compilations;
  }

  function clearSelectedRun() {
    requestVersion++;
    runId = null;
    run = null;
    previousSignature = "";
    compileButtons = [];
    $("benchmarkRunCard").hidden = true;
  }

  function deleteRun(id = null) {
    const subject = id ? "这条 Benchmark 记录" : "所有已结束的 Benchmark 记录";
    return deleteRecords("/api/benchmark/runs" + (id ? "/" + encodeURIComponent(id) : ""),
      "确定删除" + subject + "？如需保留已保存的 JSON 报告，请取消对应选项。",
      deleted => {
        if (latestState?.benchmark) {
          latestState.benchmark.runs = latestState.benchmark.runs.filter(item => !deleted.has(item.run_id));
        }
        if (deleted.has(runId)) clearSelectedRun();
      }, {allowReport: true});
  }
  $("clearBenchmarkRuns").addEventListener("click", () => deleteRun());

  async function selectRun(id) {
    runId = id; run = null; previousSignature = "";
    await fetchRun(id);
  }

  async function fetchRun(id) {
    const version = ++requestVersion;
    let data;
    try {
      data = await api("/api/benchmark/runs/" + encodeURIComponent(id));
    } catch (error) {
      if (id !== runId || version !== requestVersion) return;
      if (error.status === 404) {
        if (latestState?.benchmark) {
          latestState.benchmark.runs = latestState.benchmark.runs.filter(item => item.run_id !== id);
        }
        clearSelectedRun();
        if (latestState?.benchmark) renderHistory(latestState.benchmark.runs);
        updateButtons();
        return;
      }
      throw error;
    }
    if (id !== runId || version !== requestVersion) return;
    run = data;
    const signature = JSON.stringify(run);
    if (signature !== previousSignature) {
      previousSignature = signature;
      renderRun();
    }
    updateButtons();
  }

  async function compileRun(id, taskId = null) {
    if (compilePosting) return;
    const label = taskId ? "该任务的成功轨迹" : "本轮全部符合条件的成功轨迹";
    if (!window.confirm("确认编译" + label + "？将调用编译模型并向 AEP 库添加新程序，不覆盖已有 AEP。")) return;
    compilePosting = true; updateButtons(); showAlert("");
    try {
      await api("/api/benchmark/runs/" + encodeURIComponent(id) + "/compile", "POST",
        taskId ? {task_id: taskId} : {});
      if (runId === id) await fetchRun(id);
    } catch (error) { showAlert(error.message); }
    finally { compilePosting = false; updateButtons(); }
  }

  $("benchmarkCompileAll").addEventListener("click", () => {
    if (runId && !$("benchmarkCompileAll").disabled) compileRun(runId);
  });

  function renderRun() {
    $("benchmarkRunCard").hidden = false;
    setText("benchmarkStatus", fields[run.status] || run.status);
    $("benchmarkStatus").className = "badge " + (run.status === "completed" ? "good" : run.status === "failed" ? "bad" : benchmarkActive.has(run.status) ? "work" : "");
    setText("benchmarkProgress", run.finished + " / " + run.planned + " 已结束 · " + (phases[run.phase] || run.phase)
      + " · " + (modeLabels[run.execution_mode] || "仅 AEP") + " · seed " + run.seed);
    $("benchmarkProgressBar").max = Math.max(1, run.planned);
    $("benchmarkProgressBar").value = run.finished;
    setText("benchmarkCurrent", run.current
      ? run.current.task_name + " · " + run.current.event + " · " + run.current.goal : "");
    setText("benchmarkPassed", run.passed + "/" + run.evaluated);
    setText("benchmarkRate", run.success_rate == null ? "—" : (run.success_rate * 100).toFixed(1) + "%");
    setText("benchmarkErrors", run.errors + run.unavailable);
    setText("benchmarkError", [run.error, run.report_error,
      run.finished_at ? "未通过 " + run.failed + " · 未执行 " + run.not_run + " · 已取消 " + run.cancelled : ""].filter(Boolean).join(" · "));
    $("benchmarkReport").hidden = !run.finished_at;
    $("benchmarkReport").href = "/api/benchmark/runs/" + encodeURIComponent(run.run_id) + "/report";
    const root = $("benchmarkCases");
    root.replaceChildren();
    compileButtons = [];
    for (const item of run.cases || []) {
      const row = node("div", "item benchmark-case");
      const info = node("div", "item-info");
      const details = node("details");
      const seconds = typeof item.runtime_seconds === "number" ? item.runtime_seconds.toFixed(1) + " s" : "—";
      const score = item.evaluation?.details?.evaluation_score;
      const stats = [(routeLabels[item.route] || "—"), seconds];
      if (typeof score === "number") stats.push("score " + score);
      if (item.aep_result) {
        stats.push("AEP " + (item.aep_result.success ? "成功" : "失败"));
        stats.push("成功动作 " + item.aep_result.successful_actions_count);
      }
      const tokens = item.retrieval_token_usage?.total_tokens;
      if (typeof tokens === "number") stats.push("检索 " + tokens + " tokens");
      info.append(node("strong", "", item.task_name + " #" + (item.combination_id + 1)),
        node("small", "", stats.join(" · ")));
      if (item.compilation) info.append(node("small", "", compilationLabels[item.compilation.status] || item.compilation.status));
      if (item.compilation_error) info.append(node("small", "", "编译：" + item.compilation_error));
      if (item.runtime_error) info.append(node("small", "", "运行：" + item.runtime_error));
      if (item.error && item.error !== item.runtime_error) info.append(node("small", "", item.error));
      details.append(node("summary", "muted", "任务与评估详情"),
        node("pre", "", JSON.stringify(item, null, 2)));
      info.append(details);
      row.append(info, badge(caseLabels[item.status] || item.status,
        item.status === "passed" ? "good" : item.status === "cancelled" ? "" : "bad"));
      if (item.compilation_eligible && run.finished_at) {
        const compile = node("button", "secondary", item.compilation ? "重新编译" : "编译");
        const id = run.run_id;
        compile.addEventListener("click", () => {
          if (!compile.disabled) compileRun(id, item.task_id);
        });
        compileButtons.push(compile);
        row.append(compile);
      }
      if (item.task_id) {
        const logs = node("button", "secondary log-shortcut", "日志");
        logs.addEventListener("click", () => window.openLogView?.("task", item.task_id));
        row.append(logs);
      }
      root.append(row);
    }
  }

  function renderHistory(runs) {
    $("clearBenchmarkRuns").disabled = !online || deletingRecords || !runs.some(runRemovable);
    const signature = JSON.stringify([runs, latestState?.benchmark?.active_run_id, online, deletingRecords]);
    if (signature === historyKey) return;
    historyKey = signature;
    const root = $("benchmarkHistory");
    root.replaceChildren();
    if (!runs.length) root.append(node("p", "empty", "暂无测试记录"));
    for (const item of runs) {
      const row = node("div", "item record-item"), info = node("div", "item-info");
      info.append(node("strong", "", item.family + " · " + item.planned + " 次测试"),
        node("small", "", timestamp(item.created_at) + " · " + item.passed + "/" + item.evaluated + " 通过"));
      const button = node("button", "secondary", "查看");
      button.addEventListener("click", () => selectRun(item.run_id).catch(error => showAlert(error.message)));
      const actions = node("div", "record-actions");
      actions.append(button, deleteRecordButton("删除此 Benchmark 记录", runRemovable(item),
        () => deleteRun(item.run_id)));
      row.append(info, badge(fields[item.status] || item.status), actions);
      root.append(row);
    }
  }

  window.updateBenchmark = (state, connected, page) => {
    latestState = state;
    online = connected;
    if (!state?.benchmark) { updateButtons(); return; }
    if (page !== "benchmark") { updateButtons(); return; }
    if (!connected) { renderHistory(state.benchmark.runs); updateButtons(); return; }
    if (!catalog || catalog.available !== state.benchmark.available) {
      catalog = null;
      window.loadBenchmarkCatalog();
    }
    renderHistory(state.benchmark.runs);
    if (!runId || !state.benchmark.runs.some(r => r.run_id === runId)) {
      clearSelectedRun();
      runId = state.benchmark.active_run_id || state.benchmark.runs[0]?.run_id || null;
    }
    if (runId && !polling) {
      polling = true;
      fetchRun(runId).catch(error => showAlert(error.message)).finally(() => { polling = false; });
    } else if (!runId) {
      run = null;
      $("benchmarkRunCard").hidden = true;
    }
    updateButtons();
  };
})();
