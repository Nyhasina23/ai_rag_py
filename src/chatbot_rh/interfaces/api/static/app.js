import { renderAnswer, renderRefusal } from "./answer.js";
import { deleteConversation, listConversations, saveTurn } from "./conversations.js";
import { element } from "./dom.js";
import { closeReader, openReader } from "./reader.js";
import { closeDrawers, showHistory } from "./sidebar.js";
import { chosenSources, showDocuments, showSources } from "./sources.js";

const $ = (id) => document.getElementById(id);
const input = $("question");
const UNREACHABLE = "Le serveur ne répond pas. Vérifiez que l’application est lancée, puis réessayez.";
let isWaiting = false;
let conversationId = null;
let contactEmail = "";

async function ask(question) {
  // Also refuses, with a message, when no document is selected.
  if (isWaiting || (input.validity.customError && !input.reportValidity())) return;
  setWaiting(true);
  conversationId ??= String(Date.now());
  closeReader({ focus: false });
  const { turn, card } = addTurn(question);
  card.append(element("p", { className: "waiting" }, "Lecture des documents…"));
  turn.scrollIntoView({ block: "start" });

  try {
    const answer = await requestAnswer(question, chosenSources());
    showAnswer(card, question, answer);
    saveTurn(conversationId, question, answer);
    refreshHistory();
  } catch (error) {
    const retry = element("button", { type: "button", className: "outline" }, "Réessayer");
    retry.onclick = () => {
      if (isWaiting) return;
      turn.remove();
      ask(question);
    };
    card.classList.add("warning");
    card.replaceChildren(element("p", {}, error.message), retry);
  } finally {
    setWaiting(false);
  }
}

function addTurn(question) {
  const card = element("div", { className: "card" });
  const avatar = element("span", { className: "avatar", ariaHidden: "true" }, "RH");
  const reply = element("div", { className: "reply" }, avatar, card);
  const turn = element("article", { className: "turn" }, element("h2", {}, question), reply);
  $("turns").append(turn);
  return { turn, card };
}

function showAnswer(card, question, answer) {
  card.classList.toggle("warning", answer.is_refusal);
  showSources(answer.citations, "Aucun passage cité pour cette réponse.");
  if (answer.is_refusal) {
    card.replaceChildren(...renderRefusal(answer, question, contactEmail));
    return;
  }
  const openSource = (citation) => {
    showSources(answer.citations);
    openReader(citation);
  };
  card.replaceChildren(...renderAnswer(answer, openSource));
}

function startNew() {
  clearThread();
  input.focus();
}

function openConversation({ id, turns }) {
  clearThread(id);
  for (const { question, answer } of turns) showAnswer(addTurn(question).card, question, answer);
  $("turns").lastElementChild?.scrollIntoView({ block: "start" });
}

function clearThread(nextId = null) {
  closeReader({ focus: false });
  closeDrawers();
  conversationId = nextId;
  $("turns").replaceChildren();
  showSources([]);
  refreshHistory();
}

function removeConversation(id) {
  deleteConversation(id);
  if (id === conversationId) startNew();
  else refreshHistory();
}

function refreshHistory() {
  showHistory(listConversations(), conversationId, { onOpen: openConversation, onDelete: removeConversation });
}

async function loadSettings() {
  try {
    const response = await fetch("/api/settings");
    if (response.ok) contactEmail = (await response.json()).hr_contact_email;
  } catch (error) {
    console.warn("Settings are unavailable: no HR contact button", error);
  }
}

async function requestAnswer(question, sources) {
  const response = await fetch("/api/questions", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, sources }),
  }).catch(() => {
    throw new Error(UNREACHABLE);
  });
  if (response.ok) return response.json();
  const { detail } = await response.json().catch(() => ({}));
  throw new Error(typeof detail === "string" ? detail : "Cette question n’a pas pu être traitée.");
}

function setWaiting(waiting) {
  isWaiting = waiting;
  // The pending answer belongs to the open conversation: do not leave it meanwhile.
  $("history").inert = waiting;
  for (const id of ["send", "new"]) $(id).disabled = waiting;
}

function fitInput() {
  input.style.height = "auto";
  input.style.height = `${input.scrollHeight}px`;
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
$("ideas").onclick = (event) => {
  const idea = event.target.closest("button");
  if (idea) ask(idea.textContent);
};
$("new").onclick = startNew;

refreshHistory();
showDocuments();
loadSettings();
