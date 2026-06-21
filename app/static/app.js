const form = document.getElementById("chat-form");
const promptInput = document.getElementById("prompt");
const submitButton = document.getElementById("submit-button");
const stopButton = document.getElementById("stop-button");
const newChatButton = document.getElementById("new-chat-button");
const regenerateButton = document.getElementById("regenerate-button");
const copyAnswerButton = document.getElementById("copy-answer-button");
const exportChatButton = document.getElementById("export-chat-button");
const developerToolsButton = document.getElementById("developer-tools-button");
const settingsButton = document.getElementById("settings-button");
const closeDeveloperButton = document.getElementById("close-developer-button");
const openSidebarButton = document.getElementById("open-sidebar-button");
const closeSidebarButton = document.getElementById("close-sidebar-button");
const settingsSidebar = document.getElementById("settings-sidebar");
const developerDrawer = document.getElementById("developer-drawer");
const screenOverlay = document.getElementById("screen-overlay");
const chatThread = document.getElementById("chat-thread");
const statusBanner = document.getElementById("status-banner");
const requestPanel = document.getElementById("request-panel");
const requestStatusPill = document.getElementById("request-status-pill");
const requestStatusText = document.getElementById("request-status-text");
const progressFill = document.getElementById("progress-fill");
const progressPercent = document.getElementById("progress-percent");
const progressMessage = document.getElementById("progress-message");
const stageList = document.getElementById("stage-list");
const activeModelsList = document.getElementById("active-models-list");
const modeSelect = document.getElementById("mode");
const languageSelect = document.getElementById("language-select");
const themeSelect = document.getElementById("theme-select");
const useCache = document.getElementById("use-cache");
const developerModeToggle = document.getElementById("developer-mode-toggle");
const debugToggle = document.getElementById("debug-toggle");
const runtimeSummary = document.getElementById("runtime-summary");
const modelsSummary = document.getElementById("models-summary");
const developerSnapshot = document.getElementById("developer-snapshot");
const workerResults = document.getElementById("worker-results");
const judgeDetails = document.getElementById("judge-details");
const historySummary = document.getElementById("history-summary");
const debugConsole = document.getElementById("debug-console");

const THEMES = ["black", "coffee", "green"];
const LANGUAGES = ["en", "uk"];
const REQUEST_STAGES = [
  "request_received",
  "launch_models",
  "receiving_answers",
  "judge_analysis",
  "final_assembly",
  "done",
];
const TERMINAL_MODEL_STATUSES = new Set(["ok", "error", "skipped"]);

