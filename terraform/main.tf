resource "kubernetes_namespace_v1" "environment" {
  lifecycle {
    ignore_changes = [
      metadata[0].annotations["cattle.io/status"],
      metadata[0].annotations["lifecycle.cattle.io/create.namespace-auth"]
    ]
  }
  for_each = toset(["dev", "test", "prod"])

  metadata {
    name = "assessment-${each.key}"
  }
}

resource "kubernetes_resource_quota_v1" "environment" {
  for_each = kubernetes_namespace_v1.environment

  metadata {
    name      = "environment-quota"
    namespace = each.value.metadata[0].name
  }

  spec {
    hard = {
      "pods"            = "2"
      "requests.cpu"    = "200m"
      "requests.memory" = "256Mi"
      "limits.cpu"      = "500m"
      "limits.memory"   = "512Mi"
    }
  }
}

resource "kubernetes_limit_range_v1" "environment" {
  for_each = kubernetes_namespace_v1.environment

  metadata {
    name      = "container-limits"
    namespace = each.value.metadata[0].name
  }

  spec {
    limit {
      type = "Container"

      default_request = {
        cpu    = "50m"
        memory = "64Mi"
      }

      default = {
        cpu    = "200m"
        memory = "128Mi"
      }
    }
  }
}
