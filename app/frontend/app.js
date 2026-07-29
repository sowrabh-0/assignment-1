(() => {
  "use strict";

  const form = document.querySelector("#chat-form");
  const input = document.querySelector("#message");
  const sendButton = document.querySelector("#send");
  const messages = document.querySelector("#messages");
  const status = document.querySelector("#status");
  const apiUrl = window.APP_CONFIG?.apiUrl;

  const sessionStorageKey = "copilot-studio-rag-session";
  let sessionId = window.localStorage.getItem(sessionStorageKey);
  if (!sessionId) {
    sessionId = crypto.randomUUID();
    window.localStorage.setItem(sessionStorageKey, sessionId);
  }

  function addMessage(role, text, citations = []) {
    const article = document.createElement("article");
    article.className = `message ${role}`;

    const paragraph = document.createElement("p");
    paragraph.textContent = text;
    article.appendChild(paragraph);

    const safeCitations = citations.filter((citation) => {
      try {
        return new URL(citation.url).protocol === "https:";
      } catch {
        return false;
      }
    });

    if (safeCitations.length > 0) {
      const list = document.createElement("ol");
      list.className = "citations";
      for (const citation of safeCitations) {
        const item = document.createElement("li");
        const link = document.createElement("a");
        link.href = citation.url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.textContent = citation.title || "Official source";
        item.appendChild(link);
        list.appendChild(item);
      }
      article.appendChild(list);
    }

    messages.appendChild(article);
    messages.scrollTop = messages.scrollHeight;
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

    addMessage("user", message);
    input.value = "";
    status.textContent = "";
    sendButton.disabled = true;

    try {
      const response = await fetch(`${apiUrl}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ sessionId, message }),
      });

      const body = await response.json();
      if (!response.ok) {
        throw new Error(body.error || "The request failed.");
      }

      addMessage("assistant", body.answer || "No answer was returned.", body.citations);
    } catch (error) {
      status.textContent =
        error instanceof Error ? error.message : "The request failed.";
    } finally {
      sendButton.disabled = false;
      input.focus();
    }
  });
})();
