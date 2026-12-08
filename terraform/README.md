# Terraform infrastructure

I use Terraform only for Kubernetes infrastructure. Fleet and Helm manage the application releases.

## Changes

- Removed the incomplete Helm release and unused application variables.
- Pinned the Kubernetes provider to 3.5.0.
- Used `for_each` to create the DEV, TEST and PROD namespaces with one ResourceQuota and LimitRange each.
- Ignored only the Rancher-managed `cattle.io/status` and `lifecycle.cattle.io/create.namespace-auth` annotations to avoid false drift.

## Usage

From this directory:

```sh
export TF_VAR_kubeconfig_path=/etc/rancher/rke2/rke2.yaml
terraform init
terraform fmt -check
terraform validate
terraform plan -out=infra.tfplan
terraform apply infra.tfplan
terraform output
terraform plan
```

Adapt the kubeconfig path to the cluster. Review the plan before applying. I verified that nine resources were created and a repeat plan reported no changes. Existing resources may need to be imported before applying.

| Setting | Per namespace quota | Per container default |
| --- | --- | --- |
| Pods | 2 | — |
| CPU request | 200m | 50m |
| Memory request | 256Mi | 64Mi |
| CPU limit | 500m | 200m |
| Memory limit | 512Mi | 128Mi |

These are demo limits, not reserved capacity. I keep state local for this demo. Commit `.terraform.lock.hcl`, but not state, plans, credentials or kubeconfig. Use a protected remote backend with locking for shared use.

Deleting a namespace also deletes its workloads and secrets. Remove Fleet deployments first and review any destroy plan.
