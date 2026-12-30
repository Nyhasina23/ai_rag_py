import { documentTitle, element } from "./dom.js";

const $ = (id) => document.getElementById(id);
const MAX_SHEETS = 5;
const pageCounts = new Map();
let current = null;
let opener = null;
let requestedUrl = null;

export async function loadLibrary() {
  const response = await fetch("/api/documents");
  if (!response.ok) throw new Error("documents");
  const documents = await response.json();
  for (const { name, pages } of documents) pageCounts.set(name, pages);

  const shown = documents.slice(0, MAX_SHEETS);
  $("sheets").replaceChildren(...shown.map((item, index) => sheet(item, index - (shown.length - 1) / 2)));
  const total = documents.length;
  $("library-note").textContent = total
    ? `${total} document${total > 1 ? "s" : ""}. Cliquez pour feuilleter.`
    : "Aucun document dans le dossier des sources.";
}

/** `offset` is the distance from the middle: sheets fan out on both sides. */
function sheet({ name, pages }, offset) {
  const title = documentTitle(name);
  const button = element(
    "button",
    { type: "button", className: "sheet" },
    element("img", { src: pageUrl(name, 1, 540), alt: "" }),
    element("span", {}, `${title}, ${pages} pages`),
  );
  button.style.setProperty("--tilt", `${offset * 5}deg`);
  button.style.setProperty("--drop", `${Math.abs(offset) * 22}px`);
  button.setAttribute("aria-label", `Feuilleter ${title}`);
  button.onclick = () => openReader({ source: name, page: 1 });
  return button;
}

export function openReader({ source, page, section, excerpt }, { focus = true } = {}) {
  if (!opener) opener = document.activeElement;
  current = { source, page, title: section ?? documentTitle(source), cited: page, excerpt };
  $("library").hidden = true;
  $("reader").hidden = false;
  showPage(page);
  if (focus) $("reader-title").focus();
}

export function closeReader({ focus = true } = {}) {
  if (!current) return;
  current = null;
  $("reader").hidden = true;
  $("library").hidden = false;
  document.querySelectorAll(".sources [aria-current]").forEach((x) => x.removeAttribute("aria-current"));
  if (focus) opener?.focus?.();
  opener = null;
}

function showPage(number) {
  current.page = number;
  const total = pageCounts.get(current.source) ?? number;
  const isCited = number === current.cited && current.excerpt;
  $("reader-title").textContent = isCited || !current.excerpt ? current.title : documentTitle(current.source);
  $("reader-source").textContent = documentTitle(current.source);
  $("position").textContent = `${number} / ${total}`;
  $("previous").disabled = number <= 1;
  $("next").disabled = number >= total;
  $("reader-error").hidden = true;
  $("reader").classList.add("loading");
  $("reader-page").alt = `Page ${number} de ${documentTitle(current.source)}`;
  showImage(pageUrl(current.source, number, 1400, isCited ? current.excerpt : ""));
}

/** Fetched rather than linked, to learn where the highlight is and scroll to it. */
async function showImage(url) {
  requestedUrl = url;
  const image = $("reader-page");
  try {
    const response = await fetch(url);
    if (!response.ok) throw new Error(response.status);
    const blob = await response.blob();
    if (requestedUrl !== url || !current) return; // another page was asked meanwhile
    URL.revokeObjectURL(image.src);
    image.src = URL.createObjectURL(blob);
    await image.decode();
    image.hidden = false;
    const top = Number(response.headers.get("X-Highlight-Top") ?? 0);
    $("reader-view").scrollTop = Math.max(0, top * image.clientHeight - $("reader-view").clientHeight / 4);
  } catch {
    if (requestedUrl !== url) return;
    image.hidden = true;
    $("reader-error").hidden = false;
  }
  $("reader").classList.remove("loading");
}

function pageUrl(source, page, width, highlight = "") {
  const parameters = new URLSearchParams({ width });
  if (highlight) parameters.set("highlight", highlight);
  return `/api/documents/${encodeURIComponent(source)}/pages/${page}?${parameters}`;
}

$("previous").onclick = () => showPage(current.page - 1);
$("next").onclick = () => showPage(current.page + 1);
$("reader-close").onclick = () => closeReader();
document.addEventListener("keydown", (event) => event.key === "Escape" && closeReader());
