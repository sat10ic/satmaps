import path from "node:path";
import { spawn } from "node:child_process";
import react from "@vitejs/plugin-react";
import { defineConfig, type Plugin } from "vite";

function advisorApi(): Plugin {
  const py = process.env.SATMAPS_PY || "python";
  const script = path.resolve(__dirname, "tools/advisor_pi.py");
  const local = (host: string | undefined) => !host || /^(localhost|127\.0\.0\.1)(:\d+)?$/.test(host);
  return {
    name: "advisor-api",
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        if (req.url !== "/api/advisor" && req.url !== "/api/advisor/status") return next();
        if (!local(req.headers.host)) { res.statusCode = 403; res.end("local only"); return; }
        const args = req.url.endsWith("/status") ? [script, "--status"] : [script];
        const child = spawn(py, args, { cwd: path.resolve(__dirname, ".."), env: process.env });
        let out = "";
        child.stdout.on("data", (b) => { out += b; });
        child.on("close", (code) => {
          res.statusCode = code && !req.url!.endsWith("/status") ? 502 : 200;
          res.setHeader("content-type", "application/json");
          res.end(out.trim() || "{}");
        });
      });
    },
  };
}

export default defineConfig({
  plugins: [react(), advisorApi()],
  resolve: { alias: { "@": path.resolve(__dirname, "./src") } },
  test: { environment: "node" },
  server: {
    host: "127.0.0.1",
    watch: { ignored: ["**/.data_snapshot/**", "**/.data_snapshot_archive/**"] },
  },
});
