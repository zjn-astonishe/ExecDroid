// Current-session diagnostics. Existing RuntimeEvent and benchmark views remain independent.
(() => {
  "use strict";
  const MAX_VISIBLE = 500;
  const PAGE_SIZE = 250;
  const output = $("logOutput");
  let filters = new URLSearchParams({level: "DEBUG", scope: "all"});
  let cursor = null, streamId = null, cacheRevision = null, generation = 0, inFlight = null;
  let paused = false, gap = false, omitted = 0, evicted = 0, capacity = 0;
  let notice = "", ready = true;

  function setConnection(label, tone = "") {
    setText("logConnection", label);
    $("logConnection").className = "badge " + tone;
  }

  function empty(label) {
    output.replaceChildren(node("p", "log-empty", label));
  }

  function updateStatus() {
    const shown = output.querySelectorAll(".log-entry").length;
    const parts = [msg("当前显示 {0} 条", shown)];
    if (capacity) parts.push(msg("服务端最多缓存 {0} 条", capacity));
    if (omitted) parts.push(msg("另有 {0} 条未展示；导出以当前缓存为准", omitted));
    if (evicted) parts.push(msg("会话中已有 {0} 条被轮转移除", evicted));
    if (gap) parts.push(msg("部分未读取日志已超出缓存范围"));
    if (notice) parts.push(notice);
    setText("logStatus", i18n.join(parts, " · "));
  }

  function updateFields() {
    const id = $("logScopeId");
    id.disabled = $("logScope").value === "all";
    id.required = !id.disabled;
  }

  function applyFilters() {
    updateFields();
    const scope = $("logScope").value;
    const id = $("logScopeId").value.trim();
    const module = $("logModule").value.trim();
    filters = new URLSearchParams({scope, level: $("logLevel").value});
    if (scope !== "all" && id) filters.set("scope_id", id);
    if (module) filters.set("module", module);
    ready = scope === "all" || !!id;
    // Ignore an old in-flight request after changing its filters.
    generation++;
    inFlight = null;
    cursor = streamId = cacheRevision = null;
    gap = false;
    omitted = evicted = capacity = 0;
    notice = "";
    $("logExport").hidden = !ready;
    $("logExport").href = "/api/logs/export?" + filters.toString();
    $("logRefresh").disabled = !ready;
    empty(ready ? msg("正在读取日志…") : msg("填写关联 ID 后筛选日志"));
    updateStatus();
    if (ready) void refresh(true);
    else setConnection(msg("等待筛选"));
  }

  function logRow(item) {
    const entry = node("article", "log-entry");
    const meta = node("div", "log-meta");
    const time = node("time", "log-time", i18n.date(item.timestamp, true));
    i18n.attr(time, "title", timestamp(item.timestamp));
    const severity = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"].includes(item.level) ? item.level : "OTHER";
    meta.append(time, node("span", "log-level log-level-" + severity.toLowerCase(), item.level),
      node("span", "log-module", item.module));
    const context = node("div", "log-context");
    for (const [label, key] of [["task", "task_id"], ["run", "run_id"], ["job", "job_id"]]) {
      if (!item[key]) continue;
      const value = String(item[key]);
      const part = node("span", "", label + ": " + value.slice(0, 8));
      part.title = value;
      context.append(part);
    }
    if (item.benchmark_task) context.append(node("span", "", item.benchmark_task + " #" + (Number(item.combination_id ?? 0) + 1)));
    if (item.device_serial) context.append(node("span", "", item.device_serial));
    entry.append(meta);
    if (context.childElementCount) entry.append(context);
    // No innerHTML: exception text and model/device log messages are untrusted.
    entry.append(node("pre", "log-message", item.message));
    return entry;
  }

  async function refresh(force = false) {
    if (page !== "logs" || !ready || (paused && !force) || inFlight !== null) return;
    const token = generation;
    inFlight = token;
    const query = new URLSearchParams(filters);
    query.set("limit", String(PAGE_SIZE));
    if (cursor !== null) query.set("after", String(cursor));
    if (streamId !== null) query.set("stream_id", streamId);
    if (cacheRevision !== null) query.set("cache_revision", String(cacheRevision));
    let more = false;
    try {
      const result = await api("/api/logs?" + query.toString());
      if (token !== generation) return;
      if (result.reset) {
        output.replaceChildren();
        gap = false;
        omitted = 0;
        notice = result.reset_reason === "purge" ? msg("关联日志缓存已清理") : msg("服务已重启，显示新会话日志");
      }
      cursor = result.next_cursor;
      streamId = result.stream_id;
      cacheRevision = result.cache_revision;
      gap = gap || result.gap;
      omitted += result.omitted || 0;
      evicted = result.evicted;
      capacity = result.capacity;
      if (result.items.length) {
        output.querySelector(".log-empty")?.remove();
        const fragment = document.createDocumentFragment();
        for (const item of result.items) fragment.append(logRow(item));
        output.append(fragment);
        while (output.childElementCount > MAX_VISIBLE) {
          output.firstElementChild.remove();
          omitted++;
        }
        if ($("logFollow").checked) output.scrollTop = output.scrollHeight;
      } else if (!output.querySelector(".log-entry")) {
        empty(msg("暂无匹配的日志；DEBUG 日志需使用 --log-level DEBUG 启动服务"));
      }
      setConnection(paused ? msg("已暂停") : msg("实时更新"), paused ? "" : "good");
      updateStatus();
      more = result.has_more;
    } catch (error) {
      if (token !== generation) return;
      setConnection(msg("连接失败"), "bad");
      setText("logStatus", msg("日志读取失败：{0}", errorMessage(error)));
    } finally {
      if (inFlight === token) inFlight = null;
      if (more && !paused && token === generation) window.setTimeout(() => refresh(), 0);
    }
  }

  $("logFilters").addEventListener("submit", event => {
    event.preventDefault();
    applyFilters();
  });
  $("logScope").addEventListener("change", () => {
    $("logScopeId").value = "";
    applyFilters();
  });
  for (const id of ["logScopeId", "logLevel", "logModule"]) {
    $(id).addEventListener("change", applyFilters);
  }
  $("logPause").addEventListener("click", () => {
    paused = !paused;
    $("logPause").setAttribute("aria-pressed", String(paused));
    setText("logPause", paused ? msg("继续") : msg("暂停"));
    if (paused) setConnection(msg("已暂停"));
    else void refresh(true);
  });
  $("logRefresh").addEventListener("click", () => refresh(true));
  $("logFollow").addEventListener("change", () => {
    if ($("logFollow").checked) output.scrollTop = output.scrollHeight;
  });

  window.onLogsPruned = () => {
    // A previous API response might still contain records that were deleted.
    generation++;
    inFlight = null;
    cursor = streamId = cacheRevision = null;
    gap = false;
    omitted = evicted = capacity = 0;
    notice = msg("关联日志缓存已清理");
    empty(ready ? msg("等待刷新剩余日志…") : msg("填写关联 ID 后筛选日志"));
    updateStatus();
    if (ready && page === "logs") void refresh(true);
  };

  window.onLogPageOpened = () => { if (!paused) void refresh(true); };
  window.openLogView = (scope, id) => {
    $("logScope").value = scope;
    $("logScopeId").value = id;
    $("logLevel").value = "DEBUG";
    $("logModule").value = "";
    paused = false;
    setText("logPause", msg("暂停"));
    $("logPause").setAttribute("aria-pressed", "false");
    // Apply before navigating so no previous-filter request is launched.
    applyFilters();
    navigate("logs");
  };
  window.setInterval(() => refresh(), 1500);
})();
