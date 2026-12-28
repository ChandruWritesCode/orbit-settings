
// The widget catalogue as plain data. The library panel, the inspector, the
// store's defaults and the tests all read this one list, so a new module is a
// QML file in ../widgets plus one entry here; no editor code changes.
//
// Every option becomes a control in the inspector:
//   toggle   on / off
//   select   one of `choices` ({ v, label })
//   range    a slider, min..max in `step`s
//   color    a theme colour token or a fixed swatch
//   text     one line
//   when: { key, eq }  shows the option only while another option has that value
//   lines    several lines
//   place    a country + city picker (Open-Meteo); the value is { name, lat, lon, … } or null
// Labels are { en, tr } pairs (see T).

function T(en, tr) {
    return { en: en, tr: tr || en };
}

var colorTokens = [
    { v: "primary",   label: T("Primary", "Birincil") },
    { v: "secondary", label: T("Secondary", "İkincil") },
    { v: "text",      label: T("Text", "Yazı") },
    { v: "muted",     label: T("Muted", "Soluk") }
];

// Fixed swatches offered next to the theme tokens.
var colorSwatches = ["#e0a458", "#e5484d", "#6ab0f3", "#c39bd3", "#5cc8b4"];

var categories = [
    { id: "clock",  name: T("Clock", "Saat") },
    { id: "system", name: T("System", "Sistem") },
    { id: "media",  name: T("Media & tools", "Medya ve araçlar") }
];

// The looks a widget can be drawn in. One is chosen for the whole desktop in
// Settings and a widget may override it with its own "Look" appearance option.
// Widgets read `family` (DwcWidget) and the shared controls and DText follow it,
// so a module does not need a version of itself per look.
var families = ["std", "mono", "dots", "term", "poster"];
var familyChoices = [
    { v: "std",    label: T("Standard", "Standart") },
    { v: "mono",   label: T("Mono", "Mono") },
    { v: "dots",   label: T("Dots", "Nokta") },
    { v: "term",   label: T("Terminal", "Terminal") },
    { v: "poster", label: T("Poster", "Poster") }
];

// Options every widget has; stored per widget under `st`.
var styleOptions = [
    { key: "family", type: "select", label: T("Look", "Görünüm"), def: "auto",
      choices: [{ v: "auto", label: T("Follow desktop", "Masaüstünü izle") }].concat(familyChoices) },
    { key: "background", type: "toggle", label: T("Background", "Arka plan"), def: true },
    { key: "bgOpacity",  type: "range",  label: T("Opacity", "Opaklık"), def: 0.85, min: 0, max: 1, step: 0.05 },
    { key: "radius",     type: "range",  label: T("Radius", "Yarıçap"), def: 16, min: 0, max: 32, step: 1 },
    { key: "padding",    type: "range",  label: T("Padding", "Dolgu"), def: 14, min: 0, max: 32, step: 1 },
    { key: "shadow",     type: "toggle", label: T("Shadow", "Gölge"), def: true },
    { key: "border",     type: "toggle", label: T("Outline", "Çerçeve"), def: false }
];

var fmtChoices = [
    { v: "24", label: T("24 hour", "24 saat") },
    { v: "12", label: T("12 hour", "12 saat") }
];
var dateChoices = [
    { v: "none",  label: T("None", "Yok") },
    { v: "short", label: T("Short", "Kısa") },
    { v: "long",  label: T("Long", "Uzun") }
];
var intervalChoices = [
    { v: 1, label: T("1 s", "1 sn") },
    { v: 2, label: T("2 s", "2 sn") },
    { v: 5, label: T("5 s", "5 sn") }
];

function color(key, def, label, when) {
    var o = { key: key, type: "color", label: label || T("Colour", "Renk"), def: def };
    if (when)
        o.when = when;
    return o;
}

