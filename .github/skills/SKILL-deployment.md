# SKILL: Production Deployment & DevOps

This guide helps agents deploy, scale, and monitor the B2B LLM RAG system in production environments.

---

## Local Development Setup

### Prerequisites

- Docker & Docker Compose
- Python 3.13+
- `uv` package manager

### Quick Start

```bash
# 1. Install dependencies
uv sync --extra dev

# 2. Create .env file
cp .env.example .env  # Or manually create with your API keys

# 3. Start infrastructure
docker compose up -d

# 4. Run API server
python main.py

# 5. In another terminal, start Celery worker (for background jobs)
celery -A src.singletons.celery_instance worker --loglevel=info

# API is now available at http://localhost:8000
# OpenAPI docs at http://localhost:8000/docs
```

---

## Docker & Container Setup

### Understanding the Dockerfile

Located in [Dockerfile](../../Dockerfile):

```dockerfile
FROM python:3.13-slim

WORKDIR /app
RUN pip install uv

COPY pyproject.toml uv.lock* ./
RUN uv sync --frozen --no-dev

COPY . .
EXPOSE 8000

CMD ["python", "main.py"]
```

**Key points:**
- **Base image:** `python:3.13-slim` (minimal, fast)
- **Dependency lock:** Uses `uv.lock` for reproducible builds
- **No dev deps:** `--no-dev` excludes pytest, reducing image size
- **Port 8000:** API listens on container port 8000

### Docker Compose Stack

Located in [docker-compose.yml](../../docker-compose.yml):

**Services:**
- **api** — FastAPI application (port 8000)
- **qdrant** — Vector database (port 6333, 6334 gRPC)
- **redis** — Celery message broker & cache (port 6379)
- **mongodb** — Data persistence (port 27017) *optional*

**Environment:** Services communicate via container networking (e.g., `qdrant:6333`)

### Build & Run Locally

```bash
# Build image
docker build -t b2b-rag-api:latest .

# Run with docker compose
docker compose up --build

# Run single container
docker run -p 8000:8000 \
  -e EMBEDDING_PROVIDER=openai \
  -e EMBEDDING_API_KEY=sk-... \
  -e LLM_PROVIDER=openai \
  -e LLM_API_KEY=sk-... \
  -e QDRANT_URL=http://qdrant:6333 \
  b2b-rag-api:latest
```

### Optimize Image Size

```dockerfile
# Reduce image layers and size
FROM python:3.13-slim as builder
WORKDIR /tmp
RUN pip install uv
COPY pyproject.toml uv.lock* ./
RUN uv sync --frozen --no-dev --compile-bytecode

FROM python:3.13-slim
WORKDIR /app
COPY --from=builder /tmp/.venv .venv
ENV PATH="/app/.venv/bin:$PATH"
COPY . .
EXPOSE 8000
CMD ["python", "main.py"]
```

**Image size reduction:**
- Base: ~150 MB → Slim: ~120 MB
- Multi-stage build: ~50 MB smaller
- Using `--compile-bytecode`: 10% faster startup

---

## Production Deployment

### Deployment Checklist

- [ ] All secrets in `.env` (not in code)
- [ ] `.env` file NOT in git (add to `.gitignore`)
- [ ] Health check endpoint `/health` returns 200
- [ ] Logging configured for production
- [ ] Database backups enabled
- [ ] Monitoring and alerting set up
- [ ] Rate limiting configured if needed
- [ ] CORS properly configured
- [ ] API documentation `/docs` disabled in production

### Environment Configuration for Production

```dotenv
# .env.production
APP_ENV=production

# API
API_HOST=0.0.0.0
API_PORT=8000
API_WORKERS=4  # Adjust based on CPU cores

# Logging
LOG_LEVEL=info

# Embeddings (use production API keys)
EMBEDDING_PROVIDER=openai
EMBEDDING_API_KEY=sk-prod-...
EMBEDDING_MODEL=text-embedding-3-large

# LLM
LLM_PROVIDER=openai
LLM_API_KEY=sk-prod-...
LLM_MODEL=gpt-4o

# Vector DB
VECTOR_DB_PROVIDER=qdrant
QDRANT_URL=https://qdrant.prod.internal:6333
QDRANT_API_KEY=secure-key

# Redis (Celery)
REDIS_URL=redis://redis.prod.internal:6379

# Timeouts
REQUEST_TIMEOUT_SECONDS=30
CRAWL_DELAY_SECONDS=1.0
```

### Multi-Worker Setup with Gunicorn

Production FastAPI typically uses Gunicorn with multiple workers:

```bash
# Install Gunicorn
pip install gunicorn

# Run with 4 workers (for quad-core CPU)
gunicorn main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 --access-logfile - --error-logfile -
```

Update [Dockerfile](../../Dockerfile):

```dockerfile
RUN pip install gunicorn

CMD ["gunicorn", "main:app", \
     "--workers", "4", \
     "--worker-class", "uvicorn.workers.UvicornWorker", \
     "--bind", "0.0.0.0:8000"]
```

---

## Scaling Strategies

### Horizontal Scaling (Multiple Instances)

