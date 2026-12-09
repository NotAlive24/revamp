import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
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
      .replace("</head>", `    ${head}\n  </head>`);

    mkdirSync(dirname(page.output), { recursive: true });
    writeFileSync(page.output, document, "utf8");
  }

  console.log(
    `Generated ${pages.length} static HTML pages (homepage + ${writeups.length} write-ups).`
  );
} finally {
  await vite.close();
}
