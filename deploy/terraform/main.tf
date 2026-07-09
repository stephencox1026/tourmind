variable "region" {
  default = "us-east-1"
}

variable "cluster_name" {
  default = "tourmind-eks"
}

# Minimal EKS module stub — run terraform init/plan after configuring AWS credentials.
# Estimated cost ~$150/mo; tear down when not demoing.

output "cluster_name" {
  value = var.cluster_name
}

output "note" {
  value = "Wire to terraform-aws-modules/eks when AWS credentials are available."
}
