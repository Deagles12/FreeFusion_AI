const form = document.getElementById("chat-form");
const submitButton = document.getElementById("submit-button");
const statusBox = document.getElementById("status");
const resultBox = document.getElementById("result");
const finalAnswer = document.getElementById("final-answer");
const judgeSummary = document.getElementById("judge-summary");
const confidence = document.getElementById("confidence");
const cachedFlag = document.getElementById("cached-flag");
const workerResults = document.getElementById("worker-results");
const workersCard = document.getElementById("workers-card");
const contradictionsCard = document.getElementById("contradictions-card");
const contradictionsList = document.getElementById("contradictions");
const citationsCard = document.getElementById("citations-card");
const citations = document.getElementById("citations");
const diagnosticsCard = document.getElementById("diagnostics-card");
const diagnosticsContent = document.getElementById("diagnostics-content");
const modelsCard = document.getElementById("models-card");
const modelsContent = document.getElementById("models-content");
const runtimeSummary = document.getElementById("runtime-summary");
const modelsSummary = document.getElementById("models-summary");
const runtimePill = document.getElementById("runtime-pill");
const modelsPill = document.getElementById("models-pill");
const activeThemePill = document.getElementById("active-theme-pill");
const promptInput = document.getElementById("prompt");
const modeSelect = document.getElementById("mode");
const languageSelect = document.getElementById("language-select");
const themeSelect = document.getElementById("theme-select");
const useCache = document.getElementById("use-cache");
const includeRaw = document.getElementById("include-raw");
const debugToggle = document.getElementById("debug-toggle");
const refreshRuntimeButton = document.getElementById("refresh-runtime");
const commandList = document.getElementById("command-list");
const historySummary = document.getElementById("history-summary");
const historyPill = document.getElementById("history-pill");
const progressCard = document.getElementById("progress-card");
const progressFill = document.getElementById("progress-fill");
const progressPercent = document.getElementById("progress-percent");
const progressText = document.getElementById("progress-text");
const progressMarkers = Array.from(document.querySelectorAll("[data-stage-marker]"));
const debugCard = document.getElementById("debug-card");
const debugConsole = document.getElementById("debug-console");

const THEMES = ["black", "coffee", "green"];
const LANGUAGES = ["en", "uk"];
const STAGE_ORDER = ["queued", "workers", "judge", "done"];

