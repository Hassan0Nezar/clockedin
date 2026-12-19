// runs in the head so the right theme is set before the page shows
const saved = localStorage.getItem("theme");
const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
const dark = saved ? saved === "dark" : prefersDark;

document.documentElement.dataset.theme = dark ? "dark" : "light";
