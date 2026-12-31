import { element, iconButton } from "./dom.js";

const $ = (id) => document.getElementById(id);
const DRAWERS = ["show-side", "show-sources"];

export function showHistory(conversations, currentId, { onOpen, onDelete }) {
  $("history").replaceChildren(
    ...conversations.map((conversation) => {
      const { id, title } = conversation;
      const open = element("button", { type: "button", className: "entry", title, onclick: () => onOpen(conversation) }, title);
      if (id === currentId) open.setAttribute("aria-current", "true");
      const remove = iconButton("cross", `Supprimer « ${title} »`, () => {
        if (confirm(`Supprimer la conversation « ${title} » ?`)) onDelete(id);
      });
      remove.classList.add("delete");
      return element("li", {}, open, remove);
    }),
  );
}

/** On narrow screens the side panels are drawers; each button is named after its class. */
export function closeDrawers() {
  document.body.classList.remove(...DRAWERS);
}

for (const name of DRAWERS) {
  $(name).onclick = () => {
    document.body.classList.add(name);
    $(name.replace("show-", "")).querySelector("button, input")?.focus();
  };
}
$("backdrop").onclick = closeDrawers;
// Escape closes one layer at a time: an open document sits above the drawers.
document.addEventListener("keydown", (event) => {
  if (event.key !== "Escape" || !$("reader").hidden) return;
  const open = DRAWERS.find((name) => document.body.classList.contains(name));
  closeDrawers();
  if (open) $(open).focus();
}, true);
