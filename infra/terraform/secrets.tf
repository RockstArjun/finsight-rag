locals {
  rds_port = var.enable_rds ? aws_db_instance.finsight[0].port : 5432
  rds_container_host = (
    length(trimspace(var.container_db_host)) > 0
    ? var.container_db_host
    : (var.enable_rds ? aws_db_instance.finsight[0].address : "postgres")
  )
  database_url_container = "postgresql://${var.db_username}:${var.db_password}@${local.rds_container_host}:${local.rds_port}/${var.db_name}"
  database_url_host      = "postgresql://${var.db_username}:${var.db_password}@127.0.0.1:${local.rds_port}/${var.db_name}"

  redis_raw_port = var.enable_elasticache ? aws_elasticache_cluster.finsight[0].cache_nodes[0].port : 6379
  redis_port = (
    var.container_redis_port > 0 ? var.container_redis_port : local.redis_raw_port
  )
  redis_container_host = (
    length(trimspace(var.container_redis_host)) > 0
    ? var.container_redis_host
    : (var.enable_elasticache ? aws_elasticache_cluster.finsight[0].cache_nodes[0].address : "redis")
  )
  redis_url_container = "redis://${local.redis_container_host}:${local.redis_port}/0"
  redis_url_host      = "redis://127.0.0.1:${local.redis_port}/0"
}

resource "aws_secretsmanager_secret" "app" {
  name                    = var.secret_name
  recovery_window_in_days = 0
}

resource "aws_secretsmanager_secret_version" "app" {
  secret_id = aws_secretsmanager_secret.app.id
  secret_string = jsonencode({
    AUTH_JWT_SECRET            = var.jwt_secret
    ENTERPRISE_DATABASE_URL    = local.database_url_container
    AGENT_RUN_DATABASE_URL     = local.database_url_container
    OBSERVABILITY_DATABASE_URL = local.database_url_container
    REDIS_URL                  = local.redis_url_container
    S3_ARTIFACTS_BUCKET        = aws_s3_bucket.artifacts.bucket
    S3_BACKUPS_BUCKET          = aws_s3_bucket.backups.bucket
  })
}
