# 🚀 NeuroK8s: AI-Powered DevOps Platform

> A production-ready Kubernetes project demonstrating event-driven auto-scaling, full observability, and AI-assisted root cause analysis using local LLMs.

---

## 🎯 Project Overview

**NeuroK8s** is a complete AIOps demonstration platform that combines:

| Feature | Technology | Purpose |
|---------|-----------|---------|
| 📦 Event-Driven Auto-Scaling | KEDA + RabbitMQ | Scale workers based on queue length |
| 👁️ Full Observability | Prometheus + Loki + Grafana | Metrics, logs, and dashboards |
| 🤖 Local LLM Inference | Ollama + tinyllama/phi3 | AI analysis without cloud APIs |
| 🔍 AI Root Cause Analysis | FastAPI Agent + LLM | Fetch logs → query LLM → suggest fixes |
| 🔔 Alert Integration | AlertmanagerConfig CRD | Route alerts to AI Agent webhook |
| 🌐 User Interface | React-like static frontend | Place orders, trigger load tests |
| 🧱 Clean Architecture | Source/Manifests separation | Reproducible, maintainable infrastructure |

**Use Cases**:
- Portfolio project for DevOps/AI engineering roles
- Demo platform for AIOps concepts
- Learning resource for Kubernetes, KEDA, observability, and LLM integration
- Foundation for production AIOps tooling

---

## 🗂️ Project Structure

```
/home/k8s-cp/misc/test/
├── README.md                    # This file
├── NOTES_PHASE1.md              # Observability setup notes
├── NOTES_PHASE2.md              # Application + KEDA notes
├── NOTES_PHASE3.md              # AI Ops Agent notes
│
├── values/                      # Helm values files
│   └── prometheus-values.yaml   # Prometheus stack configuration
│
├── manifests/                   # Kubernetes manifests (apply these!)
│   ├── monitoring/              # Prometheus, Loki, Grafana
│   │   ├── services.yaml        # NodePort exposures
│   │   └── loki-service.yaml    # Loki API exposure
│   │
│   ├── app/                     # Application components
│   │   ├── rabbitmq/            # Message queue
│   │   │   └── deployment.yaml
│   │   ├── backend/             # Flask API → RabbitMQ
│   │   │   └── deployment.yaml
│   │   ├── worker/              # Queue consumer (KEDA target)
│   │   │   └── deployment.yaml
│   │   └── frontend/            # Static UI (Nginx)
│   │       └── deployment.yaml
│   │
│   ├── keda/                    # KEDA configuration
│   │   └── worker-scaledobject.yaml
│   │
│   └── aiops/                   # AI Ops components (Phase 3)
│       ├── ollama/              # Local LLM runtime
│       │   ├── deployment.yaml  # Ollama with hostPath persistence
│       │   ├── service.yaml
│       │   ├── service-nodeport.yaml
│       │   └── configmap.yaml
│       ├── ai-agent/            # FastAPI AI agent
│       │   ├── deployment.yaml
│       │   ├── service.yaml
│       │   ├── configmap.yaml
│       │   └── rbac.yaml
│       └── alertmanager/
│           └── aiops-alertmanagerconfig.yaml  # Alert routing CRD
│
├── src/                         # Application source code
│   ├── backend/                 # Flask API with CORS + Prometheus metrics
│   │   ├── app.py
│   │   ├── requirements.txt
│   │   └── Dockerfile
│   ├── worker/                  # RabbitMQ consumer with error handling
│   │   ├── worker.py
│   │   ├── requirements.txt
│   │   └── Dockerfile
│   ├── frontend/                # Static HTML/JS UI
│   │   ├── index.html
│   │   ├── nginx.conf
│   │   └── Dockerfile
│   └── aiops/
│       └── agent/               # FastAPI AI agent + LLM client
│           ├── main.py
│           ├── requirements.txt
│           └── Dockerfile
│
├── scripts/                     # Helper scripts
│   ├── build-images.sh          # Build + push Docker images
│   ├── demo.sh                  # End-to-end demo script
│   └── verify-aiops.sh          # Diagnostic checks
│
├── .gitignore
└── docker-compose.yml           # (Optional) Local testing without K8s
```

---

## 🔄 Architecture & Data Flow

