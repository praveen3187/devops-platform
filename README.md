# DevOps Platform — End-to-End Production Pipeline

A **production-grade DevOps project** demonstrating a complete cloud-native deployment lifecycle:
Python Flask REST API → Docker → Kubernetes (EKS) → GitHub Actions CI/CD → Terraform (AWS) → Prometheus + Grafana monitoring.

Built to showcase real-world DevOps engineering practices across the full stack.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        GitHub Actions CI/CD                     │
│   Code Push → Test → Security Scan → Build Image → Deploy      │
└────────────────────────────┬────────────────────────────────────┘
                             │
              ┌──────────────▼──────────────┐
              │      Amazon ECR              │
              │  (Docker Image Registry)     │
              └──────────────┬──────────────┘
                             │
┌────────────────────────────▼────────────────────────────────────┐
│                    AWS (Terraform-managed)                       │
│                                                                 │
│   ┌─────────────────────────────────────────────────────────┐   │
│   │                    VPC (10.0.0.0/16)                    │   │
│   │                                                         │   │
│   │  Public Subnets          Private Subnets                │   │
│   │  ┌────────────┐          ┌───────────────────────────┐  │   │
│   │  │  Internet  │          │     EKS Node Group        │  │   │
│   │  │  Gateway   │          │  ┌────────┐ ┌────────┐   │  │   │
│   │  └────────────┘          │  │  Pod   │ │  Pod   │   │  │   │
│   │                          │  │  API   │ │  API   │   │  │   │
│   │                          │  └────────┘ └────────┘   │  │   │
│   │                          │     HPA (2–10 replicas)   │  │   │
│   │                          └───────────────────────────┘  │   │
│   └─────────────────────────────────────────────────────────┘   │
│                                                                 │
│   S3 (Artifacts)          ECR (Images)                         │
└─────────────────────────────────────────────────────────────────┘
                             │
              ┌──────────────▼──────────────┐
              │   Prometheus + Grafana       │
              │  (Metrics & Dashboards)      │
              └─────────────────────────────┘
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| Application | Python 3.12, Flask, Gunicorn |
| Containerization | Docker (multi-stage build) |
| Orchestration | Kubernetes (AWS EKS), Helm |
| Autoscaling | Horizontal Pod Autoscaler (CPU + Memory) |
| CI/CD | GitHub Actions |
| Infrastructure | Terraform (AWS VPC, EKS, ECR, S3, IAM) |
| Monitoring | Prometheus + Grafana |
| Security | Trivy scanning, non-root containers, read-only filesystem |

---

## Project Structure

```
devops-platform/
├── app/
│   ├── main.py                  # Flask REST API with Prometheus metrics
│   └── requirements.txt
├── tests/
│   └── test_api.py              # 15 unit tests (100% endpoint coverage)
├── docker/
│   ├── Dockerfile               # Multi-stage production build
│   └── docker-compose.yml       # Local dev with Prometheus + Grafana
├── k8s/
│   └── helm/devops-platform/
│       ├── Chart.yaml
│       ├── values.yaml          # HPA, PDB, rolling updates, anti-affinity
│       └── templates/
│           └── deployment.yaml  # Deployment + Service + HPA + PDB
├── terraform/
│   ├── main.tf                  # VPC, EKS, ECR, S3, IAM
│   ├── variables.tf
│   └── outputs.tf
├── monitoring/
│   ├── prometheus/prometheus.yml
│   └── grafana/dashboard.json   # Pre-built API dashboard
└── .github/workflows/
    └── ci-cd.yml                # Full 4-stage pipeline
```

---

## CI/CD Pipeline (GitHub Actions)

```
Push to main
     │
     ▼
┌─────────┐    ┌──────────────┐    ┌───────────────────┐    ┌────────────┐
│  Test   │───▶│ Security     │───▶│  Build & Push     │───▶│  Deploy    │
│         │    │ Scan (Trivy) │    │  Docker → ECR     │    │  to EKS    │
│ pytest  │    │              │    │  (multi-stage)    │    │  via Helm  │
│ 15 tests│    │ CRITICAL CVE │    │  image hardening  │    │            │
└─────────┘    └──────────────┘    └───────────────────┘    └────────────┘
                                                                   │
                                                         Auto-rollback on failure
```

