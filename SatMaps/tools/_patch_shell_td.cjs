const fs = require("fs");
let shell = fs.readFileSync("ui/html/shell.html", "utf8");

if (!shell.includes('id="d-theme-back"')) {
  shell = shell.replace(
    /(<div class="drawer-nav">\s*)(<button class="drawer-close" id="drawerclose")/,
    '$1<button type="button" class="d-theme-back" id="d-theme-back" hidden aria-label="Back to theme">&#8249; Theme</button>\n      $2'
  );
}

const themeAside = `
<!-- Theme analytics drawer (sec 5.17 / 6.2) - opens from card header flag -->
<aside class="drawer theme-drawer" id="theme-drawer" role="dialog" aria-modal="true" aria-labelledby="td-title" hidden>
  <div class="drawer-header-row td-head">
    <div class="drawer-head-main" style="width:100%">
      <div class="drawer-title-line" style="justify-content:space-between;width:100%">
        <h2 class="drawer-title" id="td-title">THEME</h2>
        <button type="button" class="drawer-close" id="theme-drawer-close" aria-label="Close theme drawer"><span aria-hidden="true">\u2715</span> Close</button>
      </div>
      <div class="td-rankline" id="td-rankline"></div>
      <div class="drawer-meta-line td-meta" id="td-meta"></div>
    </div>
  </div>
  <div id="td-warn" class="td-warn" hidden></div>
  <div id="td-body" class="td-body" data-el="theme-drawer-body"></div>
  <div class="td-footer muted" id="td-footer">Shadow items are Lab candidates, not signals. Seasonality (Lab row 83) omitted \u2014 not present as shadow in this payload.</div>
</aside>
`;

if (!shell.includes('id="theme-drawer"')) {
  const re = /(<button id="btn-export-story-png"><\/button>\s*<\/div>\s*<\/aside>)/;
  if (!re.test(shell)) {
    console.error("stock drawer end marker not found");
    process.exit(1);
  }
  shell = shell.replace(re, "$1\n" + themeAside);
}

fs.writeFileSync("ui/html/shell.html", shell);
console.log("ok theme=", (shell.match(/id="theme-drawer"/g) || []).length,
  "back=", (shell.match(/id="d-theme-back"/g) || []).length);