![Architecture Overview](screenshots/queue-depth-driven-KEDA-autoscaling.png)

```
┌─────────────────────────────────────────────────────────┐
│                    USER / FRONTEND                       │
│  • Static UI served by Nginx (NodePort :30022)          │
│  • POST /order → Backend API                             │
│  • POST /simulate-load → Load testing endpoint          │
│  • POST /simulate-error → Chaos testing endpoint        │
└─────────────────┬───────────────────────────────────────┘
                  │ HTTP POST {customer, product, qty}
                  ▼
┌─────────────────────────────────────────────────────────┐
│                 BACKEND API (Flask)                      │
│  • Flask app with Gunicorn (2 workers)                   │
│  • CORS enabled for frontend communication              │
│  • Prometheus metrics exposed at /metrics               │
│  • Endpoints:                                            │
│    - GET  /health          → Health check               │
│    - POST /order           → Create order → RabbitMQ    │
│    - POST /simulate-load   → Bulk order generation      │
│    - POST /simulate-error  → Chaos testing              │
│    - GET  /metrics         → Prometheus scraping        │
│  • Access: NodePort :30021                               │
└─────────────────┬───────────────────────────────────────┘
                  │ AMQP: basic_publish to queue "orders"
                  ▼
┌─────────────────────────────────────────────────────────┐
│              RABBITMQ (Message Queue)                    │
│  • Durable queue "orders"                                │
│  • Messages persist across restarts                      │
│  • Management UI: NodePort :30020 (admin/admin123)      │
│  • Exposes queue_length metric for KEDA scraping        │
└─────────────────┬───────────────────────────────────────┘
                  │ Queue Length Metric (prometheus)
                  ▼
┌─────────────────────────────────────────────────────────┐
│              KEDA (Event-Driven Autoscaler)              │
│  • Polls RabbitMQ every 15 seconds                       │
│  • Scaling rules:                                        │
│    - minReplicas: 1                                      │
│    - maxReplicas: 10                                     │
│    - trigger: queueLength >= 5 → SCALE UP               │
│    - cooldown: 30 seconds before scaling down           │
│  • Updates Deployment.replicas automatically            │
└─────────────────┬───────────────────────────────────────┘
                  │ Kubernetes: Create/Delete Worker Pods
                  ▼
┌─────────────────────────────────────────────────────────┐
│              WORKER PODS (Order Processors)              │
│  • Python consumer using pika library                    │
│  • Prefetch: 1 message at a time (fair dispatch)        │
│  • Processing:                                           │
│    1. Parse JSON order                                   │
│    2. Simulate work (0.5-2.0s sleep)                     │
│    3. Log: [WORKER] ✅ Order abc123 completed           │
│    4. Acknowledge message                                │
│  • Configurable via env vars:                            │
│    - ERROR_RATE: 0-100% simulated failures              │
│    - PROCESS_TIME_MIN/MAX: Work duration range          │
│  • Logs sent to stdout → Promtail → Loki                │
└─────────────────┬───────────────────────────────────────┘
                  │ Container stdout/stderr
                  ▼
┌─────────────────────────────────────────────────────────┐
│            PROMTAIL → LOKI (Log Aggregation)             │
│  • Promtail DaemonSet scrapes /var/log/containers        │
│  • Labels attached:                                      │
│    {namespace="app", app="worker", pod="worker-xyz"}    │
│  • Sent to Loki for storage/query                        │
│  • Access: Loki API via ClusterIP, NodePort :30013      │
└─────────────────┬───────────────────────────────────────┘
                  │ Query API
                  ▼
┌─────────────────────────────────────────────────────────┐
│              GRAFANA (Visualization)                     │
│  • Explore logs: {app="worker"} \|~ "error"             │
│  • Dashboard metrics:                                    │
│    - Queue depth over time                               │
│    - Worker replica count                                │
│    - Error rate per minute                               │
│  • Access: NodePort :30010 (admin/admin123)             │
└─────────────────┬───────────────────────────────────────┘
                  │
    ┌─────────────┴─────────────┐
    │                           │
    ▼                           ▼
┌─────────────────┐  ┌─────────────────────┐
│  Prometheus     │  │  AlertManager       │
│  (Metrics)      │  │  (Alerting)         │
│  NodePort :30011│  │  CRD + Webhook      │
└────────┬────────┘  └────────┬────────────┘
         │                    │ webhook to AI Agent
         │                    ▼
         │    ┌─────────────────────────┐
         │    │  🤖 AI OPS AGENT        │
         │    │  (FastAPI + LLM)        │
         │    │  NodePort :30031        │
         │    └────────┬────────────────┘
         │             │
         │   ┌─────────┴─────────┐
         │   ▼                   ▼
         │ ┌─────────┐  ┌─────────────────┐
         │ │  Ollama │  │  Loki API       │
         │ │  (LLM)  │  │  (Fetch logs)   │
         │ │ :30030  │  │  :3100          │
         │ └─────────┘  └─────────────────┘
         │             │
         │             ▼
         │   ┌─────────────────┐
         │   │  Root Cause +   │
         │   │  Fix Suggestion │
         │   └────────┬────────┘
         │            │
         ▼            ▼
┌─────────────────┐  ┌─────────────────────┐
│  Grafana UI     │  │  ConfigMap/Slack    │
│  (Observability)│  │  (AI Suggestions)   │
└─────────────────┘  └─────────────────────┘
```

