# USF-Guesser: Terraform Infrastructure (AWS EC2)

**Course:** CIS4930 · Terraform & Docker IaC Assignment
**Option:** 6 (Design Your Own) on the AWS Learner Lab environment

## Purpose

This folder holds the Infrastructure as Code for [USF-Guesser](https://github.com/jsouvenir/USF-Guesser), a GeoGuessr-style campus game. Terraform provisions an EC2 instance and security group on AWS. On first boot, a `user_data` script installs Docker and Docker Compose, generates a database password on the instance, and starts three containers: the FastAPI backend (pulled from GHCR), PostGIS, and Redis. A test script then checks the API's `/api/health` endpoint, which confirms the API can reach the database.

**Industry application:** Teams define servers in version-controlled code instead of console clicks. The same config can be reviewed, reproduced on another account, torn down cleanly, and run automatically from a CI/CD pipeline (the follow-on GitHub Actions project). Secrets are generated on the server at boot, so they never appear in the repo or Terraform state.

## Architecture

```
terraform apply
   ├── aws_security_group        port 8000 open; SSH only when my_ip is passed
   │     ├── ingress rule: app (8000)
   │     ├── ingress rule: ssh (optional, count = 0 or 1)
   │     └── egress rule: all outbound
   └── aws_instance (t3.micro, us-east-1, Amazon Linux 2023)
          └── user_data.sh.tftpl
                ├── install Docker + Compose plugin
                ├── write .env (random DB password, chmod 600)
                ├── write docker-compose.yml (from docker-compose.prod.yml)
                └── docker compose up -d
                      ├── api    ghcr.io/jsouvenir/usf-guesser-api  :8000
                      ├── db     postgis/postgis (named volume, healthcheck, not exposed)
                      └── redis

test.sh → curl http://<public-ip>:8000/api/health (retries) → exit 0 pass / 1 fail
```

## Files

```
infra/
├── main.tf                   provider, security group + rules, EC2 instance
├── variables.tf              region, app port, AMI ID, instance type, my IP
├── outputs.tf                public IP, health check URL, instance ID
├── user_data.sh.tftpl        boot script (Terraform template)
├── docker-compose.prod.yml   api + PostGIS + Redis, inserted into user_data
├── test.sh                   automated health check with retries
└── README.md
```

## Prerequisites

- Terraform, AWS CLI, Docker installed
- AWS Learner Lab session started
- Credentials from **AWS Details → AWS CLI** in `~/.aws/credentials` (they expire when the session ends, so re-copy each session)
- API image pushed to GHCR (`linux/amd64`) and set to **public**

Verify:

```bash
terraform version
docker version
docker ps
aws sts get-caller-identity
```

## Deploy, Test, Destroy

Run from `infra/`:

```bash
terraform init
terraform fmt
terraform validate
terraform plan
terraform apply

./test.sh             # waits for boot, then checks /api/health
echo $?               # 0 = pass

terraform plan        # expected: No changes
terraform destroy
```

Allow 3 to 5 minutes after `apply` for the instance to install Docker and pull images. `test.sh` retries for about 3 minutes.

**Optional SSH for debugging:**

```bash
terraform apply -var="my_ip=$(curl -s ifconfig.me)/32"
ssh -i ~/.ssh/labsuser.pem ec2-user@$(terraform output -raw public_ip)
sudo tail -50 /var/log/cloud-init-output.log
terraform apply       # closes SSH again
```

## Notes

- **Second plan shows no changes** because the AMI ID is pinned and no values depend on the network you run from.
- **Boot log without SSH:** `aws ec2 get-console-output --instance-id $(terraform output -raw instance_id) --latest --output text`
- **Data persistence:** the database lives in a named Docker volume, so it survives container restarts. It is deleted with the instance on `destroy` or when `user_data` changes.
- **Budget:** Learner Lab has $50. `t3.micro` costs about a cent an hour. Always `terraform destroy` when finished.

## Next: CI/CD Project (Part 2)

- Move state to an S3 backend so local runs and GitHub Actions share it
- Add Learner Lab credentials (including session token) as GitHub secrets, refreshed before each run
- `.github/workflows/deploy.yml`: on push, build and push the image, `terraform apply`, run `test.sh`
- `.github/workflows/destroy.yml`: manual teardown
