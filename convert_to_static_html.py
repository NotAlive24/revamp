#!/usr/bin/env python3
"""Convert the NotAlive Vite/React portfolio into a prerendered static site.

Run this from the root of a fresh checkout of NotAlive24/revamp:
    python convert_to_static_html.py

The script validates every expected source fragment before writing anything.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path.cwd()
EXPECTED = ROOT / "package.json"
if not EXPECTED.is_file():
    raise SystemExit("Run this script from the root of the revamp repository.")


def read(rel: str) -> str:
    path = ROOT / rel
    if not path.is_file():
        raise SystemExit(f"Missing expected file: {rel}")
    return path.read_text(encoding="utf-8")


def replace_exact(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"Expected one occurrence of {label}; found {count}. No files were changed.")
    return source.replace(old, new, 1)

# Read and prepare every changed file in memory first. Nothing is written until
# all compatibility checks have succeeded.
changes: dict[str, str] = {}

package = json.loads(read("package.json"))
package.setdefault("scripts", {})["build"] = (
    "node scripts/generate-sitemap.js && vite build && node scripts/prerender.js"
)
changes["package.json"] = json.dumps(package, indent=2, ensure_ascii=False) + "\n"

changes["index.html"] = '''<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="color-scheme" content="dark" />
    <meta name="supported-color-schemes" content="dark" />
    <meta name="theme-color" content="#0a0a0a" />
    <script async src="https://www.googletagmanager.com/gtag/js?id=G-73D1FGWK93"></script>
    <script>
      window.dataLayer = window.dataLayer || [];
      function gtag(){dataLayer.push(arguments);}
      gtag('js', new Date());
      gtag('config', 'G-73D1FGWK93');
    </script>
  </head>
  <body class="unselectable">
    <div id="root"></div>
    <script type="module" src="/src/main.jsx"></script>
  </body>
</html>
'''

main = read("src/main.jsx")
main = replace_exact(
    main,
    'import { createRoot } from "react-dom/client";',
    'import { createRoot, hydrateRoot } from "react-dom/client";',
    "React DOM import",
)
main = replace_exact(
    main,
    '''createRoot(document.getElementById("root")).render(
  <BrowserRouter>
    <HelmetProvider>
      <App />
    </HelmetProvider>
  </BrowserRouter>
);''',
    '''const root = document.getElementById("root");
const app = (
  <BrowserRouter>
    <HelmetProvider>
      <App />
    </HelmetProvider>
  </BrowserRouter>
);

// Static production pages already contain server-rendered markup. In Vite's
// development server the root is empty, so use a normal client render there.
if (root.hasChildNodes()) {
  hydrateRoot(root, app);
} else {
  createRoot(root).render(app);
}''',
    "React root render",
)
changes["src/main.jsx"] = main

writeups = read("src/data/writeups.js")
writeups = replace_exact(
    writeups,
    '''const markdownFiles = import.meta.glob("../writeups/**/*.md", {
  query: "?raw",
  import: "default",
});''',
    '''// Eager raw imports make the article text available to the static renderer.
// The write-up collection is small enough to keep this data in the client bundle.
const markdownFiles = import.meta.glob("../writeups/**/*.md", {
  eager: true,
  query: "?raw",
  import: "default",
});''',
    "Markdown glob",
)
writeups = replace_exact(
    writeups,
    '''      path,
      loader,
      title: cleanTitle(fileName),''',
    '''      path,
      content: loader,
      title: cleanTitle(fileName),''',
    "write-up content property",
)
changes["src/data/writeups.js"] = writeups

article = read("src/components/Writeuppage.jsx")
article = replace_exact(
    article,
    'import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";',
    '''import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";

// useLayoutEffect is browser-only; useEffect keeps server rendering warning-free.
const useIsomorphicLayoutEffect = typeof window !== "undefined" ? useLayoutEffect : useEffect;''',
    "write-up React imports",
)
article = replace_exact(
    article,
    '''  const [markdown, setMarkdown] = useState("");
  const [status, setStatus] = useState("loading"); // "loading" | "ready" | "error"
  const [copied, setCopied] = useState(false);''',
    '''  const [copied, setCopied] = useState(false);''',
    "asynchronous markdown state",
)
article = replace_exact(
    article,
    '''  const index = writeups.findIndex((w) => w.slug === slug);
  const writeup = index >= 0 ? writeups[index] : null;

  const previousWriteup''',
    '''  const index = writeups.findIndex((w) => w.slug === slug);
  const writeup = index >= 0 ? writeups[index] : null;
  const markdown = writeup?.content ? fixObsidianMarkdown(writeup.content) : "";

  const previousWriteup''',
    "synchronous article markdown",
)
article = replace_exact(
    article,
    '''  useLayoutEffect(() => {
    window.scrollTo({ top: 0, left: 0, behavior: "instant" });
  }, [writeup]);

  useEffect(() => {
    if (!writeup) {
      setStatus("error");
      return;
    }

    let cancelled = false;
    setStatus("loading");
    setCopied(false);

    writeup
      .loader()
      .then((content) => {
        if (cancelled) return;
        setMarkdown(fixObsidianMarkdown(content));
        setStatus("ready");
      })
      .catch(() => {
        if (!cancelled) setStatus("error");
      });

    return () => {
      cancelled = true;
    };
  }, [writeup]);

  // Prefetch the next writeup's markdown once the current one is ready.
  useEffect(() => {
    if (status === "ready" && nextWriteup) {
      nextWriteup.loader().catch(() => {});
    }
  }, [status, nextWriteup]);''',
    '''  useIsomorphicLayoutEffect(() => {
    window.scrollTo({ top: 0, left: 0, behavior: "instant" });
  }, [writeup]);

  useEffect(() => {
    setCopied(false);
  }, [writeup]);''',
    "asynchronous article loading and prefetch",
)
article = replace_exact(
    article,
    '''      {status === "ready" && (
        <ReadingProgressBar key={writeup.slug} articleRef={articleRef} />
      )}''',
    '''      {markdown && <ReadingProgressBar key={writeup.slug} articleRef={articleRef} />}''',
    "reading progress visibility",
)
article = replace_exact(
    article,
    '''            {status === "loading" && <p>Loading…</p>}
            {status === "error" && <p>Couldn't load this write-up.</p>}

            {status === "ready" && (
              <ReactMarkdown''',
    '''            <ReactMarkdown''',
    "loading and error placeholders",
)
article = replace_exact(
    article,
    '''              >
                {markdown}
              </ReactMarkdown>
            )}''',
    '''            >
              {markdown}
            </ReactMarkdown>''',
    "Markdown component wrapper",
)
changes["src/components/Writeuppage.jsx"] = article

workflow = read(".github/workflows/deploy.yml")
workflow = replace_exact(
    workflow,
    "node-version: 20",
    "node-version: 22",
    "GitHub Actions Node version",
)
changes[".github/workflows/deploy.yml"] = workflow

changes["public/404.html"] = '''<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="theme-color" content="#0a0a0a" />
    <meta name="robots" content="noindex" />
    <title>404 — Page not found | NotAlive</title>
    <style>
      :root { color-scheme: dark; font-family: Inter, ui-sans-serif, system-ui, sans-serif; background: #0a0a0a; color: #f5f5f5; }
      * { box-sizing: border-box; }
      body { min-height: 100vh; margin: 0; display: grid; place-items: center; padding: 24px; }
      main { width: min(100%, 620px); }
      .eyebrow { color: #8b8b8b; font: 600 12px/1.5 ui-monospace, monospace; letter-spacing: .18em; }
      h1 { margin: 18px 0 12px; font-size: clamp(42px, 8vw, 72px); letter-spacing: -.06em; }
      p { color: #a3a3a3; line-height: 1.7; }
      a { display: inline-flex; margin-top: 18px; padding: 12px 16px; border: 1px solid #353535; border-radius: 8px; color: #f5f5f5; text-decoration: none; }
      a:hover { border-color: #888; background: #171717; }
    </style>
  </head>
  <body>
    <main>
      <div class="eyebrow">NOTALIVE / 404</div>
      <h1>Page not found.</h1>
      <p>The page you are looking for does not exist or may have moved.</p>
      <a href="/">Return to homepage</a>
    </main>
  </body>
</html>
'''

changes["README.md"] = '''# NotAlive — Cyber Research

Personal cybersecurity research site built with React, React Router, and Vite.

## Development

```bash
npm ci
npm run dev
```

## Production build

```bash
npm run build
npm run preview
```

The production build is a static site. The build pipeline renders the homepage and every Markdown write-up into an individual HTML document under `dist/`, including route-specific SEO metadata. Write-ups are available directly at `/writeups/<slug>` without a hosting-side SPA rewrite. Client-side React hydrates the pre-rendered HTML to keep navigation, search, the music player, and page controls interactive.

GitHub Pages deployment is handled by `.github/workflows/deploy.yml`.
'''

if (ROOT / "src/entry-server.jsx").exists() or (ROOT / "scripts/prerender.js").exists():
    raise SystemExit("A static-rendering entry/script already exists. Review the repository before applying. No files were changed.")

changes["src/entry-server.jsx"] = '''import { renderToString } from "react-dom/server";
import { HelmetProvider } from "react-helmet-async";
import { StaticRouter } from "react-router-dom/server";
import App from "./App.jsx";

export function render(url) {
  const helmetContext = {};
  const html = renderToString(
    <HelmetProvider context={helmetContext}>
      <StaticRouter location={url}>
        <App />
      </StaticRouter>
    </HelmetProvider>
  );

  const { helmet } = helmetContext;
  const head = [
    helmet?.title?.toString(),
    helmet?.priority?.toString(),
    helmet?.base?.toString(),
    helmet?.meta?.toString(),
    helmet?.link?.toString(),
    helmet?.script?.toString(),
  ]
    .filter(Boolean)
    .join("\\n");

  return {
    html,
    head,
    htmlAttributes: helmet?.htmlAttributes?.toString() || 'lang="en"',
    bodyAttributes: helmet?.bodyAttributes?.toString() || "",
  };
}
'''

changes["scripts/prerender.js"] = '''import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { createServer } from "vite";

const root = process.cwd();
const distDir = resolve(root, "dist");
const templatePath = resolve(distDir, "index.html");
const template = readFileSync(templatePath, "utf8");
const rootPlaceholder = '<div id="root"></div>';

if (!template.includes(rootPlaceholder)) {
  throw new Error("The Vite HTML template is missing the #root placeholder.");
}

const vite = await createServer({
  configFile: resolve(root, "vite.config.js"),
  root,
  server: { middlewareMode: true },
  appType: "custom",
  logLevel: "error",
});

try {
  const [{ render }, { writeups }] = await Promise.all([
    vite.ssrLoadModule("/src/entry-server.jsx"),
    vite.ssrLoadModule("/src/data/writeups.js"),
  ]);

  const pages = [
    { url: "/", output: templatePath },
    ...writeups.map((writeup) => ({
      url: `/writeups/${writeup.slug}`,
      output: resolve(distDir, "writeups", writeup.slug, "index.html"),
    })),
  ];

  const seen = new Set();
  for (const page of pages) {
    if (seen.has(page.url)) {
      throw new Error(`Duplicate static route detected: ${page.url}`);
    }
    seen.add(page.url);

    const { html, head, htmlAttributes, bodyAttributes } = render(page.url);
    const document = template
      .replace('<html lang="en">', `<html ${htmlAttributes}>`)
      .replace('<body class="unselectable">', `<body class="unselectable" ${bodyAttributes}>`)
      .replace(rootPlaceholder, `<div id="root">${html}</div>`)
      .replace("</head>", `    ${head}\\n  </head>`);

    mkdirSync(dirname(page.output), { recursive: true });
    writeFileSync(page.output, document, "utf8");
  }

  console.log(
    `Generated ${pages.length} static HTML pages (homepage + ${writeups.length} write-ups).`
  );
} finally {
  await vite.close();
}
'''

# Write all prepared changes only after all source checks passed.
for rel, content in changes.items():
    path = ROOT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")

print("Static HTML conversion applied successfully.")
print(f"Updated {len(changes)} files; added src/entry-server.jsx and scripts/prerender.js.")
print("Next: npm ci && npm run build && npm run preview")
