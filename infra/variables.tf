variable "region" {
  description = "AWS region to deploy into"
  type        = string
  default     = "us-east-1"
}

variable "app_port" {
  description = "Port the backend container listens on"
  type        = number
  default     = 8000
}

variable "my_ip" {
  description = "Your public IP in CIDR form, for SSH"
  type        = string
  default     = null
}

variable "ami_id" {
  description = "Amazon Linux 2023 (x86_64) AMI in us-east-1, pinned so plans stay stable"
  type        = string
  default     = "ami-000d209a4fc9822c4"
}

variable "instance_type" {
  description = "EC2 instance size"
  type        = string
  default     = "t3.micro"
}