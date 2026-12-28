const chat = document.querySelector("#chat"),
  form = document.querySelector("form"),
  input = form.querySelector("input");
let session = "",
  busy = false;
function add(text, cls) {
  const div = document.createElement("div");
  div.className = cls;
  div.textContent = text;
  chat.append(div);
  chat.scrollTop = chat.scrollHeight;
  return div;
}
function choices(items) {
  const row = add("", "options");
  for (const item of items) {
    const btn = document.createElement("button");
    btn.textContent = item;
    btn.onclick = () => send(item);
    row.append(btn);
  }
  chat.scrollTop = chat.scrollHeight;
}
function start() {
  if (busy) return;
  session = "";
  chat.replaceChildren();
  form.reset();
  form.hidden = false;
  form.style.display = "flex";
  const intro = add("How may I help you?", "welcome");
  const p = document.createElement("p");
  p.textContent =
    "Welcome to Ashcombe & Rowe. Choose an option below or ask me about a particular property.";
  intro.append(p);
  choices(["Buy a home", "Sell a home", "Opening hours"]);
}
async function send(text) {
  if (busy || !text.trim()) return;
  busy = true;
  document.querySelector("#reset").disabled = true;
  chat.querySelector(".options")?.remove();
  add(text, "bubble mine");
  input.value = "";
  input.disabled = true;
  const reply = add("One moment…", "bubble");
  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session, text }),
    });
    if (res.status === 410)
      throw Error("This chat expired. Please select New chat.");
    if (!res.ok) throw Error("Please try again.");
    const data = await res.json();
    session = data.session;
    reply.textContent = data.reply;
    choices(data.choices);
    if (data.step === "end") form.style.display = "none";
  } catch (e) {
    reply.textContent = e.message;
    input.value = text;
  } finally {
    busy = input.disabled = document.querySelector("#reset").disabled = false;
    input.focus();
    chat.scrollTop = chat.scrollHeight;
  }
}
form.onsubmit = (e) => {
  e.preventDefault();
  send(input.value);
};
document.querySelector("#reset").onclick = start;
start();
