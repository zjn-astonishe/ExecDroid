"use strict";
const $ = id => document.getElementById(id);
const pages = {home: msg("任务"), history: msg("历史"), library: msg("AEP 库"), benchmark: "Benchmark", logs: msg("运行日志"), device: msg("设备与设置")};
const taskLabels = {queued: msg("等待执行"), running: msg("执行中"), cancelling: msg("正在取消"), succeeded: msg("任务成功"), failed: msg("任务失败"), cancelled: msg("已取消"), interrupted: msg("服务重启中断")};
const jobLabels = {queued: msg("排队中"), running: msg("编译中"), succeeded: msg("已发布"), failed: msg("编译失败"), skipped: msg("已跳过"), cancelled: msg("已取消"), interrupted: msg("服务重启中断")};
const routeLabels = {aep: msg("AEP 复用"), exploration: msg("探索新任务"), recovery: msg("失败恢复"), none: msg("未进入执行")};
const active = new Set(["queued", "running", "cancelling"]);
const working = new Set(["queued", "running", "cancelling"]);
let page = "home", state = null, selectedTask = null, detail = null, library = null;
let connected = false, submitting = false, cancelling = false, libraryLoading = false;
let lastLibraryLoad = 0, latestPublication = "", lastEventKey = "", detailRequest = 0;
let historySignature = null, jobSignature = null, selectedAep = null;
let deletingRecords = false, recordRevision = 0;

function node(tag, className, value) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (value !== undefined && value !== null) i18n.text(element, value);
  return element;
}
function setText(id, value) { i18n.text($(id), value); }
function errorMessage(error) { return error.displayMessage ?? error.message; }
function uiError(message) {
  const error = new Error(i18n.format(message));
  error.displayMessage = message;
  return error;
}
function tone(status) {
  return status === "succeeded" ? "good" : ["failed", "interrupted"].includes(status) ? "bad" : working.has(status) ? "work" : "";
}
function badge(label, type = "") { return node("span", "badge " + type, label); }
function timestamp(value) {
  return value == null ? "—" : i18n.date(value);
}
function showAlert(message) {
  setText("alert", message); $("alert").hidden = !message;
}
async function api(path, method = "GET", data) {
  const options = {method, cache: "no-store"};
  if (method !== "GET") {
    options.headers = {"Content-Type": "application/json"};
    options.body = JSON.stringify(data ?? {});
  }
  const response = await fetch(path, options);
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}));
    const message = typeof payload.detail === "string" ? payload.detail : msg("请求失败 ({0})", response.status);
    const error = uiError(message);
    error.status = response.status;
    throw error;
  }
  return response.json();
}
function navigate(name) {
  page = name;
  document.querySelectorAll(".page").forEach(section => section.hidden = section.id !== name);
  document.querySelectorAll("[data-page]").forEach(button => {
    const chosen = button.dataset.page === name;
    button.classList.toggle("selected", chosen);
    if (chosen) button.setAttribute("aria-current", "page");
    else button.removeAttribute("aria-current");
  });
  setText("pageTitle", pages[name]);
  window.scrollTo(0, 0);
  if (name === "library") refreshLibrary();
  if (name === "benchmark") window.loadBenchmarkCatalog?.();
  if (name === "logs") window.onLogPageOpened?.();
}
document.querySelectorAll("[data-page]").forEach(button => button.addEventListener("click", () => navigate(button.dataset.page)));
document.querySelectorAll("[data-query]").forEach(button => button.addEventListener("click", () => {
  $("query").value = i18n.format(msg(button.dataset.query));
  $("query").focus();
}));

function updateControls() {
  const benchmarkBusy = !!state?.benchmark?.active_run_id;
  const busy = !!state?.active_task_id || benchmarkBusy;
  $("run").disabled = !connected || busy || submitting;
  setText("run", submitting ? msg("正在提交…") : benchmarkBusy ? msg("Benchmark 执行中") : busy ? msg("任务执行中") : msg("执行任务 ↗"));
  $("allowExplore").disabled = !state?.explorer_enabled || submitting;
  const canCancel = connected && selectedTask && selectedTask === state?.active_task_id && detail && active.has(detail.status);
  $("cancel").hidden = !canCancel;
  $("cancel").disabled = cancelling || detail?.status === "cancelling";
  setText("cancel", $("cancel").disabled ? msg("正在取消…") : msg("取消任务"));
}

