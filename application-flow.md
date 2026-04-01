┌─────────────────────────────────────────────────────────────┐
│                    USER / FRONTEND                           │
│  (Could be a React app, curl, or Postman)                    │
└─────────────────┬───────────────────────────────────────────┘
                  │ POST /order {customer, product, qty}
                  ▼
┌─────────────────────────────────────────────────────────────┐
│                 BACKEND API (Flask)                          │
│  • Receives HTTP request                                     │
│  • Validates input                                           │
│  • Generates order_id (UUID)                                 │
│  • Pushes order to RabbitMQ queue "orders"                   │
│  • Returns 201 Created                                       │
│                                                              │
│  📝 Logs: "[BACKEND] Order created: abc123"                 │
└─────────────────┬───────────────────────────────────────────┘
                  │ AMQP: BasicPublish to queue "orders"
                  ▼
┌─────────────────────────────────────────────────────────────┐
│              RABBITMQ (Message Queue)                        │
│  • Holds orders until workers are ready                      │
│  • Durable queue = messages survive restarts                 │
│  • Metrics exposed for KEDA to scrape                        │
└─────────────────┬───────────────────────────────────────────┘
                  │ Queue Length Metric
                  ▼
┌─────────────────────────────────────────────────────────────┐
│              KEDA (Event-Driven Autoscaler)                  │
│  • Polls RabbitMQ every 15s                                  │
│  • If queue_length > 5: SCALE UP workers                     │
│  • If queue_length = 0 for 30s: SCALE DOWN                   │
│  • Updates Deployment replicas automatically                 │
└─────────────────┬───────────────────────────────────────────┘
                  │ Kubernetes: Create/Delete Worker Pods
                  ▼
┌─────────────────────────────────────────────────────────────┐
│              WORKER PODS (Order Processors)                  │
│  • Connect to RabbitMQ, consume messages                     │
│  • Process order (simulate work: sleep, DB write, etc.)      │
│  • Acknowledge message when done                             │
│                                                              │
│  📝 Logs: "[WORKER] Processing order: abc123"               │
│  📝 Logs: "[WORKER] ✅ Order abc123 completed"              │
│  ❌ If error: "[WORKER] ❌ Error: Connection timeout"        │
└─────────────────┬───────────────────────────────────────────┘
                  │ Container stdout/stderr
                  ▼
┌─────────────────────────────────────────────────────────────┐
│            PROMTAIL → LOKI (Log Aggregation)                 │
│  • Promtail runs as DaemonSet on each node                   │
│  • Reads /var/log/containers/*.log                           │
│  • Sends logs to Loki with labels:                           │
│    {namespace="app", app="worker", pod="worker-xyz"}        │
└─────────────────┬───────────────────────────────────────────┘
                  │ Query API
                  ▼
┌─────────────────────────────────────────────────────────────┐
│              GRAFANA (Visualization)                         │
│  • Explore logs: {namespace="app"} \|~ "error"              │
│  • Dashboard: Queue depth, worker replicas, error rate       │
└─────────────────────────────────────────────────────────────┘

                  🚨 WHEN THINGS GO WRONG 🚨
                  
┌─────────────────────────────────────────────────────────────┐
│         PROMETHEUS → ALERTMANAGER (Alerting)                │
│  • Rule: worker_error_rate > 10% for 2m → FIRE ALERT        │
│  • Sends webhook to AI Ops Agent endpoint                    │
└─────────────────┬───────────────────────────────────────────┘
                  │ Webhook: {alert, labels, annotations}
                  ▼
┌─────────────────────────────────────────────────────────────┐
│         🤖 AI OPS AGENT (Phase 3 - Coming Next!)            │
│  1. Receives alert from AlertManager                         │
│  2. Queries Loki API for recent logs from failing pod        │
│  3. Sends logs + alert context to local LLM (Ollama)         │
│  4. LLM analyzes: "Root cause: RabbitMQ connection timeout"  │
│  5. Agent suggests fix: "kubectl rollout restart worker"     │
│  6. Posts suggestion to Slack/Discord or updates ConfigMap   │
│                                                              │
│  🔮 BONUS: Predictive Scaling                               │
│  • Agent scans logs for "slow", "timeout", "latency"         │
│  • If trend detected: patches KEDA ScaledObject              │
│  • Lowers queueLength threshold → scale up EARLIER           │
└─────────────────────────────────────────────────────────────┘