const translations = {
  en: {
    page_title: "Deagles AI",
    hero_title: "Multi-model answers with a judge step.",
    hero_lede: "Ask once, run multiple models in parallel, and get one final answer with confidence.",
    language_label: "Language",
    theme_label: "Theme",
    refresh_button: "Refresh runtime",
    prompt_label: "Prompt",
    prompt_placeholder: "Ask anything or type /help...",
    mode_label: "Mode",
    cache_toggle: "Use cache",
    raw_toggle: "Show worker outputs",
    debug_toggle: "Debug mode",
    run_button: "Run council",
    command_center_title: "Command center",
    command_center_copy: "Type slash commands into the prompt box or use quick actions.",
    runtime_title: "Runtime",
    models_title: "Worker registry",
    request_history_title: "Recent requests",
    final_answer_title: "Final answer",
    judge_title: "Judge verdict",
    diagnostics_title: "Diagnostics",
    models_api_title: "Configured models",
    citations_title: "Used by judge",
    conflicts_title: "Conflicts",
    workers_title: "Worker outputs",
    live_console_title: "Live console",
    progress_title: "Request progress",
    confidence_label: "Confidence",
    duration_label: "Duration",
    progress_waiting: "Waiting for request.",
    stage_names: {
      queued: "Queued",
      workers: "Workers",
      judge: "Judge",
      done: "Done",
    },
    status_running: "Running worker models and judge stage...",
    status_completed: "Completed.",
    status_started: "Started {count} worker models...",
    status_received: "Received {count} worker result(s)...",
    status_live_answer: "Streaming draft answer...",
    status_judge: "Judge step: {summary}",
    status_cache: "Cached response returned.",
    status_theme: "Theme switched to {value}.",
    status_lang: "Language switched to English.",
    status_mode: "Mode set to {value}.",
    status_cache_toggle: "Cache {value}.",
    status_raw_toggle: "Worker output visibility {value}.",
    status_debug_toggle: "Debug mode {value}.",
    status_cleared: "Workspace cleared.",
    status_logs: "Loaded recent request logs.",
    runtime_ok: "runtime ready",
    runtime_limited: "limited runtime",
    runtime_none: "not configured",
    cache_on: "on",
    cache_off: "off",
    raw_on: "on",
    raw_off: "off",
    debug_on: "enabled",
    debug_off: "disabled",
    cache_hit: "Cache hit",
    fresh_run: "Fresh run",
    live_draft: "Live draft",
    diagnostics_header: "Runtime diagnostics",
    models_header: "Configured worker models",
    history_empty: "No requests logged yet.",
    help_summary: "Slash command reference and shortcuts.",
    help_answer:
      "/help\nShow the command reference.\n\n" +
      "/diag\nLoad runtime diagnostics.\n\n" +
      "/models\nLoad configured models.\n\n" +
      "/logs\nLoad recent request logs.\n\n" +
      "/mode fast|balanced|deep|local\nSwitch orchestration mode.\n\n" +
      "/theme black|coffee|green\nSwitch UI palette.\n\n" +
      "/lang en|uk\nSwitch interface language.\n\n" +
      "/cache on|off\nToggle response cache.\n\n" +
      "/raw on|off\nToggle worker output visibility.\n\n" +
      "/debug on|off\nToggle request debug mode.\n\n" +
      "/clear\nClear the workspace.\n\n" +
      "/ask your prompt\nSend the remaining text to the AI council.",
    command_items: [
      "/help - command reference",
      "/diag - fetch runtime diagnostics",
      "/models - fetch configured models",
      "/logs - fetch recent request logs",
      "/mode deep - switch mode fast/balanced/deep/local",
      "/theme black - switch palette black/coffee/green",
      "/lang en - switch interface language",
      "/debug on - enable live debug console",
    ],
    runtime_labels: {
      ollama: "Ollama executable",
      docker: "Docker executable",
      ollama_api_reachable: "Ollama API",
      routing_ready: "Routing ready",
      local_transformers: "Local transformers",
      openrouter_configured: "OpenRouter key",
      gemini_configured: "Gemini key",
      telegram_configured: "Telegram token",
    },
    mode_names: {
      fast: "Fast",
      balanced: "Balanced",
      deep: "Deep",
      local: "Local",
    },
    command_errors: {
      unknown: "Unknown command. Use /help.",
      missing_value: "Command is missing a value.",
      bad_mode: "Mode must be fast, balanced, deep, or local.",
      bad_theme: "Theme must be black, coffee, or green.",
      bad_lang: "Language must be en or uk.",
      bad_toggle: "Value must be on or off.",
    },
    model_enabled: "enabled",
    model_disabled: "disabled",
    model_roles: "roles",
    model_modes: "modes",
    model_local: "local",
    model_remote: "remote",
    model_free: "free-only",
    model_paid: "paid-allowed",
    diagnostics_yes: "yes",
    diagnostics_no: "no",
    worker_empty: "[empty]",
    worker_error: "Error",
    history_status: "status",
    history_workers: "workers",
    history_debug: "debug",
    history_confidence: "confidence",
    debug_console_empty: "Debug console is empty.",
  },
  uk: {
    page_title: "Deagles AI",
    hero_title: "Мультимодельні відповіді з етапом судді.",
    hero_lede: "Один запит, кілька моделей паралельно і одна фінальна відповідь з оцінкою впевненості.",
    language_label: "Мова",
    theme_label: "Тема",
    refresh_button: "Оновити runtime",
    prompt_label: "Запит",
    prompt_placeholder: "Пишіть запит або введіть /help...",
    mode_label: "Режим",
    cache_toggle: "Використовувати кеш",
    raw_toggle: "Показувати відповіді моделей",
    debug_toggle: "Debug режим",
    run_button: "Запустити консиліум",
    command_center_title: "Центр команд",
    command_center_copy: "Вводьте slash-команди в поле запиту або використовуйте швидкі дії.",
    runtime_title: "Runtime",
    models_title: "Реєстр моделей",
    request_history_title: "Останні запити",
    final_answer_title: "Фінальна відповідь",
    judge_title: "Вердикт судді",
    diagnostics_title: "Діагностика",
    models_api_title: "Налаштовані моделі",
    citations_title: "Використано суддею",
    conflicts_title: "Суперечності",
    workers_title: "Відповіді моделей",
    live_console_title: "Живий лог",
    progress_title: "Прогрес запиту",
    confidence_label: "Впевненість",
    duration_label: "Тривалість",
    progress_waiting: "Очікування запиту.",
    stage_names: {
      queued: "Черга",
      workers: "Моделі",
      judge: "Суддя",
      done: "Готово",
    },
    status_running: "Запускаю worker-моделі та judge-етап...",
    status_completed: "Готово.",
    status_started: "Запущено моделей: {count}.",
    status_received: "Отримано відповідей моделей: {count}.",
    status_live_answer: "Пишу відповідь у реальному часі...",
    status_judge: "Judge-етап: {summary}",
    status_cache: "Повернуто кешовану відповідь.",
    status_theme: "Тему змінено на {value}.",
    status_lang: "Мову інтерфейсу змінено на українську.",
    status_mode: "Режим змінено на {value}.",
    status_cache_toggle: "Кеш {value}.",
    status_raw_toggle: "Показ відповідей моделей {value}.",
    status_debug_toggle: "Debug режим {value}.",
    status_cleared: "Робочу область очищено.",
    status_logs: "Завантажено останні запити.",
    runtime_ok: "runtime готовий",
    runtime_limited: "runtime обмежений",
    runtime_none: "нічого не налаштовано",
    cache_on: "увімкнено",
    cache_off: "вимкнено",
    raw_on: "увімкнено",
    raw_off: "вимкнено",
    debug_on: "увімкнено",
    debug_off: "вимкнено",
    cache_hit: "Кеш",
    fresh_run: "Новий запуск",
    live_draft: "Чернетка наживо",
    diagnostics_header: "Діагностика runtime",
    models_header: "Налаштовані worker-моделі",
    history_empty: "Поки що немає журналу запитів.",
    help_summary: "Довідка по slash-командах і швидких діях.",
    help_answer:
      "/help\nПоказати довідку по командах.\n\n" +
      "/diag\nЗавантажити діагностику runtime.\n\n" +
      "/models\nПоказати налаштовані моделі.\n\n" +
      "/logs\nПоказати останні запити.\n\n" +
      "/mode fast|balanced|deep|local\nПереключити режим оркестрації.\n\n" +
      "/theme black|coffee|green\nПереключити палітру UI.\n\n" +
      "/lang en|uk\nПереключити мову інтерфейсу.\n\n" +
      "/cache on|off\nУвімкнути або вимкнути кеш.\n\n" +
      "/raw on|off\nПоказувати або ховати сирі відповіді моделей.\n\n" +
      "/debug on|off\nУвімкнути або вимкнути debug режим.\n\n" +
      "/clear\nОчистити робочу область.\n\n" +
      "/ask ваш запит\nНадіслати решту тексту в AI-консиліум.",
    command_items: [
      "/help - довідка по командах",
      "/diag - діагностика runtime",
      "/models - список налаштованих моделей",
      "/logs - останні запити",
      "/mode deep - зміна режиму fast/balanced/deep/local",
      "/theme black - зміна палітри black/coffee/green",
      "/lang uk - зміна мови інтерфейсу",
      "/debug on - увімкнути живий лог",
    ],
    runtime_labels: {
      ollama: "Виконуваний файл Ollama",
      docker: "Виконуваний файл Docker",
      ollama_api_reachable: "Ollama API",
      routing_ready: "Готовність маршрутизації",
      local_transformers: "Локальні transformers",
      openrouter_configured: "Ключ OpenRouter",
      gemini_configured: "Ключ Gemini",
      telegram_configured: "Токен Telegram",
    },
    mode_names: {
      fast: "Швидкий",
      balanced: "Збалансований",
      deep: "Глибокий",
      local: "Локальний",
    },
    command_errors: {
      unknown: "Невідома команда. Використайте /help.",
      missing_value: "Для команди бракує значення.",
      bad_mode: "Режим має бути fast, balanced, deep або local.",
      bad_theme: "Тема має бути black, coffee або green.",
      bad_lang: "Мова має бути en або uk.",
      bad_toggle: "Значення має бути on або off.",
    },
    model_enabled: "активна",
    model_disabled: "вимкнена",
    model_roles: "ролі",
    model_modes: "режими",
    model_local: "локальна",
    model_remote: "зовнішня",
    model_free: "лише free-tier",
    model_paid: "може бути платна",
    diagnostics_yes: "так",
    diagnostics_no: "ні",
    worker_empty: "[порожньо]",
    worker_error: "Помилка",
    history_status: "статус",
    history_workers: "моделі",
    history_debug: "debug",
    history_confidence: "впевненість",
    debug_console_empty: "Debug лог порожній.",
  },
};

