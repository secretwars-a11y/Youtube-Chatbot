const $ = (id) => document.getElementById(id);
const thread = $("thread");
const question = $("question");
const askButton = $("ask-form").querySelector("button");
let videoId = null;
let transcript = "";
const history = []; // kept in the browser because the server is stateless
let busy = false;

function post(url, body) {
  return fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text) node.textContent = text;
  return node;
}

// Minimal Markdown (paragraphs, lists, headings, bold, code).
// Builds DOM nodes and never uses innerHTML, so model output can't inject markup.
function inline(parent, text) {
  for (const part of text.split(/(\*\*[^*]+\*\*|`[^`]+`)/)) {
    if (part.startsWith("**") && part.endsWith("**")) parent.append(element("strong", "", part.slice(2, -2)));
    else if (part.startsWith("`") && part.endsWith("`")) parent.append(element("code", "", part.slice(1, -1)));
    else parent.append(part);
  }
}

function render(target, markdown) {
  target.replaceChildren();
  let list = null;
  for (const line of markdown.split("\n")) {
    const item = line.match(/^\s*(?:([-*])|(\d+)\.)\s+(.*)/);
    const heading = line.match(/^#{1,6}\s+(.*)/);
    if (item) {
      const tag = item[1] ? "ul" : "ol";
      if (list?.localName !== tag) {
        list = element(tag);
        if (tag === "ol") list.start = Number(item[2]);
        target.append(list);
      }
      const li = element("li");
      inline(li, item[3]);
      list.append(li);
    } else if (line.trim()) {
      list = null;
      const block = element(heading ? "h4" : "p");
      inline(block, heading ? heading[1] : line);
      target.append(block);
    }
  }
}

$("load-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = event.target.querySelector("button");
  const status = $("load-status");
  button.disabled = true;
  status.className = "status";
  status.textContent = "Reading the captions and building the index…";

  try {
    const response = await post("/api", { action: "load", video: $("video").value, transcript: $("transcript").value });
    const data = await response.json();
    if (data.needsTranscript) {
      $("paste").open = true;
      $("transcript").focus();
      throw new Error(`${data.error} Paste the transcript below instead.`);
    }
    if (!response.ok) throw new Error(data.error);
    ({ videoId, transcript } = data);
    $("player").src = `https://www.youtube-nocookie.com/embed/${data.videoId}`;
    $("landing").hidden = true;
    $("workspace").hidden = false;
    $("reset").hidden = false;
    question.focus();
  } catch (error) {
    status.className = "status error";
    status.textContent = error.message || "Couldn't reach the server.";
  } finally {
    button.disabled = false;
  }
});

async function ask(text) {
  if (busy || !text) return;
  busy = askButton.disabled = true;
  $("starters").hidden = true;
  question.value = "";

  const turn = element("article", "turn");
  const answer = element("div", "answer pending");
  turn.append(element("h3", "", text), answer);
  thread.append(turn);
  thread.scrollTop = thread.scrollHeight;

  try {
    const response = await post("/api", { action: "ask", videoId, transcript, question: text, history });
    if (!response.ok) throw new Error((await response.json()).error);

    const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
    let buffer = "", full = "", finished = false;
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += value;
      const lines = buffer.split("\n");
      buffer = lines.pop(); // keep any half-received line for later
      for (const line of lines) {
        const data = JSON.parse(line);
        if (data.error) throw new Error(data.error);
        if (data.done) finished = true;
        if (!data.text) continue;
        // Follow the answer only if the reader hasn't scrolled up
        const atBottom = thread.scrollHeight - thread.scrollTop - thread.clientHeight < 80;
        full += data.text;
        answer.classList.remove("pending");
        render(answer, full);
        if (atBottom) thread.scrollTop = thread.scrollHeight;
      }
    }
    if (!finished) throw new Error("The answer was cut off. Please try again.");
    history.push([text, full]);
    if (history.length > 6) history.shift();
  } catch (error) {
    answer.className = "answer error";
    answer.textContent = error.message || "Couldn't reach the server.";
    question.value ||= text;
  } finally {
    busy = askButton.disabled = false;
    question.focus();
  }
}

$("ask-form").addEventListener("submit", (event) => {
  event.preventDefault();
  ask(question.value.trim());
});

question.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    ask(question.value.trim());
  }
});

$("starters").addEventListener("click", (event) => {
  if (event.target.localName === "button") ask(event.target.textContent);
});

// A reload is the simplest way to clear the player, thread and history together
$("reset").addEventListener("click", () => location.reload());
