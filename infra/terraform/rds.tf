resource "aws_db_instance" "finsight" {
  count = var.enable_rds ? 1 : 0

  identifier          = "finsight-${var.environment}-pg"
  allocated_storage   = 20
  engine              = "postgres"
  engine_version      = "16.4"
  instance_class      = "db.t3.micro"
  db_name             = var.db_name
  username            = var.db_username
  password            = var.db_password
  skip_final_snapshot = true
  publicly_accessible = local.use_custom_endpoint
}