const uiState = {
  lang: localStorage.getItem("deagles-lang") || "en",
  theme: localStorage.getItem("deagles-theme") || "coffee",
  diagnostics: null,
  models: null,
  logs: [],
  currentRequestId: null,
  progress: { percent: 0, stage: "queued", message: "" },
};

function t(key) {
  return translations[uiState.lang][key];
}

function interpolate(template, values = {}) {
  return Object.entries(values).reduce(
    (current, [key, value]) => current.replaceAll(`{${key}}`, String(value)),
    template,
  );
}

function showStatus(message, isError = false) {
  statusBox.textContent = message;
  statusBox.classList.remove("hidden");
  statusBox.style.borderColor = isError ? "rgba(180, 10, 10, 0.28)" : "var(--border)";
}

function setTheme(theme) {
  if (!THEMES.includes(theme)) {
    throw new Error(t("command_errors").bad_theme);
  }
  uiState.theme = theme;
  document.body.dataset.theme = theme;
  themeSelect.value = theme;
  activeThemePill.textContent = theme;
  localStorage.setItem("deagles-theme", theme);
}

function setLanguage(lang) {
  if (!LANGUAGES.includes(lang)) {
    throw new Error(t("command_errors").bad_lang);
  }
  uiState.lang = lang;
  document.documentElement.lang = lang === "uk" ? "uk" : "en";
  document.title = t("page_title");
  languageSelect.value = lang;
  localStorage.setItem("deagles-lang", lang);
  applyTranslations();
}

