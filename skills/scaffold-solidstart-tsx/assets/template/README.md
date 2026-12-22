# __APP_TITLE__

A small SolidStart app that keeps its data in files. It needs Node 24.

```sh
pnpm install
pnpm dev
```

`pnpm typecheck` and `pnpm build` check it. `pnpm start` runs the build.

The data is in `data/app-data.json`. Edit it by hand or from a script, and the page updates. Set `DATA_DIR` to keep it in another folder.

The app has no sign-in, so `pnpm start` answers only on this computer. Set `HOST=0.0.0.0` to open it to your network. Anyone who can reach it can then change the data.
