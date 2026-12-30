import { documentTitle, element } from "./dom.js";

const INLINE = /(\*\*[^*]+\*\*|\[\d+(?:\s*,\s*\d+)*\])/;
const BULLET = /^\s*(?:[*•-]|\d+[.)])\s+/;

/** Show an answer with clickable references; `openSource` receives a citation. */
export function renderAnswer(answer, openSource) {
  if (answer.is_refusal) return [renderRefusal(answer.text)];
  const byNumber = new Map(answer.citations.map((citation) => [citation.number, citation]));
  const blocks = renderText(answer.text, (number) => {
    const citation = byNumber.get(number);
    if (!citation) return "";
    const button = element("button", { type: "button", className: "reference" }, String(number));
    button.setAttribute("aria-label", `Voir la source ${number}`);
    button.onclick = () => openSource(citation);
    return button;
  });
  if (!answer.citations.length) {
    blocks.push(element("p", { className: "refusal" }, "Cette réponse ne cite aucune source : à vérifier auprès du service RH."));
    return blocks;
  }
  return [...blocks, renderSources(answer.citations, openSource)];
}

function renderRefusal(text) {
  return element(
    "div",
    { className: "refusal" },
    element("p", {}, text),
    element("p", {}, "Aucun passage des documents ne répond à cette question."),
  );
}

function renderSources(citations, openSource) {
  const items = citations.map((citation) => {
    const title = documentTitle(citation.source);
    const button = element(
      "button",
      { type: "button" },
      element("b", {}, String(citation.number)),
      element("span", {}, element("strong", {}, citation.section ?? title), citation.section ? element("small", {}, title) : ""),
      element("span", { className: "where" }, `page ${citation.page}`),
    );
    button.dataset.number = citation.number;
    button.onclick = () => openSource(citation);
    return element("li", {}, button);
  });
  return element("ul", { className: "sources" }, ...items);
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
