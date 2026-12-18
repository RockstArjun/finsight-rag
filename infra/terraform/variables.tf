variable "aws_region" {
  type        = string
  description = "Target AWS region."
  default     = "us-east-1"
}

variable "aws_endpoint_url" {
  type        = string
  description = "Custom AWS API endpoint (e.g. Floci at http://host.docker.internal:4566). Leave empty for real AWS."
  default     = ""
}

variable "environment" {
  type        = string
  description = "Environment prefix for provisioned resources."
  default     = "floci"
}

variable "db_name" {
  type        = string
  description = "Single PostgreSQL database name."
  default     = "finsight"
}

variable "db_username" {
  type        = string
  description = "Master PostgreSQL username."
  default     = "postgres"
}

variable "db_password" {
  type        = string
  description = "Master PostgreSQL password (pass via TF_VAR_db_password)."
  sensitive   = true
  default     = "postgres"
}

variable "jwt_secret" {
  type        = string
  description = "JWT signing secret stored in Secrets Manager (pass via TF_VAR_jwt_secret)."
  sensitive   = true
  default     = "local-dev-jwt-secret-change-in-production-32b"
}

variable "secret_name" {
  type        = string
  description = "Secrets Manager secret name."
  default     = "finsight/app"
}

variable "enable_rds" {
  type        = bool
  description = "Whether Terraform provisions the RDS PostgreSQL instance."
  default     = true
}

variable "enable_elasticache" {
  type        = bool
  description = "Whether Terraform provisions the ElastiCache Redis cluster."
  default     = true
}

variable "container_db_host" {
  type        = string
  description = "Optional hostname override used inside container connection strings (e.g. host.docker.internal for Floci on Docker Desktop)."
  default     = ""
}

variable "container_redis_host" {
  type        = string
  description = "Optional hostname override used inside container Redis URLs."
  default     = ""
}

variable "container_redis_port" {
  type        = number
  description = "Optional port override for container Redis URLs (e.g. 6380 host mapping for Floci)."
  default     = 0
}
