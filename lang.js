// Picks the page language for a visitor who lands on the site root.
// Same rules as middleware.js (which does this on the server on Vercel, from
// the visitor's IP country); here the country is guessed from the time zone.
// Order: a language the visitor chose before (switcher) > a language of the
// visitor's country that the browser also asks for > the country's main
// language > any language the browser asks for > English (the root page).
(function () {
  var BUILT = ["en", "tr", "de", "fr", "es", "it", "pt", "nl", "sv", "da", "nb", "fi", "pl", "cs", "sk", "hu", "ro", "bg", "el", "uk", "ru", "hr", "sr", "sl", "lt", "lv", "et", "ar", "he", "fa", "ur", "hi", "bn", "ta", "te", "mr", "th", "vi", "id", "ms", "fil", "zh-Hans", "zh-Hant", "ja", "ko", "kk", "az", "uz", "sw"];
  var COUNTRY = {"TR":["tr"],"AZ":["az","ru"],"DE":["de"],"AT":["de"],"LI":["de"],"CH":["de","fr","it"],"FR":["fr"],"MC":["fr"],"BE":["nl","fr","de"],"LU":["fr","de"],"ES":["es"],"AD":["es"],"MX":["es"],"AR":["es"],"CO":["es"],"PE":["es"],"CL":["es"],"VE":["es"],"EC":["es"],"GT":["es"],"CU":["es"],"BO":["es"],"DO":["es"],"HN":["es"],"PY":["es"],"SV":["es"],"NI":["es"],"CR":["es"],"PA":["es"],"UY":["es"],"PR":["es","en"],"US":["en","es"],"GB":["en"],"IE":["en"],"AU":["en"],"NZ":["en"],"CA":["en","fr"],"ZA":["en"],"IT":["it"],"SM":["it"],"VA":["it"],"PT":["pt"],"BR":["pt"],"AO":["pt"],"MZ":["pt"],"NL":["nl"],"SR":["nl"],"SE":["sv"],"FI":["fi","sv"],"AX":["sv"],"DK":["da"],"NO":["nb"],"PL":["pl"],"CZ":["cs"],"SK":["sk"],"HU":["hu"],"RO":["ro"],"MD":["ro","ru"],"BG":["bg"],"GR":["el"],"CY":["el","tr"],"UA":["uk","ru"],"RU":["ru"],"BY":["ru"],"KZ":["kk","ru"],"KG":["ru"],"TJ":["ru"],"TM":["ru"],"UZ":["uz","ru"],"HR":["hr"],"RS":["sr"],"BA":["hr","sr"],"ME":["sr"],"SI":["sl"],"LT":["lt"],"LV":["lv","ru"],"EE":["et","ru"],"SA":["ar"],"AE":["ar"],"EG":["ar"],"IQ":["ar"],"JO":["ar"],"KW":["ar"],"QA":["ar"],"BH":["ar"],"OM":["ar"],"YE":["ar"],"SY":["ar"],"LB":["ar"],"PS":["ar"],"LY":["ar"],"TN":["ar"],"DZ":["ar"],"MA":["ar"],"SD":["ar"],"MR":["ar"],"IL":["he","ar"],"IR":["fa"],"AF":["fa"],"PK":["ur","en"],"IN":["hi","en","bn","ta","te","mr"],"BD":["bn"],"LK":["ta","en"],"NP":["hi"],"TH":["th"],"VN":["vi"],"ID":["id"],"MY":["ms","en","zh-Hans","ta"],"BN":["ms"],"SG":["en","zh-Hans","ms","ta"],"PH":["fil","en"],"CN":["zh-Hans"],"TW":["zh-Hant"],"HK":["zh-Hant"],"MO":["zh-Hant"],"JP":["ja"],"KR":["ko"],"KE":["sw","en"],"TZ":["sw","en"],"UG":["sw","en"]};   // country code -> languages spoken there (first is the default)
  var TZ = {"Europe/Istanbul":"TR","Asia/Istanbul":"TR","Asia/Baku":"AZ","Europe/Berlin":"DE","Europe/Vienna":"AT","Europe/Zurich":"CH","Europe/Paris":"FR","Europe/Brussels":"BE","Europe/Luxembourg":"LU","Europe/Madrid":"ES","Atlantic/Canary":"ES","America/Mexico_City":"MX","America/Monterrey":"MX","America/Tijuana":"MX","America/Cancun":"MX","America/Argentina/Buenos_Aires":"AR","America/Buenos_Aires":"AR","America/Bogota":"CO","America/Lima":"PE","America/Santiago":"CL","America/Caracas":"VE","America/Guayaquil":"EC","America/Guatemala":"GT","America/Havana":"CU","America/La_Paz":"BO","America/Santo_Domingo":"DO","America/Tegucigalpa":"HN","America/Asuncion":"PY","America/El_Salvador":"SV","America/Managua":"NI","America/Costa_Rica":"CR","America/Panama":"PA","America/Montevideo":"UY","America/Puerto_Rico":"PR","America/New_York":"US","America/Chicago":"US","America/Denver":"US","America/Los_Angeles":"US","America/Phoenix":"US","America/Anchorage":"US","Pacific/Honolulu":"US","America/Detroit":"US","America/Toronto":"CA","America/Vancouver":"CA","America/Montreal":"CA","America/Edmonton":"CA","America/Winnipeg":"CA","America/Halifax":"CA","Europe/London":"GB","Europe/Dublin":"IE","Australia/Sydney":"AU","Australia/Melbourne":"AU","Australia/Brisbane":"AU","Australia/Perth":"AU","Australia/Adelaide":"AU","Pacific/Auckland":"NZ","Africa/Johannesburg":"ZA","Europe/Rome":"IT","Europe/Lisbon":"PT","America/Sao_Paulo":"BR","America/Fortaleza":"BR","America/Recife":"BR","America/Manaus":"BR","America/Bahia":"BR","Africa/Luanda":"AO","Africa/Maputo":"MZ","Europe/Amsterdam":"NL","Europe/Stockholm":"SE","Europe/Helsinki":"FI","Europe/Copenhagen":"DK","Europe/Oslo":"NO","Europe/Warsaw":"PL","Europe/Prague":"CZ","Europe/Bratislava":"SK","Europe/Budapest":"HU","Europe/Bucharest":"RO","Europe/Chisinau":"MD","Europe/Sofia":"BG","Europe/Athens":"GR","Asia/Nicosia":"CY","Europe/Kiev":"UA","Europe/Kyiv":"UA","Europe/Moscow":"RU","Asia/Yekaterinburg":"RU","Asia/Novosibirsk":"RU","Asia/Vladivostok":"RU","Europe/Samara":"RU","Europe/Minsk":"BY","Asia/Almaty":"KZ","Asia/Qostanay":"KZ","Asia/Aqtobe":"KZ","Asia/Bishkek":"KG","Asia/Dushanbe":"TJ","Asia/Ashgabat":"TM","Asia/Tashkent":"UZ","Asia/Samarkand":"UZ","Europe/Zagreb":"HR","Europe/Belgrade":"RS","Europe/Sarajevo":"BA","Europe/Podgorica":"ME","Europe/Ljubljana":"SI","Europe/Vilnius":"LT","Europe/Riga":"LV","Europe/Tallinn":"EE","Asia/Riyadh":"SA","Asia/Dubai":"AE","Africa/Cairo":"EG","Asia/Baghdad":"IQ","Asia/Amman":"JO","Asia/Kuwait":"KW","Asia/Qatar":"QA","Asia/Bahrain":"BH","Asia/Muscat":"OM","Asia/Aden":"YE","Asia/Damascus":"SY","Asia/Beirut":"LB","Asia/Gaza":"PS","Asia/Hebron":"PS","Africa/Tripoli":"LY","Africa/Tunis":"TN","Africa/Algiers":"DZ","Africa/Casablanca":"MA","Africa/Khartoum":"SD","Asia/Jerusalem":"IL","Asia/Tel_Aviv":"IL","Asia/Tehran":"IR","Asia/Kabul":"AF","Asia/Karachi":"PK","Asia/Kolkata":"IN","Asia/Calcutta":"IN","Asia/Dhaka":"BD","Asia/Colombo":"LK","Asia/Kathmandu":"NP","Asia/Bangkok":"TH","Asia/Ho_Chi_Minh":"VN","Asia/Saigon":"VN","Asia/Jakarta":"ID","Asia/Makassar":"ID","Asia/Jayapura":"ID","Asia/Kuala_Lumpur":"MY","Asia/Brunei":"BN","Asia/Singapore":"SG","Asia/Manila":"PH","Asia/Shanghai":"CN","Asia/Urumqi":"CN","Asia/Taipei":"TW","Asia/Hong_Kong":"HK","Asia/Macau":"MO","Asia/Tokyo":"JP","Asia/Seoul":"KR","Africa/Nairobi":"KE","Africa/Dar_es_Salaam":"TZ","Africa/Kampala":"UG"};             // IANA time zone -> country code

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
