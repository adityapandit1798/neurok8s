#!/usr/bin/env python3
"""AI Ops Agent - AlertManager webhook handler with LLM analysis"""

import os, logging, asyncio, httpx, re
from contextlib import asynccontextmanager
from fastapi import FastAPI, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, List, Dict
from kubernetes import client, config

logging.basicConfig(level=logging.INFO, format='[AI-AGENT] %(message)s')
logger = logging.getLogger(__name__)

OLLAMA_URL = os.getenv('OLLAMA_URL', 'http://ollama.aiops.svc.cluster.local:11434')
LOKI_URL = os.getenv('LOKI_URL', 'http://loki.monitoring.svc.cluster.local:3100')
MODEL_NAME = os.getenv('MODEL_NAME', 'phi3')

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"🤖 AI Ops Agent starting - Model: {MODEL_NAME}")
    yield
    logger.info("👋 Shutting down")

app = FastAPI(title="NeuroK8s AI Ops Agent", version="1.0.0", lifespan=lifespan)

class AlertWebhook(BaseModel):
    status: str
    alerts: List[Dict]
    groupLabels: Dict
    commonLabels: Dict

async def query_ollama(prompt: str) -> str:
    async with httpx.AsyncClient(timeout=120.0) as c:
        r = await c.post(f"{OLLAMA_URL}/api/generate", json={
            "model": MODEL_NAME, "prompt": prompt, "stream": False,
            "options": {"temperature": 0.1, "num_predict": 500}
        })
        r.raise_for_status()
        return r.json()['response']

async def fetch_loki_logs(pod: str, ns: str, limit: int = 30) -> List[str]:
    async with httpx.AsyncClient(timeout=30.0) as c:
        r = await c.get(f"{LOKI_URL}/loki/api/v1/query_range", params={
            "query": f'{{pod="{pod}", namespace="{ns}"}}', "limit": limit, "direction": "BACKWARD"
        })
        if r.status_code != 200: return []
        logs = []
        for res in r.json().get('data', {}).get('result', []):
            for entry in res.get('values', []): logs.append(entry[1])
        return logs

@app.get("/health")
async def health():
    ollama_ok = loki_ok = False
    async with httpx.AsyncClient(timeout=10.0) as c:
        try:
            r = await c.get(f"{OLLAMA_URL}/api/tags")
            ollama_ok = r.status_code == 200
        except: pass
        try:
            r = await c.get(f"{LOKI_URL}/loki/api/v1/labels")
            loki_ok = r.status_code == 200
        except: pass
    return {"status": "healthy", "service": "ai-ops-agent", "model": MODEL_NAME, "ollama": ollama_ok, "loki": loki_ok}

@app.post("/webhook/alert")
async def alert_webhook(payload: AlertWebhook, bg: BackgroundTasks):
    if payload.status != "firing": return {"status": "ignored"}
    logger.info(f"🚨 Alert: {payload.groupLabels}")
    for alert in payload.alerts: bg.add_task(process_alert, alert, payload.commonLabels)
    return {"status": "accepted", "count": len(payload.alerts)}

async def process_alert(alert: dict, common: dict):
    try:
        labels = {**common, **alert.get('labels', {})}
        pod = labels.get('pod') or labels.get('instance', '').split('/')[0].split('.')[0]
        ns = labels.get('namespace', 'default')
        name = labels.get('alertname', 'unknown')
        if not pod: return
        logger.info(f"🔍 Analyzing {name} for {pod}")
        logs = await fetch_loki_logs(pod, ns, 20)
        logs_txt = "\n".join(f"  - {l}" for l in logs[-10:])
        prompt = f"""You are an expert SRE analyzing Kubernetes pod logs.

POD: {pod}
NAMESPACE: {namespace}
ALERT: {alert_name}

RECENT LOGS:
{logs_text}

INSTRUCTIONS:
1. Identify the ROOT CAUSE in ONE concise sentence.
2. Suggest ONE specific kubectl command to fix it.
3. Format your response EXACTLY as:
   ROOT CAUSE: <explanation>
   SUGGESTED FIX: <kubectl command>

EXAMPLE:
ROOT CAUSE: Simulated error rate causing processing failures.
SUGGESTED FIX: kubectl set env deployment/worker -n app ERROR_RATE=0
"""
        logger.info(f"🧠 Querying {MODEL_NAME}...")
        resp = await query_ollama(prompt)
        logger.info(f"💡 {resp[:200]}...")
        await save_suggestion(pod, ns, resp.strip(), name)
    except Exception as e:
        logger.error(f"❌ Error: {e}")

async def save_suggestion(pod: str, ns: str, suggestion: str, alert: str):
    try:
        config.load_incluster_config()
    except:
        config.load_kube_config()
    v1 = client.CoreV1Api()
    cm_name, key = "aiops-suggestions", f"{ns}/{pod}"
    try:
        cm = v1.read_namespaced_config_map(cm_name, "aiops")
        if not cm.data: cm.data = {}
    except:
        cm = client.V1ConfigMap(metadata=client.V1ObjectMeta(name=cm_name, namespace="aiops"), data={})
    cm.data[key] = f"[{alert}] {suggestion}"
    v1.patch_namespaced_config_map(cm_name, "aiops", body=cm)
    logger.info(f"💾 Saved to ConfigMap[{key}]")

@app.get("/api/test-analysis")
async def test_analysis(pod: str, namespace: str = "app"):
    logs = await fetch_loki_logs(pod, namespace, 10)
    logs_txt = "\n".join(f"  - {l}" for l in logs)
    prompt = f"""SRE analysis for pod {pod}:
{logs_txt}
ROOT CAUSE: <1 sentence>
SUGGESTED FIX: <kubectl command>
"""
    try:
        return {"pod": pod, "analysis": (await query_ollama(prompt)).strip()}
    except Exception as e:
        return {"pod": pod, "error": str(e)}

if __name__ == '__main__':
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000)