---

## ⚙️ How KEDA + RabbitMQ Auto-Scaling Works

### The Scaling Loop

```
1. Backend publishes order → RabbitMQ queue "orders"
2. RabbitMQ exposes queue_length metric via Prometheus exporter
3. KEDA polls this metric every 15 seconds (pollingInterval)
4. If queue_length >= 5 (threshold):
   → KEDA calculates desired replicas: ceil(queue_length / 5)
   → KEDA patches Worker Deployment with new replica count
5. Kubernetes schedules new Worker pods
6. Workers consume messages, queue length decreases
7. After 30 seconds of low queue (cooldownPeriod):
   → KEDA scales down to minReplicas (1)
```

### Key Configuration (`manifests/keda/worker-scaledobject.yaml`)

```yaml
apiVersion: keda.sh/v1alpha1
kind: ScaledObject
metadata:
  name: worker-scaler
  namespace: app
spec:
  scaleTargetRef:
    name: worker              # Target Deployment
    kind: Deployment
  minReplicaCount: 1          # Always keep 1 worker
  maxReplicaCount: 10         # Max 10 workers
  pollingInterval: 15         # Check queue every 15s
  cooldownPeriod: 30          # Wait 30s before scaling down
  triggers:
  - type: rabbitmq
    metadata:
      protocol: amqp
      queueName: orders        # Queue to monitor
      host: rabbitmq.app.svc.cluster.local
      username: admin
      password: admin123
      queueLength: "5"         # Scale when 5+ messages queued
      mode: QueueLength        # Use queue length metric
```

### Testing Auto-Scaling

![Load Testing Interface](screenshots/simulate-load.png)

```bash
# Watch worker pods
watch -n 2 'kubectl get pods -n app -l app=worker'

# Generate load (in another terminal)
curl -X POST http://192.168.192.187:30021/simulate-load \
  -H "Content-Type: application/json" \
  -d '{"count":50}'

# Observe:
# T+0s:  1 worker pod
# T+15s: KEDA detects queue_length=50 > threshold=5
# T+30s: Worker pods scale to 5-10
# T+60s: Queue empties, cooldown starts
# T+90s: Worker pods scale back to 1
```

---

## 🤖 How the AI Ops Agent Works

![AI Analysis Workflow](screenshots/AI-analysis-on-errors.png)

### AI Agent Architecture

```
Alert fires (Prometheus → AlertManager)
        │
        ▼
AlertManager sends webhook to AI Agent
        │
        ▼
AI Agent parses alert → extracts pod_name, namespace
        │
        ▼
AI Agent queries Loki API for recent logs
        │
        ▼
AI Agent builds prompt: alert + logs + context
        │
        ▼
AI Agent sends prompt to Ollama (local LLM)
        │
        ▼
Ollama returns analysis: "ROOT CAUSE: ... | FIX: ..."
        │
        ▼
AI Agent saves suggestion to ConfigMap / sends to Slack
```

![AI Agent Trigger](screenshots/trigger-AI-for errors.png)