function modeLabel() {
  if (!state) return msg("未连接");
  return (state.mode === "demo" ? msg("Demo · 模拟数据") : msg("本地运行"));
}
function renderEnvironment() {
  $("connection").className = "badge " + (connected ? state.mode === "demo" ? "demo" : "good" : "bad");
  setText("connection", connected ? msg("{0} · Runtime 已连接", modeLabel()) : msg("Runtime 未连接"));
  $("sideIndicator").classList.toggle("online", connected);
  setText("sideDevice", state?.device_serial ?? msg("等待后端"));
  setText("sideMode", connected ? modeLabel() : msg("连接断开"));
  setText("deviceSerial", state?.device_serial ?? "—");
  setText("mode", modeLabel());
  setText("runtimeStatus", connected ? msg("服务可访问") : msg("不可访问"));
  setText("explorerStatus", state ? state.explorer_enabled ? msg("已配置") : msg("未配置（仅 AEP）") : "—");
  setText("reflectorStatus", state ? state.reflector_enabled ? state.mode === "demo" ? msg("模拟验证") : msg("已配置") : msg("未配置") : "—");
  setText("compilerStatus", state ? state.auto_compile ? msg("已启用") : msg("已关闭") : "—");
  setText("modeNotice", state?.mode === "demo"
    ? msg("Demo 模式：所有设备操作、验证与 AEP 内容均为模拟；实际执行 Runtime 和编译队列，不调用模型、不修改真实 AEP 库。")
    : msg("本地单设备模式。任务会实际操作已配置的 Android 设备，请确认任务目标。"));
}

function phasesFor(events) {
  const items = new Map();
  function stage(key, title, status, description) {
    items.set(key, {title, status, description});
  }
  for (const e of events || []) {
    const d = e.data || {};
    switch (e.event) {
      case "retrieval_started": stage("retrieve", msg("检索 AEP"), "running", msg("正在匹配已有程序")); break;
      case "retrieval_completed": stage("retrieve", msg("检索 AEP"), "succeeded", d.matched ? msg("已匹配 {0}", d.aep_name) : msg("没有匹配的 AEP")); break;
      case "retrieval_failed": stage("retrieve", msg("检索 AEP"), "failed", msg("检索失败")); break;
      case "execution_started": stage("execute", msg("执行 AEP"), "running", d.aep_name); break;
      case "execution_completed": stage("execute", msg("执行 AEP"), d.success ? "succeeded" : "failed", d.success ? msg("程序报告执行成功") : msg("程序执行失败")); break;
      case "exploration_started": stage("explore", d.recovery ? msg("恢复任务") : msg("探索任务"), "running", msg("Explorer 正在运行")); break;
      case "exploration_completed": stage("explore", d.recovery ? msg("恢复任务") : msg("探索任务"), d.success ? "succeeded" : "failed", d.success ? msg("Explorer 报告成功") : msg("Explorer 报告失败")); break;
      case "verification_started": stage("verify-" + d.route, msg("目标验证 · {0}", routeLabels[d.route] || d.route), "running", msg("Reflector 正在检查")); break;
      case "verification_completed": stage("verify-" + d.route, msg("目标验证 · {0}", routeLabels[d.route] || d.route), d.success === true ? "succeeded" : "failed", d.success === true ? msg("验证通过") : d.success === false ? msg("验证未通过") : msg("验证不可用")); break;
    }
  }
  return [...items.values()];
}

