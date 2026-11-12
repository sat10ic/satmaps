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
// UX_LOOK=classic|clean pins the look for a run (the app remembers it under localStorage satmaps.deskLook; a ?desk= query still wins).
// The per-screen verifiers were written against the classic layout (one 1000 px viewport); run them with UX_LOOK=classic for that
// contract and without it to see the default clean look.
if (process.env.UX_LOOK === 'classic' || process.env.UX_LOOK === 'clean') {
  const look = process.env.UX_LOOK, pin = (l) => { try { window.localStorage.setItem('satmaps.deskLook', l); } catch (e) { /* storage blocked */ } };
  const prev = pw.chromium.launch;
  pw.chromium.launch = async (o) => {
    const b = await prev(o), nc = b.newContext.bind(b), np = b.newPage.bind(b);
    b.newContext = async (...a) => { const c = await nc(...a); await c.addInitScript(pin, look); return c; };
    b.newPage = async (...a) => { const p = await np(...a); await p.addInitScript(pin, look); return p; };
    return b;
  };
}
