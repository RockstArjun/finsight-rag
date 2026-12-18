locals {
  use_custom_endpoint = length(trimspace(var.aws_endpoint_url)) > 0
}

provider "aws" {
  region                      = var.aws_region
  access_key                  = local.use_custom_endpoint ? "test" : null
  secret_key                  = local.use_custom_endpoint ? "test" : null
  skip_credentials_validation = local.use_custom_endpoint
  skip_metadata_api_check     = local.use_custom_endpoint
  skip_requesting_account_id  = local.use_custom_endpoint
  s3_use_path_style           = local.use_custom_endpoint

  dynamic "endpoints" {
    for_each = local.use_custom_endpoint ? [1] : []
    content {
      s3             = var.aws_endpoint_url
      secretsmanager = var.aws_endpoint_url
      rds            = var.aws_endpoint_url
      elasticache    = var.aws_endpoint_url
    }
  }
}