function renderTask() {
  updateControls();
  const root = $("phases");
  root.replaceChildren();
  $("result").hidden = true;
  if (!detail) {
    setText("taskQuery", msg("提交任务后，在此查看执行路径。"));
    setText("taskState", msg("等待任务"));
    $("taskState").className = "badge";
    $("showEvents").hidden = true;
    $("showTaskLogs").hidden = true;
    $("eventPanel").hidden = true;
    return;
  }
  setText("taskQuery", detail.query);
  setText("taskState", taskLabels[detail.status] || detail.status);
  $("taskState").className = "badge " + tone(detail.status);
  for (const stage of phasesFor(detail.events)) {
    const item = node("div", "phase");
    const icon = node("div", "phase-icon " + stage.status, stage.status === "succeeded" ? "✓" : stage.status === "failed" ? "!" : "…");
    const body = node("div", "phase-body");
    body.append(node("strong", "", stage.title), node("span", "", stage.description));
    item.append(icon, body); root.append(item);
  }
  if (detail.result || detail.error || detail.status === "cancelled" || detail.warning) {
    const result = $("result");
    const value = detail.result;
    result.hidden = false;
    result.className = "result" + (detail.status === "failed" ? " failed" : "");
    result.replaceChildren(node("strong", "", value?.success
      ? value.verified === true ? msg("任务验证成功") : msg("任务报告成功")
      : taskLabels[detail.status] || detail.status));
    if (value) {
      const seconds = typeof value.execution_time === "number" ? value.execution_time.toFixed(1) + " s" : "—";
      result.append(node("p", "", i18n.join([routeLabels[value.route] || value.route, seconds, ...(value.verified == null ? [msg("未独立验证")] : [])], " · ")));
      if (value.message) result.append(node("p", "", value.message));
      if (value.return_values != null) result.append(node("pre", "", JSON.stringify(value.return_values, null, 2)));
      if (Object.keys(value.retrieval_token_usage || {}).length) {
        const tokens = value.retrieval_token_usage.total_tokens;
        result.append(node("p", "", msg("检索 Token：{0}", tokens ?? JSON.stringify(value.retrieval_token_usage))));
      }
    }
    if (detail.error) result.append(node("p", "", detail.error));
    if (detail.warning) result.append(node("p", "", detail.warning));
    if (detail.status === "cancelled") result.append(node("p", "", msg("已执行的设备操作不会自动撤销。")));
  }
  $("showEvents").hidden = !detail.events?.length;
  $("showTaskLogs").hidden = false;
  const eventKey = detail.task_id + ":" + (detail.events?.at(-1)?.sequence || 0);
  if (eventKey !== lastEventKey) {
    lastEventKey = eventKey;
    const log = $("events"); log.replaceChildren();
    for (const event of detail.events || []) {
      const item = node("li");
      item.append(node("time", "", timestamp(event.timestamp)), node("strong", "", event.component + " / " + event.event));
      if (Object.keys(event.data || {}).length) {
        const info = node("details");
        info.append(node("summary", "", msg("事件数据")), node("pre", "", JSON.stringify(event.data, null, 2)));
        item.append(info);
      }
      log.append(item);
    }
  }
}

$("showTaskLogs").addEventListener("click", () => {
  if (detail?.task_id) window.openLogView?.("task", detail.task_id);
});

$("showEvents").addEventListener("click", () => {
  $("eventPanel").hidden = !$("eventPanel").hidden;
  setText("showEvents", $("eventPanel").hidden ? msg("查看运行事件") : msg("收起运行事件"));
});

async function selectTask(id, goHome = false) {
  selectedTask = id;
  detail = null;
  $("eventPanel").hidden = true;
  setText("showEvents", msg("查看运行事件"));
  if (goHome) navigate("home");
  await fetchTask(id);
}
async function fetchTask(id) {
  if (!id) return;
  const sequence = ++detailRequest;
  try {
    const response = await api("/api/tasks/" + encodeURIComponent(id));
    if (selectedTask !== id || sequence !== detailRequest) return;
    if (JSON.stringify(detail) !== JSON.stringify(response)) {
      detail = response;
      renderTask();
    }
  } catch (error) {
    if (selectedTask !== id || sequence !== detailRequest) return;
    if (error.status === 404) { selectedTask = null; detail = null; renderTask(); }
    else throw error;
  }
}