### AI Agent API Endpoints

| Endpoint | Method | Purpose | Example |
|----------|--------|---------|---------|
| `/health` | GET | Health check | `curl http://:30031/health` |
| `/webhook/alert` | POST | AlertManager webhook | AlertManager → AI Agent |
| `/api/test-analysis` | GET | Manual analysis (debug) | `curl ...?pod=worker-xxx&namespace=app` |

### Prompt Engineering

The AI Agent uses structured prompts to get consistent, actionable responses:

```python
prompt = f"""You are an expert Site Reliability Engineer (SRE).

Alert: {alert_name}
Pod: {pod_name} (namespace: {namespace})

Recent logs:
{logs_text}

Task:
1. Identify the ROOT CAUSE in 1 sentence.
2. Suggest ONE specific kubectl command or config fix.

Format exactly:
ROOT CAUSE: <explanation>
SUGGESTED FIX: <command>
"""
```

### Example AI Response

```json
{
  "pod": "worker-6f784bf6d7-p54g8",
  "analysis": "ROOT CAUSE: Simulated error rate 50% causing request failures. | SUGGESTED FIX: kubectl set env deployment/worker -n app ERROR_RATE=0"
}
```

### Model Options

| Model | Params | Size | RAM Required | Quality | Best For |
|-------|--------|------|-------------|---------|----------|
| `tinyllama` | 1.1B | ~600MB | ~1GB | ⭐⭐ | Fast demos, low-resource nodes |
| `phi3:mini` | 3.8B | ~2.2GB | ~3GB | ⭐⭐⭐⭐ | Balanced quality/speed |
| `phi3` | 3.8B | ~2.5GB | ~3.5GB | ⭐⭐⭐⭐ | Better reasoning, needs more RAM |
| `mistral` | 7B | ~4GB | ~6GB | ⭐⭐⭐⭐⭐ | Production quality, needs 8GB+ RAM |

> 💡 **Default**: `tinyllama` for demo reliability. Change to `phi3` in ConfigMaps if your node has ≥4GB free RAM.

---

## 🚀 Quick Start: Deploy NeuroK8s

### Prerequisites

- Kubernetes cluster (kubeadm, k3s, or managed) with ≥2 nodes
- `kubectl`, `helm`, `docker` installed on control plane
- Docker Hub account (`addydaddyaddydaddy` or your username)
- Baremetal worker node with ≥4GB free RAM for Ollama

### Step 1: Clone/Prepare Project

```bash
# Ensure you're in the project directory
cd /home/k8s-cp/misc/test

# Verify structure
ls -R
```

### Step 2: Build and Push Docker Images

```bash
# Set your Docker Hub username
export DH_USER="addydaddyaddydaddy"  # ← Change to your username
export TAG="v1.0.0"

# Login to Docker Hub
docker login

# Build and push all images
./scripts/build-images.sh
# Or manually:
for app in backend worker frontend ai-agent; do
  docker build -t ${DH_USER}/neurok8s-${app}:${TAG} ./src/${app}
  docker push ${DH_USER}/neurok8s-${app}:${TAG}
done
```

### Step 3: Deploy Observability Stack

```bash
# Create namespace
kubectl create namespace monitoring --dry-run=client -o yaml | kubectl apply -f -

# Add Helm repos
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update

# Install Prometheus stack
helm install prometheus prometheus-community/kube-prometheus-stack \
  -f values/prometheus-values.yaml \
  --namespace monitoring

# Install Loki stack
helm install loki grafana/loki-stack \
  --namespace monitoring \
  --set promtail.enabled=true

# Deploy NodePort services
kubectl apply -f manifests/monitoring/
```

### Step 4: Deploy Application + KEDA

```bash
# Create app namespace
kubectl create namespace app --dry-run=client -o yaml | kubectl apply -f -

# Install KEDA
helm repo add kedacore https://kedacore.github.io/charts
helm repo update
helm install keda kedacore/keda \
  --namespace keda \
  --create-namespace

# Deploy application manifests
kubectl apply -f manifests/app/
kubectl apply -f manifests/keda/

# Wait for pods to be ready
kubectl wait --for=condition=ready pod -l app in (backend,worker,rabbitmq,frontend) -n app --timeout=180s
```

