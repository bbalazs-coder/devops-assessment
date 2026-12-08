# Code review

The project has a good basic structure. I would fix these five issues first to get a working and maintainable delivery flow. My comments refer to the original project.

## 1. Implement the application and Dockerfile

`app/` only contains the endpoint specification and there is no Dockerfile. Start with the six required endpoints, input validation and unit tests. Build a small image, run it as a non-root user and check that the config create/read/delete flow works. An in-memory store is enough for this demo.

## 2. Fix Service and Ingress routing

In `helm/templates/service.yaml`, the selector is `app: myapps`, but the pods use `app: myapp`. The Service would have no matching endpoints. The target port is 8080 instead of the application's 5000. In `ingress.yaml`, the backend is `homeworks` instead of `myapp`. Use consistent labels, a named container port and the actual Service name. Test HTTP traffic through the Service, not just Helm lint.

## 3. Fix Terraform and clarify ownership

In `terraform/main.tf`, the chart path `../helm/homework` is incorrect, `image.tag` is incomplete and `prod` is not quoted. The namespace is hardcoded, the declared variables are unused and provider versions are not pinned. Run `fmt`, `init`, `validate` and `plan` before applying. I would keep infrastructure in Terraform and give application deployment to a single tool. Keep state out of Git and commit the provider lockfile.

## 4. Complete the CI/CD workflow

The current CI jobs only print messages. Add real unit tests, image build and registry push. Tag images with the commit SHA and deploy by digest. Promote the same image across environments instead of rebuilding it. Connect the build to a deployment workflow and verify the rollout. I chose Fleet with an explicit Git change for deployment; a CI-driven GitOps update would be a further improvement. Keep credentials outside Git.

## 5. Improve deployment safety

The Deployment hardcodes the replica count and lacks health probes, resource settings and a security context. The default image uses `latest`, which makes releases less predictable. Add configurable resources, startup/readiness/liveness probes, non-root execution and immutable image references. Keep Ingress disabled until the API has appropriate authentication. Verify readiness and HTTP responses before promoting a release.
