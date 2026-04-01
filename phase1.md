---

```markdown
# 🚀 Project NeuroK8s - Phase 1 Notes
## AI-Driven DevOps Pipeline | Observability Foundation


---

## 📋 Cluster Information

| Node | Role | IP | Labels |
|------|------|-----|--------|
| `k8s-cp` | control-plane | `192.168.192.187` | `node-role.kubernetes.io/control-plane` |
| `k8s-w2` | worker (baremetal) | `192.168.192.190` | `role=ai-worker` |

```bash
# Label baremetal node for AI workloads
kubectl label node k8s-w2 role=ai-worker --overwrite
```

---

## 🗂️ Project Structure

```
/home/k8s-cp/misc/test/
├── NOTES_PHASE1.md          # These notes
├── NOTES_PHASE2.md          # (Future) App + KEDA
├── NOTES_PHASE3.md          # (Future) AI Ops Agent
├── values/
│   └── prometheus-values.yaml
├── manifests/
│   ├── monitoring/
│   │   ├── services.yaml    # NodePort exposures
│   │   └── alertmanager-config.yaml  # (Future)
│   ├── app/                 # (Future) RabbitMQ, Backend, Worker
│   ├── aiops/               # (Future) Ollama + AI Agent
│   └── keda/                # (Future) ScaledObjects
└── README.md                # (Final) Consolidated docs
```

---

## 📦 Phase 1: Observability Stack Deployment

### 1️⃣ Prerequisites

```bash
# Verify cluster health
kubectl get nodes
# Output: Both nodes should be Ready

# Verify Helm
helm version
# If missing: curl https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash

# Create namespaces
kubectl create namespace monitoring --dry-run=client -o yaml | kubectl apply -f -
kubectl create namespace app --dry-run=client -o yaml | kubectl apply -f -
kubectl create namespace aiops --dry-run=client -o yaml | kubectl apply -f -
```

### 2️⃣ Prometheus Stack Installation

**Problem Encountered**: Helm `emptyDir` syntax error with inline `--set` flags.  
**Solution**: Use a values file for complex nested objects.

#### Create `values/prometheus-values.yaml`:
```yaml
prometheus:
  prometheusSpec:
    storageSpec:
      emptyDir: {}
    retention: 6h

alertmanager:
  alertmanagerSpec:
    storage:
      emptyDir: {}

grafana:
  persistence:
    enabled: false
  service:
    type: NodePort
    nodePort: 30010  # Adjusted to avoid port conflict
  adminPassword: "admin123"
  datasources:
    datasources.yaml:
      apiVersion: 1
      datasources:
      - name: Loki
        type: loki
        url: http://loki:3100
        access: proxy
        isDefault: false

# Resource optimization for baremetal
kubeStateMetrics:
  enabled: true
nodeExporter:
  enabled: true
```

#### Install:
```bash
# Add repo
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update

# Clean failed installs (if any)
helm uninstall prometheus -n monitoring 2>/dev/null || true

# Install with values file
helm install prometheus prometheus-community/kube-prometheus-stack \
  -f values/prometheus-values.yaml \
  --namespace monitoring
```

### 3️⃣ Loki Stack Installation (Logging)

```bash
# Add repo
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update

# Install (chart is deprecated but functional)
helm install loki grafana/loki-stack \
  --namespace monitoring \
  --set promtail.enabled=true \
  --set loki.persistence.enabled=false
```

### 4️⃣ Expose Services via NodePort

**Problem Encountered**: Port `30000` already allocated on baremetal node.  
**Solution**: Use alternative ports in range 30000-32767.

#### Create `manifests/monitoring/services.yaml`:
```yaml
apiVersion: v1
kind: Service
metadata:
  name: grafana-nodeport
  namespace: monitoring
spec:
  type: NodePort
  selector:
    app.kubernetes.io/name: grafana
  ports:
    - port: 80
      targetPort: 3000
      nodePort: 30010  # Grafana UI
---
apiVersion: v1
kind: Service
metadata:
  name: prometheus-nodeport
  namespace: monitoring