### Step 5: Deploy AI Ops Components

```bash
# Create aiops namespace
kubectl create namespace aiops --dry-run=client -o yaml | kubectl apply -f -

# Label baremetal node for AI workloads (if not done)
kubectl label node k8s-w2 role=ai-worker --overwrite

# Deploy Ollama + AI Agent
kubectl apply -f manifests/aiops/ollama/
kubectl apply -f manifests/aiops/ai-agent/

# Wait for pods to be ready
kubectl wait --for=condition=ready pod -l app=ollama -n aiops --timeout=120s
kubectl wait --for=condition=ready pod -l app=ai-agent -n aiops --timeout=60s

# Pull LLM model into Ollama
OLLAMA_POD=$(kubectl get pods -n aiops -l app=ollama -o jsonpath='{.items[0].metadata.name}')
kubectl exec -n aiops $OLLAMA_POD -- ollama pull tinyllama
```

### Step 6: Configure AlertManager Webhook

```bash
# Apply AlertmanagerConfig CRD for AI Agent routing
kubectl apply -f manifests/aiops/alertmanager/aiops-alertmanagerconfig.yaml

# Verify
kubectl get alertmanagerconfig -n monitoring | grep aiops
```

> 💡 AlertManager auto-reloads — no restart needed!

---

## 🔗 Access URLs

| Service | URL | Credentials | Purpose |
|---------|-----|-------------|---------|
| **Grafana** | `http://192.168.192.187:30010` | `admin` / `admin123` | Dashboards, log exploration |
| **Prometheus** | `http://192.168.192.187:30011` | None | Metrics queries, alert status |
| **AlertManager** | `http://192.168.192.187:30012` | None | Alert management |
| **RabbitMQ UI** | `http://192.168.192.187:30020` | `admin` / `admin123` | Queue monitoring |
| **Backend API** | `http://192.168.192.187:30021` | None | Order API, load testing |
| **Frontend UI** | `http://192.168.192.187:30022` | None | User interface |
| **Ollama API** | `http://192.168.192.187:30030` | None | LLM API (debug) |
| **AI Agent API** | `http://192.168.192.187:30031` | None | AI analysis, webhook |

### Service Screenshots

![Prometheus Dashboard](screenshots/prometheus.png)

![RabbitMQ Management](screenshots/rabbit-mq.png)

![Grafana Logs](screenshots/loki-logs-in-grafana.png)

![Ollama LLM Service](screenshots/ollama-integration.png)

> 🔐 **Production**: Replace `admin123` with strong passwords and use ingress + TLS.

---

## 🧪 Testing & Demo

### Run the Demo Script

```bash
# Make executable and run
chmod +x scripts/demo.sh
./scripts/demo.sh
```

### Manual Testing Flow

```bash
# 1. Test backend health
curl -s http://192.168.192.187:30021/health | jq

# 2. Place an order
curl -X POST http://192.168.192.187:30021/order \
  -H "Content-Type: application/json" \
  -d '{"customer":"alice","product":"laptop","quantity":1}' | jq

# 3. Test auto-scaling
watch -n 2 'kubectl get pods -n app -l app=worker'
# In another terminal:
curl -X POST http://192.168.192.187:30021/simulate-load \
  -H "Content-Type: application/json" -d '{"count":50}'

# 4. Test AI analysis (manual)
WORKER=$(kubectl get pods -n app -l app=worker -o jsonpath='{.items[0].metadata.name}')
curl -s --max-time 45 "http://192.168.192.187:30031/api/test-analysis?pod=${WORKER}&namespace=app" | jq

# 5. Test AI webhook (simulated alert)
curl -s -X POST http://192.168.192.187:30031/webhook/alert \
  -H "Content-Type: application/json" \
  -d "{\"status\":\"firing\",\"alerts\":[{\"labels\":{\"alertname\":\"Test\",\"pod\":\"${WORKER}\",\"namespace\":\"app\"}}],\"groupLabels\":{},\"commonLabels\":{},\"externalURL\":\"\",\"version\":\"4\",\"groupKey\":\"\"}" | jq

# 6. Check AI suggestions output
kubectl get configmap aiops-suggestions -n aiops -o yaml 2>/dev/null | grep -A10 "worker-"
```

