# ─── Smart Energy Africa — Infrastructure Terraform ───────────────────
terraform {
  required_version = ">= 1.6.0"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.0" }
  }
  backend "s3" {
    bucket = "sea-terraform-state"
    key    = "global/terraform.tfstate"
    region = "af-south-1"
  }
}

provider "aws" {
  region = var.aws_region
  default_tags { tags = { Project = "SmartEnergyAfrica", ManagedBy = "Terraform" } }
}

module "eks" { source = "./modules/eks"; cluster_name = var.cluster_name }
module "vpc" { source = "./modules/vpc"; cidr = "10.0.0.0/16" }
module "rds" { source = "./modules/rds"; engine = "postgres"; version = "15" }
