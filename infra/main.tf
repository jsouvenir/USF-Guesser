# --- Terraform + provider setup ---
terraform {
  required_version = ">= 1.5"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.region
}

resource "aws_security_group" "app_sg" {
  name        = "usfguesser-sg"
  description = "Firewall for the USF-Guesser app server"

  tags = {
    Name = "usfguesser-sg"
  }
}
# Rule 1: anyone on the internet can reach the app port.
resource "aws_vpc_security_group_ingress_rule" "app" {
  security_group_id = aws_security_group.app_sg.id # attach to the SG above
  cidr_ipv4         = "0.0.0.0/0"                  # 0.0.0.0/0 = everyone
  from_port         = var.app_port                 # from/to = a port range;
  to_port           = var.app_port                 # same value = one port
  ip_protocol       = "tcp"
  description       = "App traffic"
}

# Rule 2: SSH only from your IP, for debugging user_data.
resource "aws_vpc_security_group_ingress_rule" "ssh" {
  count             = var.my_ip == null ? 0 : 1 # only opens ssh when a var is passed
  security_group_id = aws_security_group.app_sg.id
  cidr_ipv4         = var.my_ip # e.g. "203.0.113.5/32"
  from_port         = 22
  to_port           = 22
  ip_protocol       = "tcp"
  description       = "SSH from my IP"
}

# Rule 3: the instance can reach anything outbound
# (needed to download Docker and pull your image).
resource "aws_vpc_security_group_egress_rule" "all_out" {
  security_group_id = aws_security_group.app_sg.id
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "-1" # -1 = all protocols, all ports
  description       = "All outbound"
}

resource "aws_instance" "app" {
  ami           = var.ami_id        # which OS image to boot (Amazon Linux 2023)
  instance_type = var.instance_type # size of the machine (t3.micro)

  key_name                    = "vockey"                       # existing Learner Lab key pair, for SSH
  vpc_security_group_ids      = [aws_security_group.app_sg.id] # attach your firewall (a list)
  associate_public_ip_address = true                           # give it a public IP so you can reach it

  # boot script: Terraform fills ${compose_file} in the template before sending it to EC2
  user_data = templatefile("${path.module}/user_data.sh.tftpl", {
    compose_file = file("${path.module}/docker-compose.prod.yml")
  })
  user_data_replace_on_change = true # edit the script → rebuild the instance

  tags = {
    Name = "usfguesser-app"
  }
}