spec:
  type: NodePort
  selector:
    app.kubernetes.io/name: prometheus
  ports:
    - port: 9090
      targetPort: 9090
      nodePort: 30011  # Prometheus UI
---
apiVersion: v1
kind: Service
metadata:
  name: alertmanager-nodeport
  namespace: monitoring
spec:
  type: NodePort
  selector:
    app.kubernetes.io/name: alertmanager
  ports:
    - port: 9093
      targetPort: 9093
      nodePort: 30012  # AlertManager UI
```

#### Apply:
```bash
kubectl apply -f manifests/monitoring/services.yaml
```

### 5️⃣ Firewall Configuration (If Needed)

```bash
# For UFW
sudo ufw allow 30010:30012/tcp

# For iptables
sudo iptables -I INPUT -p tcp --dport 30010:30012 -j ACCEPT

# Verify
sudo ss -tlnp | grep 3001
```

---

## 🔍 Verification Checklist

### ✅ Helm Releases
```bash
helm list -n monitoring
# Expected: prometheus (deployed), loki (deployed)
```

### ✅ Pod Status
```bash
kubectl get pods -n monitoring -o wide
# Expected: All pods Running, scheduled on k8s-cp or k8s-w2
```

### ✅ Service Endpoints
```bash
kubectl get svc -n monitoring | grep NodePort
# Expected: grafana-nodeport, prometheus-nodeport, alertmanager-nodeport
```

### ✅ Web Access Test
```bash
# Grafana health check
curl -s http://192.168.192.187:30010/api/health | jq

# Prometheus targets
curl -s http://192.168.192.187:30011/api/v1/targets | jq '.data.activeTargets[] | select(.health=="up")' | wc -l
```

### ✅ Grafana Login
- URL: `http://192.168.192.187:30010`
- Username: `admin`
- Password: `admin123` (or retrieve via `kubectl get secret`)

### ✅ Loki Data Source in Grafana
1. Go to **Connections** → **Data Sources**
2. Verify **Loki** is listed and configured with URL `http://loki:3100`
3. Test with query in **Explore**: `{namespace="monitoring"}`

---

## 🐛 Troubleshooting Tips

| Issue | Solution |
|-------|----------|
| `emptyDir: Invalid value: "array"` | Use values file instead of `--set` for nested objects |
| `nodePort: Invalid value: 30000: already allocated` | Check existing ports: `kubectl get svc -A -o jsonpath='{.spec.ports[*].nodePort}'` |
| Grafana page won't load | Check firewall: `sudo ufw status` or `sudo iptables -L` |
| Loki datasource not appearing | Wait 2-3 mins for Grafana to reload datasources, or restart pod |
| Pods stuck in Pending | Check node resources: `kubectl describe node k8s-w2` |
| AlertManager not sending alerts | Verify config: `kubectl get configmap -n monitoring alertmanager-prometheus-kube-prometheus-alertmanager -o yaml` |

---

## 📊 Useful Commands Cheat Sheet

```bash
# View Grafana password
kubectl get secret prometheus-grafana -n monitoring -o jsonpath="{.data.admin-password}" | base64 --decode

# Watch monitoring pods
kubectl get pods -n monitoring -w

# View Prometheus targets
kubectl port-forward svc/prometheus-nodeport -n monitoring 9090:9090 &
# Then visit: http://localhost:9090/targets

# Query Loki logs via API
curl -G "http://192.168.192.187:30011/loki/api/v1/query_range" \
  --data-urlencode 'query={namespace="app"}' \
  --data-urlencode 'limit=10'

# Check NodePort allocations
kubectl get svc -A -o jsonpath='{range .items[*]}{.metadata.name}{"\t"}{.spec.ports[*].nodePort}{"\n"}{end}' | sort -k2 -n
```

---

## 🎯 Phase 1 Completion Criteria

- [x] Kubernetes cluster healthy (2 nodes Ready)
- [x] Prometheus stack deployed via Helm
- [x] Loki stack deployed for log aggregation
- [x] Grafana accessible via NodePort (`:30010`)
- [x] Loki configured as Grafana datasource
- [x] Node `k8s-w2` labeled for AI workloads
- [x] Project directory structure initialized

---

