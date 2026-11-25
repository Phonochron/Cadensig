let language = "id";
const staticText = Array.from(document.querySelectorAll("[data-en]"), (element) => ({
  element, id: element.textContent, en: element.dataset.en,
}));
const dynamicText = new Map();

export function translate(id, en) {
  return language === "id" ? id : en;
}

export function setText(id, indonesian, english = indonesian) {
  dynamicText.set(id, [indonesian, english]);
  document.getElementById(id).textContent = translate(indonesian, english);
}

for (const button of document.querySelectorAll("[data-language]")) {
  button.onclick = () => {
    language = button.dataset.language;
    document.documentElement.lang = language;
    document.title = translate("Cadensig · Pola Ketik", "Cadensig · Typing Patterns");
    for (const { element, id, en } of staticText) element.textContent = translate(id, en);
    for (const [id, strings] of dynamicText) setText(id, ...strings);
    for (const option of document.querySelectorAll("[data-language]")) {
      option.setAttribute("aria-pressed", String(option === button));
    }
    document.dispatchEvent(new Event("languagechange"));
  };
}
