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
// Dates in the page's language (the HTML carries them as YYYY-MM-DD for every language)
try {
  const fmt = new Intl.DateTimeFormat(document.documentElement.lang, { dateStyle: "long" });
  document.querySelectorAll("time[datetime]").forEach((t) => {
    t.textContent = fmt.format(new Date(t.getAttribute("datetime") + "T12:00:00"));
  });
} catch (e) {}