$("taskForm").addEventListener("submit", async event => {
  event.preventDefault();
  const query = $("query").value.trim();
  if (!query || !connected || state?.active_task_id || state?.benchmark?.active_run_id || submitting) return;
  submitting = true; updateControls(); showAlert("");
  try {
    const task = await api("/api/tasks", "POST", {
      query, enable_exploration: !!state.explorer_enabled && $("allowExplore").checked
    });
    state.active_task_id = task.task_id;
    await selectTask(task.task_id, true);
  } catch (error) { showAlert(errorMessage(error)); }
  finally { submitting = false; updateControls(); }
});
$("cancel").addEventListener("click", async () => {
  if (!selectedTask || cancelling) return;
  cancelling = true; updateControls(); showAlert("");
  try {
    await api("/api/tasks/" + encodeURIComponent(selectedTask) + "/cancel", "POST", {});
    await fetchTask(selectedTask);
  } catch (error) { showAlert(errorMessage(error)); }
  finally { cancelling = false; updateControls(); }
});

function taskRemovable(task) {
  return task.task_id !== state?.active_task_id && task.finished_at != null && !active.has(task.status);
}
function jobRemovable(job) {
  return job.finished_at != null && !active.has(job.status);
}

function deleteRecordButton(label, removable, handler) {
  const button = node("button", "secondary record-delete", msg("删除"));
  button.type = "button";
  i18n.attr(button, "aria-label", label);
  button.disabled = !connected || deletingRecords || !removable;
  if (!removable) i18n.attr(button, "title", msg("只能删除已结束的记录"));
  button.addEventListener("click", handler);
  return button;
}

function refreshRecordControls() {
  renderHistory();
  renderJobs();
  window.updateBenchmark?.(state, connected, page);
}

function confirmRecordDeletion(prompt, allowReport) {
  const dialog = $("recordDeleteDialog");
  setText("recordDeleteDescription", prompt);
  $("deleteRecordLogs").checked = true;
  $("deleteRecordReport").checked = true;
  $("deleteRecordReportOption").hidden = !allowReport;
  dialog.returnValue = "";
  return new Promise(resolve => {
    dialog.addEventListener("close", () => {
      resolve(dialog.returnValue === "delete" ? {
        clear_logs: $("deleteRecordLogs").checked,
        ...(allowReport ? {delete_report: $("deleteRecordReport").checked} : {})
      } : null);
    }, {once: true});
    dialog.showModal();
  });
}

async function deleteRecords(path, prompt, applyDeleted, {allowReport = false} = {}) {
  if (!connected || deletingRecords) return;
  deletingRecords = true;
  refreshRecordControls();
  try {
    const options = await confirmRecordDeletion(prompt, allowReport);
    if (!options) return;
    if (!connected) throw uiError(msg("服务已断开，请重新连接后再试"));
    showAlert("");
    const response = await api(path, "DELETE", options);
    // A state poll started before this mutation must not restore old rows.
    recordRevision++;
    applyDeleted(new Set(response.deleted));
    if (options.clear_logs && response.deleted.length) window.onLogsPruned?.();
    const failures = Object.entries(response.failed || {});
    if (failures.length) {
      showAlert(msg("部分历史记录删除失败，相关记录已保留：{0}", failures
        .map(([id, message]) => id.slice(0, 8) + " · " + message).join("; ")));
    }
  } catch (error) {
    showAlert(msg("删除记录失败：{0}", errorMessage(error)));
  } finally {
    deletingRecords = false;
    refreshRecordControls();
  }
}

function deleteTaskRecord(id = null) {
  const subject = id ? msg("这条任务记录") : msg("所有已结束的任务记录");
  return deleteRecords("/api/tasks" + (id ? "/" + encodeURIComponent(id) : ""),
    msg("确定删除{0}？不会撤销手机操作，独立编译记录的日志仍保留。", subject),
    deleted => {
      if (state) state.tasks = state.tasks.filter(task => !deleted.has(task.task_id));
      if (deleted.has(selectedTask)) {
        selectedTask = null;
        detailRequest++;
        detail = null;
        lastEventKey = "";
        $("events").replaceChildren();
        renderTask();
      }
    });
}

