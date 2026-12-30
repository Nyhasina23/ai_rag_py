import { renderAnswer } from "./answer.js";
import { element } from "./dom.js";
import { closeReader, loadLibrary, openReader } from "./reader.js";

const $ = (id) => document.getElementById(id);
const thread = $("thread");
const input = $("question");
const welcome = $("welcome");
const wideScreen = matchMedia("(min-width: 901px)");
const UNREACHABLE = "Le serveur ne répond pas. Vérifiez que l’application est lancée, puis réessayez.";
let isWaiting = false;

async function ask(question) {
  if (isWaiting) return;
  setWaiting(true);
  welcome.remove();
  document.body.classList.add("chatting");
  $("reset").hidden = false;

  const body = element("div", {}, element("p", { className: "waiting" }, element("span", {}, "Lecture des documents…")));
  const turn = element("article", { className: "turn" }, element("h2", {}, question), body);
  thread.append(turn);
  turn.scrollIntoView({ block: "start" });

  try {
    const answer = await requestAnswer(question);
    const openSource = (citation, options) => {
      markCurrent(turn, citation.number);
      openReader(citation, options);
    };
    body.replaceChildren(...renderAnswer(answer, openSource));
    if (!turn.isConnected) return;
    // Show the evidence at once where there is room for it, without moving the focus.
    if (!answer.citations.length) closeReader({ focus: false });
    else if (wideScreen.matches) openSource(answer.citations[0], { focus: false });
  } catch (error) {
    const retry = element("button", { type: "button", className: "quiet" }, "Réessayer");
    retry.onclick = () => {
      if (isWaiting) return;
      turn.remove();
      ask(question);
    };
    body.replaceChildren(element("p", {}, error.message), retry);
  } finally {
    setWaiting(false);
  }
}

async function requestAnswer(question) {
  const response = await fetch("/api/questions", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  }).catch(() => {
    throw new Error(UNREACHABLE);
  });
  if (response.ok) return response.json();
  const { detail } = await response.json().catch(() => ({}));
  throw new Error(typeof detail === "string" ? detail : "Cette question n’a pas pu être traitée.");
}

function markCurrent(turn, number) {
  document.querySelectorAll(".sources [aria-current]").forEach((x) => x.removeAttribute("aria-current"));
  turn.querySelector(`.sources [data-number="${number}"]`)?.setAttribute("aria-current", "true");
}

function setWaiting(waiting) {
  isWaiting = waiting;
  $("send").disabled = waiting;
}

function fitInput() {
  input.style.height = "auto";
  input.style.height = `${input.scrollHeight + 3}px`;
}

$("ask").onsubmit = (event) => {
  event.preventDefault();
  const question = input.value.trim();
  if (question.length < 2 || isWaiting) return;
  input.value = "";
  fitInput();
  ask(question);
};
input.oninput = fitInput;
input.onkeydown = (event) => {
  if (event.key !== "Enter" || event.shiftKey || event.isComposing) return;
  event.preventDefault();
  $("ask").requestSubmit();
};
$("ideas").onclick = (event) => event.target.closest("button") && ask(event.target.textContent);
$("reset").onclick = () => {
  closeReader();
  thread.replaceChildren(welcome);
  document.body.classList.remove("chatting");
  $("reset").hidden = true;
  input.focus();
};

loadLibrary().catch(() => ($("library-note").textContent = "Les documents n’ont pas pu être chargés."));