var modules = [
    {
        type: "orbit-phone", category: "media", name: T("Phone · GSConnect", "Telefon · GSConnect"),
        sizes: ["M","W"], size: "M", interactive: true, source: "widgets/OrbitPhone.qml",
        opts: [color("color","primary"),
            { key:"shortcut", type:"select", label:T("Quick action","Kısayol"), def:"sms", choices:[
                {v:"sms",label:T("Messages","Mesajlar")}, {v:"share",label:T("Send files","Dosya gönder")},
                {v:"clipboardPush",label:T("Push clipboard","Panoyu gönder")} ] }]
    },
    {
        type: "phone-media", category: "media", name: T("Phone media", "Telefon medyası"),
        sizes: ["M","W"], size: "M", interactive: true, source: "widgets/PhoneMedia.qml",
        opts: [color("color","secondary")]
    },
    // ---- clocks ----
    {
        type: "clock-led", category: "clock", name: T("LED pixel", "LED piksel"),
        sizes: ["M", "L", "W"], size: "M", interactive: false, source: "widgets/ClockLed.qml",
        opts: [
            { key: "design", type: "select", label: T("Style", "Stil"), def: "classic", choices: [
                { v: "classic", label: T("Classic", "Klasik") },
                { v: "ring",    label: T("Ring", "Halka") },
                { v: "strip",   label: T("Day strip", "Gün şeridi") }
            ] },
            { key: "ringOf",  type: "select", label: T("Ring shows", "Halka neyi gösterir"), def: "seconds",
              when: { key: "design", eq: "ring" }, choices: [
                { v: "seconds", label: T("Seconds", "Saniyeyi") },
                { v: "minutes", label: T("Minutes of the hour", "Saatin dakikasını") }
            ] },
            { key: "format",  type: "select", label: T("Format", "Biçim"), def: "24", choices: fmtChoices },
            { key: "seconds", type: "toggle", label: T("Seconds", "Saniye"), def: false },
            { key: "date",    type: "select", label: T("Date", "Tarih"), def: "short", choices: dateChoices,
              when: { key: "design", eq: ["classic", "ring"] } },
            color("color", "primary")
        ]
    },
    {
        type: "clock-analog", category: "clock", name: T("Analog", "Analog"),
        sizes: ["S", "M", "L"], size: "S", interactive: false, source: "widgets/ClockAnalog.qml",
        opts: [
            { key: "seconds", type: "toggle", label: T("Second hand", "Saniye ibresi"), def: false },
            { key: "ticks",   type: "select", label: T("Ticks", "Çizgiler"), def: "all", choices: [
                { v: "none", label: T("None", "Yok") },
                { v: "quarters", label: T("Quarters", "Çeyrekler") },
                { v: "all", label: T("All", "Hepsi") }
            ] },
            { key: "date",    type: "toggle", label: T("Date", "Tarih"), def: true },
            color("color", "text"),
            color("accent", "primary", T("Accent", "Vurgu"))
        ]
    },
    {
        type: "clock-serif", category: "clock", name: T("Serif", "Serif"),
        sizes: ["M", "L", "W"], size: "M", interactive: false, source: "widgets/ClockSerif.qml",
        opts: [
            { key: "format", type: "select", label: T("Format", "Biçim"), def: "24", choices: fmtChoices },
            { key: "date",   type: "select", label: T("Date", "Tarih"), def: "long", choices: dateChoices },
            color("color", "text")
        ]
    },
    {
        type: "clock-poster", category: "clock", name: T("Poster", "Poster"),
        sizes: ["M", "L", "W"], size: "W", interactive: false, source: "widgets/ClockPoster.qml",
        style: { background: false, shadow: false },
        opts: [
            { key: "design",   type: "select", label: T("Style", "Stil"), def: "classic", choices: [
                { v: "classic", label: T("Classic", "Klasik") },
                { v: "cut",     label: T("Cut letters", "Kesik harfler") },
                { v: "sign",    label: T("Sign", "Afiş") }
            ] },
            { key: "format",   type: "select", label: T("Format", "Biçim"), def: "24", choices: fmtChoices },
            { key: "spacing",  type: "select", label: T("Letter spacing", "Harf aralığı"), def: "wide",
              when: { key: "design", eq: ["classic", "cut"] }, choices: [
                { v: "tight",  label: T("Tight", "Dar") },
                { v: "normal", label: T("Normal", "Normal") },
                { v: "wide",   label: T("Wide", "Geniş") }
            ] },
            { key: "showDate", type: "toggle", label: T("Date", "Tarih"), def: true },
            { key: "showTime", type: "toggle", label: T("Time", "Saat"), def: true },
            { key: "seconds",  type: "toggle", label: T("Seconds", "Saniye"), def: false,
              when: { key: "design", eq: "sign" } },
            color("color", "text"),
            color("accent", "secondary", T("Accent", "Vurgu"), { key: "design", eq: "sign" })
        ]
    },
    {
        type: "clock-mono", category: "clock", name: T("Mono + seconds", "Mono + saniye"),
        sizes: ["S", "M"], size: "M", interactive: false, source: "widgets/ClockMono.qml",
        opts: [
            { key: "format",  type: "select", label: T("Format", "Biçim"), def: "24", choices: fmtChoices },
            { key: "seconds", type: "toggle", label: T("Seconds", "Saniye"), def: true },
            { key: "bar",     type: "toggle", label: T("Second bar", "Saniye çubuğu"), def: true },
            { key: "date",    type: "select", label: T("Date", "Tarih"), def: "short", choices: dateChoices },
            color("color", "primary")
        ]
    },
    {
        type: "clock-world", category: "clock", name: T("World clock", "Dünya saati"),
        sizes: ["M", "L"], size: "M", interactive: false, source: "widgets/ClockWorld.qml",
        opts: [
            { key: "zones",  type: "text", label: T("Time zones", "Saat dilimleri"), def: "Europe/London,Asia/Tokyo,America/New_York",
              hint: T("IANA names, comma separated", "IANA adları, virgülle ayır") },
            { key: "format", type: "select", label: T("Format", "Biçim"), def: "24", choices: fmtChoices },
            color("color", "primary")
        ]
    },

    // ---- system ----
    {
        type: "battery-power", category: "system", name: T("Battery power", "Pil gücü"),
        sizes: ["M"], size: "M", interactive: false, source: "widgets/BatteryPower.qml",
        opts: [color("color", "primary")]
    },
    {
        type: "cpu-graph", category: "system", name: T("CPU graph", "CPU grafik"),
        sizes: ["S", "M", "L"], size: "M", interactive: false, source: "widgets/CpuGraph.qml",
        opts: [
            { key: "design",   type: "select", label: T("Style", "Stil"), def: "bars", choices: [
                { v: "bars", label: T("Bars (btop)", "Çubuk (btop)") },
                { v: "line", label: T("Line", "Çizgi") }
            ] },
            { key: "scale",    type: "select", label: T("Scale", "Ölçek"), def: "auto", choices: [
                { v: "auto",  label: T("Auto", "Otomatik") },
                { v: "fixed", label: T("0 – 100 %", "0 – %100") }
            ] },
            { key: "gradient", type: "toggle", label: T("Colour by load", "Yüke göre renk"), def: true,
              when: { key: "design", eq: "bars" } },
            { key: "series2",  type: "select", label: T("Second line", "İkinci çizgi"), def: "temp", choices: [
                { v: "none", label: T("None", "Yok") },
                { v: "temp", label: T("Temperature", "Sıcaklık") },
                { v: "mem",  label: T("Memory", "Bellek") }
            ] },
            { key: "interval", type: "select", label: T("Refresh", "Yenileme"), def: 2, choices: intervalChoices },
            { key: "fill",     type: "toggle", label: T("Filled", "Dolgulu"), def: false,
              when: { key: "design", eq: "line" } },
            { key: "label",    type: "toggle", label: T("Label", "Etiket"), def: true },
            color("color", "primary", T("Line 1", "Çizgi 1")),
            color("color2", "secondary", T("Line 2", "Çizgi 2"))
        ]
    },
    {
        type: "ram-ring", category: "system", name: T("RAM ring", "RAM halka"),
        sizes: ["S", "M"], size: "S", interactive: false, source: "widgets/RamRing.qml",
        opts: [
            { key: "swap",     type: "toggle", label: T("Show swap", "Swap göster"), def: true },
            { key: "interval", type: "select", label: T("Refresh", "Yenileme"), def: 2, choices: intervalChoices },
            { key: "label",    type: "toggle", label: T("Label", "Etiket"), def: true },
            color("color", "primary")
        ]
    },
    {
        type: "disk", category: "system", name: T("Disk", "Disk"),
        sizes: ["S", "M"], size: "M", interactive: false, source: "widgets/DiskBars.qml",
        opts: [
            { key: "mounts", type: "text", label: T("Mount points", "Bağlama noktaları"), def: "/",
              hint: T("Comma separated", "Virgülle ayır") },
            { key: "warn",   type: "range", label: T("Warn above", "Uyarı eşiği"), def: 85, min: 50, max: 99, step: 1, unit: "%" },
            color("color", "primary")
        ]
    },
    {
        type: "net", category: "system", name: T("Network", "Ağ"),
        sizes: ["S", "M", "W"], size: "M", interactive: false, source: "widgets/NetSpark.qml",
        opts: [
            { key: "design",   type: "select", label: T("Style", "Stil"), def: "bars", choices: [
                { v: "bars", label: T("Bars (btop)", "Çubuk (btop)") },
                { v: "line", label: T("Line", "Çizgi") }
            ] },
            { key: "iface",    type: "text", label: T("Interface", "Arayüz"), def: "auto",
              hint: T("auto or a name like wlan0", "auto ya da wlan0 gibi bir ad") },
            { key: "unit",     type: "select", label: T("Unit", "Birim"), def: "bytes", choices: [
                { v: "bytes", label: T("Bytes", "Bayt") },
                { v: "bits",  label: T("Bits", "Bit") }
            ] },
            { key: "interval", type: "select", label: T("Refresh", "Yenileme"), def: 1, choices: intervalChoices },
            color("color", "primary", T("Down", "İndirme")),
            color("color2", "secondary", T("Up", "Yükleme"))
        ]
    },
    {
        type: "temp-gauge", category: "system", name: T("Temperature", "Sıcaklık"),
        sizes: ["S", "M"], size: "S", interactive: false, source: "widgets/TempGauge.qml",
        opts: [
            { key: "max",  type: "range", label: T("Scale top", "Ölçek üst sınırı"), def: 100, min: 60, max: 120, step: 5, unit: "°" },
            { key: "warn", type: "range", label: T("Warn above", "Uyarı eşiği"), def: 70, min: 40, max: 110, step: 1, unit: "°" },
            { key: "crit", type: "range", label: T("Critical above", "Kritik eşik"), def: 85, min: 50, max: 120, step: 1, unit: "°" },
            color("color", "primary")
        ]
    },

    // ---- media & tools ----
    {
        type: "media", category: "media", name: T("Media player", "Müzik"),
        sizes: ["S", "M", "L", "W", "X"], size: "M", interactive: true, source: "widgets/MediaPlayer.qml",
        opts: [
            { key: "look",     type: "select", label: T("Style", "Stil"), def: "card", choices: [
                { v: "card",  label: T("Card", "Kart") },
                { v: "wide",  label: T("Wide strip", "Geniş şerit") },
                { v: "pill",  label: T("Pill", "Hap") },
                { v: "scope", label: T("Oscilloscope", "Osiloskop") }
            ] },
            { key: "player",   type: "text", label: T("Player", "Oynatıcı"), def: "",
              hint: T("Empty = whichever is playing", "Boş = çalan oynatıcı") },
            { key: "viz",      type: "select", label: T("Visualizer (needs cava)", "Görselleştirici (cava gerekir)"), def: "wave", choices: [
                { v: "wave",     label: T("In the progress bar", "İlerleme çubuğunda") },
                { v: "backdrop", label: T("Behind the card", "Kartın arkasında") },
                { v: "both",     label: T("Both", "İkisi birden") },
                { v: "off",      label: T("Off", "Kapalı") }
            ] },
            { key: "art",      type: "toggle", label: T("Cover art", "Kapak"), def: true },
            { key: "progress", type: "toggle", label: T("Progress bar", "İlerleme çubuğu"), def: true },
            color("color", "primary")
        ]
    },
    {
        type: "usage-limits", category: "media", name: T("AI limits", "YZ limitleri"),
        sizes: ["M", "W"], size: "M", interactive: true, source: "widgets/UsageLimits.qml",
        opts: [
            { key: "look", type: "select", label: T("Style", "Stil"), def: "rings", choices: [
                { v: "rings", label: T("Twin rings", "Çift halka") },
                { v: "led",   label: T("LED dots", "LED nokta") }
            ] },
            { key: "show", type: "select", label: T("Show", "Göster"), def: "both", choices: [
                { v: "both",   label: T("Claude and Codex", "Claude ve Codex") },
                { v: "claude", label: T("Claude only", "Yalnızca Claude") },
                { v: "codex",  label: T("Codex only", "Yalnızca Codex") }
            ] },
            { key: "warn", type: "range", label: T("Warn above", "Uyarı eşiği"), def: 90, min: 50, max: 99, step: 1, unit: "%" },
            { key: "claudeApi", type: "toggle", label: T("Claude: official API", "Claude: resmi API"), def: false,
              hint: T("Reads the token Claude Code keeps and asks api.anthropic.com every 5 minutes. Off: only the status line capture.",
                      "Claude Code'un token'ını okuyup 5 dakikada bir api.anthropic.com'a sorar. Kapalı: yalnızca status line yakalaması.") },
            color("color", "primary", T("Codex colour", "Codex rengi")),
            color("color2", "secondary", T("Claude colour", "Claude rengi"))
        ]
    },
    {
        type: "github-profile", category: "media", name: T("GitHub profile", "GitHub profili"),
        sizes: ["M", "L", "W", "X", "B", "H"], size: "B", interactive: true, source: "widgets/GithubProfile.qml",
        opts: [
            { key: "user", type: "text", label: T("GitHub name", "GitHub adı"), def: "",
              hint: T("A public profile or organisation, read from github.com without logging in",
                      "Herkese açık bir profil ya da kuruluş; giriş yapmadan github.com'dan okunur") },
            { key: "graph", type: "toggle", label: T("Contribution graph", "Katkı grafiği"), def: true },
            { key: "languages", type: "toggle", label: T("Languages", "Diller"), def: true },
            { key: "repoSort", type: "select", label: T("Repositories", "Depolar"), def: "stars", choices: [
                { v: "stars",  label: T("Most starred", "En çok yıldızlı") },
                { v: "pushed", label: T("Recently pushed", "Son güncellenen") }
            ] },
            { key: "forks", type: "toggle", label: T("Count forks", "Fork'ları say"), def: false },
            { key: "avatar", type: "toggle", label: T("Picture", "Fotoğraf"), def: true,
              hint: T("Downloads the avatar once a day into the cache folder", "Avatarı günde bir kez önbellek klasörüne indirir") },
            { key: "login", type: "toggle", label: T("Use gh login", "gh girişini kullan"), def: false,
              hint: T("Sends the token of the GitHub CLI (gh auth login) to api.github.com: 5,000 reads an hour and your private contributions in the calendar. Off: no token is read",
                      "GitHub CLI'nin (gh auth login) token'ını api.github.com'a gönderir: saatte 5.000 okuma ve takvimde özel katkıların. Kapalıyken token okunmaz") },
            { key: "refresh", type: "select", label: T("Refresh", "Yenileme"), def: 30, choices: [
                { v: 15, label: T("15 min", "15 dk") },
                { v: 30, label: T("30 min", "30 dk") },
                { v: 60, label: T("1 hour", "1 saat") },
                { v: 1440, label: T("Daily", "Günlük") },
                { v: 10080, label: T("Weekly", "Haftalık") }
            ],
              hint: T("The refresh button on the card (it shows when the pointer is over it) reads again at once",
                      "Kartın üzerindeki yenile düğmesi (imleç üzerindeyken görünür) hemen yeniden okur") },
            color("color", "primary", T("Graph", "Grafik")),
            color("color2", "secondary", T("Stars", "Yıldız"))
        ]
    },
    {
        type: "calendar", category: "media", name: T("Calendar", "Takvim"),
        sizes: ["M", "L"], size: "L", interactive: false, source: "widgets/Calendar.qml",
        opts: [
            { key: "firstDay", type: "select", label: T("Week starts on", "Hafta başlangıcı"), def: "mon", choices: [
                { v: "mon", label: T("Monday", "Pazartesi") },
                { v: "sun", label: T("Sunday", "Pazar") }
            ] },
            { key: "weeks", type: "toggle", label: T("Week numbers", "Hafta numaraları"), def: false },
            color("color", "primary")
        ]
    },
    {
        type: "weather", category: "media", name: T("Weather", "Hava"),
        sizes: ["S", "M", "L"], size: "M", interactive: false, source: "widgets/Weather.qml",
        opts: [
            { key: "place",    type: "place", label: T("Place", "Yer"), def: null },
            // Older layouts stored a plain city name; it still works but is no longer shown.
            { key: "city",     type: "text", label: T("City", "Şehir"), def: "", hidden: true },
            { key: "units",    type: "select", label: T("Units", "Birim"), def: "metric", choices: [
                { v: "metric",   label: T("°C · km/h", "°C · km/sa") },
                { v: "imperial", label: T("°F · mph", "°F · mph") }
            ] },
            { key: "forecast", type: "toggle", label: T("Forecast", "Tahmin"), def: true },
            color("color", "primary")
        ]
    },
    {
        type: "pomodoro", category: "media", name: T("Pomodoro", "Pomodoro"),
        sizes: ["S", "M"], size: "S", interactive: true, source: "widgets/Pomodoro.qml",
        opts: [
            { key: "focus",  type: "range", label: T("Focus", "Odak"), def: 25, min: 5, max: 90, step: 5, unit: " min" },
            { key: "rest",   type: "range", label: T("Break", "Mola"), def: 5, min: 1, max: 30, step: 1, unit: " min" },
            { key: "notify", type: "toggle", label: T("Notify when done", "Bitince bildir"), def: true },
            color("color", "primary")
        ]
    },
    {
        type: "notes", category: "media", name: T("Notes", "Notlar"),
        sizes: ["M", "L"], size: "M", interactive: true, source: "widgets/Notes.qml",
        opts: [
            { key: "title", type: "text", label: T("Title", "Başlık"), def: "Notes" },
            { key: "lines", type: "lines", label: T("Items", "Maddeler"), def: "- [ ] First thing\n- [ ] Second thing\n- [x] Install Desktop Widget Control",
              hint: T("One per line: - [ ] todo, - [x] done", "Satır başına bir madde: - [ ] yapılacak, - [x] bitti") },
            color("color", "primary")
        ]
    }
];

