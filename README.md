# NotAlive — Cyber Research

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
