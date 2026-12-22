
# Junior DevOps -- Highly Available Three-Tier Application on Kubernetes

A containerized Todo application deployed on Kubernetes. It uses an
HTML/CSS/JavaScript frontend served by Nginx, a Python Flask REST API,
and PostgreSQL managed by CloudNativePG (CNPG). The repository also
contains Helm deployment templates, a GitHub Actions CI/CD workflow, HPA
configuration, Prometheus/Grafana values, and a k6 load test.

> **Environment limitation:** The project has been developed on a local
> Minikube cluster. The three PostgreSQL instances currently run on the
> same Minikube node. Database replication is configured, but this does
> not provide node-level high availability.

## Contents

-   [Overview](#overview)
-   [Architecture](#architecture)
-   [Technology Stack](#technology-stack)
-   [Repository Structure](#repository-structure)
-   [Application and API](#application-and-api)
-   [Database and Persistence](#database-and-persistence)
-   [Docker Images](#docker-images)
-   [Kubernetes and Helm](#kubernetes-and-helm)
-   [Autoscaling](#autoscaling)
-   [CI/CD Pipeline](#cicd-pipeline)
-   [Monitoring](#monitoring)
-   [Load Testing](#load-testing)
-   [Local Development](#local-development)
-   [Validation Commands](#validation-commands)
-   [Security Notes](#security-notes)
-   [Known Limitations and Future
    Work](#known-limitations-and-future-work)

## Overview

The project demonstrates deployment and operation of a three-tier
application on Kubernetes:

1.  **Frontend:** HTML, CSS and JavaScript served by Nginx.
2.  **Backend:** Flask REST API running on Python 3.12.
3.  **Database:** PostgreSQL managed by CloudNativePG, configured with
    three instances.

Additional project capabilities include Docker containerization,
Helm-based deployment, backend horizontal pod autoscaling, persistent
storage, CI/CD through GitHub Actions, monitoring with Prometheus and
Grafana, and load testing with k6.

## Architecture

### Application request flow

![Junior DevOps Application Architecture](docs/Architecture.png)

``` text
                  USER / BROWSER
                        |
                        v
              Frontend NodePort Service
                    Port 30080
                        |
                        v
                Frontend Deployment
                  2 Nginx Pods
                        |
                        v
                   Nginx Proxy
                 /todos requests
                        |
                        v
              Backend ClusterIP Service
                    Port 5001
                        |
                        v
                Backend Deployment
                 Flask API Pods
                    2 to 4
                        |
                        v
                 todo-postgres-rw
                CNPG Read/Write Service
                        |
                        v
              CloudNativePG Cluster
              1 Primary + 2 Replicas
                        |
                        v
               Persistent Volumes
```

The browser sends requests to the relative path `/todos`. Nginx serves
the frontend files and proxies `/todos` requests to the Kubernetes
Service `junior-devops-backend` on port `5001`.

### CI/CD flow

``` text
Developer Push / Manual Trigger
              |
              v
       GitHub Repository
              |
              v
        GitHub Actions
       Self-hosted WSL Runner
              |
       +------+------+
       |             |
       v             v
 Backend Tests   Environment Check
       |             |
       v             |
 Docker Build & Push |
       |             |
       v             |
 GitLab Container   |
 Registry           |
       |             |
       +------+------+
              |
              v
       Helm Deployment
              |
              v
        Minikube Cluster
              |
              v
     Deployment Rollout Checks
```

**Platform clarification:** GitHub Actions runs the CI/CD workflow.
GitLab Container Registry is used as the Docker image registry; the
pipeline does not run on GitLab CI.

## Technology Stack

  Area                         Technologies
  ---------------------------- ------------------------------------
  Frontend                     HTML5, CSS3, JavaScript
  Web server / reverse proxy   Nginx
  Backend                      Python 3.12, Flask
  PostgreSQL driver            Psycopg 3
  Database                     PostgreSQL
  Database operator            CloudNativePG
  Containerization             Docker
  Orchestration                Kubernetes, Minikube
  Deployment management        Helm
  CI/CD                        GitHub Actions, self-hosted runner
  Container registry           GitLab Container Registry
  Autoscaling                  Kubernetes HPA (`autoscaling/v2`)
  Monitoring                   Prometheus, Grafana
  Load testing                 k6
  Unit testing                 Python `unittest`

## Repository Structure

``` text
junior-devops-ha-app/
├── .github/
│   └── workflows/
│       └── ci-cd.yml
├── backend/
│   ├── app.py
│   └── Dockerfile
├── backups/
│   └── PostgreSQL backup files
├── database/
│   └── init.sql
├── frontend/
│   ├── index.html
│   ├── nginx.conf
│   └── Dockerfile
├── helm/
│   └── junior-devops-ha-app/
│       ├── Chart.yaml
│       ├── values.yaml
│       └── templates/
├── k8s/
│   ├── backend-deployment.yaml
│   ├── backend-hpa.yaml
│   ├── backend-service.yaml
│   ├── cnpg-cluster.yaml
│   ├── cnpg-database.yaml
│   ├── cnpg-role.yaml
│   ├── frontend-deployment.yaml
│   ├── frontend-service.yaml
│   ├── postgres-endpoints.yaml
│   ├── postgres-service.yaml
│   ├── gitlab-deployer-role.yaml
│   └── gitlab-deployer-rolebinding.yaml
├── load-tests/
│   └── backend-load-test.js
├── monitoring/
│   ├── prometheus-values.yaml
│   └── grafana-values.yaml
├── tests/
│   └── test_app.py
├── daily-health-check.sh
├── docker-compose.yml
├── requirements.txt
└── README.md
```

Local files such as `.env`, virtual environments and the self-hosted
runner directory are not shown. Do not commit runner credentials or
environment secrets.

## Application and API

The Todo application supports creating, listing, editing, completing and
deleting tasks.

The Flask backend listens on port `5001`.

  -----------------------------------------------------------------------
  Method            Endpoint          Description       Success status
  ----------------- ----------------- ----------------- -----------------
  GET               `/`               Application       200
                                      welcome/status
                                      message

  GET               `/health`         Checks database   200 when healthy
                                      connectivity

  POST              `/todos`          Creates a Todo    201

  GET               `/todos`          Retrieves all     200
                                      Todos

  PUT               `/todos/<id>`     Updates task text 200
                                      and/or completion
                                      status

  DELETE            `/todos/<id>`     Deletes a Todo    200
  -----------------------------------------------------------------------

### Example API requests

Create a task:

``` bash
curl -X POST http://localhost:5001/todos \
  -H "Content-Type: application/json" \
  -d '{"task":"Learn Kubernetes"}'
```

List tasks:

``` bash
curl http://localhost:5001/todos
```

Mark a task as completed:

``` bash
curl -X PUT http://localhost:5001/todos/1 \
  -H "Content-Type: application/json" \
  -d '{"completed":true}'
```

Edit a task:

``` bash
curl -X PUT http://localhost:5001/todos/1 \
  -H "Content-Type: application/json" \
  -d '{"task":"Practice Helm"}'
```

Delete a task:

``` bash
curl -X DELETE http://localhost:5001/todos/1
```

Check backend and database health:

``` bash
curl http://localhost:5001/health
```

The health endpoint returns HTTP `200` when PostgreSQL is reachable and
HTTP `503` when the database check fails.

These examples assume the backend is reachable at `localhost:5001`, for
example through a Kubernetes port-forward.

## Database and Persistence

PostgreSQL is managed by CloudNativePG.

| Configuration | Value |
|---|---|
| CNPG cluster | `todo-postgres` |
| Namespace | `junior-devops` |
| Instances | 3 |
| Database | `todo_db` |
| Database owner | `todo_user` |
| Read/write service | `todo-postgres-rw` |
| Storage class | `standard` |
| Storage per instance | `1Gi` |
| CPU request and limit | `500m` |
| Memory request and limit | `512Mi` |

The cluster is configured with one primary and two replicas using PostgreSQL streaming replication. Each database instance has persistent storage configured through the CNPG cluster specification.

### Kubernetes Database Secret Setup

The backend requires a Kubernetes Secret named `todo-user-password` containing the PostgreSQL user's password.

For a fresh installation, create the application namespace:

```bash
kubectl create namespace junior-devops --dry-run=client -o yaml | kubectl apply -f -
```

Create the Kubernetes Secret:

```bash
kubectl create secret generic todo-user-password \
  --namespace junior-devops \
  --from-literal=password='<YOUR_DATABASE_PASSWORD>'
```

The password must match the password configured for the `todo_user` role in CloudNativePG.

Verify the Secret:

```bash
kubectl describe secret todo-user-password -n junior-devops
```

The Secret must contain the key `password`.

**Security guidelines:**
- Never commit database passwords or Secret values to Git.
- Never store passwords in Helm values files.
- Keep credentials consistent between CloudNativePG and the backend.
- Create the Secret before deploying resources that reference it.

### Backend Database Configuration

The backend uses these environment variables:

| Variable | Purpose |
|---|---|
| `DB_HOST` | PostgreSQL hostname |
| `DB_PORT` | PostgreSQL port |
| `DB_NAME` | Database name |
| `DB_USER` | Database username |
| `DB_PASSWORD` | Database password |

In Kubernetes, the backend connects through `todo-postgres-rw` on port `5432`. The password is read from the Secret `todo-user-password`, key `password`.

The CNPG `Database` resource is named `todo-db`, maintains database `todo_db`, assigns owner `todo_user`, and uses `databaseReclaimPolicy: retain`.

### Database Initialization

The repository includes `database/init.sql`, which creates the `todos` table if it does not already exist.

For a fresh database installation, execute the initialization script after creating the database:

```bash
psql -h <DATABASE_HOST> -p 5432 -U todo_user -d todo_db -f database/init.sql
```

This script creates the table structure required by the Todo application. It does not delete existing records.

### Useful Checks

```bash
kubectl get cluster todo-postgres -n junior-devops
kubectl get pods -n junior-devops
kubectl get pvc -n junior-devops
kubectl get services -n junior-devops
kubectl describe secret todo-user-password -n junior-devops
```

A controlled primary promotion was performed during project work. Cluster health, replication, application database connectivity and existing Todo records were checked afterward.

> **High-availability scope:** All three PostgreSQL instances currently run on the same Minikube node. Replication and controlled promotion were exercised, but protection against loss of the Minikube node is not demonstrated.

## Docker Images

The frontend and backend are built as separate images.

### Backend

- Base image: `python:3.12-slim`
- Working directory: `/app`
- Installs packages from `requirements.txt`
- Copies the backend application
- Creates and runs as a non-root user named `appuser`
- Exposes port `5001`
- Starts the Flask application using Gunicorn with 2 workers and a 60-second timeout

Build from the repository root:

``` bash
docker build -f backend/Dockerfile -t junior-devops-backend:local .
```

### Frontend

-   Base image: `nginx:alpine`
-   Copies `frontend/index.html` into the Nginx web root
-   Copies `frontend/nginx.conf` into the Nginx configuration directory
-   Exposes port `80`
-   Starts Nginx in the foreground

Build from the repository root:

``` bash
docker build -f frontend/Dockerfile -t junior-devops-frontend:local .
```

The CI workflow publishes images to:

``` text
registry.gitlab.com/tejagandham18/junior-devops-ha-app/backend
registry.gitlab.com/tejagandham18/junior-devops-ha-app/frontend
```

Images are tagged with the first seven characters of the Git commit SHA.

## Kubernetes and Helm

The application Helm chart is located at:

``` text
helm/junior-devops-ha-app
```

### Frontend configuration

  Setting                  Value
  ------------------------ --------------------------
  Deployment               `junior-devops-frontend`
  Replicas                 2
  Container port           80
  Service type             NodePort
  Service port             80
  NodePort                 30080
  CPU request / limit      `50m` / `250m`
  Memory request / limit   `32Mi` / `64Mi`

### Backend configuration

  Setting                  Value
  ------------------------ -------------------------
  Deployment               `junior-devops-backend`
  HPA minimum / maximum    2 / 4
  Container port           5001
  Service type             ClusterIP
  Service port             5001
  CPU request / limit      `100m` / `500m`
  Memory request / limit   `128Mi` / `256Mi`

The backend Deployment's replica count is managed by the HPA. The
frontend Deployment is configured for two replicas.

### Access the frontend

With the `devops-fresh` Minikube profile running:

``` bash
minikube -p devops-fresh service junior-devops-frontend -n junior-devops --url
```

Open the URL returned by Minikube in a browser.

### Inspect the deployment

``` bash
kubectl get pods -n junior-devops
kubectl get deployments -n junior-devops
kubectl get services -n junior-devops
helm list -n junior-devops
```

### Helm deployment command

The GitHub Actions workflow supplies commit-specific image tags:

``` bash
IMAGE_TAG="<7-character-commit-sha>"

helm upgrade --install junior-devops \
  helm/junior-devops-ha-app \
  --namespace junior-devops \
  --set backend.image.tag="$IMAGE_TAG" \
  --set frontend.image.tag="$IMAGE_TAG" \
  --wait \
  --timeout 5m
```

The chart's default image tag is `local-test`; the CI/CD workflow
overrides it with the current commit SHA. The chart uses the
`gitlab-registry` image pull Secret for private registry access.

## Autoscaling

The backend uses a Kubernetes HorizontalPodAutoscaler with API version
`autoscaling/v2`.

  Setting                      Value
  ---------------------------- -----------------------------
  HPA name                     `junior-devops-backend-hpa`
  Target Deployment            `junior-devops-backend`
  Minimum replicas             2
  Maximum replicas             4
  Metric                       CPU utilization
  Target average utilization   50%

Check HPA status:

``` bash
kubectl get hpa -n junior-devops
kubectl describe hpa junior-devops-backend-hpa -n junior-devops
```

During a previously recorded k6 HPA load test, backend replicas scaled
from 2 to 4.

## CI/CD Pipeline

The workflow is stored at:

``` text
.github/workflows/ci-cd.yml
```

### Triggers

-   Push to the `main` branch.
-   Manual execution through `workflow_dispatch`.

### Runner

All jobs use a GitHub Actions self-hosted runner running in WSL. The
runner requires access to Python, Git, Docker, `kubectl`, Helm and the
target Minikube/Kubernetes environment.

### Pipeline jobs

  -----------------------------------------------------------------------
  Job                                 Responsibility
  ----------------------------------- -----------------------------------
  Run Backend Tests                   Checks out source, creates a Python
                                      virtual environment, installs
                                      requirements, compiles backend
                                      Python files and runs unit tests

  Build and Push Docker Images        Authenticates to GitLab Container
                                      Registry using GitHub Secrets,
                                      builds both images and pushes
                                      commit-tagged images

  Verify WSL Runner and Kubernetes    Checks Python, Git, Docker, kubectl
                                      and Helm; verifies Kubernetes
                                      connectivity and the Helm release

  Deploy Application to Kubernetes    Runs Helm upgrade/install, waits
                                      for deployment and verifies
                                      backend/frontend rollouts
  -----------------------------------------------------------------------

The image build and environment verification jobs depend on backend
tests. The deployment job depends on both image publishing and
environment verification.

### Required GitHub repository secrets

-   `REGISTRY_USER`
-   `REGISTRY_PASSWORD`

Do not store credentials in source code or this README.

### Successful pipeline evidence

GitHub Actions Run #8 completed successfully, with all four jobs green:

1.  Run Backend Tests
2.  Build and Push Docker Images
3.  Verify WSL Runner and Kubernetes
4.  Deploy Application to Kubernetes

The self-hosted runner was started manually for this run. If it is not
running, jobs targeting `self-hosted` may remain queued until a runner
becomes available.

## Monitoring

Prometheus and Grafana configurations are stored in `monitoring/`.

### Prometheus

-   kube-state-metrics enabled.
-   Node exporter enabled.
-   Persistent storage enabled with a `2Gi` PVC.
-   Data retention: `3d`, with a retention size of `1GB`.
-   CPU request/limit: `100m` / `500m`.
-   Memory request/limit: `256Mi` / `512Mi`.
-   Alertmanager disabled.
-   Pushgateway disabled.

### Grafana

-   ClusterIP Service on port `80`.
-   Persistent storage enabled with a `1Gi` PVC.
-   Prometheus configured as the default data source:
    `http://prometheus-server.monitoring.svc.cluster.local`
-   Admin credentials read from the existing Secret `grafana-admin`.
-   CPU request/limit: `50m` / `200m`.
-   Memory request/limit: `128Mi` / `256Mi`.

This configuration provides metrics collection and dashboard
visualization. Alertmanager is disabled, so automated alert delivery is
not currently configured by these values.

## Load Testing

The k6 script is:

``` text
load-tests/backend-load-test.js
```

It sends requests to:

``` text
http://junior-devops-backend.junior-devops.svc.cluster.local:5001/health
```

The script configures:

-   5 virtual users.
-   60 seconds of test duration.
-   A check for HTTP status `200`.
-   A check that the response contains `database: connected`.
-   A one-second sleep between iterations.

### Previously recorded test results

  Test                   Requests   Checks   Checks passed   Average response
  -------------------- ---------- -------- --------------- ------------------
  Smoke test                    9       18            100%          116.49 ms
  Standard load test          276      552            100%           90.91 ms
  HPA load test             1,637    3,274            100%          105.94 ms

During the HPA load test, backend replicas scaled from 2 to 4. These are
previously recorded results; new test runs may produce different
measurements.

## Local Development

The repository includes `docker-compose.yml` and `database/init.sql` for
local Docker-based development.

Create and activate a Python virtual environment:

``` bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

The backend requires a reachable PostgreSQL database and the following
environment variables:

``` text
DB_HOST
DB_PORT
DB_NAME
DB_USER
DB_PASSWORD
```

Run the backend:

``` bash
python backend/app.py
```

The Flask application listens on port `5001`.

A local `.env` file may be used for development configuration. Keep it
out of Git and never share its contents. Check `docker-compose.yml` for
the exact local service names and port mappings before using Docker
Compose commands.

## Validation Commands

``` bash
# Application workloads
kubectl get pods -n junior-devops
kubectl get deployments -n junior-devops
kubectl get services -n junior-devops

# PostgreSQL / CNPG
kubectl get cluster todo-postgres -n junior-devops
kubectl get pvc -n junior-devops

# Autoscaling
kubectl get hpa -n junior-devops

# Helm
helm list -n junior-devops
```

To check backend health through a port-forward, run:

``` bash
kubectl port-forward service/junior-devops-backend 5001:5001 -n junior-devops
```

In another terminal:

``` bash
curl http://localhost:5001/health
```

Previously verified project outcomes include successful backend tests in
CI, successful image build/push, successful Kubernetes environment
checks, successful Helm deployment and rollout verification, healthy
database connectivity, a three-instance CNPG cluster with streaming
replicas, a controlled primary promotion followed by health/data checks,
successful recorded k6 checks, and HPA scaling from two to four backend
replicas.

## Security Notes

-   Registry credentials are provided through GitHub Actions Secrets.
-   The backend database password is provided through a Kubernetes
    Secret.
-   Grafana admin credentials are provided through an existing
    Kubernetes Secret.
-   Do not commit `.env`, runner credential files, registry passwords,
    database passwords or other secrets.
-   Review `.gitignore` and `.dockerignore` to ensure secrets, local
    build artifacts and files not intended for publication are excluded.
-   Use appropriately scoped credentials and rotate any credential that
    may have been exposed.

## Known Limitations and Future Work

1.  **Single-node Minikube:** The three CNPG instances currently share
    one Minikube node. This does not demonstrate node-level high
    availability.
2.  **Ingress:** The inspected Helm chart exposes the frontend through a
    NodePort Service. An Ingress resource was not present in the
    inspected chart templates.
3.  **Health probes:** The inspected frontend and backend Deployment
    templates do not define Kubernetes readiness or liveness probes.
4.  **Continuous database backups:** Manual SQL backup files exist, but
    scheduled/continuous CNPG backup automation and recovery have not
    been verified as configured.
5.  **Alerting:** Alertmanager is disabled. Metrics and dashboards are
    configured, but automated alert delivery is not established by the
    current Prometheus values.
6.  **Failure testing:** A controlled PostgreSQL primary promotion was
    performed. A separate unplanned primary-failure test should be
    completed and documented before claiming that the full automatic
    failover scenario has been proven.
7.  **Runner lifecycle:** The self-hosted runner was started manually in
    a WSL terminal. A persistent service or reliable startup procedure
    would improve availability.
8.  **Production readiness:** Authentication, authorization, TLS,
    external secrets management, multi-node scheduling and
    disaster-recovery procedures require further work before production
    use.

Potential improvements:

-   Add and validate readiness and liveness probes.
-   Configure and test Ingress if required by the assignment.
-   Configure scheduled PostgreSQL backups and test restoration.
-   Test unplanned primary failure and replica promotion in a controlled
    environment.
-   Use a multi-node Kubernetes cluster to demonstrate node-level
    availability.
-   Enable and configure alerting if required.
-   Improve self-hosted runner lifecycle management.
-   Document operational recovery procedures.

------------------------------------------------------------------------

## Project Status

The application, Helm deployment, database replication setup, monitoring
configuration, load-testing script and four-stage GitHub Actions
workflow have been implemented and exercised.

The latest recorded GitHub Actions Run #8 completed successfully with
all four jobs green.

Remaining project work includes completing the architecture diagram,
carrying out final validation against the assignment acceptance
criteria, and collecting submission evidence. Keep the limitations above
visible until the corresponding improvements are implemented and
verified.

## PostgreSQL Automatic Failover Test

- Initial primary: todo-postgres-2
- Simulated failure by deleting the primary pod.
- CloudNativePG detected the primary failure.
- Automatically promoted todo-postgres-1 as the new primary.
- Kubernetes recreated the failed pod.
- All 3 PostgreSQL instances returned to a healthy state.
- Verified that all 4 existing TODO records remained accessible
  through the backend API.

Result: Automatic failover and data persistence verified.
