document.addEventListener("DOMContentLoaded", function () {
  var form = document.getElementById("chatForm");
  if (!form) return;
  var input = document.getElementById("chatInput");
  var messagesEl = document.getElementById("chatMessages");
  var sendButton = document.getElementById("sendButton");
  var history = [];

  function addMessage(role, text, links) {
    var row = document.createElement("div");
    row.className = "message " + (role === "user" ? "user-message" : "assistant-message");
    var avatar = document.createElement("div");
    avatar.className = "message-avatar";
    avatar.textContent = role === "user" ? "You" : "✿";
    var body = document.createElement("div");
    body.className = "message-content";
    String(text || "").split(/\n\s*\n/).forEach(function (part) {
      var p = document.createElement("p");
      p.textContent = part;
      body.appendChild(p);
    });
    if (links && links.length) {
      var wrap = document.createElement("div");
      wrap.className = "retailer-links";
      links.forEach(function (item) {
        var a = document.createElement("a");
        a.href = item.url;
        a.target = "_blank";
        a.rel = "noopener noreferrer";
        a.textContent = "Search on " + item.name + " ↗";
        wrap.appendChild(a);
      });
      body.appendChild(wrap);
    }
    row.append(avatar, body);
    messagesEl.appendChild(row);
    messagesEl.scrollTop = messagesEl.scrollHeight;
    return row;
  }

  async function sendMessage(value) {
    var message = value.trim();
    if (!message || sendButton.disabled) return;
    addMessage("user", message);
    history.push({role:"user", content:message});
    input.value = "";
    input.style.height = "auto";
    sendButton.disabled = true;
    var typing = document.createElement("div");
    typing.className = "typing-indicator";
    typing.textContent = "LUNELLE is thinking…";
    messagesEl.appendChild(typing);
    messagesEl.scrollTop = messagesEl.scrollHeight;
    try {
      var response = await fetch("/api/chat", {
        method:"POST",
        headers:{"Content-Type":"application/json"},
        body:JSON.stringify({messages:history})
      });
      var data = await response.json();
      typing.remove();
      if (!response.ok) throw new Error(data.error || "The assistant could not respond.");
      addMessage("assistant", data.answer, data.retailers || []);
      history.push({role:"assistant", content:data.answer});
      if (history.length > 12) history = history.slice(-12);
    } catch (error) {
      typing.remove();
      addMessage("assistant", error.message || "Something went wrong. Please try again.");
      history.pop();
    } finally {
      sendButton.disabled = false;
      input.focus();
    }
  }

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    sendMessage(input.value);
  });
  input.addEventListener("input", function () {
    input.style.height = "auto";
    input.style.height = Math.min(input.scrollHeight, 120) + "px";
  });
  document.querySelectorAll(".suggestion-chip").forEach(function (button) {
    button.addEventListener("click", function () {
      sendMessage(button.getAttribute("data-prompt") || button.textContent);
    });
  });
});
