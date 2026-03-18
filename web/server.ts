const API_TARGET = "http://localhost:8000";
const PORT = 7847;
const STATIC_DIR = import.meta.dir;

// Bundle app.js with dependencies
const bundleResult = await Bun.build({
  entrypoints: [`${STATIC_DIR}/app.ts`],
  outdir: `${STATIC_DIR}/dist`,
  minify: false,
});

if (!bundleResult.success) {
  console.error("Bundle failed:", bundleResult.logs);
  process.exit(1);
}

Bun.serve({
  port: PORT,
  async fetch(req) {
    const url = new URL(req.url);

    // Proxy API calls to FastAPI
    if (url.pathname.startsWith("/api/")) {
      const apiPath = url.pathname.replace("/api", "");
      const target = `${API_TARGET}${apiPath}${url.search}`;
      const res = await fetch(target, {
        method: req.method,
        headers: req.headers,
        body: req.method !== "GET" ? await req.text() : undefined,
      });
      return new Response(res.body, {
        status: res.status,
        headers: res.headers,
      });
    }

    // Serve bundled app.js
    if (url.pathname === "/app.js") {
      return new Response(Bun.file(`${STATIC_DIR}/dist/app.js`));
    }

    // Serve static files
    let filePath = url.pathname === "/" ? "/index.html" : url.pathname;
    const file = Bun.file(`${STATIC_DIR}${filePath}`);
    if (await file.exists()) {
      return new Response(file);
    }

    // SPA fallback
    return new Response(Bun.file(`${STATIC_DIR}/index.html`));
  },
});

console.log(`WiZ Lights UI → http://localhost:${PORT}`);