function deleteJobRecord(id = null) {
  const subject = id ? msg("这条编译记录") : msg("所有已结束的编译记录");
  return deleteRecords("/api/jobs" + (id ? "/" + encodeURIComponent(id) : ""),
    msg("确定清除{0}？不会取消编译或删除已生成的 AEP。", subject),
    deleted => {
      if (state) state.jobs = state.jobs.filter(job => !deleted.has(job.job_id));
    });
}

$("clearTasks").addEventListener("click", () => deleteTaskRecord());
$("clearJobs").addEventListener("click", () => deleteJobRecord());

function renderHistory() {
  const tasks = state?.tasks || [];
  $("clearTasks").disabled = !connected || deletingRecords || !tasks.some(taskRemovable);
  const signature = JSON.stringify([tasks, state?.active_task_id, connected, deletingRecords]);
  if (signature === historySignature) return;
  historySignature = signature;
  const root = $("historyList"); root.replaceChildren();
  if (!tasks.length) { root.append(node("p", "empty", msg("暂无任务记录"))); return; }
  for (const task of tasks) {
    const item = node("div", "item record-item"); const info = node("div", "item-info");
    info.append(node("strong", "", task.query), node("small", "", i18n.join([timestamp(task.created_at), routeLabels[task.route] || msg("待执行")], " · ")));
    const button = node("button", "secondary", msg("查看"));
    button.addEventListener("click", () => selectTask(task.task_id, true).catch(error => showAlert(errorMessage(error))));
    const logs = node("button", "secondary log-shortcut", msg("日志"));
    logs.addEventListener("click", () => window.openLogView?.("task", task.task_id));
    const actions = node("div", "record-actions");
    actions.append(button, logs, deleteRecordButton(msg("删除此任务记录"), taskRemovable(task),
      () => deleteTaskRecord(task.task_id)));
    item.append(info, badge(taskLabels[task.status] || task.status, tone(task.status)), actions);
    root.append(item);
  }
}

function renderJobs() {
  const jobs = state?.jobs || [];
  $("clearJobs").disabled = !connected || deletingRecords || !jobs.some(jobRemovable);
  const signature = JSON.stringify([state?.auto_compile, jobs, state?.tasks.map(task => task.task_id), connected, deletingRecords]);
  if (signature === jobSignature) return;
  jobSignature = signature;
  const root = $("jobs"); root.replaceChildren();
  const pending = jobs.filter(job => job.status === "queued" || job.status === "running");
  setText("jobCount", msg("{0} 项进行中", pending.length));
  if (!jobs.length) {
    root.append(node("p", "empty", state?.auto_compile ? msg("暂无编译任务") : msg("自动编译未启用")));
    return;
  }
  // Active jobs always remain visible; show recent terminal jobs below them.
  for (const job of [...pending, ...jobs.filter(j => !pending.includes(j)).slice(0, 6)]) {
    const item = node("div", "item record-item");
    const info = node("div", "item-info");
    const task = state.tasks.find(t => t.task_id === job.task_id);
    const name = job.kind === "correct" ? msg("修正 {0}", job.aep_name || "AEP") : msg("生成新 AEP");
    info.append(node("strong", "", name), node("small", "", task?.query || msg("任务 {0}", job.task_id.slice(0, 8))));
    if (job.error) info.append(node("small", "", job.error));
    item.append(node("span", "item-icon", job.kind === "correct" ? "↻" : "+"), info,
      badge(jobLabels[job.status] || job.status, tone(job.status)));
    const logs = node("button", "secondary log-shortcut", msg("日志"));
    logs.addEventListener("click", () => window.openLogView?.("job", job.job_id));
    const actions = node("div", "record-actions");
    actions.append(logs, deleteRecordButton(msg("删除此编译记录"), jobRemovable(job),
      () => deleteJobRecord(job.job_id)));
    item.append(actions);
    root.append(item);
  }
}

