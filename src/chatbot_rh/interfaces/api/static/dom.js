/** Create an element. Text is never parsed as HTML: answers come from an LLM. */
export function element(tag, properties = {}, ...children) {
  const node = Object.assign(document.createElement(tag), properties);
  node.append(...children);
  return node;
}

/** File names are the only titles we have: make them readable. */
export function documentTitle(name) {
  const title = name.replace(/\.pdf$/i, "").replace(/[_-]+/g, " ");
  return title.charAt(0).toUpperCase() + title.slice(1);
}