**Architecture:**
```
Load Balancer
  ├─ API Instance 1 (port 8000)
  ├─ API Instance 2 (port 8000)
  ├─ API Instance 3 (port 8000)
  └─ API Instance N (port 8000)
       ↓
   Shared Services
   ├─ Qdrant (vector DB)
   ├─ Redis (Celery broker)
   └─ MongoDB (persistence)
```

**Docker Compose for Scaling:**

```yaml
version: '3.8'

services:
  nginx:
    image: nginx:latest
    ports:
      - "80:80"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
    depends_on:
      - api

  api:
    build: .
    environment:
      - QDRANT_URL=http://qdrant:6333
      - REDIS_URL=redis://redis:6379
    depends_on:
      - qdrant
      - redis
    deploy:
      replicas: 3  # 3 API instances

  qdrant:
    image: qdrant/qdrant:latest
    ports:
      - "6333:6333"
    volumes:
      - qdrant_storage:/qdrant/storage

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

volumes:
  qdrant_storage:
```

Start with scaling:
```bash
docker compose up --scale api=3
```

**Nginx Load Balancer Config:**

```nginx
# nginx.conf
upstream api {
    server api:8000;
}

server {
    listen 80;
    location / {
        proxy_pass http://api;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### Vertical Scaling (Bigger Instance)

For single-instance deployments, increase:
- CPU cores → More Gunicorn workers
- Memory → Larger Qdrant cache
- Disk → More vector storage

```bash
# Example: 8-core machine → 8 workers
gunicorn main:app --workers 8 --worker-class uvicorn.workers.UvicornWorker
```

### Celery Worker Scaling

Background jobs can be handled by separate workers:

```bash
# Worker 1 (main worker)
celery -A src.singletons.celery_instance worker -n worker1@%h --loglevel=info

# Worker 2 (high-priority tasks)
celery -A src.singletons.celery_instance worker -n worker2@%h -Q high_priority --loglevel=info

# Monitor
celery -A src.singletons.celery_instance events
```

Docker Compose for workers:

```yaml
worker:
  build: .
  command: celery -A src.singletons.celery_instance worker --loglevel=info
  environment:
    - REDIS_URL=redis://redis:6379
  depends_on:
    - redis
  deploy:
    replicas: 2  # 2 worker instances
```

---

## Monitoring & Observability

### Health Checks

API includes `/health` endpoint for monitoring:

```bash
curl http://localhost:8000/health
```

Response:
```json
{
  "status": "ok",
  "version": "0.1.0",
  "timestamp": "2026-05-08T10:30:00Z"
}
```

Configure health checks in Docker:

```yaml
services:
  api:
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s
```

### Logging

Configure logging in `[src/alogging/instance.py](../../src/alogging/instance.py)`:

```python
import logging

# Configure logging level via env
LOG_LEVEL = os.getenv("LOG_LEVEL", "info").upper()
logging.basicConfig(level=getattr(logging, LOG_LEVEL))

logger = logging.getLogger(__name__)
```

Production settings:

```dotenv
LOG_LEVEL=warning  # Reduce noise in production
```

Log aggregation tools:
- **ELK Stack** (Elasticsearch, Logstash, Kibana)
- **Datadog** / **New Relic**
- **CloudWatch** (AWS)
- **Stackdriver** (Google Cloud)

### Metrics Collection

Add Prometheus metrics:

```bash
# Install
pip install prometheus-client
```

```python
# src/monitoring/metrics.py
from prometheus_client import Counter, Histogram

query_counter = Counter('rag_queries_total', 'Total queries', ['status'])
query_duration = Histogram('rag_query_duration_seconds', 'Query duration')

# In routes_query.py
@query_duration.time()
def query_endpoint():
    try:
        result = generate_answer(...)
        query_counter.labels(status='success').inc()
        return result
    except Exception as e:
        query_counter.labels(status='error').inc()
        raise
```

Expose metrics endpoint:

```python
# main.py
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST

@app.get("/metrics")
async def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
```

Scrape with Prometheus:

```yaml
# prometheus.yml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'b2b-rag-api'
    static_configs:
      - targets: ['localhost:8000']
```

---

## Database Management

### Qdrant Backups

```bash
# Backup Qdrant data
docker compose exec qdrant curl -X POST \
  "http://localhost:6333/snapshots" \
  -H "Content-Type: application/json"

# List snapshots
docker compose exec qdrant curl http://localhost:6333/snapshots
```

### MongoDB Backups

```bash
# Backup MongoDB
docker compose exec mongodb mongodump --out /backup

# Restore
docker compose exec mongodb mongorestore /backup
```

### Redis Persistence

In [docker-compose.yml](../../docker-compose.yml):

```yaml
redis:
  image: redis:7-alpine
  volumes:
    - redis_data:/data
  command: redis-server --appendonly yes  # Enable AOF persistence

volumes:
  redis_data:
```

---

## Kubernetes Deployment (K8s)

### Docker Image Push to Registry

```bash
# Tag image
docker tag b2b-rag-api:latest myregistry.azurecr.io/b2b-rag-api:v1.0

