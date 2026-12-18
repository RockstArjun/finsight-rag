output "aws_endpoint_url" {
  value = var.aws_endpoint_url
}

output "secrets_manager_secret_id" {
  value = aws_secretsmanager_secret.app.name
}

output "secrets_manager_secret_arn" {
  value = aws_secretsmanager_secret.app.arn
}

output "artifacts_bucket_name" {
  value = aws_s3_bucket.artifacts.bucket
}

output "backups_bucket_name" {
  value = aws_s3_bucket.backups.bucket
}

output "rds_endpoint" {
  value = var.enable_rds ? aws_db_instance.finsight[0].endpoint : null
}

output "database_url" {
  value     = local.database_url_host
  sensitive = true
}

output "database_url_container" {
  value     = local.database_url_container
  sensitive = true
}

output "elasticache_endpoint" {
  value = var.enable_elasticache ? "${aws_elasticache_cluster.finsight[0].cache_nodes[0].address}:${aws_elasticache_cluster.finsight[0].cache_nodes[0].port}" : null
}

output "redis_url" {
  value     = local.redis_url_host
  sensitive = true
}