async function refreshLibrary() {
  if (!connected || libraryLoading) return;
  libraryLoading = true;
  try {
    const updated = await api("/api/library");
    const changed = JSON.stringify(library) !== JSON.stringify(updated);
    library = updated;
    lastLibraryLoad = Date.now();
    if (changed) renderLibrary();
    if (selectedAep && !library.items.some(item => item.name === selectedAep)) {
      selectedAep = null; skillRequest++; $("skillDetail").hidden = true;
    } else if (selectedAep && !$("skillDetail").hidden) {
      await showAep(selectedAep, false);
    }
  } catch (error) { showAlert(errorMessage(error)); }
  finally { libraryLoading = false; }
}
function renderLibrary() {
  if (!library) return;
  setText("aepCount", library.total);
  setText("successCount", library.successful_attempts);
  setText("failureCount", library.failed_attempts);
  const root = $("skills"); root.replaceChildren();
  const query = $("search").value.toLowerCase().trim();
  const items = library.items.filter(item => [item.name, item.description, ...(item.tags || [])].join(" ").toLowerCase().includes(query));
  if (!items.length) { root.append(node("p", "empty", query ? msg("没有匹配的 AEP") : msg("AEP 库为空"))); return; }
  for (const aep of items) {
    const item = node("div", "item"), info = node("div", "item-info");
    info.append(node("strong", "", aep.name), node("small", "", aep.description),
      node("small", "", (aep.tags || []).slice(0, 5).join(" · ")));
    const button = node("button", "secondary", msg("查看"));
    button.addEventListener("click", () => showAep(aep.name));
    item.append(node("span", "item-icon", "▤"), info, button); root.append(item);
  }
}

let skillRequest = 0;
async function showAep(name, scroll = true) {
  const requested = ++skillRequest;
  try {
    const aep = await api("/api/library/" + encodeURIComponent(name));
    if (requested !== skillRequest) return;
    setText("skillName", aep.name);
    setText("skillSummary", msg("v{0} · 成功 {1} 次 · 失败 {2} 次", aep.version, aep.success_counter, aep.failure_counter));
    const root = $("detailContent"); root.replaceChildren(node("p", "", aep.description));
    for (const [label, value] of [[msg("应用"), aep.app], [msg("参数"), aep.parameters], [msg("返回值"), aep.returns_value], [msg("任务计划"), aep.plan], [msg("状态约束"), aep.condition], [msg("程序路径"), aep.script_path]]) {
      root.append(node("h3", "", label), node("pre", "", typeof value === "string" ? value || msg("无") : JSON.stringify(value, null, 2)));
    }
    selectedAep = name;
    $("skillDetail").hidden = false;
    if (scroll) $("skillDetail").scrollIntoView({block: "nearest", behavior: "smooth"});
  } catch (error) { if (requested === skillRequest) showAlert(errorMessage(error)); }
}
$("refreshLibrary").addEventListener("click", refreshLibrary);
$("search").addEventListener("input", renderLibrary);
$("closeDetail").addEventListener("click", () => { skillRequest++; selectedAep = null; $("skillDetail").hidden = true; });

async function poll() {
  const revision = recordRevision;
  try {
    const next = await api("/api/state");
    if (revision !== recordRevision) return;
    state = next;
    if (!connected) showAlert("");
    connected = true;
    renderEnvironment();
    if (!selectedTask && !submitting) selectedTask = state.active_task_id || state.tasks[0]?.task_id || null;
    if (selectedTask) await fetchTask(selectedTask);
    renderHistory(); renderJobs(); updateControls();
    window.updateBenchmark?.(state, connected, page);
    const publication = state.jobs.filter(job => job.status === "succeeded").map(job => job.job_id).join(",");
    if (publication !== latestPublication) {
      latestPublication = publication;
      if (page === "library") refreshLibrary();
    }
    if (page === "library" && Date.now() - lastLibraryLoad > 4000) refreshLibrary();
  } catch (error) {
    if (revision !== recordRevision) return;
    connected = false; renderEnvironment(); updateControls();
    renderHistory(); renderJobs();
    window.updateBenchmark?.(state, connected, page);
    showAlert(msg("无法获取 Runtime 状态：{0}。正在尝试重新连接。", errorMessage(error)));
  } finally { window.setTimeout(poll, 800); }
}
poll();
