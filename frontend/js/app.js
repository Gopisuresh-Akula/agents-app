/* ─────────────────────────────────────────────
   Agents App — Frontend
   
   SSE event protocol:
     TOOL_META    → build tool cards in left panel
     THOUGHT      → show in trace panel
     TOOL_CALL    → highlight tool card, log call
     TOOL_RESULT  → update tool card, log result
     TOKEN        → stream final answer word-by-word
     DONE         → finalize, show step count
     ERROR        → show error message
───────────────────────────────────────────── */

const API = "http://localhost:8000";

// DOM refs
const messagesEl   = document.getElementById("messages");
const inputEl      = document.getElementById("input");
const sendBtn      = document.getElementById("sendBtn");
const toolsList    = document.getElementById("toolsList");
const traceLog     = document.getElementById("traceLog");
const clearBtn     = document.getElementById("clearBtn");

let isThinking = false;
let activeCards = {};   // tool name → card element
let currentBubble = null;
let currentStepBadge = null;
let stepCount = 0;


// ─────────────────────────────────────────────
// Load tools on startup
// ─────────────────────────────────────────────

async function loadTools() {
  try {
    const res = await fetch(`${API}/api/tools`);
    const { tools } = await res.json();
    renderToolCards(tools);
  } catch (e) {
    toolsList.innerHTML = `<div style="color:#f87171;padding:12px;font-size:12px;">
      Could not connect to backend.<br>Is it running on port 8000?
    </div>`;
  }
}

function renderToolCards(tools) {
  toolsList.innerHTML = "";
  activeCards = {};

  tools.forEach(tool => {
    const card = document.createElement("div");
    card.className = "tool-card";
    card.id = `tool-${tool.name}`;
    card.style.setProperty("--color", tool.color || "#6c63ff");
    card.innerHTML = `
      <div class="tool-card-top">
        <span class="tool-icon">${tool.icon || "🔧"}</span>
        <span class="tool-label">${tool.label || tool.name}</span>
        <span class="tool-status">idle</span>
      </div>
      <div class="tool-args"></div>
      <div class="tool-result-preview"></div>
    `;
    toolsList.appendChild(card);
    activeCards[tool.name] = card;
  });
}

function resetToolCards() {
  document.querySelectorAll(".tool-card").forEach(card => {
    card.classList.remove("active", "done");
    card.querySelector(".tool-status").textContent = "idle";
    card.querySelector(".tool-args").textContent = "";
    card.querySelector(".tool-result-preview").textContent = "";
  });
}


// ─────────────────────────────────────────────
// Chat
// ─────────────────────────────────────────────

function addMessage(role, text) {
  const msg = document.createElement("div");
  msg.className = `message ${role}`;

  const now = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  msg.innerHTML = `
    <div class="message-bubble">${formatText(text)}</div>
    <div class="message-meta">${role === "user" ? "You" : "Agent"} · ${now}</div>
  `;
  messagesEl.appendChild(msg);
  scrollToBottom();
  return msg.querySelector(".message-bubble");
}

function addTypingIndicator() {
  const msg = document.createElement("div");
  msg.className = "message assistant";
  msg.id = "typing";
  msg.innerHTML = `
    <div class="typing-indicator">
      <div class="typing-dot"></div>
      <div class="typing-dot"></div>
      <div class="typing-dot"></div>
    </div>
  `;
  messagesEl.appendChild(msg);
  scrollToBottom();
  return msg;
}

function removeTypingIndicator() {
  const el = document.getElementById("typing");
  if (el) el.remove();
}

function startAssistantMessage() {
  removeTypingIndicator();
  const msg = document.createElement("div");
  msg.className = "message assistant";
  msg.id = "streaming-msg";

  currentStepBadge = document.createElement("div");
  currentStepBadge.className = "step-badge";
  currentStepBadge.innerHTML = `<span>⚡</span><span>Thinking...</span>`;

  const bubble = document.createElement("div");
  bubble.className = "message-bubble";

  const meta = document.createElement("div");
  meta.className = "message-meta";
  meta.textContent = `Agent · ${new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}`;

  msg.appendChild(currentStepBadge);
  msg.appendChild(bubble);
  msg.appendChild(meta);
  messagesEl.appendChild(msg);
  scrollToBottom();
  return bubble;
}

function finalizeAssistantMessage(steps) {
  const msg = document.getElementById("streaming-msg");
  if (msg) {
    msg.removeAttribute("id");
    if (currentStepBadge) {
      currentStepBadge.innerHTML = `<span>✓</span><span>${steps} step${steps !== 1 ? "s" : ""}</span>`;
    }
  }
  currentBubble = null;
  currentStepBadge = null;
}


// ─────────────────────────────────────────────
// Trace panel
// ─────────────────────────────────────────────

function clearTrace() {
  traceLog.innerHTML = `<div class="trace-empty">Agent thought trace will appear here during reasoning.</div>`;
}

function addTraceEntry(type, label, content) {
  const empty = traceLog.querySelector(".trace-empty");
  if (empty) empty.remove();

  const entry = document.createElement("div");
  entry.className = `trace-entry ${type}`;
  entry.innerHTML = `
    <div class="trace-label">${label}</div>
    <div class="trace-content">${escapeHtml(content).substring(0, 300)}${content.length > 300 ? "..." : ""}</div>
  `;
  traceLog.appendChild(entry);
  traceLog.scrollTop = traceLog.scrollHeight;
}


// ─────────────────────────────────────────────
// Main send flow
// ─────────────────────────────────────────────

