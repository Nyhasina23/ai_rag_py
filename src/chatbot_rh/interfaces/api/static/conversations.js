const KEY = "chatbot-rh.conversations";
const MAX_CONVERSATIONS = 50;

/** Past conversations, most recent first. They only live in this browser. */
export function listConversations() {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY));
    return Array.isArray(saved) ? saved : [];
  } catch (error) {
    console.warn("History is unreadable", error);
    return [];
  }
}

/** Add a turn; the first question names the conversation. */
export function saveTurn(id, question, answer) {
  const all = listConversations();
  const conversation = all.find((item) => item.id === id) ?? { id, title: question, turns: [] };
  conversation.turns.push({ question, answer });
  store([conversation, ...all.filter((item) => item.id !== id)].slice(0, MAX_CONVERSATIONS));
}

export function deleteConversation(id) {
  store(listConversations().filter((item) => item.id !== id));
}

/** The chat must keep working when the browser refuses to store anything. */
function store(conversations) {
  try {
    localStorage.setItem(KEY, JSON.stringify(conversations));
  } catch (error) {
    console.warn("History could not be saved", error);
  }
}
