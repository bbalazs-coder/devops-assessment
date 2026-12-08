variable "kubeconfig_path" {
  description = "Path to the Kubernetes kubeconfig file."
  type        = string
  default     = "~/.kube/config"
}
