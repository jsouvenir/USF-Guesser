output "public_ip" {
  description = "Public IP of the app server"
  value       = aws_instance.app.public_ip
}

output "app_url" {
  description = "Health check URL"
  value       = "http://${aws_instance.app.public_ip}:${var.app_port}/api/health"
}

output "instance_id" {
  description = "EC2 instance ID (for console lookups / system log)"
  value       = aws_instance.app.id
}