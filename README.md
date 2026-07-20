# AI-Powered Container Anomaly Detection & Alerting System

An observability pipeline that monitors Docker container metrics in real time and uses AI to detect anomalies and explain them in plain English — instead of just showing red graphs, it tells you *why* something looks wrong.

## Problem it solves

Traditional monitoring dashboards show metrics but require a human to interpret whether a spike is actually a problem. This project adds an AI layer on top of standard observability tools (Prometheus + Grafana) that automatically analyzes metric trends and sends a human-readable alert only when something is genuinely anomalous — reducing alert fatigue and manual dashboard watching.

## Architecture

```
Docker Containers → cAdvisor → Prometheus → Python AI Agent → Gemini API → Discord Alert
                                     ↓
                                  Grafana Dashboard
```

1. **cAdvisor** collects real-time CPU/memory metrics from all running Docker containers
2. **Prometheus** scrapes and stores those metrics as time-series data
3. **Grafana** visualizes metrics on live dashboards
4. **Python AI Agent** queries Prometheus every 60 seconds, summarizes the data, and sends it to Gemini AI for anomaly analysis
5. **Discord webhook** delivers an alert with the AI's explanation whenever an anomaly is detected

[Add architecture diagram image here — e.g. draw.io export]

## Tech stack

- **Containerization:** Docker, Docker Compose
- **Monitoring:** Prometheus, cAdvisor, Grafana
- **Automation/Scripting:** Python (requests, python-dotenv)
- **AI Integration:** Google Gemini API
- **Alerting:** Discord Webhooks
- **CI/CD:** GitHub Actions (lint → build → push to Docker Hub)
- **Version Control:** Git, GitHub

## Features

- Real-time container CPU/memory monitoring via Grafana dashboards
- AI-driven anomaly detection with plain-English root cause explanation
- Automated Discord alerts (no manual dashboard watching required)
- Fully containerized — one command spins up the entire stack
- CI/CD pipeline that lints, builds, and publishes the agent image to Docker Hub on every push

## How to run locally

1. Clone the repo:
   ```bash
   git clone https://github.com/MalikMuzaffar/ai-alerting-agent.git
   cd <your-repo>
   ```

2. Copy the environment template and add your keys:
   ```bash
   cp .env.example .env
   ```
   Fill in:
   - `GEMINI_API_KEY` — from [Google AI Studio](https://aistudio.google.com/)
   - `DISCORD_WEBHOOK_URL` — from your Discord server's channel settings → Integrations → Webhooks

3. Start the stack:
   ```bash
   docker-compose up -d
   ```

4. Access the services:
   - Grafana: `http://localhost:3000` (login: admin/admin)
   - Prometheus: `http://localhost:9090`
   - cAdvisor: `http://localhost:8080`

5. Watch the AI agent in action:
   ```bash
   docker logs -f ai-agent
   ```

## Demo

![alt text](screenshots/grafana.png)

![alt text](screenshots/discord.png)

To simulate an anomaly and test the full pipeline:
```bash
docker run -d --name stress-test --rm alpine sh -c "for i in 1 2 3 4; do (while true; do :; done) & done; sleep 120; kill %1 %2 %3 %4"
```

## CI/CD Pipeline

Every push to `main` triggers a GitHub Actions workflow that:
1. Lints the Python agent code with flake8
2. Builds the AI agent's Docker image
3. Pushes the image to Docker Hub: `docker pull <your-dockerhub-username>/ai-alerting-agent:latest`

## What I learned / engineering decisions

- Summarizing metrics (min/max/avg) before sending to the AI instead of raw JSON — reduces token usage and cost significantly while preserving the signal the AI needs
- Used Discord's Slack-compatible webhook payload format for straightforward integration without a bot framework
- Kept the AI agent stateless and interval-based rather than event-driven, to keep the architecture simple and easy to reason about

## Future improvements

- Add Grafana annotations so AI-flagged anomalies show directly on the graph
- Support multiple metric types (disk I/O, network) in a single check
- Add a historical log of past anomalies/alerts for trend analysis

## License

MIT