# Push
docker push myregistry.azurecr.io/b2b-rag-api:v1.0
```

### Kubernetes Deployment YAML

```yaml
# k8s/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: b2b-rag-api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: b2b-rag-api
  template:
    metadata:
      labels:
        app: b2b-rag-api
    spec:
      containers:
      - name: api
        image: myregistry.azurecr.io/b2b-rag-api:v1.0
        ports:
        - containerPort: 8000
        env:
        - name: EMBEDDING_PROVIDER
          value: "openai"
        - name: EMBEDDING_API_KEY
          valueFrom:
            secretKeyRef:
              name: api-secrets
              key: embedding-key
        - name: QDRANT_URL
          value: "http://qdrant:6333"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 5

---
apiVersion: v1
kind: Service
metadata:
  name: b2b-rag-api
spec:
  selector:
    app: b2b-rag-api
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8000
  type: LoadBalancer
```

Deploy to K8s:

```bash
kubectl apply -f k8s/deployment.yaml
kubectl get pods
kubectl logs -f deployment/b2b-rag-api
```

---

## CI/CD Pipeline

### GitHub Actions Deployment

```yaml
# .github/workflows/deploy.yml
name: Deploy to Production

on:
  push:
    branches: [main]
  workflow_dispatch:

jobs:
  build-and-deploy:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Build Docker image
      run: docker build -t b2b-rag-api:${{ github.sha }} .
    
    - name: Push to registry
      run: |
        echo ${{ secrets.REGISTRY_PASSWORD }} | docker login -u ${{ secrets.REGISTRY_USERNAME }} --password-stdin
        docker tag b2b-rag-api:${{ github.sha }} myregistry.azurecr.io/b2b-rag-api:${{ github.sha }}
        docker push myregistry.azurecr.io/b2b-rag-api:${{ github.sha }}
    
    - name: Deploy to Kubernetes
      run: |
        kubectl set image deployment/b2b-rag-api api=myregistry.azurecr.io/b2b-rag-api:${{ github.sha }}
        kubectl rollout status deployment/b2b-rag-api
    
    - name: Run smoke tests
      run: |
        curl -f http://deployed-service/health || exit 1
```

---

## Performance Tuning

### Qdrant Vector DB Tuning

```yaml
# docker-compose.yml
qdrant:
  environment:
    QDRANT_STORAGE__SNAPSHOTS_PATH=/qdrant/snapshots
    QDRANT_STORAGE__VECTORS_PATH=/qdrant/vectors
    QDRANT_STORAGE__WAL_PATH=/qdrant/wal
    # Performance settings
    QDRANT_STORAGE__HNSW_INDEX__M=16
    QDRANT_STORAGE__HNSW_INDEX__EF_CONSTRUCT=200
```

### Redis Memory Limits

```yaml
redis:
  command: redis-server --maxmemory 512mb --maxmemory-policy allkeys-lru
```

### API Worker Tuning

```bash
# Calculate optimal worker count: (2 x CPU_CORES) + 1
# For 4-core CPU: (2 x 4) + 1 = 9 workers

gunicorn main:app --workers 9 \
  --worker-class uvicorn.workers.UvicornWorker \
  --max-requests 1000 \
  --max-requests-jitter 50
```

---

## Troubleshooting Production Issues

### Service Won't Start

```bash
# Check logs
docker compose logs api

# Common causes:
# - Missing .env file
# - Invalid API keys
# - Port already in use
# - Vector DB not running
```

### High Memory Usage

```bash
# Check container memory
docker stats

# Solutions:
# - Reduce chunk size in chunking.py
# - Limit vector DB cache in YAML config
# - Scale horizontally (more instances)
```

### Slow Query Performance

```bash
# Profile query endpoint
curl -w "@curl-format.txt" http://localhost:8000/query

# Check vector DB connection
curl http://qdrant:6333/health

# Check Redis latency
redis-cli ping
```

### Worker Task Queue Backlog

```bash
# Monitor Celery queue
celery -A src.singletons.celery_instance inspect active
celery -A src.singletons.celery_instance inspect stats

# Solutions:
# - Scale workers horizontally
# - Increase worker concurrency
# - Optimize task logic
```

---

## Deployment Checklist

**Pre-deployment:**
- [ ] Tests pass (`pytest tests/ -v`)
- [ ] No secrets in code (use `.env`)
- [ ] Health check endpoint working
- [ ] Documentation updated
- [ ] Version bumped in pyproject.toml

**Deployment:**
- [ ] Build Docker image
- [ ] Push to registry
- [ ] Run smoke tests
- [ ] Monitor logs for errors
- [ ] Verify endpoints responding

**Post-deployment:**
- [ ] Health check passing consistently
- [ ] Metrics/logs flowing to monitoring
- [ ] Alert thresholds configured
- [ ] Rollback plan tested

---

## Quick Reference Commands

```bash
# Local development
docker compose up
python main.py
celery -A src.singletons.celery_instance worker

# Production checks
curl http://localhost:8000/health
docker stats

# Debugging
docker compose logs api -f
docker exec -it container-name bash

# Scaling
docker compose up --scale api=3

# Cleanup
docker compose down -v  # Remove volumes too
```
