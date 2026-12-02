try {
  document.documentElement.dataset.theme =
    localStorage.getItem("grid-theme") || "system";
} catch {
  document.documentElement.dataset.theme = "system";
}