async function sendMessage() {
  const text = inputEl.value.trim();
  if (!text || isThinking) return;

  isThinking = true;
  sendBtn.disabled = true;
  inputEl.value = "";
  inputEl.style.height = "auto";
  stepCount = 0;

  addMessage("user", text);
  resetToolCards();
  clearTrace();
  addTypingIndicator();

  try {
    const response = await fetch(`${API}/api/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text }),
    });

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });

      const lines = buffer.split("\n");
      buffer = lines.pop();

      for (const line of lines) {
        if (!line.startsWith("data: ")) continue;
        try {
          const data = JSON.parse(line.slice(6));
          handleEvent(data);
        } catch (e) {
          // ignore malformed lines
        }
      }
    }
  } catch (e) {
    removeTypingIndicator();
    addMessage("assistant", `⚠️ Connection error: ${e.message}. Is the backend running?`);
  } finally {
    isThinking = false;
    sendBtn.disabled = false;
    inputEl.focus();
  }
}


// ─────────────────────────────────────────────
// SSE event handler
// ─────────────────────────────────────────────

function handleEvent(data) {
  switch (data.event) {

    case "TOOL_META":
      // Tools already loaded on startup; just reset cards
      break;

    case "THOUGHT":
      addTraceEntry("thought", "💭 Thought", data.text);
      break;

    case "TOOL_CALL": {
      stepCount++;
      const card = activeCards[data.tool];
      if (card) {
        // Reset all cards first
        document.querySelectorAll(".tool-card.active").forEach(c => {
          if (c !== card) {
            c.classList.remove("active");
            c.classList.add("done");
            c.querySelector(".tool-status").textContent = "done";
          }
        });
        card.classList.remove("done");
        card.classList.add("active");
        card.querySelector(".tool-status").textContent = "running...";
        const argsStr = JSON.stringify(data.args, null, 1)
          .replace(/[{}"]/g, "")
          .trim()
          .substring(0, 80);
        card.querySelector(".tool-args").textContent = argsStr;
        card.querySelector(".tool-result-preview").textContent = "";
        card.scrollIntoView({ behavior: "smooth", block: "nearest" });
      }

      const meta = data.meta || {};
      addTraceEntry("call",
        `${meta.icon || "🔧"} ${meta.label || data.tool}`,
        JSON.stringify(data.args)
      );

      // Show typing if first tool call
      if (!document.getElementById("streaming-msg")) {
        addTypingIndicator();
      }
      break;
    }

    case "TOOL_RESULT": {
      const card = activeCards[data.tool];
      if (card) {
        card.classList.remove("active");
        card.classList.add("done");
        card.querySelector(".tool-status").textContent = "done ✓";
        card.querySelector(".tool-result-preview").textContent =
          data.result.substring(0, 80) + (data.result.length > 80 ? "..." : "");
      }
      addTraceEntry("result", `✅ Result`, data.result);
      break;
    }

    case "TOKEN":
      removeTypingIndicator();
      if (!currentBubble) {
        currentBubble = startAssistantMessage();
        currentBubble._rawText = "";
      }
      currentBubble._rawText = (currentBubble._rawText || "") + data.text;
      currentBubble.innerHTML = formatText(currentBubble._rawText);
      scrollToBottom();
      break;

    case "DONE":
      // Mark remaining active cards as done
      document.querySelectorAll(".tool-card.active").forEach(c => {
        c.classList.remove("active");
        c.classList.add("done");
        c.querySelector(".tool-status").textContent = "done ✓";
      });

      finalizeAssistantMessage(data.steps || stepCount);

      if (data.warning) {
        addTraceEntry("error", "⚠️ Warning", data.warning);
      }
      break;

    case "ERROR":
      removeTypingIndicator();
      addMessage("assistant", `⚠️ Error: ${data.message}`);
      addTraceEntry("error", "❌ Error", data.message);
      break;
  }
}


// ─────────────────────────────────────────────
// Clear
// ─────────────────────────────────────────────

clearBtn.addEventListener("click", async () => {
  await fetch(`${API}/api/clear`, { method: "POST" });
  messagesEl.innerHTML = "";
  clearTrace();
  resetToolCards();

  addMessage("assistant",
    "Conversation cleared. Notes reset. I'm ready for a new task!");
});


// ─────────────────────────────────────────────
// Quick prompts
// ─────────────────────────────────────────────

document.querySelectorAll(".quick-btn").forEach(btn => {
  btn.addEventListener("click", () => {
    inputEl.value = btn.dataset.prompt;
    inputEl.focus();
    autoResize();
  });
});


// ─────────────────────────────────────────────
// Input
// ─────────────────────────────────────────────

function autoResize() {
  inputEl.style.height = "auto";
  inputEl.style.height = Math.min(inputEl.scrollHeight, 120) + "px";
}

inputEl.addEventListener("input", autoResize);

inputEl.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
});

sendBtn.addEventListener("click", sendMessage);


// ─────────────────────────────────────────────
// Helpers
// ─────────────────────────────────────────────

function scrollToBottom() {
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

function formatText(text) {
  if (!text) return "";
  // code blocks
  text = text.replace(/```[\w]*\n?([\s\S]*?)```/g,
    (_, code) => `<pre><code>${escapeHtml(code.trim())}</code></pre>`);
  // inline code
  text = text.replace(/`([^`]+)`/g,
    (_, code) => `<code>${escapeHtml(code)}</code>`);
  // bold
  text = text.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  // line breaks
  text = text.replace(/\n/g, "<br>");
  return text;
}


// ─────────────────────────────────────────────
// Init
// ─────────────────────────────────────────────

(async () => {
  await loadTools();
  clearTrace();
  addMessage("assistant",
    "Hi! I'm your AI Agent. I can calculate, run Python code, search knowledge, " +
    "track time, save notes, and convert units. What would you like me to help with?");
})();
