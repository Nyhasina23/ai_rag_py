const ICONS = {
  document: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/>',
  copy: '<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
  check: '<path d="M5 12l5 5L20 7"/>',
  cross: '<path d="M6 6l12 12M18 6L6 18"/>',
  open: '<path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',
};

/** Create an element. Text is never parsed as HTML: answers come from an LLM. */
export function element(tag, properties = {}, ...children) {
  const node = Object.assign(document.createElement(tag), properties);
  node.append(...children);
  return node;
}

export function icon(name) {
  const template = element("template", { innerHTML: `<svg viewBox="0 0 24 24" aria-hidden="true">${ICONS[name]}</svg>` });
  return template.content.firstChild;
}

/** A button showing only an icon: its label is read aloud and shown on hover. */
export function iconButton(name, label, onclick) {
  const button = element("button", { type: "button", className: "icon", title: label, onclick }, icon(name));
  button.setAttribute("aria-label", label);
  return button;
}

/** File names are the only titles we have: make them readable. */
export function documentTitle(name) {
  const title = name.replace(/\.pdf$/i, "").replace(/[_-]+/g, " ");
  return title.charAt(0).toUpperCase() + title.slice(1);
}

export function citationTitle({ section, source }) {
  return section ?? documentTitle(source);
}