function applyTranslations() {
  document.querySelectorAll("[data-i18n]").forEach((node) => {
    node.textContent = t(node.dataset.i18n);
  });
  document.getElementById("hero-title").textContent = t("hero_title");
  document.getElementById("hero-lede").textContent = t("hero_lede");
  promptInput.placeholder = t("prompt_placeholder");
  Array.from(modeSelect.options).forEach((option) => {
    option.textContent = t("mode_names")[option.value];
  });
  progressMarkers.forEach((marker) => {
    marker.textContent = t("stage_names")[marker.dataset.stageMarker];
  });

  commandList.innerHTML = "";
  t("command_items").forEach((item) => {
    const li = document.createElement("li");
    li.textContent = item;
    commandList.appendChild(li);
  });

  renderRuntimeSummary(uiState.diagnostics);
  renderModelSummary(uiState.models);
  renderHistorySummary(uiState.logs);
  renderProgress(uiState.progress.percent, uiState.progress.stage, uiState.progress.message || t("progress_waiting"));
  if (!debugConsole.textContent.trim()) {
    debugConsole.textContent = t("debug_console_empty");
  }
}

function renderWorker(result) {
  const article = document.createElement("article");
  article.className = "worker-tile";

  const title = document.createElement("h3");
  title.textContent = result.label;

  const meta = document.createElement("div");
  meta.className = "worker-meta";
  meta.innerHTML = `
    <span>${result.model_id}</span>
    <span>${result.provider}</span>
    <span>${result.status}</span>
    <span>${result.latency_ms ?? "-"} ms</span>
  `;

  const body = document.createElement("pre");
  body.className = "worker-answer";
  body.textContent = result.error
    ? `${t("worker_error")}: ${result.error}`
    : result.text || t("worker_empty");

  article.append(title, meta, body);
  return article;
}

function renderCitation(item) {
  const article = document.createElement("article");
  article.className = "citation-tile";

  const title = document.createElement("h3");
  title.textContent = `${item.label} (${item.model_id})`;

  const reason = document.createElement("p");
  reason.textContent = item.reason;

  const excerpt = document.createElement("pre");
  excerpt.className = "worker-answer";
  excerpt.textContent = item.excerpt;

  article.append(title, reason, excerpt);
  return article;
}

function renderKeyValueTile(title, text) {
  const article = document.createElement("article");
  article.className = "stack-item";
  const strong = document.createElement("strong");
  strong.textContent = title;
  const body = document.createElement("p");
  body.textContent = text;
  article.append(strong, body);
  return article;
}

function renderModelTile(model) {
  const article = document.createElement("article");
  article.className = "worker-tile";

  const title = document.createElement("h3");
  title.textContent = model.label;

  const meta = document.createElement("div");
  meta.className = "worker-meta";
  meta.innerHTML = `
    <span>${model.id}</span>
    <span>${model.provider}</span>
    <span>${model.enabled ? t("model_enabled") : t("model_disabled")}</span>
  `;

  const body = document.createElement("pre");
  body.className = "worker-answer";
  body.textContent =
    `${t("model_roles")}: ${model.roles.join(", ")}\n` +
    `${t("model_modes")}: ${model.modes.join(", ")}\n` +
    `${model.is_local ? t("model_local") : t("model_remote")} / ` +
    `${model.free_tier_only ? t("model_free") : t("model_paid")}`;

  article.append(title, meta, body);
  return article;
}