const translations = {
  en: {
    page_title: "Deagles AI",
    chat_title: "AI chat workspace",
    prompt_label: "Message",
    prompt_placeholder: "Ask anything...",
    mode_label: "Mode",
    language_label: "Language",
    theme_label: "Theme",
    cache_toggle: "Use cache",
    debug_toggle: "Debug mode",
    developer_mode_label: "Developer Mode",
    developer_tools_button: "Developer Tools",
    settings_title: "Settings",
    preferences_title: "Preferences",
    runtime_title: "Runtime",
    models_title: "Model list",
    request_history_title: "Recent requests",
    judge_title: "Judge analysis",
    workers_title: "Worker outputs",
    live_console_title: "Live console",
    developer_snapshot_title: "Current request",
    new_chat_button: "New Chat",
    regenerate_button: "Regenerate",
    stop_generation_button: "Stop Generation",
    copy_answer_button: "Copy Answer",
    export_chat_button: "Export Chat",
    send_button: "Send",
    sidebar_hint: "The main screen stays focused on the chat. Technical blocks open only in Developer Tools.",
    welcome_title: "Ask once. Watch the answer appear live.",
    welcome_copy:
      "The chat stays focused on the final answer first. Confidence, models, and deeper internals stay secondary.",
    user_label: "You",
    assistant_label: "Deagles AI",
    live_badge: "Generating",
    confidence_badge: "Confidence",
    models_badge: "Models",
    duration_badge: "Duration",
    copied_status: "Answer copied.",
    export_status: "Chat exported.",
    new_chat_status: "Started a new chat.",
    stopped_status: "Generation stopped.",
    regenerated_status: "Regenerating the last prompt.",
    status_running: "Generating answer...",
    status_live_answer: "Streaming answer...",
    status_completed: "Answer ready.",
    status_error: "Request failed.",
    status_debug_on: "Developer Mode enabled.",
    status_debug_off: "Developer Mode disabled.",
    status_sidebar_open: "Settings opened.",
    status_sidebar_closed: "Settings closed.",
    status_ready: "Ready to work.",
    status_waiting: "Waiting for the next request.",
    status_model_error: "A model returned an error.",
    history_empty: "No requests yet.",
    dev_disabled: "Enable Developer Mode to inspect routing, workers, and logs.",
    system_status_title: "System status",
    progress_title: "Request progress",
    active_models_title: "Active models",
    no_models_active: "Models will appear here when the request starts.",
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
    diagnostics_yes: "yes",
    diagnostics_no: "no",
    worker_error: "Error",
    worker_empty: "[empty]",
    stage_labels: {
      request_received: "Request received",
      launch_models: "Launching models",
      receiving_answers: "Receiving answers",
      judge_analysis: "Judge analysis",
      final_assembly: "Final answer",
      done: "Done",
    },
    stage_statuses: {
      pending: "Waiting",
      running: "Running",
      completed: "Completed",
      error: "Error",
    },
    model_statuses: {
      pending: "Waiting",
      running: "Working",
      ok: "Replied",
      error: "Error",
      skipped: "Skipped",
    },
    request_states: {
      idle: "Ready to work",
      request_received: "Request received",
      launch_models: "Launching models",
      receiving_answers: "Receiving answers",
      judge_analysis: "Judge analysis",
      final_assembly: "Building final answer",
      done: "Completed",
      error: "Error",
    },
    command_errors: {
      unknown: "Unknown command.",
      bad_mode: "Mode must be fast, balanced, deep, or local.",
      bad_theme: "Theme must be black, coffee, or green.",
      bad_lang: "Language must be en or uk.",
      bad_toggle: "Value must be on or off.",
    },
    debug_console_empty: "No debug events yet.",
  },
  uk: {
    page_title: "Deagles AI",
    chat_title: "AI чат",
    prompt_label: "Повідомлення",
    prompt_placeholder: "Напишіть запит...",
    mode_label: "Режим",
    language_label: "Мова",
    theme_label: "Тема",
    cache_toggle: "Використовувати кеш",
    debug_toggle: "Debug режим",
    developer_mode_label: "Developer Mode",
    developer_tools_button: "Developer Tools",
    settings_title: "Налаштування",
    preferences_title: "Параметри",
    runtime_title: "Runtime",
    models_title: "Список моделей",
    request_history_title: "Останні запити",
    judge_title: "Аналіз judge",
    workers_title: "Відповіді worker-моделей",
    live_console_title: "Живий лог",
    developer_snapshot_title: "Поточний запит",
    new_chat_button: "Новий чат",
    regenerate_button: "Згенерувати знову",
    stop_generation_button: "Зупинити",
    copy_answer_button: "Копіювати відповідь",
    export_chat_button: "Експорт чату",
    send_button: "Надіслати",
    sidebar_hint: "Головний екран сфокусований лише на чаті. Технічні блоки відкриваються тільки в Developer Tools.",
    welcome_title: "Один запит. Жива відповідь у чаті.",
    welcome_copy:
      "Основний фокус інтерфейсу тепер на фінальній відповіді. Confidence, моделі та технічні деталі лишаються другорядними.",
    user_label: "Ви",
    assistant_label: "Deagles AI",
    live_badge: "Генерація",
    confidence_badge: "Впевненість",
    models_badge: "Моделі",
    duration_badge: "Тривалість",
    copied_status: "Відповідь скопійовано.",
    export_status: "Чат експортовано.",
    new_chat_status: "Новий чат створено.",
    stopped_status: "Генерацію зупинено.",
    regenerated_status: "Повторно запускаю останній запит.",
    status_running: "Генерую відповідь...",
    status_live_answer: "Пишу відповідь у реальному часі...",
    status_completed: "Відповідь готова.",
    status_error: "Запит завершився помилкою.",
    status_debug_on: "Developer Mode увімкнено.",
    status_debug_off: "Developer Mode вимкнено.",
    status_sidebar_open: "Бокову панель відкрито.",
    status_sidebar_closed: "Бокову панель закрито.",
    status_ready: "Готовий до роботи.",
    status_waiting: "Очікую наступний запит.",
    status_model_error: "Одна з моделей повернула помилку.",
    history_empty: "Ще немає запитів.",
    dev_disabled: "Увімкніть Developer Mode, щоб бачити routing, worker outputs і логи.",
    system_status_title: "Стан системи",
    progress_title: "Прогрес запиту",
    active_models_title: "Активні моделі",
    no_models_active: "Моделі з'являться тут після старту запиту.",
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
    diagnostics_yes: "так",
    diagnostics_no: "ні",
    worker_error: "Помилка",
    worker_empty: "[порожньо]",
    stage_labels: {
      request_received: "Запит отримано",
      launch_models: "Запуск моделей",
      receiving_answers: "Отримання відповідей",
      judge_analysis: "Аналіз Judge",
      final_assembly: "Фінальна відповідь",
      done: "Готово",
    },
    stage_statuses: {
      pending: "Очікує",
      running: "Виконується",
      completed: "Завершено",
      error: "Помилка",
    },
    model_statuses: {
      pending: "Очікує",
      running: "Працює",
      ok: "Відповіла",
      error: "Помилка",
      skipped: "Пропущено",
    },
    request_states: {
      idle: "Готовий до роботи",
      request_received: "Запит отримано",
      launch_models: "Запуск моделей",
      receiving_answers: "Отримання відповідей",
      judge_analysis: "Аналіз Judge",
      final_assembly: "Формування відповіді",
      done: "Готово",
      error: "Помилка",
    },
    command_errors: {
      unknown: "Невідома команда.",
      bad_mode: "Режим має бути fast, balanced, deep або local.",
      bad_theme: "Тема має бути black, coffee або green.",
      bad_lang: "Мова має бути en або uk.",
      bad_toggle: "Значення має бути on або off.",
    },
    debug_console_empty: "Поки немає debug подій.",
  },
};

function buildStageState() {
  return Object.fromEntries(
    REQUEST_STAGES.map((stage) => [stage, { status: stage === "request_received" ? "pending" : "pending" }]),
  );
}

function createRequestState() {
  return {
    requestId: null,
    mode: modeSelect ? modeSelect.value : "balanced",
    stage: "idle",
    percent: 0,
    message: "",
    models: {},
    stages: buildStageState(),
    hadError: false,
  };
}

const uiState = {
  lang: localStorage.getItem("deagles-lang") || "uk",
  theme: localStorage.getItem("deagles-theme") || "black",
  developerMode: localStorage.getItem("deagles-developer-mode") === "true",
  chat: [],
  diagnostics: null,
  models: null,
  logs: [],
  currentStream: null,
  lastPrompt: "",
  latestResponse: null,
  latestDebugLines: [],
  latestWorkerResults: [],
  latestRouting: null,
  latestJudge: null,
  abortController: null,
  sidebarOpen: false,
  developerDrawerOpen: false,
  requestState: createRequestState(),
};

function t(key) {
  return translations[uiState.lang][key];
}

