#!/bin/bash
# Quick AI Demo - 5 minutes

NODE="192.168.192.187"

echo "🤖 NeuroK8s AI Demo"
echo "==================="

# 1. Show AI is healthy
echo -e "\n1️⃣  AI Agent Health:"
curl -s http://${NODE}:30031/health | jq

# 2. Induce errors
echo -e "\n2️⃣  Inducing 50% errors..."
kubectl set env deployment/worker -n app ERROR_RATE=50

# 3. Generate load
echo -e "\n3️⃣  Generating 20 orders..."
curl -s -X POST http://${NODE}:30021/simulate-load \
  -H "Content-Type: application/json" -d '{"count":20}' | jq -r '.message'

# 4. Wait for errors to accumulate
echo -e "\n⏳  Waiting 20 seconds for errors..."
sleep 20

# 5. Show AI analysis
echo -e "\n4️⃣  AI Analysis:"
WORKER=$(kubectl get pods -n app -l app=worker -o jsonpath='{.items[0].metadata.name}')
curl -s --max-time 45 "http://${NODE}:30031/api/test-analysis?pod=${WORKER}&namespace=app" | jq -r '.analysis' | head -15

# 6. Save to ConfigMap via webhook
echo -e "\n5️⃣  Saving suggestion to ConfigMap..."
curl -s -X POST http://${NODE}:30031/webhook/alert \
  -H "Content-Type: application/json" \
  -d "{\"status\":\"firing\",\"alerts\":[{\"labels\":{\"alertname\":\"Demo\",\"pod\":\"${WORKER}\",\"namespace\":\"app\"}}],\"groupLabels\":{},\"commonLabels\":{},\"externalURL\":\"\",\"version\":\"4\",\"groupKey\":\"\"}" | jq -r '.status'
sleep 3

# 7. Show saved suggestion
echo -e "\n6️⃣  Saved Suggestion:"
kubectl get configmap aiops-suggestions -n aiops -o yaml 2>/dev/null | grep -A3 "worker-" | head -5 || echo "(checking...)"

# 8. Apply fix
echo -e "\n7️⃣  Applying fix (ERROR_RATE=0)..."
kubectl set env deployment/worker -n app ERROR_RATE=0

echo -e "\n✅ Demo complete!"
