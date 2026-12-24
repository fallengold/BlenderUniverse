# Blendkit Asset Service

This package owns Blendkit catalog access, preview normalization, idempotent asset
installation, cache maintenance, optional owner authentication, and the official
`bk_client` child process. It exposes a role-neutral HTTP service; MCP presentation
belongs to `blender_universe.providers.blendkit_mcp`.

Service endpoints are `/health`, `/search`, `/preview`, and `/install`. The
`blendkit-stack` command starts the configured official client, waits for readiness,
then serves HTTP on `BLENDKIT_SERVICE_PORT`.

Required environment:

```text
BLENDKIT_CLIENT_BIN
BLENDKIT_DOWNLOAD_ROOT
BLENDKIT_CLIENT_PORT
BLENDKIT_SERVICE_PORT
```

Optional owner authentication is performed with `blendkit-auth`; credentials are
never model tools. OAuth PKCE S256 is retained because the external protocol requires
it.

Install and update are one idempotent download operation. A package matching the
provider asset base/version and expected file state is reused. Installation uses a
staging directory followed by one atomic directory rename.

Cache reset:

```bash
blendkit-clean /absolute/download/root
```

This removes `.search`, `.previews`, `.staging`, and abandoned partial state while
preserving published asset packages.
