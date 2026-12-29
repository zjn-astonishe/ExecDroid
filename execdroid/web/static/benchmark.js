// AndroidWorld is optional. No simulated evaluations are shown in Demo.
(() => {
  "use strict";
  const fields = {
    queued: msg("等待执行"), running: msg("执行中"), cancelling: msg("正在停止"), completed: msg("已完成"),
    failed: msg("运行异常"), cancelled: msg("已停止"), interrupted: msg("服务重启中断"), passed: msg("通过"), unavailable: msg("评估不可用"), error: msg("异常")
  };
  const phases = {
    queued: msg("等待执行"), waiting_for_compiler: msg("等待已有编译任务完成"),
    setup: msg("准备 AndroidWorld 环境"), initialize: msg("初始化任务"), execute: msg("执行任务"),
    evaluate: msg("评估目标状态"), teardown: msg("清理任务"), cleanup: msg("关闭评估环境"), finished: msg("结束")
  };
  const caseLabels = {...fields, failed: msg("未通过")};
  const modeLabels = {aep_only: msg("仅 AEP"), aep_with_explorer: "AEP + GUI Agent", gui_agent_only: msg("仅 GUI Agent")};
  const compilationLabels = {queued: msg("等待编译"), running: msg("编译中"), succeeded: msg("已编译"),
    failed: msg("编译失败"), skipped: msg("已跳过"), cancelled: msg("编译取消"), interrupted: msg("服务重启中断")};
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
    setText("benchmarkSelected", i18n.join([msg("已选 {0} 项 · {1} 次测试", selected.size, valid ? count : "—"),
      ...(hidden > 0 ? [msg("{0} 项不在当前筛选", hidden)] : [])], " · "));
    const mode = $("benchmarkMode");
    for (const option of mode.options) {
      option.disabled = option.value !== "aep_only" && !latestState?.explorer_enabled;
    }
    const requiresExplorer = mode.value !== "aep_only";
    $("benchmarkStart").disabled = !online || !catalog?.available || busy || posting
      || !valid || !selected.size || count > catalog?.max_cases || !$("benchmarkConfirm").checked
      || (requiresExplorer && !latestState?.explorer_enabled);
    setText("benchmarkStart", posting ? msg("正在提交…") : busy ? msg("设备使用中") : msg("开始测试"));
    mode.disabled = posting || busy;
    const canAuto = !!latestState?.auto_compile && !!latestState?.explorer_enabled;
    const autoInternalize = $("benchmarkAutoInternalize"), autoEvolve = $("benchmarkAutoEvolve");
    const supportsInternalize = canAuto && requiresExplorer;
    const supportsEvolve = canAuto && mode.value === "aep_with_explorer";
    if (!supportsInternalize) autoInternalize.checked = false;
    if (!supportsEvolve) autoEvolve.checked = false;
    autoInternalize.disabled = posting || busy || !supportsInternalize;
    autoEvolve.disabled = posting || busy || !supportsEvolve;
    const canQueue = online && !busy && !compilePosting && !!latestState?.auto_compile && !!run?.finished_at;
    const compileAll = $("benchmarkCompileAll");
    compileAll.hidden = !run?.finished_at || !run?.internalizable_cases;
    compileAll.disabled = !canQueue || !run?.internalizable_cases;
    const evolveAll = $("benchmarkEvolveAll");
    evolveAll.hidden = !run?.finished_at || !run?.evolvable_cases;
    evolveAll.disabled = !canQueue || !run?.evolvable_cases;
    for (const button of compileButtons) button.disabled = !canQueue;
    $("benchmarkCancel").hidden = !run || latestState?.benchmark?.active_run_id !== run.run_id;
    $("benchmarkCancel").disabled = !online || run?.status === "cancelling" || !benchmarkActive.has(run?.status);
  }

  function renderTasks() {
    const root = $("benchmarkTasks");
    root.replaceChildren();
    const tasks = visibleTasks();
    if (!tasks.length) root.append(node("p", "empty", msg("没有匹配的任务")));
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
        setText("benchmarkNotice", msg("{0} 安装可选依赖 .[web,androidworld] 后使用 --androidworld，在真实测试模拟器上运行。", catalog.reason || msg("AndroidWorld 未启用")));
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
      setText("benchmarkNotice", errorMessage(error));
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
        auto_internalize: $("benchmarkAutoInternalize").checked,
        auto_evolve: $("benchmarkAutoEvolve").checked,
        confirm_reset: $("benchmarkConfirm").checked
      });
      latestState.benchmark.active_run_id = response.run_id;
      updateControls();
      await selectRun(response.run_id);
    } catch (error) { showAlert(errorMessage(error)); }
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
    } catch (error) { showAlert(errorMessage(error)); updateButtons(); }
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
    const subject = id ? msg("这条 Benchmark 记录") : msg("所有已结束的 Benchmark 记录");
    return deleteRecords("/api/benchmark/runs" + (id ? "/" + encodeURIComponent(id) : ""),
      msg("确定删除{0}？如需保留已保存的 JSON 报告，请取消对应选项。", subject),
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

  async function compileRun(id, kind, taskId = null) {
    if (compilePosting) return;
    const label = taskId ? msg("该任务") : msg("本轮全部符合条件的任务");
    const prompt = kind === "correct"
      ? msg("确认进化{0}对应的 AEP？将根据成功恢复轨迹修正原程序，仅在原版本仍有效时发布更新。", label)
      : msg("确认内化{0}的完整探索轨迹？将向 AEP 库添加新程序，不覆盖已有 AEP。", label);
    if (!window.confirm(i18n.format(prompt))) return;
    compilePosting = true; updateButtons(); showAlert("");
    try {
      await api("/api/benchmark/runs/" + encodeURIComponent(id) + "/compile", "POST",
        taskId ? {kind, task_id: taskId} : {kind});
      if (runId === id) await fetchRun(id);
    } catch (error) { showAlert(errorMessage(error)); }
    finally { compilePosting = false; updateButtons(); }
  }

  $("benchmarkCompileAll").addEventListener("click", () => {
    if (runId && !$("benchmarkCompileAll").disabled) compileRun(runId, "generate");
  });
  $("benchmarkEvolveAll").addEventListener("click", () => {
    if (runId && !$("benchmarkEvolveAll").disabled) compileRun(runId, "correct");
  });

  function renderRun() {
    $("benchmarkRunCard").hidden = false;
    setText("benchmarkStatus", fields[run.status] || run.status);
    $("benchmarkStatus").className = "badge " + (run.status === "completed" ? "good" : run.status === "failed" ? "bad" : benchmarkActive.has(run.status) ? "work" : "");
    setText("benchmarkProgress", msg("{0} / {1} 已结束 · {2} · {3} · seed {4}", run.finished, run.planned, phases[run.phase] || run.phase, modeLabels[run.execution_mode] || msg("仅 AEP"), run.seed));
    $("benchmarkProgressBar").max = Math.max(1, run.planned);
    $("benchmarkProgressBar").value = run.finished;
    setText("benchmarkCurrent", run.current
      ? run.current.task_name + " · " + run.current.event + " · " + run.current.goal : "");
    setText("benchmarkPassed", run.passed + "/" + run.evaluated);
    setText("benchmarkRate", run.success_rate == null ? "—" : (run.success_rate * 100).toFixed(1) + "%");
    setText("benchmarkErrors", run.errors + run.unavailable);
    setText("benchmarkError", i18n.join([run.error, run.report_error,
      run.finished_at ? msg("未通过 {0} · 未执行 {1} · 已取消 {2}", run.failed, run.not_run, run.cancelled) : ""].filter(Boolean), " · "));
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
        stats.push(item.aep_result.success ? msg("AEP 成功") : msg("AEP 失败"));
        stats.push(msg("成功动作 {0}", item.aep_result.successful_actions_count));
      }
      const tokens = item.retrieval_token_usage?.total_tokens;
      if (typeof tokens === "number") stats.push(msg("检索 {0} tokens", tokens));
      info.append(node("strong", "", item.task_name + " #" + (item.combination_id + 1)),
        node("small", "", i18n.join(stats, " · ")));
      const evolution = item.compilation_kind === "correct";
      const operation = evolution ? msg("进化") : msg("内化");
      if (item.compilation) info.append(node("small", "", msg("{0}：{1}", operation, compilationLabels[item.compilation.status] || item.compilation.status)));
      if (item.compilation_error) info.append(node("small", "", msg("{0}：{1}", operation, item.compilation_error)));
      if (item.runtime_error) info.append(node("small", "", msg("运行：{0}", item.runtime_error)));
      if (item.error && item.error !== item.runtime_error) info.append(node("small", "", item.error));
      details.append(node("summary", "muted", msg("任务与评估详情")),
        node("pre", "", JSON.stringify(item, null, 2)));
      info.append(details);
      row.append(info, badge(caseLabels[item.status] || item.status,
        item.status === "passed" ? "good" : item.status === "cancelled" ? "" : "bad"));
      if (item.compilation_eligible && run.finished_at) {
        const compile = node("button", "secondary", item.compilation ? (evolution ? msg("重试进化") : msg("重试内化")) : operation);
        const id = run.run_id;
        compile.addEventListener("click", () => {
          if (!compile.disabled) compileRun(id, item.compilation_kind, item.task_id);
        });
        compileButtons.push(compile);
        row.append(compile);
      }
      if (item.task_id) {
        const logs = node("button", "secondary log-shortcut", msg("日志"));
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
    if (!runs.length) root.append(node("p", "empty", msg("暂无测试记录")));
    for (const item of runs) {
      const row = node("div", "item record-item"), info = node("div", "item-info");
      info.append(node("strong", "", msg("{0} · {1} 次测试", item.family, item.planned)),
        node("small", "", msg("{0} · {1}/{2} 通过", timestamp(item.created_at), item.passed, item.evaluated)));
      const button = node("button", "secondary", msg("查看"));
      button.addEventListener("click", () => selectRun(item.run_id).catch(error => showAlert(errorMessage(error))));
      const actions = node("div", "record-actions");
      actions.append(button, deleteRecordButton(msg("删除此 Benchmark 记录"), runRemovable(item),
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
      fetchRun(runId).catch(error => showAlert(errorMessage(error))).finally(() => { polling = false; });
    } else if (!runId) {
      run = null;
      $("benchmarkRunCard").hidden = true;
    }
    updateButtons();
  };
})();
