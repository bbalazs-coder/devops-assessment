output "namespaces" {
  description = "Namespaces available for Fleet deployments."
  value       = { for env, ns in kubernetes_namespace_v1.environment : env => ns.metadata[0].name }
}