function escapeHtml(value) {
  return String(value == null ? "" : value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}

function sanitizeUrl(url) {
  const normalized = String(url || "").replaceAll("&amp;", "&");
  if (/^(https?:\/\/|mailto:)/i.test(normalized)) {
    return normalized;
  }
  return null;
}

function showStatus(message, isError = false) {
  statusBanner.textContent = message;
  statusBanner.classList.remove("hidden");
  statusBanner.style.borderColor = isError ? "rgba(180, 10, 10, 0.28)" : "var(--border)";
}

function hideStatus() {
  statusBanner.classList.add("hidden");
}

function setTheme(theme) {
  if (!THEMES.includes(theme)) {
    throw new Error(t("command_errors").bad_theme);
  }
  uiState.theme = theme;
  document.body.dataset.theme = theme;
  themeSelect.value = theme;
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

function setDeveloperMode(enabled) {
  uiState.developerMode = enabled;
  developerModeToggle.checked = enabled;
  localStorage.setItem("deagles-developer-mode", String(enabled));
  developerToolsButton.classList.toggle("hidden", !enabled);
  if (!enabled) {
    closeDeveloperDrawer();
  }
  renderDeveloperTools();
}

function applyTranslations() {
  document.querySelectorAll("[data-i18n]").forEach((node) => {
    node.textContent = t(node.dataset.i18n);
  });
  promptInput.placeholder = t("prompt_placeholder");
  Array.from(modeSelect.options).forEach((option) => {
    option.textContent = t("mode_names")[option.value];
  });
  if (!uiState.latestDebugLines.length) {
    debugConsole.textContent = t("debug_console_empty");
  }
  renderRequestPanel();
  renderChat();
  renderDeveloperTools();
}

function autosizePrompt() {
  promptInput.style.height = "auto";
  promptInput.style.height = `${Math.min(promptInput.scrollHeight, 240)}px`;
}

function makeId() {
  return `${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

function latestAssistantMessage() {
  return [...uiState.chat].reverse().find((message) => message.role === "assistant") || null;
}

function renderWelcome() {
  return `
    <article class="welcome-card">
      <p class="chat-kicker">Deagles AI</p>
      <h3>${escapeHtml(t("welcome_title"))}</h3>
      <p>${escapeHtml(t("welcome_copy"))}</p>
    </article>
  `;
}

function formatModels(message) {
  const labels = message.models || [];
  return labels.length ? labels.join(", ") : "—";
}

function formatPercent(value) {
  return `${Math.max(0, Math.min(100, Math.round(value || 0)))}%`;
}

function normalizeStage(rawStage) {
  const stageMap = {
    queued: "request_received",
    workers: "receiving_answers",
    request_received: "request_received",
    launch_models: "launch_models",
    receiving_answers: "receiving_answers",
    judge_analysis: "judge_analysis",
    final_assembly: "final_assembly",
    done: "done",
  };
  return stageMap[rawStage] || "request_received";
}

function buildInlineCodeToken(index) {
  return `@@CODE_SPAN_${index}@@`;
}

function buildBlockToken(index) {
  return `@@BLOCK_${index}@@`;
}

function renderInlineMarkdown(source) {
  const codeSpans = [];
  let text = String(source == null ? "" : source).replace(/`([^`\n]+)`/g, (_, code) => {
    const token = buildInlineCodeToken(codeSpans.length);
    codeSpans.push(`<code>${escapeHtml(code)}</code>`);
    return token;
  });

  text = escapeHtml(text);

  text = text.replace(/\[([^\]]+)\]\(([^)]+)\)/g, (_, label, url) => {
    const safeUrl = sanitizeUrl(url);
    if (!safeUrl) {
      return escapeHtml(label);
    }
    return `<a href="${escapeHtml(safeUrl)}" target="_blank" rel="noreferrer noopener">${label}</a>`;
  });

  text = text
    .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
    .replace(/__([^_]+)__/g, "<strong>$1</strong>")
    .replace(/(^|[\s(])\*([^*\n]+)\*(?=[\s).,!?:;]|$)/g, "$1<em>$2</em>")
    .replace(/(^|[\s(])_([^_\n]+)_(?=[\s).,!?:;]|$)/g, "$1<em>$2</em>");

  codeSpans.forEach((markup, index) => {
    text = text.replaceAll(buildInlineCodeToken(index), markup);
  });
  return text;
}

function splitTableRow(line) {
  return line
    .trim()
    .replace(/^\|/, "")
    .replace(/\|$/, "")
    .split("|")
    .map((cell) => cell.trim());
}

function renderMarkdown(markdown) {
  const input = String(markdown == null ? "" : markdown).replace(/\r\n?/g, "\n").trim();
  if (!input) {
    return "";
  }

  const blocks = [];
  let prepared = input.replace(/```([a-zA-Z0-9_-]+)?\n([\s\S]*?)```/g, (_, lang, code) => {
    const token = buildBlockToken(blocks.length);
    const language = lang ? ` data-lang="${escapeHtml(lang)}"` : "";
    blocks.push(
      `<pre class="markdown-code-block"><code${language}>${escapeHtml(code.replace(/\n$/, ""))}</code></pre>`,
    );
    return token;
  });

  const parts = prepared.split(/\n{2,}/).map((item) => item.trim()).filter(Boolean);
  const html = parts.map((block) => {
    const blockIndexMatch = block.match(/^@@BLOCK_(\d+)@@$/);
    if (blockIndexMatch) {
      return blocks[Number(blockIndexMatch[1])];
    }

    if (/^#{1,6}\s+/.test(block) && !block.includes("\n")) {
      const [, hashes, value] = block.match(/^(#{1,6})\s+(.+)$/) || [];
      const level = Math.min(hashes.length, 6);
      return `<h${level}>${renderInlineMarkdown(value)}</h${level}>`;
    }

    if (/^(-{3,}|\*{3,})$/.test(block)) {
      return "<hr />";
    }

    const lines = block.split("\n");
    const tableSeparator = lines[1] ? lines[1].trim() : "";
    const looksLikeTable =
      lines.length >= 2 &&
      lines.every((line) => line.includes("|")) &&
      /^\|?[\s:-]+(?:\|[\s:-]+)+\|?$/.test(tableSeparator || "");

    if (looksLikeTable) {
      const headers = splitTableRow(lines[0]);
      const rows = lines.slice(2).map(splitTableRow);
      return `
        <div class="markdown-table-wrap">
          <table>
            <thead>
              <tr>${headers.map((cell) => `<th>${renderInlineMarkdown(cell)}</th>`).join("")}</tr>
            </thead>
            <tbody>
              ${rows
                .map(
                  (row) =>
                    `<tr>${row.map((cell) => `<td>${renderInlineMarkdown(cell)}</td>`).join("")}</tr>`,
                )
                .join("")}
            </tbody>
          </table>
        </div>
      `;
    }

    if (lines.every((line) => /^\s*>\s?/.test(line))) {
      const quote = lines.map((line) => line.replace(/^\s*>\s?/, "")).join("\n");
      return `<blockquote>${renderMarkdown(quote)}</blockquote>`;
    }

    if (lines.every((line) => /^\d+\.\s+/.test(line))) {
      return `<ol>${lines
        .map((line) => line.replace(/^\d+\.\s+/, ""))
        .map((line) => `<li>${renderInlineMarkdown(line)}</li>`)
        .join("")}</ol>`;
    }

    if (lines.every((line) => /^[-*+]\s+/.test(line))) {
      return `<ul>${lines
        .map((line) => line.replace(/^[-*+]\s+/, ""))
        .map((line) => `<li>${renderInlineMarkdown(line)}</li>`)
        .join("")}</ul>`;
    }

    const paragraph = lines
      .map((line) => {
        const tokenMatch = line.match(/^@@BLOCK_(\d+)@@$/);
        if (tokenMatch) {
          return blocks[Number(tokenMatch[1])];
        }
        return renderInlineMarkdown(line);
      })
      .join("<br />");

    return `<p>${paragraph}</p>`;
  });

  return html.join("");
}

function renderPlainText(text) {
  return escapeHtml(text || "").replace(/\n/g, "<br />");
}

function getStageStateLabel(status) {
  return t("stage_statuses")[status] || t("stage_statuses").pending;
}

function getModelStateLabel(status) {
  return t("model_statuses")[status] || status;
}

function getSystemStateLabel(state) {
  return t("request_states")[state] || t("request_states").idle;
}

function getStatusTone(status) {
  if (status === "error") {
    return "error";
  }
  if (status === "done" || status === "completed" || status === "ok") {
    return "done";
  }
  if (status === "running" || status === "request_received" || status === "launch_models" || status === "receiving_answers" || status === "judge_analysis" || status === "final_assembly") {
    return "running";
  }
  return "idle";
}

function renderStageCards() {
  return REQUEST_STAGES.map((stage) => {
    const stageState = uiState.requestState.stages[stage];
    const state = stageState ? stageState.status : "pending";
    return `
      <article class="stage-card ${state}">
        <strong>${escapeHtml(t("stage_labels")[stage])}</strong>
        <span>${escapeHtml(getStageStateLabel(state))}</span>
      </article>
    `;
  }).join("");
}

function renderModelChips() {
  const models = Object.values(uiState.requestState.models);
  if (!models.length) {
    return `<div class="model-status-empty">${escapeHtml(t("no_models_active"))}</div>`;
  }

  return models
    .map(
      (model) => `
        <article class="model-status-chip ${getStatusTone(model.status)}">
          <div>
            <strong>${escapeHtml(model.label || model.model_id || "Model")}</strong>
            <span>${escapeHtml(model.provider || "")}</span>
          </div>
          <div class="model-status-meta">
            <span class="pill small">${escapeHtml(getModelStateLabel(model.status))}</span>
            ${model.latency_ms != null ? `<span>${escapeHtml(`${model.latency_ms} ms`)}</span>` : ""}
          </div>
        </article>
      `,
    )
    .join("");
}

function renderRequestPanel() {
  const systemState = uiState.requestState.hadError ? "error" : uiState.requestState.stage;
  requestStatusPill.className = `system-pill ${getStatusTone(systemState)}`;
  requestStatusPill.textContent = getSystemStateLabel(systemState);
  requestStatusText.textContent = uiState.requestState.message || t("status_waiting");
  progressFill.style.width = `${Math.max(0, Math.min(100, uiState.requestState.percent || 0))}%`;
  progressPercent.textContent = formatPercent(uiState.requestState.percent);
  progressMessage.textContent = uiState.requestState.message || t("status_waiting");
  stageList.innerHTML = renderStageCards();
  activeModelsList.innerHTML = renderModelChips();
  requestPanel.classList.remove("hidden");
}

function renderMessage(message) {
  const title = message.role === "user" ? t("user_label") : t("assistant_label");
  const confidence = message.confidence != null ? `${Math.round(message.confidence * 100)}%` : null;
  const duration = message.durationMs != null ? `${message.durationMs} ms` : null;
  const badges = [];
  if (message.status === "streaming") {
    badges.push(`<span class="pill">${escapeHtml(t("live_badge"))}</span>`);
  }
  if (message.role === "assistant" && confidence) {
    badges.push(`<span class="pill">${escapeHtml(t("confidence_badge"))}: ${escapeHtml(confidence)}</span>`);
  }
  if (message.role === "assistant" && message.models && message.models.length) {
    badges.push(`<span class="pill">${escapeHtml(t("models_badge"))}: ${escapeHtml(formatModels(message))}</span>`);
  }
  if (message.role === "assistant" && duration) {
    badges.push(`<span class="pill">${escapeHtml(t("duration_badge"))}: ${escapeHtml(duration)}</span>`);
  }

  const content =
    message.role === "assistant"
      ? renderMarkdown(message.content || "")
      : `<p>${renderPlainText(message.content || "")}</p>`;

  return `
    <div class="message-row ${message.role}">
      <article class="message-bubble">
        <div class="message-meta">
          <h3 class="message-title">${escapeHtml(title)}</h3>
          <div class="badge-row">${badges.join("")}</div>
        </div>
        <div class="message-content markdown-body">${content}</div>
        ${
          message.role === "assistant" && message.judgeSummary
            ? `
              <div class="message-footer">
                <div class="stack-list">
                  <div class="stack-item">
                    <strong>${escapeHtml(t("judge_title"))}</strong>
                    <p>${escapeHtml(message.judgeSummary)}</p>
                  </div>
                </div>
              </div>
            `
            : ""
        }
      </article>
    </div>
  `;
}

function scrollChatToBottom() {
  requestAnimationFrame(() => {
    chatThread.scrollTop = chatThread.scrollHeight;
  });
}

function renderChat() {
  if (!uiState.chat.length) {
    chatThread.innerHTML = renderWelcome();
    updateActionState();
    return;
  }
  chatThread.innerHTML = uiState.chat.map(renderMessage).join("");
  scrollChatToBottom();
  updateActionState();
}

function updateActionState() {
  const latestAssistant = latestAssistantMessage();
  const hasChat = uiState.chat.length > 0;
  stopButton.disabled = !uiState.currentStream;
  regenerateButton.disabled = !uiState.lastPrompt || Boolean(uiState.currentStream);
  copyAnswerButton.disabled = !(latestAssistant && latestAssistant.content);
  exportChatButton.disabled = !hasChat;
  submitButton.disabled = Boolean(uiState.currentStream);
}

function pushMessage(message) {
  uiState.chat.push(message);
  renderChat();
}

function updateMessage(messageId, updater) {
  const index = uiState.chat.findIndex((item) => item.id === messageId);
  if (index === -1) {
    return;
  }
  uiState.chat[index] = { ...uiState.chat[index], ...updater(uiState.chat[index]) };
  renderChat();
}

function extractModels(response) {
  const successful = (response.worker_results || []).filter((item) => item.status === "ok");
  const labels = successful.map((item) => item.label);
  if (labels.length) {
    return labels;
  }
  return (response.metadata && response.metadata.routing && response.metadata.routing.selected_model_labels) || [];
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

function renderWorkerTile(result) {
  const article = document.createElement("article");
  article.className = "worker-tile";
  const title = document.createElement("h4");
  title.textContent = `${result.label} (${result.model_id})`;
  const meta = document.createElement("p");
  meta.className = "worker-answer";
  meta.textContent = `${result.provider} • ${result.status} • ${result.latency_ms != null ? result.latency_ms : "-"} ms`;
  const body = document.createElement("pre");
  body.className = "worker-answer";
  body.textContent = result.error ? `${t("worker_error")}: ${result.error}` : result.text || t("worker_empty");
  article.append(title, meta, body);
  return article;
}

function renderRuntimeSummary() {
  runtimeSummary.innerHTML = "";
  if (!uiState.developerMode) {
    runtimeSummary.appendChild(renderKeyValueTile(t("developer_mode_label"), t("dev_disabled")));
    return;
  }
  if (!uiState.diagnostics) {
    return;
  }
  const labels = t("runtime_labels");
  const yes = t("diagnostics_yes");
  const no = t("diagnostics_no");
  const items = [
    [labels.ollama, uiState.diagnostics.executables.ollama ? yes : no],
    [labels.docker, uiState.diagnostics.executables.docker ? yes : no],
    [labels.ollama_api_reachable, uiState.diagnostics.services.ollama_api_reachable ? yes : no],
    [labels.routing_ready, uiState.diagnostics.services.routing_ready ? yes : no],
    [
      labels.local_transformers,
      uiState.diagnostics.providers &&
      uiState.diagnostics.providers.local_transformers &&
      uiState.diagnostics.providers.local_transformers.available
        ? yes
        : no,
    ],
    [labels.openrouter_configured, uiState.diagnostics.api_keys.openrouter_configured ? yes : no],
    [labels.gemini_configured, uiState.diagnostics.api_keys.gemini_configured ? yes : no],
    [labels.telegram_configured, uiState.diagnostics.api_keys.telegram_configured ? yes : no],
  ];
  items.forEach(([label, value]) => runtimeSummary.appendChild(renderKeyValueTile(label, value)));
}

function renderModelSummary() {
  modelsSummary.innerHTML = "";
  if (!uiState.developerMode) {
    modelsSummary.appendChild(renderKeyValueTile(t("developer_mode_label"), t("dev_disabled")));
    return;
  }
  if (!uiState.models) {
    return;
  }
  uiState.models.models
    .filter((item) => item.enabled)
    .forEach((model) => {
      modelsSummary.appendChild(
        renderKeyValueTile(model.label, `${model.provider} / ${model.model} / ${model.modes.join(", ")}`),
      );
    });
}

function renderHistorySummary() {
  historySummary.innerHTML = "";
  if (!uiState.developerMode) {
    historySummary.appendChild(renderKeyValueTile(t("developer_mode_label"), t("dev_disabled")));
    return;
  }
  if (!uiState.logs.length) {
    historySummary.appendChild(renderKeyValueTile(t("request_history_title"), t("history_empty")));
    return;
  }
  uiState.logs.slice(0, 8).forEach((log) => {
    historySummary.appendChild(
      renderKeyValueTile(
        `#${log.id} • ${log.mode} • ${log.duration_ms != null ? log.duration_ms : "-"} ms`,
        `${log.prompt.slice(0, 120)}\nstatus: ${log.status}, workers: ${log.successful_workers}/${log.worker_count}`,
      ),
    );
  });
}

function renderDeveloperSnapshot() {
  developerSnapshot.innerHTML = "";
  if (!uiState.developerMode) {
    developerSnapshot.appendChild(renderKeyValueTile(t("developer_mode_label"), t("dev_disabled")));
    return;
  }
  if (!uiState.latestResponse) {
    developerSnapshot.appendChild(renderKeyValueTile(t("developer_snapshot_title"), t("history_empty")));
    return;
  }
  const metadata = uiState.latestResponse.metadata || {};
  developerSnapshot.appendChild(
    renderKeyValueTile("request_id", String(metadata.request_id != null ? metadata.request_id : "-")),
  );
  developerSnapshot.appendChild(renderKeyValueTile("requested_mode", metadata.requested_mode || "-"));
  developerSnapshot.appendChild(renderKeyValueTile("effective_mode", metadata.effective_mode || "-"));
  developerSnapshot.appendChild(
    renderKeyValueTile(
      "successful_workers",
      String(metadata.successful_workers != null ? metadata.successful_workers : 0),
    ),
  );
  developerSnapshot.appendChild(renderKeyValueTile("routing", JSON.stringify(metadata.routing || {}, null, 2)));
}

function renderWorkerResults() {
  workerResults.innerHTML = "";
  if (!uiState.developerMode) {
    workerResults.appendChild(renderKeyValueTile(t("developer_mode_label"), t("dev_disabled")));
    return;
  }
  if (!uiState.latestWorkerResults.length) {
    workerResults.appendChild(renderKeyValueTile(t("workers_title"), t("history_empty")));
    return;
  }
  uiState.latestWorkerResults.forEach((result) => workerResults.appendChild(renderWorkerTile(result)));
}

function renderJudgeDetails() {
  judgeDetails.innerHTML = "";
  if (!uiState.developerMode) {
    judgeDetails.appendChild(renderKeyValueTile(t("developer_mode_label"), t("dev_disabled")));
    return;
  }
  if (!uiState.latestResponse) {
    judgeDetails.appendChild(renderKeyValueTile(t("judge_title"), t("history_empty")));
    return;
  }
  judgeDetails.appendChild(renderKeyValueTile("summary", uiState.latestResponse.judge_summary || "-"));
  judgeDetails.appendChild(
    renderKeyValueTile("confidence", `${Math.round((uiState.latestResponse.confidence || 0) * 100)}%`),
  );
  judgeDetails.appendChild(
    renderKeyValueTile("models", extractModels(uiState.latestResponse).join(", ") || "—"),
  );
}

function renderDeveloperTools() {
  developerToolsButton.classList.toggle("hidden", !uiState.developerMode);
  renderRuntimeSummary();
  renderModelSummary();
  renderHistorySummary();
  renderDeveloperSnapshot();
  renderWorkerResults();
  renderJudgeDetails();
  if (!uiState.latestDebugLines.length) {
    debugConsole.textContent = t("debug_console_empty");
  } else {
    debugConsole.textContent = uiState.latestDebugLines.join("\n");
  }
}

async function fetchDiagnostics() {
  const response = await fetch("/api/diagnostics");
  uiState.diagnostics = await response.json();
  renderDeveloperTools();
}

async function fetchModels() {
  const response = await fetch("/api/models");
  uiState.models = await response.json();
  renderDeveloperTools();
}

async function fetchRecentLogs() {
  const response = await fetch("/api/logs/recent?limit=12");
  const payload = await response.json();
  uiState.logs = payload.logs || [];
  renderDeveloperTools();
}

function openSidebar() {
  uiState.sidebarOpen = true;
  settingsSidebar.classList.add("open");
  screenOverlay.classList.remove("hidden");
  showStatus(t("status_sidebar_open"));
}

function closeSidebar() {
  uiState.sidebarOpen = false;
  settingsSidebar.classList.remove("open");
  if (!uiState.developerDrawerOpen) {
    screenOverlay.classList.add("hidden");
  }
  showStatus(t("status_sidebar_closed"));
}

function openDeveloperDrawer() {
  if (!uiState.developerMode) {
    return;
  }
  uiState.developerDrawerOpen = true;
  developerDrawer.classList.remove("hidden");
  screenOverlay.classList.remove("hidden");
}

function closeDeveloperDrawer() {
  uiState.developerDrawerOpen = false;
  developerDrawer.classList.add("hidden");
  if (!uiState.sidebarOpen) {
    screenOverlay.classList.add("hidden");
  }
}

function resetRequestState() {
  uiState.requestState = createRequestState();
  uiState.requestState.message = t("status_ready");
  renderRequestPanel();
}

function resetDeveloperState() {
  uiState.latestResponse = null;
  uiState.latestDebugLines = [];
  uiState.latestWorkerResults = [];
  uiState.latestRouting = null;
  uiState.latestJudge = null;
  resetRequestState();
  renderDeveloperTools();
}

function seedModels(models = [], labels = []) {
  models.forEach((modelId, index) => {
    if (!uiState.requestState.models[modelId]) {
      uiState.requestState.models[modelId] = {
        model_id: modelId,
        label: labels[index] || modelId,
        provider: "",
        status: "pending",
      };
    }
  });
}

function setActiveStage(stage, percent, message) {
  const normalizedStage = normalizeStage(stage);
  const stageIndex = REQUEST_STAGES.indexOf(normalizedStage);
  REQUEST_STAGES.forEach((item, index) => {
    if (uiState.requestState.stages[item] && uiState.requestState.stages[item].status === "error") {
      return;
    }
    if (normalizedStage === "done") {
      uiState.requestState.stages[item] = { status: "completed" };
      return;
    }
    if (index < stageIndex) {
      uiState.requestState.stages[item] = { status: "completed" };
      return;
    }
    if (index === stageIndex) {
      uiState.requestState.stages[item] = { status: "running" };
      return;
    }
    uiState.requestState.stages[item] = { status: "pending" };
  });
  uiState.requestState.stage = normalizedStage;
  uiState.requestState.percent = percent != null ? percent : uiState.requestState.percent;
  uiState.requestState.message = message || getSystemStateLabel(normalizedStage);
  renderRequestPanel();
}

function markRequestError(message) {
  const currentStage = normalizeStage(uiState.requestState.stage === "idle" ? "request_received" : uiState.requestState.stage);
  uiState.requestState.hadError = true;
  uiState.requestState.message = message || t("status_error");
  uiState.requestState.percent = Math.max(uiState.requestState.percent, 1);
  if (uiState.requestState.stages[currentStage]) {
    uiState.requestState.stages[currentStage] = { status: "error" };
  }
  renderRequestPanel();
}

function markRequestDone(message) {
  REQUEST_STAGES.forEach((stage) => {
    uiState.requestState.stages[stage] = { status: "completed" };
  });
  uiState.requestState.stage = "done";
  uiState.requestState.percent = 100;
  uiState.requestState.message = message || t("status_completed");
  uiState.requestState.hadError = false;
  renderRequestPanel();
}

function updateModelStatus(payload) {
  const modelId = payload.model_id || payload.modelId;
  if (!modelId) {
    return;
  }
  uiState.requestState.models[modelId] = {
    ...uiState.requestState.models[modelId],
    ...payload,
    label:
      payload.label ||
      (uiState.requestState.models[modelId] ? uiState.requestState.models[modelId].label : "") ||
      modelId,
    provider:
      payload.provider ||
      (uiState.requestState.models[modelId] ? uiState.requestState.models[modelId].provider : "") ||
      "",
    status:
      payload.status ||
      (uiState.requestState.models[modelId] ? uiState.requestState.models[modelId].status : "") ||
      "pending",
  };
  if (payload.status === "error") {
    uiState.requestState.message = payload.error || t("status_model_error");
  }
  renderRequestPanel();
}

function startAssistantDraft(prompt) {
  const assistantId = makeId();
  uiState.currentStream = { assistantId, prompt };
  pushMessage({
    id: assistantId,
    role: "assistant",
    content: "",
    status: "streaming",
    confidence: null,
    models: [],
    judgeSummary: t("status_live_answer"),
    durationMs: null,
  });
  uiState.requestState = createRequestState();
  uiState.requestState.mode = modeSelect.value;
  uiState.requestState.message = t("status_running");
  setActiveStage("request_received", 2, t("status_running"));
  return assistantId;
}

function finalizeAssistantDraft(response) {
  if (!uiState.currentStream) {
    return;
  }
  const assistantId = uiState.currentStream.assistantId;
  updateMessage(assistantId, () => ({
    content: response.final_answer,
    status: "complete",
    confidence: response.confidence,
    models: extractModels(response),
    judgeSummary: response.judge_summary,
    durationMs: response.metadata && response.metadata.duration_ms != null ? response.metadata.duration_ms : null,
  }));
  uiState.latestResponse = response;
  uiState.latestWorkerResults = response.worker_results || [];
  uiState.latestRouting = response.metadata && response.metadata.routing ? response.metadata.routing : null;
  uiState.latestJudge = {
    summary: response.judge_summary,
    confidence: response.confidence,
    model: response.judge_model,
  };
  Object.values(uiState.requestState.models).forEach((model) => {
    if (!TERMINAL_MODEL_STATUSES.has(model.status)) {
      model.status = "ok";
    }
  });
  uiState.currentStream = null;
  uiState.abortController = null;
  markRequestDone(response.judge_summary || t("status_completed"));
  renderDeveloperTools();
  updateActionState();
}

function markAssistantError(message) {
  if (!uiState.currentStream) {
    pushMessage({
      id: makeId(),
      role: "assistant",
      content: message,
      status: "error",
      confidence: 0,
      models: [],
      judgeSummary: message,
      durationMs: null,
    });
    markRequestError(message);
    return;
  }
  updateMessage(uiState.currentStream.assistantId, () => ({
    content: message,
    status: "error",
    confidence: 0,
    models: [],
    judgeSummary: message,
    durationMs: null,
  }));
  uiState.currentStream = null;
  uiState.abortController = null;
  markRequestError(message);
  updateActionState();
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
    uiState.requestState.requestId =
      event.data.request_id != null ? event.data.request_id : uiState.requestState.requestId;
    uiState.requestState.mode = event.data.mode || uiState.requestState.mode;
    seedModels(event.data.models || [], event.data.model_labels || []);
    renderRequestPanel();
    return;
  }

  if (event.event === "progress") {
    setActiveStage(event.data.stage, event.data.percent, event.data.message);
    if (event.data.stage === "judge_analysis") {
      showStatus(t("request_states").judge_analysis);
    }
    if (event.data.stage === "done") {
      showStatus(t("status_completed"));
    }
    return;
  }

  if (event.event === "model_status") {
    updateModelStatus(event.data);
    if (event.data.status === "error") {
      showStatus(event.data.error || t("status_model_error"), true);
    }
    return;
  }

  if (event.event === "answer_started") {
    showStatus(t("status_live_answer"));
    updateModelStatus({ ...event.data, status: "running" });
    setActiveStage("receiving_answers", Math.max(uiState.requestState.percent, 30), t("status_live_answer"));
    return;
  }

  if (event.event === "answer_delta") {
    if (!uiState.currentStream) {
      return;
    }
    updateMessage(uiState.currentStream.assistantId, (message) => ({
      content: `${message.content}${event.data.delta}`,
    }));
    scrollChatToBottom();
    return;
  }

  if (event.event === "worker_result") {
    uiState.latestWorkerResults = [
      ...uiState.latestWorkerResults.filter((item) => item.model_id !== event.data.model_id),
      event.data,
    ];
    updateModelStatus(event.data);
    renderDeveloperTools();
    return;
  }

  if (event.event === "debug") {
    uiState.latestDebugLines.push(`[${event.data.step}] ${JSON.stringify(event.data.payload)}`);
    renderDeveloperTools();
    return;
  }

  if (event.event === "judge") {
    uiState.latestJudge = event.data;
    renderDeveloperTools();
    return;
  }

  if (event.event === "cache_hit") {
    showStatus("Cache hit.");
    setActiveStage("done", 100, "Cache hit.");
    return;
  }

  if (event.event === "final") {
    finalizeAssistantDraft(event.data);
    showStatus(t("status_completed"));
    fetchRecentLogs().catch(() => {});
    return;
  }

  if (event.event === "error") {
    markAssistantError(event.data.detail || t("status_error"));
    showStatus(event.data.detail || t("status_error"), true);
  }
}

async function runPrompt(promptOverride = null) {
  const prompt = (promptOverride || promptInput.value).trim();
  if (!prompt) {
    return;
  }

  hideStatus();
  resetDeveloperState();
  promptInput.value = promptOverride ? prompt : "";
  autosizePrompt();

  uiState.lastPrompt = prompt;
  pushMessage({
    id: makeId(),
    role: "user",
    content: prompt,
    status: "complete",
  });
  startAssistantDraft(prompt);
  showStatus(t("status_running"));

  const payload = {
    prompt,
    mode: modeSelect.value,
    use_cache: useCache.checked,
    include_raw_outputs: developerModeToggle.checked,
    debug: debugToggle.checked,
  };
  const controller = new AbortController();
  uiState.abortController = controller;
  updateActionState();

  try {
    const response = await fetch("/api/chat/stream", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      signal: controller.signal,
    });

    if (!response.ok) {
      const data = await response.json();
      throw new Error(data.detail || t("status_error"));
    }

    await readStream(response);
  } catch (error) {
    if (error.name === "AbortError") {
      markAssistantError(t("stopped_status"));
      showStatus(t("stopped_status"));
    } else {
      markAssistantError(error.message || t("status_error"));
      showStatus(error.message || t("status_error"), true);
    }
  } finally {
    uiState.currentStream = null;
    uiState.abortController = null;
    updateActionState();
  }
}

async function executeCommand(rawInput) {
  const [command, ...rest] = rawInput.trim().split(/\s+/);
  const value = rest.join(" ").trim();

  if (command === "/clear") {
    uiState.chat = [];
    uiState.lastPrompt = "";
    resetDeveloperState();
    renderChat();
    showStatus(t("new_chat_status"));
    return true;
  }

  if (command === "/mode") {
    if (!["fast", "balanced", "deep", "local"].includes(value)) {
      throw new Error(t("command_errors").bad_mode);
    }
    modeSelect.value = value;
    return true;
  }

  if (command === "/theme") {
    setTheme(value);
    return true;
  }

  if (command === "/lang") {
    setLanguage(value);
    return true;
  }

  if (command === "/debug") {
    if (!["on", "off"].includes(value)) {
      throw new Error(t("command_errors").bad_toggle);
    }
    debugToggle.checked = value === "on";
    return true;
  }

  if (command === "/diag") {
    await fetchDiagnostics();
    setDeveloperMode(true);
    openDeveloperDrawer();
    return true;
  }

  if (command === "/models") {
    await fetchModels();
    setDeveloperMode(true);
    openDeveloperDrawer();
    return true;
  }

  if (command === "/logs") {
    await fetchRecentLogs();
    setDeveloperMode(true);
    openDeveloperDrawer();
    return true;
  }

  throw new Error(t("command_errors").unknown);
}

function copyLatestAnswer() {
  const latestAssistant = latestAssistantMessage();
  if (!(latestAssistant && latestAssistant.content)) {
    return;
  }
  navigator.clipboard.writeText(latestAssistant.content).then(() => showStatus(t("copied_status")));
}

function exportChat() {
  if (!uiState.chat.length) {
    return;
  }
  const payload = uiState.chat.map((item) => ({
    role: item.role,
    content: item.content,
    confidence: item.confidence != null ? item.confidence : null,
    models: item.models || [],
    judgeSummary: item.judgeSummary != null ? item.judgeSummary : null,
  }));
  const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = `deagles-chat-${Date.now()}.json`;
  anchor.click();
  URL.revokeObjectURL(url);
  showStatus(t("export_status"));
}

function newChat() {
  if (uiState.abortController) {
    uiState.abortController.abort();
  }
  uiState.chat = [];
  uiState.lastPrompt = "";
  promptInput.value = "";
  autosizePrompt();
  resetDeveloperState();
  renderChat();
  showStatus(t("new_chat_status"));
}

function stopGeneration() {
  if (!uiState.abortController) {
    return;
  }
  uiState.abortController.abort();
}

function regenerateLastPrompt() {
  if (!uiState.lastPrompt || uiState.currentStream) {
    return;
  }
  showStatus(t("regenerated_status"));
  runPrompt(uiState.lastPrompt).catch((error) => showStatus(error.message || t("status_error"), true));
}

async function handleSubmission(event) {
  event.preventDefault();
  const raw = promptInput.value.trim();
  if (!raw) {
    return;
  }
  try {
    if (raw.startsWith("/")) {
      const handled = await executeCommand(raw);
      if (handled) {
        promptInput.value = "";
        autosizePrompt();
        return;
      }
    }
    await runPrompt();
  } catch (error) {
    showStatus(error.message || t("status_error"), true);
  }
}

form.addEventListener("submit", handleSubmission);
promptInput.addEventListener("input", autosizePrompt);
promptInput.addEventListener("keydown", async (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
    event.preventDefault();
    await handleSubmission(event);
  }
});

newChatButton.addEventListener("click", newChat);
regenerateButton.addEventListener("click", regenerateLastPrompt);
copyAnswerButton.addEventListener("click", copyLatestAnswer);
exportChatButton.addEventListener("click", exportChat);
stopButton.addEventListener("click", stopGeneration);
developerToolsButton.addEventListener("click", openDeveloperDrawer);
settingsButton.addEventListener("click", openSidebar);
closeDeveloperButton.addEventListener("click", closeDeveloperDrawer);
openSidebarButton.addEventListener("click", openSidebar);
closeSidebarButton.addEventListener("click", closeSidebar);
screenOverlay.addEventListener("click", () => {
  closeSidebar();
  closeDeveloperDrawer();
});

languageSelect.addEventListener("change", () => {
  try {
    setLanguage(languageSelect.value);
  } catch (error) {
    showStatus(error.message, true);
  }
});

themeSelect.addEventListener("change", () => {
  try {
    setTheme(themeSelect.value);
  } catch (error) {
    showStatus(error.message, true);
  }
});

developerModeToggle.addEventListener("change", () => {
  setDeveloperMode(developerModeToggle.checked);
  showStatus(developerModeToggle.checked ? t("status_debug_on") : t("status_debug_off"));
});

function bootstrapRequestPanel() {
  resetRequestState();
}

async function bootstrap() {
  setTheme(uiState.theme);
  setDeveloperMode(uiState.developerMode);
  setLanguage(uiState.lang);
  debugConsole.textContent = t("debug_console_empty");
  bootstrapRequestPanel();
  renderChat();
  autosizePrompt();
  await Promise.all([fetchDiagnostics(), fetchModels(), fetchRecentLogs()]);
  updateActionState();
}

bootstrap().catch((error) => {
  showStatus(error.message || t("status_error"), true);
});
