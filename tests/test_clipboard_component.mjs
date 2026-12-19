import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import uploadComponent from "../src/components/clipboard_image.mjs";

class Element {
  constructor() {
    this.listeners = new Map();
    this.hidden = false;
    this.textContent = "";
    this.value = "";
    this.files = [];
    this.attributes = {};
    this.classes = new Set();
    this.classList = {
      add: name => this.classes.add(name),
      remove: name => this.classes.delete(name),
      contains: name => this.classes.has(name),
    };
  }
  addEventListener(name, callback) {
    const callbacks = this.listeners.get(name) || [];
    callbacks.push(callback);
    this.listeners.set(name, callbacks);
  }
  dispatch(name, event = {}) {
    if (!event.target) event.target = { closest: () => null };
    if (!event.preventDefault) event.preventDefault = function() { this.defaultPrevented = true; };
    if (!event.stopPropagation) event.stopPropagation = () => {};
    for (const callback of this.listeners.get(name) || []) callback(event);
    return event;
  }
  click() { this.clicked = true; }
  focus() { this.focused = true; }
  contains() { return true; }
  removeAttribute(name) { delete this.attributes[name]; }
  set src(value) { this.attributes.src = value; }
  get src() { return this.attributes.src; }
}

const selectors = [
  ".paste-zone", ".paste-input", ".paste-empty", ".paste-preview",
  ".preview-image", ".preview-fallback", ".preview-name", ".preview-type", ".upload-status",
  ".replace-image", ".remove-image", ".browse-image",
];

function setup(data = { image: null }) {
  const elements = Object.fromEntries(selectors.map(selector => [selector, new Element()]));
  const values = [];
  const parentElement = { querySelector: selector => elements[selector] };
  uploadComponent({ parentElement, data, setStateValue: (key, value) => values.push([key, value]) });
  return { elements, values };
}

const png = { name: "review.png", type: "image/png", size: 4, bytes: [137, 80, 78, 71] };

globalThis.FileReader = class {
  readAsDataURL(file) {
    this.result = `data:${file.type};base64,${Buffer.from(file.bytes).toString("base64")}`;
    this.onload();
  }
};

test("browse selection sends the selected image content to Streamlit", () => {
  const { elements, values } = setup();
  elements[".browse-image"].dispatch("click");
  assert.equal(elements[".paste-input"].clicked, true);
  elements[".paste-input"].files = [png];
  elements[".paste-input"].dispatch("change");
  assert.equal(values[0][0], "image");
  assert.equal(Buffer.from(values[0][1].data, "base64").toString("hex"), "89504e47");
  assert.equal(elements[".paste-preview"].hidden, false);
  assert.equal(elements[".preview-image"].hidden, true);
  elements[".preview-image"].dispatch("load");
  assert.equal(elements[".preview-image"].hidden, false);
  assert.equal(elements[".preview-fallback"].hidden, true);
});

test("drag and drop highlights the zone and transfers actual image bytes", () => {
  const { elements, values } = setup();
  const zone = elements[".paste-zone"];
  zone.dispatch("dragover");
  assert.equal(zone.classList.contains("is-dragging"), true);
  zone.dispatch("drop", { dataTransfer: { files: [png] } });
  assert.equal(zone.classList.contains("is-dragging"), false);
  assert.equal(Buffer.from(values[0][1].data, "base64").toString("hex"), "89504e47");
});

test("Ctrl+V image paste transfers actual clipboard image bytes", () => {
  const { elements, values } = setup();
  let prevented = false;
  elements[".paste-zone"].dispatch("paste", {
    clipboardData: {
      items: [{ type: "image/png", getAsFile: () => png }],
    },
    preventDefault() { prevented = true; },
  });
  assert.equal(prevented, true);
  assert.equal(values[0][1].name, "review.png");
  assert.equal(Buffer.from(values[0][1].data, "base64").toString("hex"), "89504e47");
});

test("remove clears the preview and the component value", () => {
  const { elements, values } = setup({ image: { ...png, data: "iVBORw==" } });
  elements[".remove-image"].dispatch("click");
  assert.equal(elements[".paste-preview"].hidden, true);
  assert.deepEqual(values, [["image", null]]);
});

test("replace reopens the picker and permits selecting the same file", () => {
  const { elements } = setup();
  elements[".paste-input"].value = "review.png";
  elements[".replace-image"].dispatch("click");
  assert.equal(elements[".paste-input"].value, "");
  assert.equal(elements[".paste-input"].clicked, true);
});

test("failed image preview shows a filename-safe fallback instead of a broken image", () => {
  const { elements } = setup();
  elements[".paste-input"].files = [png];
  elements[".paste-input"].dispatch("change");
  elements[".preview-image"].dispatch("error");
  assert.equal(elements[".preview-image"].hidden, true);
  assert.equal(elements[".preview-image"].src, undefined);
  assert.equal(elements[".preview-fallback"].hidden, false);
  assert.equal(elements[".preview-fallback"].textContent, "Preview unavailable");
  assert.equal(elements[".preview-name"].textContent, "review.png");
  assert.equal(elements[".preview-type"].textContent, "PNG · 0.00 MB");
});

test("component CSS hides flex layout children when the HTML hidden attribute is set", () => {
  const css = readFileSync(new URL("../src/components/clipboard_image.css", import.meta.url), "utf8");
  assert.match(css, /\.paste-uploader\s+\[hidden\]\s*\{\s*display:\s*none\s*!important;/);
  assert.match(css, /\.paste-zone\s*\{[^}]*min-height:\s*120px/s);
});
