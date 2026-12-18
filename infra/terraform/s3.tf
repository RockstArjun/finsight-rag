resource "aws_s3_bucket" "artifacts" {
  bucket        = "finsight-${var.environment}-artifacts"
  force_destroy = true
}

resource "aws_s3_bucket" "backups" {
  bucket        = "finsight-${var.environment}-backups"
  force_destroy = true
}
