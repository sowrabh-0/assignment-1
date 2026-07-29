(() => {
  "use strict";

  const form = document.querySelector("#chat-form");
  const input = document.querySelector("#message");
  const sendButton = document.querySelector("#send");
  const messages = document.querySelector("#messages");
  const status = document.querySelector("#status");
  const historyList = document.querySelector("#history-list");
  const newChatButton = document.querySelector("#new-chat");
  const conversationTitle = document.querySelector("#conversation-title");
  const sidebar = document.querySelector("#sidebar");
  const menuToggle = document.querySelector("#menu-toggle");
  const sidebarBackdrop = document.querySelector("#sidebar-backdrop");
  const apiUrl = window.APP_CONFIG?.apiUrl;

  const activeSessionKey = "copilot-studio-rag-session";
  const sessionListKey = "copilot-studio-rag-sessions";
  const sessionPattern = /^[A-Za-z0-9._:-]{1,128}$/;
  const historyRetentionMilliseconds = 7 * 24 * 60 * 60 * 1000;
  let sessions = readSessions();
  let activeSessionId = window.localStorage.getItem(activeSessionKey);
  let loadSequence = 0;

  if (!activeSessionId || !sessionPattern.test(activeSessionId)) {
    activeSessionId = crypto.randomUUID();
  }
  ensureSession(activeSessionId);
  persistSessions();

  function readSessions() {
    try {
      const parsed = JSON.parse(window.localStorage.getItem(sessionListKey) || "[]");
      if (!Array.isArray(parsed)) {
        return [];
      }
      return parsed
        .filter((item) => item && sessionPattern.test(String(item.id || "")))
        .map((item) => ({
          id: String(item.id),
          title: String(item.title || "New conversation").slice(0, 80),
          updatedAt: Number(item.updatedAt) || 0,
        }))
        .filter(
          (item) =>
            item.updatedAt === 0 ||
            item.updatedAt >= Date.now() - historyRetentionMilliseconds,
        )
        .slice(0, 20);
    } catch {
      return [];
    }
  }

  function ensureSession(sessionId) {
    if (!sessions.some((session) => session.id === sessionId)) {
      sessions.unshift({
        id: sessionId,
        title: "New conversation",
        updatedAt: Date.now(),
      });
    }
  }

  function persistSessions() {
    sessions.sort((left, right) => right.updatedAt - left.updatedAt);
    sessions = sessions.slice(0, 20);
    window.localStorage.setItem(activeSessionKey, activeSessionId);
    window.localStorage.setItem(sessionListKey, JSON.stringify(sessions));
    renderSessionList();
  }

  function activeSession() {
    return sessions.find((session) => session.id === activeSessionId);
  }

  function titleFromMessage(message) {
    return message.length > 42 ? `${message.slice(0, 42)}…` : message;
  }

  function renderSessionList() {
    historyList.replaceChildren();
    for (const session of sessions) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "history-item";
      button.classList.toggle("active", session.id === activeSessionId);
      button.textContent = session.title;
      button.title = session.title;
      button.addEventListener("click", () => selectSession(session.id));
      historyList.appendChild(button);
    }
    conversationTitle.textContent = activeSession()?.title || "New conversation";
  }

  function setSidebar(open) {
    sidebar.classList.toggle("open", open);
    sidebarBackdrop.classList.toggle("visible", open);
    menuToggle.setAttribute("aria-expanded", String(open));
  }

  function emptyState() {
    const wrapper = document.createElement("div");
    wrapper.className = "empty-state";
    wrapper.innerHTML = `
      <span class="empty-icon" aria-hidden="true">
        <svg viewBox="0 0 24 24"><path d="M7 7.5A4.5 4.5 0 0 1 11.5 3H17v6.5A4.5 4.5 0 0 1 12.5 14H7V7.5Z"/><path d="M17 16.5A4.5 4.5 0 0 1 12.5 21H7v-7h5.5a4.5 4.5 0 0 1 4.5 2.5Z"/></svg>
      </span>
      <h2>How can I help?</h2>
      <p>Ask a focused question and get a concise answer grounded in official Copilot Studio documentation.</p>
      <div class="suggestions">
        <button class="suggestion" type="button" data-prompt="How do I create an action in Copilot Studio?">Create an action in Copilot Studio</button>
        <button class="suggestion" type="button" data-prompt="What are system topics in Copilot Studio?">Understand system topics</button>
        <button class="suggestion" type="button" data-prompt="How do knowledge sources work in Copilot Studio?">Explore knowledge sources</button>
      </div>
    `;
    for (const suggestion of wrapper.querySelectorAll(".suggestion")) {
      suggestion.addEventListener("click", () => {
        input.value = suggestion.dataset.prompt;
        resizeInput();
        input.focus();
      });
    }
    return wrapper;
  }

  function showEmptyState() {
    messages.replaceChildren(emptyState());
  }

  function safeCitations(citations) {
    if (!Array.isArray(citations)) {
      return [];
    }
    return citations.filter((citation) => {
      try {
        return new URL(citation.url).protocol === "https:";
      } catch {
        return false;
      }
    });
  }

  function addMessage(role, text, citations = [], shouldScroll = true) {
    messages.querySelector(".empty-state")?.remove();
    const article = document.createElement("article");
    article.className = `message ${role}`;

    const content = document.createElement("div");
    content.className = "message-content";
    const paragraph = document.createElement("p");
    paragraph.textContent = text;
    content.appendChild(paragraph);

    const verifiedCitations = safeCitations(citations);
    if (verifiedCitations.length > 0) {
      const list = document.createElement("ol");
      list.className = "citations";
      for (const citation of verifiedCitations) {
        const item = document.createElement("li");
        const link = document.createElement("a");
        link.href = citation.url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.textContent = citation.title || "Official source";
        item.appendChild(link);
        list.appendChild(item);
      }
      content.appendChild(list);
    }

    if (role === "assistant") {
      const avatar = document.createElement("span");
      avatar.className = "avatar";
      avatar.textContent = "AI";
      avatar.setAttribute("aria-hidden", "true");
      article.appendChild(avatar);
    }
    article.appendChild(content);
    messages.appendChild(article);

    if (shouldScroll) {
      messages.scrollTop = messages.scrollHeight;
    }
  }

  async function loadHistory() {
    const requestedSession = activeSessionId;
    const currentSequence = ++loadSequence;
    messages.replaceChildren();
    status.textContent = "Loading history…";

    if (!apiUrl || apiUrl.includes("REPLACED_BY_TERRAFORM")) {
      status.textContent = "The API URL has not been configured.";
      showEmptyState();
      return;
    }

    try {
      const response = await fetch(
        `${apiUrl}/history?sessionId=${encodeURIComponent(requestedSession)}`,
      );
      const body = await response.json();
      if (!response.ok) {
        throw new Error(body.error || "History could not be loaded.");
      }
      if (currentSequence !== loadSequence || requestedSession !== activeSessionId) {
        return;
      }

      const exchanges = body.exchanges || [];
      for (const exchange of exchanges) {
        addMessage("user", exchange.userMessage || "", [], false);
        addMessage(
          "assistant",
          exchange.assistantMessage || "",
          exchange.citations,
          false,
        );
      }
      if (!exchanges.length) {
        showEmptyState();
      } else {
        const session = activeSession();
        if (session?.title === "New conversation" && exchanges[0].userMessage) {
          session.title = titleFromMessage(exchanges[0].userMessage);
          persistSessions();
        }
        messages.scrollTop = messages.scrollHeight;
      }
      status.textContent = "";
    } catch (error) {
      if (currentSequence !== loadSequence) {
        return;
      }
      showEmptyState();
      status.textContent =
        error instanceof Error ? error.message : "History could not be loaded.";
    }
  }

  function selectSession(sessionId) {
    if (sessionId === activeSessionId) {
      setSidebar(false);
      return;
    }
    activeSessionId = sessionId;
    persistSessions();
    setSidebar(false);
    loadHistory();
  }

  function startNewChat() {
    activeSessionId = crypto.randomUUID();
    ensureSession(activeSessionId);
    persistSessions();
    status.textContent = "";
    showEmptyState();
    setSidebar(false);
    input.focus();
  }

  function updateSessionTitle(message) {
    const session = activeSession();
    if (!session) {
      return;
    }
    if (session.title === "New conversation") {
      session.title = titleFromMessage(message);
    }
    session.updatedAt = Date.now();
    persistSessions();
  }

  function resizeInput() {
    input.style.height = "auto";
    input.style.height = `${Math.min(input.scrollHeight, 128)}px`;
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const message = input.value.trim();
    if (!message || !apiUrl || apiUrl.includes("REPLACED_BY_TERRAFORM")) {
      status.textContent = apiUrl
        ? "Enter a question."
        : "The API URL has not been configured.";
      return;
    }

    const requestSession = activeSessionId;
    addMessage("user", message);
    updateSessionTitle(message);
    input.value = "";
    resizeInput();
    status.textContent = "Searching official documentation…";
    sendButton.disabled = true;

    try {
      const response = await fetch(`${apiUrl}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ sessionId: requestSession, message }),
      });
      const body = await response.json();
      if (!response.ok) {
        throw new Error(body.error || "The request failed.");
      }
      if (requestSession === activeSessionId) {
        addMessage(
          "assistant",
          body.answer || "No answer was returned.",
          body.citations,
        );
        status.textContent = "";
      }
    } catch (error) {
      status.textContent =
        error instanceof Error ? error.message : "The request failed.";
    } finally {
      sendButton.disabled = false;
      input.focus();
    }
  });

  input.addEventListener("input", resizeInput);
  input.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      form.requestSubmit();
    }
  });
  newChatButton.addEventListener("click", startNewChat);
  menuToggle.addEventListener("click", () => {
    setSidebar(!sidebar.classList.contains("open"));
  });
  sidebarBackdrop.addEventListener("click", () => setSidebar(false));

  renderSessionList();
  resizeInput();
  loadHistory();
})();