// Orbit Pixel additions
var extraGroups=[["daily","Daily","Günlük"],["dev","Developer","Geliştirici"],["device","Devices","Cihazlar"],["life","Lifestyle","Yaşam"]]
extraGroups.forEach(function(g){categories.push({id:g[0],name:T(g[1],g[2])})})
var pixelNames=[
["glance","At a glance","Bir bakışta"],["screen","Screen time","Ekran süresi"],["tasks","Google Tasks","Google Görevler"],["keep","Google Keep","Google Keep"],["focus","Focus mode","Odak modu"],["countdown","Countdown","Geri sayım"],["habits","Habit tracker","Alışkanlıklar"],["classes","College timetable","Ders programı"],["clips","Clipboard","Pano"],["notes","Quick notes","Hızlı notlar"],
["contests","Programming contests","Yarışmalar"],["codeforces","Codeforces profile","Codeforces profili"],["leetcode","LeetCode progress","LeetCode ilerleme"],["github","GitHub activity","GitHub etkinliği"],["coding","Coding time","Kodlama süresi"],["projects","Project launcher","Proje başlatıcı"],["services","Local services","Yerel hizmetler"],["terminal","Quick terminal","Hızlı uçbirim"],
["devices","Connected devices","Bağlı cihazlar"],["energy","Energy monitor","Enerji takibi"],["storage","Storage","Depolama"],["gpu","GPU monitor","GPU takibi"],["quick","Quick settings","Hızlı ayarlar"],["mixer","Audio mixer","Ses karıştırıcı"],["updates","System updates","Güncellemeler"],["display","Display controls","Ekran ayarları"],["workspace","Workspace monitor","Çalışma alanları"],["bluetooth","Bluetooth devices","Bluetooth cihazları"],
["photos","Photos","Fotoğraflar"],["world","World clock","Dünya saati"],["air","Air quality","Hava kalitesi"],["sun","Sunrise and sunset","Gün doğumu ve batımı"],["playing","Now playing","Şimdi çalıyor"],["calculator","Calculator","Hesap makinesi"],["launch","Quick launch","Uygulamalar"],["water","Water reminder","Su hatırlatıcı"],["break","Break reminder","Mola hatırlatıcı"],["wallpaper","Wallpaper controls","Duvar kağıdı"]]
function pickOption(k,en,tr,list){
    return {key:k,type:"select",label:T(en,tr),def:list[0][0],choices:list.map(function(x){return {v:x[0],label:T(x[1],x[2])}})}
}
function rangeOpt(k,en,tr,d,a,b,s){return {key:k,label:T(en,tr),type:"range",def:d,min:a,max:b,step:s}}
function valueOpt(k,en,tr,d,lines){return {key:k,label:T(en,tr),type:lines?"lines":"text",def:d}}
function checkOpt(k,en,tr,d){return {key:k,label:T(en,tr),type:"toggle",def:d}}
var looks=[["pixel","Pixel Expressive","Pixel İfadeli"],["glass","Pixel Glass","Pixel Cam"],["oled","Pixel OLED","Pixel OLED"]]
looks.forEach(function(v){families.push(v[0]);var c={v:v[0],label:T(v[1],v[2])};familyChoices.push(c);styleOptions[0].choices.push(c)})
styleOptions=styleOptions.concat([
pickOption("shape","Shape","Şekil",[["auto","Adaptive","Uyarlanır"],["custom","Radius","Yarıçap"],["pill","Capsule","Kapsül"],["arch","Arch","Kemer"],["tile","Soft square","Kare"]]),
rangeOpt("stroke","Border px","Kenar px",1,0,5,.5),
color("shade","primary",T("Surface tint","Yüzey tonu")),
pickOption("faceChoice","Typeface","Yazı tipi",[["auto","Theme","Tema"],["Rubik","Rubik"],["mono","Mono"],["body","Sans"],["display","Display","Başlık"]]),
pickOption("boldness","Weight","Kalınlık",[[0,"Default","Varsayılan"],[400,"Regular","Normal"],[500,"Medium","Orta"],[600,"Semibold","Yarı kalın"],[700,"Bold","Kalın"]]),
rangeOpt("densityScale","Text %","Yazı %",100,80,120,5),
pickOption("motion","Motion","Hareket",[["lift","Lift","Yüksel"],["spring","Spring","Yay"],["quiet","Fade","Solma"],["none","Off","Kapalı"]]),
rangeOpt("speedPct","Speed %","Hız %",100,50,200,10),
rangeOpt("slowSeconds","Min seconds","En az saniye",0,0,300,1),
checkOpt("eco","Battery saver","Pil tasarrufu",true),
pickOption("tap","Click","Tıkla",[["native","Widget action","Özgün"],["editor","Edit widgets","Düzenle"],["files","Files","Dosyalar"],["monitor","System monitor","Sistem izleyici"],["terminal","Terminal","Uçbirim"],["disabled","Disabled","Kapalı"]])
])
var gadgetLines={
keep:["Pinned notes · label | Keep URL","Not · ad | Keep adresi",""],
habits:["One habit per line","Her satıra bir alışkanlık","Read\nExercise\nStudy"],
classes:["Day 09:00-10:00 Course · Room","Gün 09:00-10:00 Ders · Salon",""],
clips:["Pinned plain text","Sabit metin",""],
projects:["Project folders","Proje dizinleri","~/Development"],
services:["Local TCP ports","Yerel TCP portları","8000\n3000\n5432"],
terminal:["Commands · confirm before running","Komutları çalıştırmadan önce onayla","uptime\ndf -h\ngit status"],
storage:["Mount paths","Bağlama yolları","/\n/home"],
world:["IANA time zones","Saat dilimleri","Asia/Kolkata\nEurope/Berlin\nAmerica/New_York"],
launch:["Desktop IDs or app names","Uygulama kimlikleri","org.gnome.Nautilus\norg.gnome.Ptyxis\ncode"],
coding:["App classes","Uygulama sınıfları","code\nptyxis\nkonsole\njetbrains\nzed\nvim\nkitty\nandroid-studio"],
glance:["Reminders","Hatırlatıcılar",""]}
pixelNames.forEach(function(n,i){
    var k=n[0], opts=[color("color","primary")], m={type:"pixel-"+k,category:extraGroups[i<10?0:i<18?1:i<28?2:3][0],name:T(n[1],n[2]),interactive:true,source: "widgets/PixelGadget.qml",sizes:["M","W","L","B"],size:"M",opts:opts}
    if(k==="playing"||k==="notes"){
        var src=byType(k==="playing"?"media":"notes")
        m.opts=src.opts.slice();m.source=src.source;m.sizes=src.sizes
        m.opts=m.opts.map(function(o){return o.key==="look"?Object.assign({},o,{def:"pill"}):o.key==="lines"?Object.assign({},o,{def:"- [ ] "}):o})
    }else{
        if(k==="calculator") {m.sizes=["L","B"];m.size="L"}
        if(["photos","water","break","focus","countdown"].indexOf(k)>=0)m.sizes.unshift("S")
        if(gadgetLines[k]){var v=gadgetLines[k];opts.push(valueOpt("lines",v[0],v[1],v[2],true))}
        if(["air","sun","glance"].indexOf(k)>=0)opts.push({key:"place",label:T("Location","Konum"),type:"place",def:null})
        if(["github","codeforces","leetcode"].indexOf(k)>=0)opts.push(valueOpt("handle","Public username","Kullanıcı adı",""))
        if(k==="github")opts.push(valueOpt("repo","Optional owner/repo","İsteğe bağlı depo",""))
        if(k==="countdown")opts.push(valueOpt("title","Event","Etkinlik","Countdown"),valueOpt("date","YYYY-MM-DD hh:mm","Tarih ve saat",""))
        if(k==="tasks")opts.push(valueOpt("sourceName","List name filter","Liste adı",""))
        if(k==="wallpaper"||k==="photos")opts.push(valueOpt("folder","Picture folder","Resim klasörü",k==="photos"?"~/Pictures":"~/Pictures/Wallpapers"))
        if(k==="water"||k==="break")opts.push(rangeOpt("minutes","Minutes","Dakika",k==="water"?60:20,5,180,5))
        if(k==="water")opts.push(rangeOpt("goal","Glasses","Bardak",8,1,20,1))
        if(k==="contests")opts.push(pickOption("platform","Platform","Platform",[["all","All","Tümü"],["Codeforces","Codeforces"],["LeetCode","LeetCode"],["CodeChef","CodeChef"]]))
        opts.push(pickOption("variant","Layout","Düzen",[["auto","Expressive","İfadeli"],["list","List","Liste"],["compact","Compact","Kompakt"]]),checkOpt("details","Details","Ayrıntılar",true),checkOpt("titleOn","Header","Başlık",true))
        if(k!=="calculator")opts.push(rangeOpt("refresh","Seconds · 0 auto","Saniye · 0 oto",0,0,3600,1))
    }
    if(k==="classes"){
        Object.assign(m,{source:"widgets/College.qml"})
        m.size="B"
        m.opts=[{key:"importPdf",type:"text",picker:"cse2",label:T("CSE · Batch 2","CSE · Grup 2"),def:"",hint:T("Import a text PDF. Check the preview before applying. Previous restores the last schedule.","PDF içe aktarın. Önizlemeyi kontrol edin. Önceki ile geri alın.")},
            {key:"calendarPdf",type:"text",picker:"academic",label:T("Academic calendar · S4","Akademik takvim · S4"),def:"",hint:T("Import the IIIT Kottayam academic PDF. Previous restores the last calendar.","IIIT Kottayam takvim PDF’sini seçin. Önceki ile geri alın.")},
            checkOpt("showFaculty","Instructor","Öğretim üyesi",true),
            pickOption("swapDay","Day override","Gün değiştir",[[-1,"Off","Kapalı"],[0,"Monday","Pazartesi"],[1,"Tuesday","Salı"],[2,"Wednesday","Çarşamba"],[3,"Thursday","Perşembe"],[4,"Friday","Cuma"]]),
            valueOpt("holidays","Holidays · YYYY-MM-DD, separated by commas","Tatiller · YYYY-MM-DD, virgülle ayırın",""),
            valueOpt("swapDate","Override date · YYYY-MM-DD","Tarih · YYYY-MM-DD",""),
            color("color","primary")]
        const keep=valueOpt("lines","Legacy schedule","Eski program","",true)
        keep.hidden=true;m.opts.push(keep)
    }
    modules.push(m)
})

