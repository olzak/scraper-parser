# Async Book Scraper & Parser Microservice

This project implements a distributed system for scraping book data from [Books to Scrape](http://books.toscrape.com/), parsing it, and storing structured JSON using **async Python**, **gRPC**, **Docker**, and **Kubernetes (Minikube)**.

---

## Overview

### Components

1. **Async Scraper**
   - Collects product page URLs and fetches HTML asynchronously using `aiohttp` and `asyncio`.
   - Sends raw HTML to the parser microservice via gRPC.

2. **Parser Microservice**
   - gRPC server in Python.
   - Validates, deduplicates, and stores book information in JSON.
   - Detects duplicates based on UPC and ensures required fields.

3. **Docker**
   - Each component is containerized for reproducibility.

4. **Kubernetes (Minikube)**
   - Parser runs as a Deployment with a Service exposing gRPC port.
   - Scraper runs as a Job to execute once and terminate.

---

## Potential Issues & Improvements

### Parser
- **Thread Safety:** `stored_upcs` and `all_products` are shared across threads; must wrap updates in `threading.Lock()`.
- **HTML Parsing:** Direct `.text` calls may crash if selectors fail. Use safe extraction.
- **File I/O:** JSON rewritten per product; for larger datasets, consider batch writes or a database.
- **Pod Restarts:** Currently lose in-memory deduplication. Could load JSON on startup.

### Async Scraper
- **Error Handling:** Wrap gRPC calls in `try/except` to prevent full scraper crash.
- **Timeouts:** Add HTTP and gRPC timeouts.
- **Concurrency:** Semaphore value should align with parser capacity to avoid overload.

### Docker
- **File Paths:** Use environment variables for JSON output instead of hardcoded paths.

### Kubernetes
- **Parser:** Add liveness/readiness probes, resource limits for stability.
- **Scraper:** Add environment variables for port, resource limits, backoff, and labels.
- **Service:** Ensure correct type (`ClusterIP`) and proper DNS name resolution.

---

## Launch Instructions

### Step 1: Build Docker Images

```bash

# Use Minikube’s Docker daemon
eval $(minikube docker-env)

# Build parser image
docker build -t parser-image:latest ./parser

# Build scraper image
docker build -t scraper-image:latest ./scraper

```

### Step 2: Deploy Parser

```bash

kubectl apply -f parser-deployment.yaml
kubectl apply -f parser-service.yaml
# Check pod status

kubectl get pods
kubectl logs <parser-pod-name>
```

### Step 3: Run Scraper Job

```bash

kubectl apply -f scraper-job.yaml

# Monitor job

kubectl get jobs
kubectl logs job/scraper-job

```

### Step 4: Verify output

```bash

kubectl exec -it <parser-pod-name> -- cat /app/books.json

```

### Step 5: Cleanup
```bash

kubectl delete job scraper-job
kubectl delete deployment parser-deployment
kubectl delete service parser-service

```