### Full Alert Flow Test

```bash
# 1. Induce errors in worker
kubectl set env deployment/worker -n app ERROR_RATE=50

# 2. Generate load to trigger HighErrorRate alert
curl -X POST http://192.168.192.187:30021/simulate-load \
  -H "Content-Type: application/json" -d '{"count":50}'

# 3. Wait ~2 minutes for alert to fire

# 4. Watch AI Agent process alert
kubectl logs -n aiops -l app=ai-agent -f

# 5. Check for AI suggestion in ConfigMap
kubectl get configmap aiops-suggestions -n aiops -o yaml | grep -A10 "worker-"

# 6. Reset after demo
kubectl set env deployment/worker -n app ERROR_RATE=0
```

---

## 🔧 Configuration

### Change LLM Model

Edit both ConfigMaps to switch models:

```bash
# Update ollama-config
kubectl patch configmap ollama-config -n aiops \
  --patch '{"data":{"MODEL_NAME":"phi3"}}'  # Options: tinyllama, phi3, mistral

# Update ai-agent-config
kubectl patch configmap ai-agent-config -n aiops \
  --patch '{"data":{"MODEL_NAME":"phi3"}}'

# Restart deployments
kubectl rollout restart deployment ollama ai-agent -n aiops

# Pull new model
OLLAMA_POD=$(kubectl get pods -n aiops -l app=ollama -o jsonpath='{.items[0].metadata.name}')
kubectl exec -n aiops $OLLAMA_POD -- ollama pull phi3
```

### Adjust KEDA Scaling Thresholds

Edit `manifests/keda/worker-scaledobject.yaml`:

```yaml
triggers:
- type: rabbitmq
  metadata:
    queueLength: "3"  # Scale when 3+ messages (more aggressive)
    pollingInterval: "10"  # Check every 10s (faster reaction)
    cooldownPeriod: "60"   # Wait 60s before scaling down (more stable)
```

Then apply:
```bash
kubectl apply -f manifests/keda/worker-scaledobject.yaml
```

### Increase Ollama Memory Limits

If switching to a larger model:

```bash
kubectl patch deployment ollama -n aiops --type='json' -p='[
  {"op": "replace", "path": "/spec/template/spec/containers/0/resources/requests/memory", "value": "4Gi"},
  {"op": "replace", "path": "/spec/template/spec/containers/0/resources/limits/memory", "value": "6Gi"}
]'
kubectl rollout restart deployment ollama -n aiops
```

---

## 🐛 Troubleshooting

### Ollama Pod CrashLoopBackOff

```bash
# Check logs
kubectl logs -n aiops -l app=ollama --tail=50

# Common fixes:
# - Model not pulled: kubectl exec ... ollama pull tinyllama
# - Wrong health endpoint: ensure probes use /api/tags not /api/health
# - OOM: increase memory limits or use smaller model
```

### AI Agent Can't Connect to Ollama

```bash
# Verify service
kubectl get svc -n aiops ollama

# Test connectivity from AI Agent pod
kubectl exec -n aiops -l app=ai-agent -- \
  python -c "import httpx; print(httpx.get('http://ollama.aiops.svc.cluster.local:11434/api/tags').status_code)"
```

### Frontend CORS Errors

```bash
# Ensure backend has flask-cors installed and enabled
cat src/backend/app.py | grep -A2 "CORS(app"

# Rebuild and redeploy backend if needed
docker build -t addydaddyaddydaddy/neurok8s-backend:v1.0.0 ./src/backend
docker push addydaddyaddydaddy/neurok8s-backend:v1.0.0
kubectl rollout restart deployment backend -n app
```

### AlertManager Webhook Not Triggering

```bash
# Verify AlertmanagerConfig CR
kubectl get alertmanagerconfig -n monitoring aiops-ai-agent -o yaml

# Check AlertManager logs
kubectl logs -n monitoring -l app.kubernetes.io/name=alertmanager --tail=50

# Test webhook manually
curl -X POST http://192.168.192.187:30031/webhook/alert \
  -H "Content-Type: application/json" \
  -d '{"status":"firing","alerts":[{"labels":{"alertname":"Test","pod":"test","namespace":"app"}}],"groupLabels":{},"commonLabels":{},"externalURL":"","version":"4","groupKey":""}' | jq
```

