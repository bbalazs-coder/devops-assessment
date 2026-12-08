# DevOps assessment

I implemented a small Python REST API and deployed it to three environments on a single-node RKE2 cluster. I kept infrastructure, image builds and application deployments separate to keep the solution simple.

## Architecture

```text
 devops-assessment
   app/ + Dockerfile -> GitLab CI (test, build) -> Container Registry
   terraform/       -> Namespaces, ResourceQuotas, LimitRanges
   helm/             -> Fleet + Helm -> DEV / TEST / PROD
     env/            -> Environment settings and image digests
```

[GitLab repository](https://gitlab.77.216.214.173.sslip.io/root/devops-assessment)

I use a single repository on an RKE2 platform with Rancher, Longhorn and GitLab.

The shared chart is in `helm/`; `helm/env/dev.yaml`, `test.yaml` and `prod.yaml` contain Fleet options and environment overrides. `gitrepo.yaml` tells Fleet to deploy the same chart with three sets of options. Terraform is run manually and manages only infrastructure.

## Implementation Summary

- **Application:** Implemented the six required endpoints using Flask, with input validation and ten unit tests. I use one Gunicorn worker because configuration is stored in memory.
- **Docker:** Added a small Python image, a non-root user and a Git commit-based version. The unused Gunicorn control socket is disabled for non-root execution.
- **Helm:** Fixed the Service selector, target port and Ingress backend. Added configurable values, health probes, resource limits and a non-root security context.
- **Terraform:** Replaced the incomplete Helm release with three namespaces, three ResourceQuotas and three LimitRanges. I pinned the Kubernetes provider and ignore only two Rancher-managed namespace annotations to avoid false drift.
- **CI/CD:** Added unit tests and a rootless BuildKit build that pushes the image to the GitLab registry. Fleet deploys an image when I update its digest in Git. This allows me to promote the same image without rebuilding it.

## User guide

### 1. Run the application locally

From the application repository root:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r app/requirements.txt
(cd app && ../.venv/bin/python -m unittest -v)
(cd app && ENVIRONMENT=dev APP_VERSION=1.0.0 ../.venv/bin/gunicorn \
  --no-control-socket --workers 1 --bind 127.0.0.1:5000 main:app)
```

In another terminal:

```sh
curl -fsS http://127.0.0.1:5000/health
curl -fsS http://127.0.0.1:5000/version
curl -fsS http://127.0.0.1:5000/env
curl -fsS -H 'Content-Type: application/json' \
  -d '{"name":"database_url","value":"postgres://example"}' \
  http://127.0.0.1:5000/config
curl -fsS http://127.0.0.1:5000/config/database_url
curl -fsS -X DELETE http://127.0.0.1:5000/config/database_url
```

Alternatively, with Docker installed:

```sh
docker build -t myapp:1.0.0 .
docker run --rm -p 127.0.0.1:5000:5000 myapp:1.0.0
```

I tested the container with BuildKit and Kubernetes, not a local Docker daemon.

### 2. Prepare infrastructure

Prerequisites: a Kubernetes cluster, kubeconfig, Terraform, Helm, GitLab with Container Registry and Kubernetes Runner, and Fleet with a registered target cluster.

```sh
cd terraform
export TF_VAR_kubeconfig_path=/etc/rancher/rke2/rke2.yaml
terraform init
terraform fmt -check
terraform validate
terraform plan -out=infra.tfplan
terraform apply infra.tfplan
terraform plan
```

Review the plan before applying. On a fresh cluster, Terraform creates nine resources. Change the kubeconfig path for other clusters. See [Terraform](terraform/README.md) for state and resource details.

Create the registry pull secrets and Fleet Git credentials before applying `gitrepo.yaml`. No credentials are committed to Git or passed into Terraform. From the repository root, for a fresh installation:

```bash
read -rp 'Registry deploy token username: ' REGISTRY_USER
read -rsp 'Registry deploy token password: ' REGISTRY_TOKEN; echo
for ENV in dev test prod; do
  kubectl create secret docker-registry registry-credentials \
    -n "assessment-$ENV" \
    --docker-server=registry.77.216.214.173.sslip.io \
    --docker-username="$REGISTRY_USER" --docker-password="$REGISTRY_TOKEN"
done
unset REGISTRY_USER REGISTRY_TOKEN

read -rp 'Fleet deploy token username: ' FLEET_USER
read -rsp 'Fleet deploy token password: ' FLEET_TOKEN; echo
kubectl create secret generic assessment-repo-auth -n fleet-local \
  --type=kubernetes.io/basic-auth \
  --from-file=username=<(printf '%s' "$FLEET_USER") \
  --from-file=password=<(printf '%s' "$FLEET_TOKEN")
unset FLEET_USER FLEET_TOKEN
```

Use a GitLab deploy token with `read_registry` for image pulls and one with `read_repository` for Fleet. Adapt the URLs in `gitrepo.yaml` and `helm/env/` for another installation. The referenced image digests must exist in the registry. These commands create new Secrets; do not recreate existing credentials blindly.

### 3. Build and publish

Push an application commit to GitLab. The `kubernetes`-tagged runner executes `unit-test` and then `build-image`. The image tag is the full commit SHA; `/version` returns the short SHA.

I use rootless BuildKit without a Docker daemon or privileged mode. The runner build container uses the AppArmor profile `Unconfined` to allow rootless BuildKit mount operations. BuildKit also uses `--oci-worker-no-process-sandbox`. Both are security trade-offs; the runner should only execute trusted builds. Build parallelism and runner concurrency are set to one for this small server.

### 4. Deploy and promote

From the repository root, apply the Fleet configuration after the namespaces, Secrets and images are ready:

```sh
kubectl apply --dry-run=server -f gitrepo.yaml
kubectl apply -f gitrepo.yaml
kubectl get gitrepos,bundles -n fleet-local
```

For a new image, update the image **manifest digest** in `helm/env/dev.yaml` to the digest from the build log. Then:

```sh
git diff
git add helm/env/dev.yaml
git commit -m "Promote image to DEV"
git push -o ci.skip
```

The push option skips the branch pipeline for this configuration-only change. Fleet still watches `main` and deploys the change automatically. Wait until Fleet reports the new Git commit, then check the rollout and version:

```sh
kubectl get gitrepos,bundles -n fleet-local
kubectl rollout status deployment/myapp -n assessment-dev --timeout=120s
kubectl -n assessment-dev port-forward svc/myapp 5000:80
# In another terminal:
curl -fsS http://127.0.0.1:5000/health
curl -fsS http://127.0.0.1:5000/version
curl -fsS http://127.0.0.1:5000/env
```

To promote the image, copy the same digest to `helm/env/test.yaml` or `helm/env/prod.yaml`, commit and push with `-o ci.skip`. To roll back, restore the previous digest in Git, provided the image is still in the registry. Do not manually upgrade a Fleet-managed release.

## Assumptions

- Three logical environments share one cluster. Each has one replica and one worker.
- The API is internal-only and stores strings in memory. It is not intended for real secrets.
- I use local Terraform state for this single-operator demo and provision credentials separately.
- I use the Recreate deployment strategy to avoid running two independent in-memory stores during an update.

## Known Limitations

- CI tests, builds and publishes the image. Deployment is triggered by a manual GitOps commit, not a CI deployment job. A CI job that updates GitOps and checks readiness is not implemented.
- The shared chart is not independently versioned per environment. Changes to its templates or defaults may affect all three environments.
- Configuration is lost on restart; there is no authentication or database. Ingress is disabled by default. There is a request size limit but no limit on the number of stored keys.
- Recreate causes brief downtime. The platform is single-node, without HA or separate cluster isolation for each environment.
- Base images, build tooling and transitive Python dependencies are not fully locked. There is no image scanning, signing or SBOM generation.

## Testing and Validation

| Check | Result |
| --- | --- |
| Unit tests | 10/10 passed |
| Local Gunicorn REST API | Required endpoints exercised |
| BuildKit build and registry push | Successful |
| Kubernetes image pull and startup | Successful |
| Helm lint, template, server dry-run and install | Passed |
| Service HTTP checks | 7/7 passed, including missing-key 404 |
| Optional Ingress | Server dry-run only |
| Terraform | 9 resources created; repeat plan: no changes |
| Fleet | Three bundles and Deployments ready |
| DEV promotion | DEV updated; TEST and PROD unchanged; Fleet 3/3 Ready |
| Environment HTTP checks | 9/9 passed: health, version and environment in DEV, TEST and PROD |

Final verified application versions: DEV `7455d5ce`, TEST and PROD `974de9a8`.

I did not separately test local Docker execution, live Ingress traffic, TEST/PROD promotion, rollback or Fleet drift correction.

## Production Improvements

For production, I would first add authentication and shared persistent storage, then support rolling updates and multiple replicas. I would also introduce isolated build runners, pinned dependencies and images, scanning, SBOMs and signing, protected remote Terraform state with locking, GitOps approval rules, automated smoke tests, monitoring and alerts.

See [REVIEW.md](REVIEW.md) for my feedback on the original project.
