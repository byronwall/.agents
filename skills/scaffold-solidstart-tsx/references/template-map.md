# Template map

Read this reference when the generated structure needs customization.

## Root files

- `vite.config.ts`: SolidStart, Nitro and the dev port.
- `package.json`: pnpm scripts and Node 24 dependencies.
- `pnpm-workspace.yaml`: pnpm 11 dependency build approvals.
- `tsconfig.json`: strict TypeScript and TSX settings.
- `.gitignore`: generated dependency and build directories.
- `README.md`: short local setup instructions.

## Application files

- `src/app.tsx`: router and global stylesheet entry.
- `src/entry-client.tsx`: client mount.
- `src/entry-server.tsx`: HTML document and server handler.
- `src/routes/index.tsx`: typed client request and page state.
- `src/routes/[...404].tsx`: the page for an unknown address.
- `src/routes/api/app-data.ts`: reads and changes the data.
- `src/routes/api/changes.ts`: tells the page when a data file changes.
- `src/server/store.ts`: the data folder, safe writes and the watcher.
- `src/components/AppShell.tsx`: first reusable TSX component.
- `src/types/app-data.ts`: shared client and server contract.
- `src/styles.css`: light and dark colors and minimal styles.

## Safe extension points

- Add API routes under `src/routes/api/`.
- Add page routes under `src/routes/`.
- Add domain types under `src/types/`.
- Add a data file with a `read` and `update` pair in `src/server/`. Import that folder only from API routes.
- Split large surfaces into `src/components/`.

Do not add a root `index.html`. SolidStart owns the HTML document through `src/entry-server.tsx`.