function renderHistorySummary(logs) {
  historySummary.innerHTML = "";
  historyPill.textContent = String(logs.length);
  if (!logs.length) {
    historySummary.appendChild(renderKeyValueTile(t("request_history_title"), t("history_empty")));
    return;
  }

  logs.slice(0, 6).forEach((log) => {
    const headline = `#${log.id} • ${log.mode} • ${log.duration_ms ?? "-"} ms`;
    const body =
      `${t("history_status")}: ${log.status}, ` +
      `${t("history_workers")}: ${log.successful_workers}/${log.worker_count}, ` +
      `${t("history_confidence")}: ${log.confidence != null ? Math.round(log.confidence * 100) + "%" : "-"}` +
      `, ${t("history_debug")}: ${log.debug_enabled ? t("debug_on") : t("debug_off")}`;
    historySummary.appendChild(renderKeyValueTile(headline, `${log.prompt.slice(0, 80)}\n${body}`));
  });
}

function resetResult() {
  resultBox.classList.add("hidden");
  workersCard.classList.add("hidden");
  contradictionsCard.classList.add("hidden");
  citationsCard.classList.add("hidden");
  diagnosticsCard.classList.add("hidden");
  modelsCard.classList.add("hidden");
  workerResults.innerHTML = "";
  contradictionsList.innerHTML = "";
  citations.innerHTML = "";
  diagnosticsContent.innerHTML = "";
  modelsContent.innerHTML = "";
  finalAnswer.textContent = "";
  judgeSummary.textContent = "";
  confidence.textContent = "";
  cachedFlag.textContent = "";
}

function resetDebugConsole() {
  debugConsole.textContent = t("debug_console_empty");
}

function appendDebugLine(line) {
  if (debugConsole.textContent === t("debug_console_empty")) {
    debugConsole.textContent = "";
  }
  debugConsole.textContent += `${line}\n`;
  debugConsole.scrollTop = debugConsole.scrollHeight;
}

function renderProgress(percent, stage, message) {
  uiState.progress = { percent, stage, message };
  progressCard.classList.remove("hidden");
  progressFill.style.width = `${percent}%`;
  progressPercent.textContent = `${percent}%`;
  progressText.textContent = message;
  const activeIndex = STAGE_ORDER.indexOf(stage);
  progressMarkers.forEach((marker, index) => {
    marker.classList.toggle("active", index === activeIndex);
    marker.classList.toggle("done", activeIndex > index || percent === 100);
  });
}

function showCommandResult(summary, answer) {
  resetResult();
  judgeSummary.textContent = summary;
  finalAnswer.textContent = answer;
  confidence.textContent = "";
  cachedFlag.textContent = "";
  resultBox.classList.remove("hidden");
}

function renderFinal(data) {
  finalAnswer.textContent = data.final_answer;
  judgeSummary.textContent = data.judge_summary;
  const duration = data.metadata?.duration_ms != null ? ` • ${t("duration_label")}: ${data.metadata.duration_ms} ms` : "";
  confidence.textContent = `${t("confidence_label")}: ${Math.round((data.confidence || 0) * 100)}%${duration}`;
  cachedFlag.textContent = data.cached ? t("cache_hit") : t("fresh_run");
  uiState.currentRequestId = data.metadata?.request_id || null;

  contradictionsList.innerHTML = "";
  if (data.contradictions && data.contradictions.length) {
    contradictionsCard.classList.remove("hidden");
    data.contradictions.forEach((item) => {
      const li = document.createElement("li");
      li.textContent = item;
      contradictionsList.appendChild(li);
    });
  } else {
    contradictionsCard.classList.add("hidden");
  }

  citations.innerHTML = "";
  if (data.citations && data.citations.length) {
    citationsCard.classList.remove("hidden");
    data.citations.forEach((item) => citations.appendChild(renderCitation(item)));
  } else {
    citationsCard.classList.add("hidden");
  }

  workerResults.innerHTML = "";
  if (data.worker_results && data.worker_results.length) {
    workersCard.classList.remove("hidden");
    data.worker_results.forEach((item) => workerResults.appendChild(renderWorker(item)));
  } else {
    workersCard.classList.add("hidden");
  }

  if (data.metadata?.debug_enabled || debugToggle.checked) {
    debugCard.classList.remove("hidden");
  }
  resultBox.classList.remove("hidden");
}

