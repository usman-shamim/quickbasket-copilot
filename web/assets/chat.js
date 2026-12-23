const element = (id) => document.getElementById(id);
const loginForm = element("login");
const chat = element("chat");
const messages = element("messages");
const messageInput = element("message");
const logoutButton = element("logout");
let token = "";
let chatId = "";
let busy = false;

function showError(text = "") {
  const error = element("error");
  error.textContent = text;
  error.hidden = !text;
}

function resetChat() {
  chatId = crypto.randomUUID();
  messages.replaceChildren();
  messageInput.value = "";
}

function signOut() {
  token = "";
  resetChat();
  element("ticket-panel").hidden = true;
  element("tickets").setAttribute("aria-expanded", "false");
  element("ticket-list").replaceChildren();
  element("welcome").textContent = "";
  chat.hidden = true;
  logoutButton.hidden = true;
  loginForm.hidden = false;
  loginForm.reset();
  element("customer-id").focus();
}

async function request(path, body) {
  const headers = {};
  if (token) headers.Authorization = "Bearer " + token;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const response = await fetch("/api/" + path, {
    method: body === undefined ? "GET" : "POST",
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await response.json();
  if (!response.ok) {
    if (response.status === 401 && path !== "login") signOut();
    throw new Error(typeof data.detail === "string" ? data.detail : "QuickBasket couldn't complete that request.");
  }
  return data;
}

function appendMessage(author, text, sources = [], ticket = null) {
  const item = document.createElement("li");
  const label = document.createElement("strong");
  label.textContent = author;
  const body = document.createElement("p");
  body.textContent = text;
  item.append(label, body);
  if (sources.length) {
    const cited = document.createElement("small");
    cited.textContent = "Sources: " + sources.join(", ");
    item.append(cited);
  }
  if (ticket) {
    const status = document.createElement("small");
    status.textContent = "Ticket " + ticket.ticket_id + " · " + ticket.status;
    item.append(status);
  }
  messages.append(item);
  messages.scrollTop = messages.scrollHeight;
}

function maskPersonalData(text) {
  return text
    .replace(/[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}/gi, "[EMAIL]")
    .replace(/(?<!\d)\d{5}-\d{7}-\d(?!\d)/g, "[CNIC]")
    .replace(/(?<!\d)\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}(?!\d)/g, "[CARD]")
    .replace(/(?<![\d+])(?:\+92[\s-]?|0)3\d{2}[\s-]?\d{3}[\s-]?\d{4}(?!\d)/g, "[PHONE]");
}

loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = loginForm.querySelector("button");
  if (button.disabled) return;
  button.disabled = true;
  showError();
  try {
    const session = await request("login", Object.fromEntries(new FormData(loginForm)));
    token = session.token;
    resetChat();
    element("welcome").textContent = "Hi, " + session.name + ". How can we help?";
    loginForm.reset();
    loginForm.hidden = true;
    chat.hidden = false;
    logoutButton.hidden = false;
    messageInput.focus();
  } catch (error) {
    showError(error.message);
  } finally {
    button.disabled = false;
  }
});

async function sendMessage(text, fromComposer) {
  if (!token || busy || !text.trim()) return;
  const activeChat = chatId;
  busy = true;
  for (const id of ["send", "handover", "new-chat"]) element(id).disabled = true;
  element("typing").hidden = false;
  showError();
  try {
    const reply = await request("chat", { chat_id: activeChat, message: text });
    if (chatId === activeChat) {
      appendMessage("You", maskPersonalData(text));
      appendMessage("QuickBasket", reply.reply, reply.sources, reply.ticket);
      if (fromComposer && messageInput.value === text) messageInput.value = "";
    }
  } catch (error) {
    showError(error.message);
  } finally {
    busy = false;
    for (const id of ["send", "handover", "new-chat"]) element(id).disabled = false;
    element("typing").hidden = true;
  }
}

element("compose").addEventListener("submit", (event) => {
  event.preventDefault();
  sendMessage(messageInput.value, true);
});
element("handover").addEventListener("click", () => sendMessage("I want to talk to a person.", false));
element("new-chat").addEventListener("click", () => {
  resetChat();
  showError();
  messageInput.focus();
});
logoutButton.addEventListener("click", async () => {
  logoutButton.disabled = true;
  try {
    await request("logout", {});
    showError();
  } catch (error) {
    showError(error.message);
  } finally {
    signOut();
    logoutButton.disabled = false;
  }
});

element("tickets").addEventListener("click", async () => {
  const button = element("tickets");
  const panel = element("ticket-panel");
  if (!panel.hidden) {
    panel.hidden = true;
    button.setAttribute("aria-expanded", "false");
    return;
  }
  button.disabled = true;
  showError();
  try {
    const activeToken = token;
    const data = await request("tickets");
    if (token !== activeToken) return;
    const list = element("ticket-list");
    list.replaceChildren();
    for (const ticket of data.tickets) {
      const item = document.createElement("li");
      item.textContent = ticket.ticket_id + " · " + ticket.status + " — " + ticket.summary;
      if (ticket.staff_reply) {
        const reply = document.createElement("p");
        reply.textContent = ticket.staff_reply;
        item.append(reply);
      }
      list.append(item);
    }
    if (!data.tickets.length) {
      const empty = document.createElement("li");
      empty.textContent = "You don’t have any tickets yet.";
      list.append(empty);
    }
    panel.hidden = false;
    button.setAttribute("aria-expanded", "true");
  } catch (error) {
    showError(error.message);
  } finally {
    button.disabled = false;
  }
});
