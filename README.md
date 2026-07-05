# ComfyUI Skopon

Unified ComfyUI custom node pack for the Skopon workflow. One install registers four nodes:

| Node | Class ID | Purpose |
| --- | --- | --- |
| Skopon Start | `SkoponStart` | Fetch stage webhook payload and expose workflow inputs |
| Skopon Unpack | `SkoponUnpack` | Unpack package JSON into a result map keyed by card |
| Skopon JSON Get | `SkoponJsonGet` | Read values from JSON using dot/bracket paths |
| Skopon Get Package Item | `SkoponGetPackageItem` | Read url/content/data from unpacked package items |

## Install

```bash
pnpm install
uv sync --locked --group dev
pnpm build
```

Install into ComfyUI via the Comfy Registry as `comfyui-skopon`, or symlink this repo into `ComfyUI/custom_nodes/comfyui-skopon`.

## Migration from split packages

If you previously installed separate packages (`comfyui-start-node`, `comfyui-skopon-unpack`, `comfyui-skopon-get`, `comfyui-skopon-get-package-item`), uninstall them before installing `comfyui-skopon`. Running both causes duplicate node type registration.

Existing workflows do not need changes — node class IDs are unchanged.

## Development

```bash
pnpm dev
pnpm typecheck
pnpm test
pnpm test:unit
pnpm test:e2e
```

`pnpm test:e2e` builds the frontend, provisions a scoped ComfyUI install, and runs the Playwright smoke suite.

## Docs

- [Testing](docs/TESTING.md)

## Publishing

After tests pass locally, add `REGISTRY_ACCESS_TOKEN` in GitHub and run the `Publish to Comfy registry` workflow.

## License

MIT
