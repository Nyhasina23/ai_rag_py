import { citationTitle, documentTitle, element, icon, iconButton } from "./dom.js";

const INLINE = /(\*\*[^*]+\*\*|\[\d+(?:\s*,\s*\d+)*\])/;
const BULLET = /^\s*(?:[*•-]|\d+[.)])\s+/;

/** Show an answer with clickable references; `openSource` receives a citation. */
export function renderAnswer(answer, openSource) {
  const byNumber = new Map(answer.citations.map((citation) => [citation.number, citation]));
  const blocks = renderText(answer.text, (number) => {
    const citation = byNumber.get(number);
    if (!citation) return "";
    const button = element("button", { type: "button", className: "reference", onclick: () => openSource(citation) }, `[${number}]`);
    button.setAttribute("aria-label", `Voir la source ${number}`);
    return button;
  });
  if (answer.citations.length) blocks.push(renderChips(answer.citations, openSource));
  else blocks.push(element("p", { className: "note" }, "Aucune source citée : à vérifier auprès de l’équipe RH."));
  // Browsers only give access to the clipboard on localhost or over HTTPS.
  if (navigator.clipboard) blocks.push(element("div", { className: "actions" }, copyButton(answer)));
  return blocks;
}

/** A refusal offers to pass the question on, when a contact is configured. */
export function renderRefusal(answer, question, contactEmail) {
  const blocks = [element("p", {}, answer.text)];
  if (contactEmail) {
    const parameters = `subject=${encodeURIComponent("Question RH")}&body=${encodeURIComponent(question)}`;
    const href = `mailto:${encodeURIComponent(contactEmail)}?${parameters}`;
    blocks.push(element("a", { className: "outline", href }, "Contacter l’équipe RH"));
  }
  return blocks;
}

function renderChips(citations, openSource) {
  const chips = citations.map((citation) =>
    element("button", { type: "button", onclick: () => openSource(citation) }, icon("document"), citationTitle(citation)),
  );
  return element("div", { className: "chips" }, ...chips);
}

function copyButton({ text, citations }) {
  const sources = citations.map((c) => `[${c.number}] ${citationTitle(c)}, ${documentTitle(c.source)}, page ${c.page}`);
  const button = iconButton("copy", "Copier la réponse", async () => {
    try {
      await navigator.clipboard.writeText([text, ...sources].join("\n"));
      button.replaceChildren(icon("check"));
      button.title = "Réponse copiée";
    } catch {
      button.title = "La copie a été refusée par le navigateur";
    }
    button.setAttribute("aria-label", button.title);
  });
  return button;
}

/** The LLM writes light Markdown: paragraphs, lists and bold text. */
function renderText(text, reference) {
  const blocks = [];
  let list = null;
  for (const line of text.split("\n")) {
    if (!line.trim()) continue;
    const content = inline(line.replace(BULLET, "").replace(/^#+\s*/, ""), reference);
    if (!BULLET.test(line)) {
      list = null;
      blocks.push(element("p", {}, ...content));
      continue;
    }
    if (!list) blocks.push((list = element("ul")));
    list.append(element("li", {}, ...content));
  }
  return blocks;
}

function inline(line, reference) {
  return line.split(INLINE).flatMap((part) => {
    if (/^\*\*.+\*\*$/.test(part)) return inline(part.slice(2, -2), reference).map((x) => element("strong", {}, x));
    if (/^\[\d/.test(part)) return part.match(/\d+/g).map((number) => reference(Number(number)));
    return part;
  });
}
