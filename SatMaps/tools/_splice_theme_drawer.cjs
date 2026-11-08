const fs = require("fs");
let app = fs.readFileSync("ui/js/app.js", "utf8");
const snippet = fs.readFileSync("tools/_theme_drawer_snippet.js", "utf8");

if (app.includes("function openThemeDrawer(")) {
  console.log("openThemeDrawer already present — skip insert");
} else {
  const anchor = 'window.addEventListener("keydown", (e) => { if (e.key === "Escape") closeDrawer(); });';
  const idx = app.indexOf(anchor);
  if (idx < 0) {
    console.error("escape anchor not found");
    process.exit(1);
  }
  const insertAt = idx + anchor.length;
  // Replace Escape to prefer stock drawer, then theme
  const newEsc = `window.addEventListener("keydown", (e) => {
  if (e.key !== "Escape") return;
  const sd = document.getElementById("drawer");
  if (sd && sd.classList.contains("open")) { closeDrawer(); return; }
  const td = document.getElementById("theme-drawer");
  if (td && !td.hidden && td.classList.contains("open") && typeof closeThemeDrawer === "function") {
    closeThemeDrawer();
  }
});`;
  app = app.slice(0, idx) + newEsc + "\n\n" + snippet + app.slice(insertAt);
  console.log("inserted theme drawer + escape patch");
}

// Wire cardhead .row1 click after card is built — look for chips.appendChild(chip...
if (!app.includes("/* theme-drawer flag click */")) {
  const wireAnchor = "for (const r of shown) chips.appendChild(chip(r, sub.name, ind.name));";
  const widx = app.indexOf(wireAnchor);
  if (widx < 0) {
    console.error("chip loop anchor not found");
    process.exit(1);
  }
  const wire = wireAnchor + `
          /* theme-drawer flag click */
          (function (cardEl, themeName) {
            const flag = cardEl.querySelector(".cardhead .row1");
            if (!flag) return;
            flag.setAttribute("role", "button");
            flag.setAttribute("tabindex", "0");
            flag.title = (flag.title || themeName) + " — open theme analytics";
            const open = (ev) => {
              if (ev.target && ev.target.closest && ev.target.closest(".cardhead-help")) return;
              ev.preventDefault();
              ev.stopPropagation();
              if (typeof openThemeDrawer === "function") openThemeDrawer(themeName);
            };
            flag.addEventListener("click", open);
            flag.addEventListener("keydown", (ev) => {
              if (ev.key === "Enter" || ev.key === " ") open(ev);
            });
            cardEl.setAttribute("tabindex", "0");
            cardEl.addEventListener("keydown", (ev) => {
              if (ev.target !== cardEl) return;
              if (ev.key === "Enter") open(ev);
            });
          })(card, sub.name);`;
  app = app.replace(wireAnchor, wire);
  console.log("wired cardhead flag click");
}

// Export
if (!app.includes("window.openThemeDrawer")) {
  app = app.replace(
    "window.openDrawerFromRect = openDrawerFromRect;    // §7.1 tile / particle -> drawer",
    "window.openDrawerFromRect = openDrawerFromRect;    // §7.1 tile / particle -> drawer\nwindow.openThemeDrawer = openThemeDrawer;\nwindow.closeThemeDrawer = closeThemeDrawer;"
  );
}

fs.writeFileSync("ui/js/app.js", app);
console.log("app.js lines", app.split(/\n/).length);
console.log("has openThemeDrawer", app.includes("function openThemeDrawer"));
console.log("has flag click", app.includes("theme-drawer flag click"));
