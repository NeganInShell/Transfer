const sections = [
  { file: "intro.html", title: "Introduction" },
  { file: "semester-scope.html", title: "Semester Scope" },
  { file: "architecture.html", title: "System Architecture" },
  { file: "workflow.html", title: "Workflow" },
  { file: "engineering-decisions.html", title: "Engineering Decisions" },
  { file: "security-analysis.html", title: "Security Analysis" },
  { file: "code-main.html", title: "Main Entry" },
  { file: "code-network.html", title: "Network Layer" },
  { file: "code-handler.html", title: "Handler Engine" },
  { file: "discovery.html", title: "Device Discovery" },
  { file: "qr-connection.html", title: "QR Connection" },
  { file: "authentication.html", title: "Authentication" },
  { file: "stats.html", title: "Statistics Module" },
  { file: "utils.html", title: "Utilities" }
];

const content = document.getElementById("content");
const sidebar = document.getElementById("sidebar-list");

async function loadSections() {
  for (const section of sections) {
    try {
      const res = await fetch(`sections/${section.file}`);
      const html = await res.text();

      const wrapper = document.createElement("section");
      wrapper.id = section.file.replace(".html", "");
      wrapper.innerHTML = html;

      content.appendChild(wrapper);

      const li = document.createElement("li");
      const a = document.createElement("a");
      a.textContent = section.title;
      a.href = `#${wrapper.id}`;

      li.appendChild(a);
      sidebar.appendChild(li);

    } catch (err) {
      console.error("Failed to load:", section.file);
    }
  }
}

loadSections();
