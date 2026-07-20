import os
import time
import requests
from datetime import datetime, timedelta, timezone

# Configuration setup
PROMETHEUS_URL = os.getenv("PROMETHEUS_URL", "http://localhost:9090")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
DISCORD_WEBHOOK_URL= os.getenv("DISCORD_WEBHOOK_URL")
CHECK_INTERVAL_SECONDS = 60  # Check every minute


# Add this temporary test block right before your while True loop:
print("Sending test initialization ping to Discord...", flush=True)
try:
    test_response = requests.post(
        DISCORD_WEBHOOK_URL, 
        json={"content": "🚀 AI Log Analyzer Agent successfully initialized and connected!"}
    )
    print(f"Webhook response status: {test_response.status_code}", flush=True)
except Exception as e:
    print(f"Failed to send test webhook: {e}", flush=True)


def query_prometheus_range(promql_query, minutes=15):
    """Pull raw data arrays from your local Prometheus instance."""
    end = datetime.now(timezone.utc)  # <-- Fixed here too!
    start = end - timedelta(minutes=minutes)
    
    params = {
        "query": promql_query,
        "start": start.timestamp(),
        "end": end.timestamp(),
        "step": "30s",
    }
    resp = requests.get(f"{PROMETHEUS_URL}/api/v1/query_range", params=params, timeout=10)
    resp.raise_for_status()
    return resp.json()

def summarize_metric_data(raw_json):
    """Condense messy JSON metric points into clean summaries for the AI."""
    results = raw_json.get("data", {}).get("result", [])
    if not results:
        return "No data returned for this query."

    summary_lines = []
    for series in results:
        metric_name = series.get("metric", {})
        values = [float(v[1]) for v in series.get("values", [])]
        if not values:
            continue
        summary_lines.append(
            f"Metric {metric_name}: min={min(values):.2f}, "
            f"max={max(values):.2f}, avg={sum(values)/len(values):.2f}, "
            f"latest={values[-1]:.2f}, samples={len(values)}"
        )
    return "\n".join(summary_lines) if summary_lines else "No usable values found."

def ask_gemini_for_anomaly(summary_text):
    """Pass the data summary to Gemini's free tier for analysis."""
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY environment variable is missing.")

    prompt = (
        "You are a DevOps monitoring assistant. Here is a summary of container "
        "CPU/memory metrics from the last 15 minutes:\n\n"
        f"{summary_text}\n\n"
        "Based on this, is there anything anomalous or concerning? "
        "Reply in this exact format:\n"
        "ANOMALY: yes/no\n"
        "REASON: <one or two line explanation>"
    )

    headers = {
        "x-goog-api-key": GEMINI_API_KEY,
        "content-type": "application/json",
    }

    payload = {
        "contents": [{"parts": [{"text": prompt}]}]
    }

    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash:generateContent"

    response = requests.post(url, headers=headers, json=payload, timeout=30)
    response.raise_for_status()
    
    data = response.json()
    try:
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError):
        return "ERROR: Could not parse response from Gemini."

def send_discord_alert(message):
    """Post the AI's finding directly to a Discord channel."""
    if not DISCORD_WEBHOOK_URL:
        print("[WARN] No Discord webhook configured, skipping alert.")
        return
        
    payload = {"content": f"🚨 **AI Alert Triggered!**\n{message}"}
    
    try:
        response = requests.post(DISCORD_WEBHOOK_URL, json=payload, timeout=10)
        response.raise_for_status()
        print(f"[Discord] Alert sent successfully, status={response.status_code}")
    except Exception as e:
        print(f"[ERROR SENDING NOTIFICATION]: {e}")
def run_check():
    print(f"[{datetime.now(timezone.utc)}] Fetching live stats from local containers...")

    query = 'sum(rate(container_cpu_usage_seconds_total{name="stress-test"}[5m])) * 100'
    
    try:
        raw_data = query_prometheus_range(query)
        summary = summarize_metric_data(raw_data)
        print("Data Sent to AI:\n", summary)

        if "No data" in summary or "No usable" in summary:
            print("Skipping AI call, containers haven't collected enough data yet.")
            return

        ai_response = ask_gemini_for_anomaly(summary)
        print("\n--- AI Analysis Result ---")
        print(ai_response)
        print("--------------------------\n")

        cleaned_response = ai_response.lower().replace(" ", "").strip()

        # Check for both standard formats or standard presence of "anomaly:yes"
        if "anomaly:yes" in cleaned_response or ("anomaly" in cleaned_response and "yes" in cleaned_response.split("reason")[0]):
            print("🚨 ALERT! The AI detected anomalous container activity!", flush=True)
            send_discord_alert(ai_response)
        else:
            print("No anomaly detected by the AI or string mismatch.", flush=True)

    except Exception as e:
        print(f"[ERROR DURING CHECK]: {e}")

if __name__ == "__main__":
    print("AI Monitoring Agent successfully started.")
    while True:
        run_check()
        time.sleep(CHECK_INTERVAL_SECONDS)