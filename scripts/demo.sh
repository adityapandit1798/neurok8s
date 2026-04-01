#!/bin/bash
# NeuroK8s Demo - Reliable Flow

NODE="192.168.192.187"

echo "🚀 NeuroK8s AIOps Demo"
echo "======================"

echo -e "\n✅ 1. System Status"
echo "   AI Agent: $(curl -s http://${NODE}:30031/health | jq -r '.status')"
echo "   Ollama: $(kubectl exec -n aiops -l app=ollama -- ollama list 2>/dev/null | grep -c tinyllama) model(s) loaded"
echo "   Worker pods: $(kubectl get pods -n app -l app=worker --no-headers | wc -l)"

echo -e "\n⚡ 2. KEDA Auto-Scaling Test"
echo "   Before: $(kubectl get pods -n app -l app=worker --no-headers | wc -l) workers"
curl -s -X POST http://${NODE}:30021/simulate-load \
  -H "Content-Type: application/json" -d '{"count":30}' | jq -r '.message'
sleep 8
echo "   After:  $(kubectl get pods -n app -l app=worker --no-headers | wc -l) workers"

echo -e "\n🤖 3. AI Root Cause Analysis (Manual Trigger)"
WORKER=$(kubectl get pods -n app -l app=worker -o jsonpath='{.items[0].metadata.name}' 2>/dev/null || echo "test")
echo "   Analyzing pod: $WORKER"
curl -s --max-time 45 "http://${NODE}:30031/api/test-analysis?pod=${WORKER}&namespace=app" | jq -r '.analysis[:150]'

echo -e "\n🔔 4. AI Webhook Integration Test"
curl -s -X POST http://${NODE}:30031/webhook/alert \
  -H "Content-Type: application/json" \
  -d "{\"status\":\"firing\",\"alerts\":[{\"labels\":{\"alertname\":\"Demo\",\"pod\":\"${WORKER}\",\"namespace\":\"app\"},\"annotations\":{\"summary\":\"Demo alert\"}}],\"groupLabels\":{},\"commonLabels\":{},\"externalURL\":\"\",\"version\":\"4\",\"groupKey\":\"demo\"}" | jq -c

echo -e "\n📦 5. AI Suggestions Output"
kubectl get configmap aiops-suggestions -n aiops -o yaml 2>/dev/null | grep "app/" | head -2 || echo "   (waiting for first alert...)"

echo -e "\n📊 6. Observability URLs"
echo "   Grafana:    http://${NODE}:30010"
echo "   Prometheus: http://${NODE}:30011/alerts"
echo "   Loki Logs:  Explore → {namespace=\"app\"}"

echo -e "\n✅ Demo Complete!"
echo "💡 Tip: For full AlertManager integration, ensure backend exposes /metrics endpoint"
