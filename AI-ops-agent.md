┌─────────────────────────────────────────────────────────┐
│                    ALERT FIRES                          │
│  • Prometheus detects: worker_error_rate > 10%          │
│  • AlertManager triggers → sends webhook                │
└─────────────────┬───────────────────────────────────────┘
                  │ POST {alert, labels, annotations}
                  ▼
┌─────────────────────────────────────────────────────────┐
│              🤖 AI OPS AGENT (FastAPI)                   │
│  1. Parse alert → extract pod_name, namespace           │
│  2. Query Loki API: "Give me logs for this pod"         │
│  3. Fetch recent metrics from Prometheus (optional)     │
│  4. Build context prompt for LLM                        │
│  5. Send to local Ollama (Llama 3/Mistral)              │
│  6. Parse LLM response: root cause + suggested fix      │
│  7. Post to Slack/Discord OR update K8s ConfigMap       │
│  8. (Bonus) Adjust KEDA thresholds if predictive signal │
└─────────────────┬───────────────────────────────────────┘
                  │ Analysis result
                  ▼
┌─────────────────────────────────────────────────────────┐
│              📢 NOTIFICATION / ACTION                    │
│  • Slack/Discord: "🔍 Root cause: RabbitMQ timeout.    │
│    💡 Fix: kubectl rollout restart worker -n app"       │
│  • OR: Update ConfigMap aiops-suggestions for dashboard │
│  • OR: Patch KEDA ScaledObject for predictive scaling   │
└─────────────────────────────────────────────────────────┘