function renderRuntimeSummary(diagnostics) {
  runtimeSummary.innerHTML = "";
  if (!diagnostics) {
    runtimePill.textContent = "...";
    return;
  }

  const labels = t("runtime_labels");
  const yes = t("diagnostics_yes");
  const no = t("diagnostics_no");
  const items = [
    [labels.ollama, diagnostics.executables.ollama ? yes : no],
    [labels.docker, diagnostics.executables.docker ? yes : no],
    [labels.ollama_api_reachable, diagnostics.services.ollama_api_reachable ? yes : no],
    [labels.routing_ready, diagnostics.services.routing_ready ? yes : no],
    [labels.local_transformers, diagnostics.providers?.local_transformers?.available ? yes : no],
    [labels.openrouter_configured, diagnostics.api_keys.openrouter_configured ? yes : no],
    [labels.gemini_configured, diagnostics.api_keys.gemini_configured ? yes : no],
    [labels.telegram_configured, diagnostics.api_keys.telegram_configured ? yes : no],
  ];
  items.forEach(([label, value]) => runtimeSummary.appendChild(renderKeyValueTile(label, value)));
  const configuredCount = items.filter(([, value]) => value === yes).length;
  runtimePill.textContent =
    configuredCount >= 4 ? t("runtime_ok") : configuredCount >= 1 ? t("runtime_limited") : t("runtime_none");
}

function renderModelSummary(payload) {
  modelsSummary.innerHTML = "";
  if (!payload) {
    modelsPill.textContent = "0";
    return;
  }

  const enabledModels = payload.models.filter((item) => item.enabled);
  enabledModels.slice(0, 4).forEach((model) => {
    modelsSummary.appendChild(renderKeyValueTile(model.label, `${model.provider} / ${model.model} / ${model.modes.join(", ")}`));
  });
  modelsPill.textContent = String(enabledModels.length);
}

function renderDiagnosticsCard(diagnostics) {
  diagnosticsContent.innerHTML = "";
  const labels = t("runtime_labels");
  const yes = t("diagnostics_yes");
  const no = t("diagnostics_no");
  diagnosticsContent.appendChild(renderKeyValueTile(labels.ollama, diagnostics.executables.ollama ? yes : no));
  diagnosticsContent.appendChild(renderKeyValueTile(labels.docker, diagnostics.executables.docker ? yes : no));
  diagnosticsContent.appendChild(
    renderKeyValueTile(labels.ollama_api_reachable, diagnostics.services.ollama_api_reachable ? yes : no),
  );
  diagnosticsContent.appendChild(
    renderKeyValueTile(labels.routing_ready, diagnostics.services.routing_ready ? yes : no),
  );
  diagnosticsContent.appendChild(
    renderKeyValueTile(
      labels.local_transformers,
      diagnostics.providers?.local_transformers?.available
        ? yes
        : diagnostics.providers?.local_transformers?.reason || no,
    ),
  );
  diagnosticsContent.appendChild(
    renderKeyValueTile(labels.openrouter_configured, diagnostics.api_keys.openrouter_configured ? yes : no),
  );
  diagnosticsContent.appendChild(
    renderKeyValueTile(labels.gemini_configured, diagnostics.api_keys.gemini_configured ? yes : no),
  );
  diagnosticsContent.appendChild(
    renderKeyValueTile(labels.telegram_configured, diagnostics.api_keys.telegram_configured ? yes : no),
  );
  Object.entries(diagnostics.providers || {}).forEach(([provider, state]) => {
    if (provider === "local_transformers") {
      return;
    }
    const value = state.available ? yes : state.reason || no;
    diagnosticsContent.appendChild(renderKeyValueTile(provider, value));
  });
  diagnosticsCard.classList.remove("hidden");
  resultBox.classList.remove("hidden");
}

function renderModelsCard(payload) {
  modelsContent.innerHTML = "";
  payload.models.forEach((model) => modelsContent.appendChild(renderModelTile(model)));
  modelsCard.classList.remove("hidden");
  resultBox.classList.remove("hidden");
}

async function fetchDiagnostics(showCard = false) {
  const response = await fetch("/api/diagnostics");
  const data = await response.json();
  uiState.diagnostics = data;
  renderRuntimeSummary(data);
  if (showCard) {
    renderDiagnosticsCard(data);
  }
  return data;
}

async function fetchModels(showCard = false) {
  const response = await fetch("/api/models");
  const data = await response.json();
  uiState.models = data;
  renderModelSummary(data);
  if (showCard) {
    renderModelsCard(data);
  }
  return data;
}

async function fetchRecentLogs(showCard = false) {
  const response = await fetch("/api/logs/recent?limit=12");
  const data = await response.json();
  uiState.logs = data.logs || [];
  renderHistorySummary(uiState.logs);
  if (showCard) {
    showCommandResult(
      t("request_history_title"),
      uiState.logs
        .map((item) => `#${item.id} ${item.mode} ${item.duration_ms ?? "-"}ms ${item.prompt}`)
        .join("\n\n") || t("history_empty"),
    );
  }
  return data;
}

