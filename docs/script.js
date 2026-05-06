/* ===============================
 *   📦 Sections config
 * ================================ */
const sections = [
  { file: "intro.html", key: "intro" },
{ file: "semester-scope.html", key: "semester_scope" },
{ file: "architecture.html", key: "architecture" },
{ file: "workflow.html", key: "workflow" },
{ file: "engineering-decisions.html", key: "engineering" },
{ file: "security-analysis.html", key: "security" },
{ file: "code-main.html", key: "main_entry" },
{ file: "code-network.html", key: "network" },
{ file: "code-handler.html", key: "handler" },
{ file: "discovery.html", key: "discovery" },
{ file: "qr-connection.html", key: "qr" },
{ file: "authentication.html", key: "auth" },
{ file: "stats.html", key: "stats" },
{ file: "utils.html", key: "utils" }
];

/* ===============================
 *   🧠 DOM references
 * ================================ */
const content = document.getElementById("content");
const sidebar = document.getElementById("sidebar-list");
const langBtn = document.getElementById("langToggleBtn");

/* ===============================
 *   🌍 Language state
 * ================================ */
let currentLanguage = "fa";

/* ===============================
 *   🌐 Translation helper
 * ================================ */
function tSection(key) {
  return (
    window.NEGAN_TRANSLATIONS?.[currentLanguage]?.sections?.[key] ||
    key
  );
}

/* ===============================
 *   📥 Load content sections
 * ================================ */
async function loadSections() {
  for (const section of sections) {
    try {
      const res = await fetch(`sections/${section.file}`);
      const html = await res.text();

      const wrapper = document.createElement("section");
      wrapper.id = section.file.replace(".html", "");
      wrapper.innerHTML = html;

      content.appendChild(wrapper);
    } catch (err) {
      console.error("❌ Failed to load:", section.file, err);
    }
  }
}

/* ===============================
 *   🧭 Build sidebar
 * ================================ */
function buildSidebar() {
  sidebar.innerHTML = "";

  for (const section of sections) {
    const li = document.createElement("li");
    const a = document.createElement("a");

    a.textContent = tSection(section.key);
    a.href = `#${section.file.replace(".html", "")}`;

    li.appendChild(a);
    sidebar.appendChild(li);
  }
}

/* ===============================
 *   🧠 Language controller ✅
 * ================================ */
function setLanguage(lang) {
  console.log("✅ setLanguage:", lang);

  currentLanguage = lang;
  localStorage.setItem("doc_lang", lang);

  // 🌍 زبان صفحه
  document.documentElement.lang = lang;

  // ❗ layout همیشه LTR می‌مونه
  document.documentElement.dir = "ltr";

  // ✅ فقط محتوای متنی RTL / LTR می‌شه
  if (content) {
    content.dir = lang === "fa" ? "rtl" : "ltr";
  }

  if (langBtn) {
    langBtn.textContent = lang === "fa" ? "🌐 FA" : "🌐 EN";
  }

  buildSidebar();
}

/* ===============================
 *   🔘 Language toggle
 * ================================ */
langBtn?.addEventListener("click", () => {
  const nextLang = currentLanguage === "fa" ? "en" : "fa";
  setLanguage(nextLang);
});

/* ===============================
 *   ⏳ Wait for translations
 * ================================ */
function waitForTranslations(callback) {
  if (window.NEGAN_TRANSLATIONS) {
    callback();
  } else {
    setTimeout(() => waitForTranslations(callback), 50);
  }
}

/* ===============================
 *   🚀 Initial boot
 * ================================ */
waitForTranslations(async () => {
  await loadSections();

  const savedLang = localStorage.getItem("doc_lang") || "fa";
  setLanguage(savedLang);
});

