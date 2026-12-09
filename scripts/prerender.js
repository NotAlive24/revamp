import {
  mkdirSync,
  readFileSync,
  writeFileSync,
} from "node:fs";

import { dirname, resolve } from "node:path";
import { createServer } from "vite";

const root = process.cwd();
const distDir = resolve(root, "dist");
const templatePath = resolve(distDir, "index.html");

const template = readFileSync(templatePath, "utf8");
const rootPlaceholder = '<div id="root"></div>';

// Extract React 19's leading metadata and resource tags.
// They belong in the document head, not inside #root.
function extractHeadTags(markup) {
  const pattern =
    /^(?:\s*<(?:link|meta)\b[^>]*\/?>|\s*<title\b[^>]*>[\s\S]*?<\/title>|\s*<script\b[^>]*>[\s\S]*?<\/script>)*/i;

  const match = markup.match(pattern);
  const head = match?.[0] ?? "";

  return {
    head,
    body: markup.slice(head.length),
  };
}

if (!template.includes(rootPlaceholder)) {
  throw new Error("Missing #root placeholder in index.html");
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
    {
      url: "/",
      output: templatePath,
    },
    ...writeups.map((writeup) => ({
      url: `/writeups/${writeup.slug}`,
      output: resolve(
        distDir,
        "writeups",
        writeup.slug,
        "index.html"
      ),
    })),
  ];

  const seen = new Set();

  for (const page of pages) {
    if (seen.has(page.url)) {
      throw new Error(`Duplicate route: ${page.url}`);
    }

    seen.add(page.url);

    const { html } = render(page.url);
    const { head, body } = extractHeadTags(html);

    if (/<(?:title|meta|link)\b/i.test(body)) {
      throw new Error(
        `Unprocessed metadata found in page body: ${page.url}`
      );
    }

    const document = template
      .replace(
        rootPlaceholder,
        `<div id="root">${body}</div>`
      )
      .replace(
        "</head>",
        `${head}\n  </head>`
      );

    mkdirSync(dirname(page.output), {
      recursive: true,
    });

    writeFileSync(page.output, document, "utf8");
  }

  console.log(
    `Generated ${pages.length} static HTML pages (homepage + ${writeups.length} write-ups).`
  );

} finally {
  await vite.close();
}