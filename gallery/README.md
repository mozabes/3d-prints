# Gallery

The site at <https://mozabes.github.io/3d-prints/>: a file explorer for every
project, its README and images, and each STL in 3D. React, react-three-fiber
and ygg-ui.

```bash
npm install
npm run dev     # http://127.0.0.1:5200
npm run build
```

`scripts/collect.mjs` runs first and copies every folder with a `README.md` into
`public/prints/`. It takes only files git would publish, so a new project shows
up by itself and ignored models never do. Restart `npm run dev` after adding or
changing files. Pushing to `main` deploys the site.

To embed it in another app, render `PrintGallery` from `src/embed.ts`, pass it
the router's `path`, `hrefFor` and `onNavigate`, and serve `public/prints/` as
`baseUrl`.

ygg-ui is vendored as a tarball in `vendor/` so the deploy needs no sibling
folder.
