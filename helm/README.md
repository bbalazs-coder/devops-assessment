# Helm chart

I use one shared chart for DEV, TEST and PROD. Fleet deploys this chart directly from the application repository using `../gitrepo.yaml`.

## Validation

From the application repository root:

```sh
helm lint ./helm
helm template myapp ./helm
```

## Configuration

- `image.repository`, `image.digest` (preferred over `image.tag`), `imagePullSecrets`: container image settings.
- `environment`: application environment.
- `resources`, `service.port`, `ingress.enabled`: runtime settings.

The Service maps port 80 to the named `http` container port (5000). Health probes use `/health`. I use one non-root replica and Recreate because the application stores data in memory. Ingress is disabled by default because the API has no authentication.

The `env/` directory contains the Fleet options for DEV, TEST and PROD. The `helm.values` section of each file overrides the common `values.yaml`. These options files are not standalone Helm values files.

After chart changes, validate the chart before committing. Shared chart changes can affect all three environments. For image-only promotion, change the digest in the chosen `env/` file and push with `-o ci.skip`. Do not manually upgrade Fleet-managed releases.

See the [root README](../README.md#4-deploy-and-promote) for deployment and verification.