async function readStream(response) {
  const decoder = new TextDecoder();
  const reader = response.body.getReader();
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) {
      break;
    }
    buffer += decoder.decode(value, { stream: true });
    let newlineIndex = buffer.indexOf("\n");
    while (newlineIndex !== -1) {
      const line = buffer.slice(0, newlineIndex).trim();
      buffer = buffer.slice(newlineIndex + 1);
      if (line) {
        handleStreamEvent(JSON.parse(line));
      }
      newlineIndex = buffer.indexOf("\n");
    }
  }
}

function handleStreamEvent(event) {
  if (event.event === "started") {
    uiState.currentRequestId = event.data.request_id;
    renderProgress(8, "queued", t("status_running"));
    appendDebugLine(`[start] request_id=${event.data.request_id} mode=${event.data.mode}`);
    showStatus(interpolate(t("status_started"), { count: event.data.worker_count }));
    return;
  }

  if (event.event === "progress") {
    renderProgress(event.data.percent, event.data.stage, event.data.message);
    return;
  }

  if (event.event === "worker_result") {
    workersCard.classList.remove("hidden");
    workerResults.appendChild(renderWorker(event.data));
    showStatus(interpolate(t("status_received"), { count: workerResults.children.length }));
    return;
  }

  if (event.event === "answer_started") {
    resultBox.classList.remove("hidden");
    finalAnswer.textContent = "";
    judgeSummary.textContent = t("status_live_answer");
    confidence.textContent = "";
    cachedFlag.textContent = t("live_draft");
    showStatus(t("status_live_answer"));
    return;
  }

  if (event.event === "answer_delta") {
    resultBox.classList.remove("hidden");
    finalAnswer.textContent += event.data.delta;
    return;
  }

  if (event.event === "judge") {
    showStatus(interpolate(t("status_judge"), { summary: event.data.summary }));
    return;
  }

  if (event.event === "debug") {
    debugCard.classList.remove("hidden");
    appendDebugLine(`[${event.data.step}] ${JSON.stringify(event.data.payload)}`);
    return;
  }

  if (event.event === "cache_hit") {
    showStatus(t("status_cache"));
    return;
  }

  if (event.event === "final") {
    renderProgress(100, "done", t("status_completed"));
    renderFinal(event.data);
    showStatus(t("status_completed"));
    fetchRecentLogs(false).catch(() => {});
  }
}

function setToggle(target, value, kind) {
  if (!["on", "off"].includes(value)) {
    throw new Error(t("command_errors").bad_toggle);
  }
  const enabled = value === "on";
  target.checked = enabled;
  const translationKey =
    kind === "cache" ? "status_cache_toggle" : kind === "raw" ? "status_raw_toggle" : "status_debug_toggle";
  const valueKey =
    kind === "cache"
      ? enabled ? "cache_on" : "cache_off"
      : kind === "raw"
        ? enabled ? "raw_on" : "raw_off"
        : enabled ? "debug_on" : "debug_off";
  showStatus(interpolate(t(translationKey), { value: t(valueKey) }));
}

async function executeCommand(rawInput) {
  const trimmed = rawInput.trim();
  const [command, ...rest] = trimmed.split(/\s+/);
  const value = rest.join(" ").trim();

  if (command === "/help") {
    showCommandResult(t("help_summary"), t("help_answer"));
    showStatus(t("help_summary"));
    return true;
  }

  if (command === "/clear") {
    resetResult();
    promptInput.value = "";
    renderProgress(0, "queued", t("progress_waiting"));
    resetDebugConsole();
    showStatus(t("status_cleared"));
    return true;
  }

  if (command === "/diag") {
    showStatus(t("refresh_button"));
    await fetchDiagnostics(true);
    showCommandResult(t("diagnostics_header"), JSON.stringify(uiState.diagnostics, null, 2));
    renderDiagnosticsCard(uiState.diagnostics);
    return true;
  }

  if (command === "/models") {
    showStatus(t("models_header"));
    await fetchModels(true);
    showCommandResult(
      t("models_header"),
      uiState.models.models.map((item) => `${item.id} [${item.provider}]`).join("\n"),
    );
    renderModelsCard(uiState.models);
    return true;
  }

  if (command === "/logs") {
    showStatus(t("status_logs"));
    await fetchRecentLogs(true);
    return true;
  }

  if (command === "/mode") {
    if (!value) {
      throw new Error(t("command_errors").missing_value);
    }
    if (!["fast", "balanced", "deep", "local"].includes(value)) {
      throw new Error(t("command_errors").bad_mode);
    }
    modeSelect.value = value;
    showStatus(interpolate(t("status_mode"), { value: t("mode_names")[value] }));
    return true;
  }

  if (command === "/theme") {
    if (!value) {
      throw new Error(t("command_errors").missing_value);
    }
    setTheme(value);
    showStatus(interpolate(t("status_theme"), { value }));
    return true;
  }

  if (command === "/lang") {
    if (!value) {
      throw new Error(t("command_errors").missing_value);
    }
    setLanguage(value);
    showStatus(t("status_lang"));
    return true;
  }

  if (command === "/cache") {
    if (!value) {
      throw new Error(t("command_errors").missing_value);
    }
    setToggle(useCache, value, "cache");
    return true;
  }

  if (command === "/raw") {
    if (!value) {
      throw new Error(t("command_errors").missing_value);
    }
    setToggle(includeRaw, value, "raw");
    return true;
  }

  if (command === "/debug") {
    if (!value) {
      throw new Error(t("command_errors").missing_value);
    }
    setToggle(debugToggle, value, "debug");
    return true;
  }

  if (command === "/ask") {
    promptInput.value = value;
    return false;
  }

  throw new Error(t("command_errors").unknown);
}

