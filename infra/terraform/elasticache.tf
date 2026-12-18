resource "aws_elasticache_cluster" "finsight" {
  count = var.enable_elasticache ? 1 : 0

  cluster_id           = "finsight-${var.environment}-redis"
  engine               = "redis"
  node_type            = "cache.t3.micro"
  num_cache_nodes      = 1
  parameter_group_name = "default.redis7"
  port                 = 6379
}