### Backend Metrics Not Scraped

```bash
# Verify /metrics endpoint
curl -s http://192.168.192.187:30021/metrics | head -10

# Check Prometheus targets
curl -s http://192.168.192.187:30011/api/v1/targets | jq '.data.activeTargets[] | select(.labels.job=="backend") | .health'

# Expected: "up"
```

---

## 📊 Monitoring Queries

### Prometheus (Metrics)

```promql
# Queue depth over time
rabbitmq_queue_messages{queue="orders"}

# Worker replica count
kube_deployment_status_replicas{deployment="worker", namespace="app"}

# Error rate
sum(rate(flask_http_request_total{status=~"5..", namespace="app"}[5m]))

# AI Agent request rate
rate(http_requests_total{job="ai-agent"}[5m])
```

### Loki (Logs)

```logql
# All logs from app namespace
{namespace="app"}

# Worker logs with "error" (case-insensitive)
{app="worker"} |~ "(?i)error"

# Logs for specific order ID
{namespace="app"} |~ "a1b2c3d4"

# Count errors per minute
sum by (pod) (count_over_time({app="worker"} |~ "error"[1m]))

# AI Agent analysis results
{app="ai-agent"} |~ "💡"
```

### Grafana Dashboards

Pre-built dashboards available:
- `Kubernetes / Compute Resources / Cluster`
- `Kubernetes / Compute Resources / Pod`
- `RabbitMQ Overview` (if imported)
- `Alertmanager / Overview`

Create custom panels with the queries above.

---

## 🤝 Contributing

1.  Fork the repository
2.  Create a feature branch (`git checkout -b feature/amazing-ai`)
3.  Commit changes (`git commit -m 'Add amazing AI feature'`)
4.  Push to branch (`git push origin feature/amazing-ai`)
5.  Open a Pull Request

### Development Tips

```bash
# Run backend locally for testing
cd src/backend
pip install -r requirements.txt
python app.py  # Runs on http://localhost:5000

# Test AI Agent locally
cd src/aiops/agent
pip install -r requirements.txt
# Set env vars for local Ollama/Loki
export OLLAMA_URL="http://localhost:11434"
export LOKI_URL="http://localhost:3100"
python main.py  # Runs on http://localhost:8000
```

---

## 📄 License

MIT License - feel free to use this project for learning, demos, or production!

---

## 🎓 Learning Outcomes

By completing this project, you'll understand:

- ✅ Kubernetes deployment patterns (Deployments, Services, ConfigMaps, RBAC)
- ✅ Event-driven auto-scaling with KEDA and custom metrics
- ✅ Observability stack setup (Prometheus, Loki, Grafana)
- ✅ Local LLM deployment with Ollama on baremetal
- ✅ Building AI agents that integrate with Kubernetes APIs
- ✅ AlertManager webhook configuration and routing via CRDs
- ✅ Clean project structure for reproducible infrastructure-as-code
- ✅ CORS handling in Flask applications
- ✅ Docker image management and Docker Hub workflows

---

## 🏁 Project Status

```
✅ Phase 1: Observability Stack
   • Prometheus + Grafana + AlertManager deployed
   • Loki + Promtail for log aggregation
   • NodePort access configured

✅ Phase 2: Application + KEDA
   • RabbitMQ queue for order processing
   • Flask Backend API with CORS + Prometheus metrics
   • Python Worker consumer with error handling
   • Static Frontend UI with load testing
   • KEDA auto-scaling based on RabbitMQ queue length

✅ Phase 3: AI Ops Agent
   • Ollama running on baremetal node with hostPath persistence
   • tinyllama model loaded (~600MB, fits in 1GB RAM)
   • FastAPI AI Agent with webhook endpoint
   • Log fetching from Loki + LLM analysis
   • AlertmanagerConfig CRD for webhook routing
   • Suggestions saved to ConfigMap for dashboard/Slack

🎯 Ready for production demo!
```

---

> **Built with ❤️ for the DevOps + AI community** 🤖✨🚀

*Last updated: April 2026*  
*Author: k8s-cp*  
*Docker Hub: addydaddyaddydaddy*