async function runPrompt() {
  submitButton.disabled = true;
  resetResult();
  resetDebugConsole();
  debugCard.classList.toggle("hidden", !debugToggle.checked);
  renderProgress(2, "queued", t("status_running"));
  showStatus(t("status_running"));

  const payload = {
    prompt: promptInput.value,
    mode: modeSelect.value,
    use_cache: useCache.checked,
    include_raw_outputs: includeRaw.checked,
    debug: debugToggle.checked,
  };

  try {
    const response = await fetch("/api/chat/stream", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    if (!response.ok) {
      const data = await response.json();
      throw new Error(data.detail || "Request failed.");
    }

    await readStream(response);
  } finally {
    submitButton.disabled = false;
  }
}

async function handleSubmission(event) {
  event.preventDefault();
  const rawPrompt = promptInput.value.trim();
  if (!rawPrompt) {
    return;
  }

  try {
    if (rawPrompt.startsWith("/") && !rawPrompt.startsWith("/ask ")) {
      const handled = await executeCommand(rawPrompt);
      if (handled) {
        return;
      }
    } else if (rawPrompt.startsWith("/ask ")) {
      promptInput.value = rawPrompt.replace(/^\/ask\s+/, "");
    }

    await runPrompt();
  } catch (error) {
    showStatus(error.message || "Unexpected error.", true);
    submitButton.disabled = false;
  }
}

function bindQuickCommands() {
  document.querySelectorAll("[data-command]").forEach((button) => {
    button.addEventListener("click", async () => {
      const command = button.dataset.command;
      promptInput.value = command;
      promptInput.focus();
      try {
        await executeCommand(command);
      } catch (error) {
        showStatus(error.message || "Unexpected error.", true);
      }
    });
  });
}

form.addEventListener("submit", handleSubmission);

promptInput.addEventListener("keydown", async (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
    event.preventDefault();
    await handleSubmission(event);
  }
});

languageSelect.addEventListener("change", () => {
  try {
    setLanguage(languageSelect.value);
    showStatus(t("status_lang"));
  } catch (error) {
    showStatus(error.message, true);
  }
});

themeSelect.addEventListener("change", () => {
  try {
    setTheme(themeSelect.value);
    showStatus(interpolate(t("status_theme"), { value: themeSelect.value }));
  } catch (error) {
    showStatus(error.message, true);
  }
});

debugToggle.addEventListener("change", () => {
  const value = debugToggle.checked ? t("debug_on") : t("debug_off");
  debugCard.classList.toggle("hidden", !debugToggle.checked && !debugConsole.textContent.trim());
  showStatus(interpolate(t("status_debug_toggle"), { value }));
});

refreshRuntimeButton.addEventListener("click", async () => {
  try {
    showStatus(t("refresh_button"));
    await Promise.all([fetchDiagnostics(true), fetchModels(false), fetchRecentLogs(false)]);
    showStatus(t("status_completed"));
  } catch (error) {
    showStatus(error.message || "Unexpected error.", true);
  }
});

async function bootstrap() {
  try {
    setTheme(uiState.theme);
  } catch {
    setTheme("coffee");
  }

  try {
    setLanguage(uiState.lang);
  } catch {
    setLanguage("en");
  }

  resetDebugConsole();
  renderProgress(0, "queued", t("progress_waiting"));
  bindQuickCommands();
  await Promise.all([fetchDiagnostics(false), fetchModels(false), fetchRecentLogs(false)]);
}

bootstrap().catch((error) => {
  showStatus(error.message || "Unexpected error.", true);
});
