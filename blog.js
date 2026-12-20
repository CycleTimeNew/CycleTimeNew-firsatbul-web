// Blog pages: the language menu remembers the choice, like the home page's menu.
const langSelect = document.getElementById("langSelect");
if (langSelect) {
  langSelect.addEventListener("change", () => {
    const opt = langSelect.selectedOptions[0];
    try { localStorage.setItem("lang", opt.dataset.lang); } catch (e) {}
    document.cookie = `lang=${opt.dataset.lang}; path=/; max-age=31536000; samesite=lax`;
    location.href = opt.value;
  });
}
const year = document.getElementById("year");
if (year) year.textContent = new Date().getFullYear();
