// Dark is the family's default; the choice is this browser's.
const KEY = "silver-theme";

export function currentTheme() {
  return document.documentElement.dataset.theme === "light" ? "light" : "dark";
}

export function setTheme(theme) {
  if (theme === "light") document.documentElement.dataset.theme = "light";
  else delete document.documentElement.dataset.theme;
  try { localStorage.setItem(KEY, theme); } catch { /* it lasts until the page closes */ }
}

try { if (localStorage.getItem(KEY) === "light") document.documentElement.dataset.theme = "light"; } catch { /* dark */ }