**Key pipeline features:**
- Automated testing with coverage report on every PR
- Trivy security scanning — blocks on CRITICAL CVEs
- Docker layer caching for faster builds
- Helm-based zero-downtime rolling deployments
- Automatic rollback if deployment health checks fail
- Smoke tests run against production post-deploy

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Liveness probe |
| GET | `/ready` | Readiness probe |
| GET | `/metrics` | Prometheus metrics |
| GET | `/api/v1/items` | List all items |
| POST | `/api/v1/items` | Create item |
| GET | `/api/v1/items/:id` | Get item by ID |
| PUT | `/api/v1/items/:id` | Update item |
| DELETE | `/api/v1/items/:id` | Delete item |

---

## Quick Start (Local)

**Prerequisites:** Docker, Docker Compose

```bash
# 1. Clone the repo
git clone https://github.com/<your-username>/devops-platform.git
cd devops-platform

# 2. Run tests
pip install -r app/requirements.txt
pytest tests/ -v

# 3. Start everything locally (API + Prometheus + Grafana)
cd docker
docker-compose up --build

# 4. Test the API
curl http://localhost:5000/health
curl http://localhost:5000/api/v1/items
curl -X POST http://localhost:5000/api/v1/items \
  -H "Content-Type: application/json" \
  -d '{"name": "Test Item", "description": "My first item"}'

# 5. View metrics dashboard
# Prometheus: http://localhost:9090
# Grafana:    http://localhost:3000  (admin / admin)
```

---

## Deploy to AWS

**Prerequisites:** AWS CLI, Terraform >= 1.7, kubectl, Helm >= 3

```bash
# 1. Provision infrastructure
cd terraform
terraform init
terraform plan -out=tfplan
terraform apply tfplan

# 2. Configure kubectl
aws eks update-kubeconfig --name devops-platform-cluster --region us-east-1

# 3. Deploy via Helm
helm upgrade --install devops-platform ./k8s/helm/devops-platform \
  --namespace production \
  --create-namespace \
  --set image.repository=$(terraform output -raw ecr_repository_url) \
  --set image.tag=latest

# 4. Verify
kubectl get pods -n production
kubectl get hpa -n production
```

---

## Kubernetes Features

- **Zero-downtime deployments** — rolling update strategy (maxUnavailable: 0)
- **Autoscaling** — HPA scales 2→10 pods based on CPU (70%) and memory (80%)
- **High availability** — pod anti-affinity spreads pods across AZs
- **Self-healing** — liveness + readiness probes with automatic pod restart
- **Pod Disruption Budget** — minimum 1 pod always available during maintenance
- **Security hardening** — non-root user, read-only filesystem, dropped Linux capabilities

---

## Monitoring

Prometheus scrapes `/metrics` every 10 seconds. The Grafana dashboard shows:

- Request rate (req/s) by endpoint
- Error rate with threshold alerts (green < 1% → yellow < 5% → red)
- P50 / P95 / P99 latency
- Active pod count from EKS

---

## Security

- Multi-stage Docker build — minimal attack surface in runtime image
- Container runs as non-root user (UID 1000)
- Read-only root filesystem in Kubernetes
- All Linux capabilities dropped
- Trivy scans both source code and Docker image in CI
- AWS IAM roles follow least-privilege principle
- S3 state bucket encrypted at rest (AES-256)

---

## Key Outcomes This Architecture Delivers

| Metric | Result |
|---|---|
| Deployment frequency | On every push to `main` |
| Pipeline duration | ~4 minutes (with layer caching) |
| Availability target | 99.9% (via HPA + PDB + multi-AZ) |
| Rollback time | < 2 minutes (automatic via Helm) |
| Security posture | Zero CRITICAL CVEs gate deployments |

---

## Author

**Sri Sai Praveen**
DevOps Engineer · AWS Certified Developer
[LinkedIn](https://linkedin.com) · srisai@myjobsmail.com
