import { citationTitle, documentTitle, element, iconButton } from "./dom.js";
import { listDocuments, openReader } from "./reader.js";

const $ = (id) => document.getElementById(id);
const NO_CITATION = "Les passages utilisés pour répondre s’afficheront ici.";

/** Show the passages behind an answer; each card opens the original page. */
export function showSources(citations, emptyText = NO_CITATION) {
  $("cards-note").textContent = emptyText;
  $("cards-note").hidden = citations.length > 0;
  $("cards").replaceChildren(...citations.map(card));
}

function card(citation) {
  return element(
    "button",
    { type: "button", onclick: () => openReader(citation) },
    element("strong", {}, element("b", {}, String(citation.number)), citationTitle(citation)),
    element("span", { className: "excerpt" }, `« ${citation.excerpt} »`),
    element("span", { className: "note" }, `${documentTitle(citation.source)} · voir la page ${citation.page}`),
  );
}

export async function showDocuments() {
  const note = $("documents-note");
  try {
    const documents = await listDocuments();
    $("documents").replaceChildren(...documents.map(documentRow));
    note.textContent = "Aucun document dans le dossier des sources.";
    note.hidden = documents.length > 0;
    updateFilter();
  } catch {
    note.textContent = "Les documents n’ont pas pu être chargés.";
    note.hidden = false;
  }
}

function documentRow({ name }) {
  const title = documentTitle(name);
  const box = element("input", { type: "checkbox", checked: true, value: name, onchange: updateFilter });
  const open = iconButton("open", `Ouvrir ${title}`, () => openReader({ source: name, page: 1 }));
  return element("li", {}, element("label", {}, box, element("span", {}, title)), open);
}

/** The documents to search: an empty list means all of them. */
export function chosenSources() {
  const { boxes, chosen } = readFilter();
  return chosen.length === boxes.length ? [] : chosen.map((box) => box.value);
}

function readFilter() {
  const boxes = [...$("documents").querySelectorAll("input")];
  return { boxes, chosen: boxes.filter((box) => box.checked) };
}

function updateFilter() {
  const { boxes, chosen } = readFilter();
  const total = `${boxes.length} document${boxes.length > 1 ? "s" : ""}`;
  $("status").hidden = !boxes.length;
  $("status").textContent = chosen.length === boxes.length ? `${total} consultable${boxes.length > 1 ? "s" : ""}` : `Recherche dans ${chosen.length} sur ${total}`;
  const isEmpty = boxes.length > 0 && !chosen.length;
  $("question").setCustomValidity(isEmpty ? "Cochez au moins un document dans « Rechercher dans »." : "");
}