function byType(type) {
    for (var i = 0; i < modules.length; i++)
        if (modules[i].type === type)
            return modules[i];
    return null;
}

function inCategory(cat) {
    var out = [];
    for (var i = 0; i < modules.length; i++)
        if (modules[i].category === cat)
            out.push(modules[i]);
    return out;
}

// Default cfg object for a module: { key: def, ... }
function cfgDefaults(type) {
    var m = byType(type);
    var out = {};
    if (!m)
        return out;
    for (var i = 0; i < m.opts.length; i++)
        out[m.opts[i].key] = m.opts[i].def;
    return out;
}

// Appearance defaults; a module may override some in its `style` (the poster
// clock starts without a card, for instance).
function styleDefaults(type) {
    var out = {};
    for (var i = 0; i < styleOptions.length; i++)
        out[styleOptions[i].key] = styleOptions[i].def;
    var m = type ? byType(type) : null;
    if (m && m.style)
        for (var k in m.style)
            out[k] = m.style[k];
    return out;
}

// Stored values over the defaults; unknown keys are dropped, missing ones filled.
function mergeCfg(type, stored) {
    var out = cfgDefaults(type);
    if (stored && typeof stored === "object")
        for (var k in out)
            if (stored[k] !== undefined && stored[k] !== null)
                out[k] = stored[k];
    return out;
}

function mergeStyle(stored, type) {
    var out = styleDefaults(type);
    if (stored && typeof stored === "object")
        for (var k in out)
            if (stored[k] !== undefined && stored[k] !== null)
                out[k] = stored[k];
    return out;
}

// Does an option apply given the widget's values? `when` is { key, eq } where eq is a value or a list of values.
function applies(opt, cfg) {
    if (!opt.when)
        return true;
    var v = cfg[opt.when.key];
    return Array.isArray(opt.when.eq) ? opt.when.eq.indexOf(v) >= 0 : v === opt.when.eq;
}

function pick(obj, lang) {
    if (!obj)
        return "";
    if (typeof obj === "string")
        return obj;
    return obj[lang] || obj.en || "";
}
