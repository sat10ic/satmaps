// Linux/cloud preload for the overhaul tools. Usage: node -r ./tools/ux_overhaul/pw_shim_linux.cjs tools/ux_overhaul/check_screen.cjs <route> --round N --base http://127.0.0.1:PORT
// No effect on Windows runs (only loaded when passed with -r).
// Maps the Windows Playwright require path used by check_screen.cjs to the Linux install and drops the Windows executablePath.
const Module = require('module');
const orig = Module._resolveFilename;
Module._resolveFilename = function (req, ...rest) {
  if (typeof req === 'string' && /ms-playwright|npm\/node_modules\/playwright/.test(req)) req = '/opt/node22/lib/node_modules/playwright';
  return orig.call(this, req, ...rest);
};
const pw = require('/opt/node22/lib/node_modules/playwright');
const launch = pw.chromium.launch.bind(pw.chromium);
pw.chromium.launch = (o = {}) => { const { executablePath, ...r } = o; return launch(r); };
