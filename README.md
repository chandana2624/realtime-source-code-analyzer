<div align="center">
  
# 🚀 Realtime Source Code Analyzer

**An enterprise-grade, ML-powered inference endpoint for source code quality analysis.**

[![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi)](https://fastapi.tiangolo.com/)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-blue.svg?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Docker](https://img.shields.io/badge/docker-%230db7ed.svg?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)
[![Prometheus](https://img.shields.io/badge/Prometheus-E6522C?style=for-the-badge&logo=Prometheus&logoColor=white)](https://prometheus.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](https://opensource.org/licenses/MIT)

</div>

---

## 📌 Overview

The **Realtime Source Code Analyzer** is a robust Machine Learning inference service designed to statically analyze source code, provide quality scores, and deliver actionable improvement suggestions. Built with **FastAPI**, it integrates a secure feature validation pipeline, extensive logging, and **Prometheus metrics** to ensure production readiness.

This project was developed as a comprehensive ML Engineering solution, adhering to strict MLOps and DevOps best practices. It's ready to be deployed on Render, Railway, Hugging Face Spaces, or any Docker-compatible infrastructure.

## ✨ Features

- **🧠 ML Inference Engine**: Evaluates code quality, cognitive complexity, and structural health.
- **🛡️ Feature Validation Pipeline**: Protects against oversized payloads, unsupported languages, and dangerous code patterns (e.g., `eval`, `exec`, system calls).
- **📊 Prometheus Monitoring**: Exposes a `/metrics` route out-of-the-box for seamless Grafana integration, tracking request latency, total requests, and error rates.
- **📝 Comprehensive Logging**: Tracks all incoming requests, errors, and validation warnings for easy debugging.
- **🚀 High Performance**: Built entirely async using FastAPI and Pydantic v2.
- **🐳 Docker Ready**: Containerized for consistent deployment across environments.

---

## 🏗️ Architecture

```mermaid
graph TD;
    Client-->|POST /analyze| FastAPI;
    Client-->|GET /metrics| Prometheus;
    FastAPI-->|Pydantic v2| Validator[Feature Validation Pipeline];
    Validator-->|Safe Code| ML_Engine[ML Inference Engine];
    Validator-.->|Dangerous/Invalid| Error[422 HTTP Error];
    ML_Engine-->|Score & Insights| Response[JSON Response];
    FastAPI-.->|Logs| FileLogger[logs.txt];
```

---

## 💻 API Reference

### `POST /analyze`
Analyzes a source code snippet.

**Request Body**
```json
{
  "language": "python",
  "code": "def hello():\n    print('world')\n"
}
```

**Response (200 OK)**
```json
{
  "status": "success",
  "language": "python",
  "score": 9.5,
  "total_lines": 2,
  "issues": [],
  "suggestions": [],
  "metadata": {
    "function_count": 1,
    "total_deductions": 0.5,
    "max_score": 10.0,
    "supported_lang": true
  }
}
```

### `GET /health`
Returns the health status of the service.

### `GET /metrics`
Scrape endpoint for Prometheus to collect API usage metrics.

---

## 🚀 Run Locally

1. **Clone the repository**
   ```bash
   git clone https://github.com/chandana2624/realtime-source-code-analyzer.git
   cd realtime-source-code-analyzer
   ```

2. **Create a virtual environment & install dependencies**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Run the server**
   ```bash
   uvicorn app:app --reload --host 0.0.0.0 --port 8000
   ```
   *The interactive API docs will be available at `http://localhost:8000/docs`.*

---

## ☁️ Deployment

### Render (Recommended)
This repository includes a `render.yaml` configuration. Connect your GitHub repository to Render, and it will automatically deploy the service using the Blueprint.

### Railway
We provide a `railway.json` configuration file. Simply link your GitHub repo to Railway for zero-config deployment.

### Docker
```bash
docker build -t ml-analyzer .
docker run -p 8000:8000 ml-analyzer
```

### Hugging Face Spaces
Create a new Docker Space on Hugging Face, push this repository, and the provided `Dockerfile` will automatically serve the FastAPI endpoint on port 7860. (Make sure to map the port if necessary).

---

## 🤝 Contributing

Contributions are what make the open-source community such an amazing place to learn, inspire, and create. Any contributions you make are **greatly appreciated**.

1. Fork the Project
2. Create your Feature Branch (`git checkout -b feature/AmazingFeature`)
3. Commit your Changes (`git commit -m 'feat: add some AmazingFeature'`)
4. Push to the Branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## 📜 License

Distributed under the MIT License. See `LICENSE` for more information.
