// Picks the page language for a visitor who lands on the site root.
// Same rules as middleware.js (which does this on the server on Vercel, from
// the visitor's IP country); here the country is guessed from the time zone.
// Order: a language the visitor chose before (switcher) > a language of the
// visitor's country that the browser also asks for > the country's main
// language > any language the browser asks for > English (the root page).
(function () {
  var BUILT = __LANGS__;
  var COUNTRY = __COUNTRY__;   // country code -> languages spoken there (first is the default)
  var TZ = __TZ__;             // IANA time zone -> country code

  function norm(tag) {
    tag = String(tag || "").replace("_", "-");
    var l = tag.toLowerCase();
    if (/^zh-(tw|hk|mo|hant)/.test(l)) return "zh-Hant";
    if (/^zh/.test(l)) return "zh-Hans";
    var base = l.split("-")[0];
    if (base === "no" || base === "nn") return "nb";
    if (base === "tl") return "fil";
    return base;
  }
  function cookie(name) {
    var m = document.cookie.match(new RegExp("(?:^|; )" + name + "=([^;]*)"));
    return m ? decodeURIComponent(m[1]) : null;
  }
  function ok(l) { return l && BUILT.indexOf(l) !== -1; }

  var chosen = null;
  try { chosen = localStorage.getItem("lang"); } catch (e) {}
  chosen = chosen || cookie("lang");
  var q = location.search.match(/[?&]lang=([\w-]+)/);
  if (q) chosen = q[1];

  var pick = null;
  if (ok(chosen)) pick = chosen;
  else {
    var browser = (navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language]).map(norm);
    var tz = "";
    try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ""; } catch (e) {}
    var spoken = COUNTRY[TZ[tz]] || [];
    for (var i = 0; i < browser.length && !pick; i++) if (spoken.indexOf(browser[i]) !== -1 && ok(browser[i])) pick = browser[i];
    if (!pick && ok(spoken[0])) pick = spoken[0];
    for (var j = 0; j < browser.length && !pick; j++) if (ok(browser[j])) pick = browser[j];
  }
  // The root URL is the English home and an hreflang target, so it is not rewritten here.
  if (ok(chosen) && chosen !== "en") location.replace(chosen + "/" + location.hash);
})();
