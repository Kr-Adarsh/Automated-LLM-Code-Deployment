# FastAPI LLM Code Deployment Utility

Deploys code-generation tasks via a simple FastAPI endpoint and publishes results to GitHub Pages.

**Key Features**

- Secure POST `/build` endpoint driving LLM-powered code and README creation
- Automatic GitHub repo creation and Pages deployment
- Attachment support for CSV or Markdown inputs
- Configurable via environment variables (GEMINI_API_KEY, GITHUB_TOKEN, MY_SECRET…)

***

## Getting Started

1. Clone this repo

```bash
git clone https://github.com/Kr-Adarsh/Automated-LLM-Code-Deployment.git
cd Automated-LLM-Code-Deployment
```

2. Install dependencies

```bash
pip install -r requirements.txt
```

3. Configure secrets
    - Remove any local `.env`
    - In your environment or CI, set:

```bash
export GEMINI_API_KEY=…
export GITHUB_TOKEN=…
export MY_SECRET=…
export GITHUB_USERNAME=…
```

4. Run locally

```bash
uvicorn app:app --reload --port 7860
```

5. Test health check

```bash
curl http://localhost:7860/
```

6. Send a build task

```bash
curl -X POST http://localhost:7860/build \
  -H "Content-Type: application/json" \
  -d @task.json
```


***

## Usage

- **Endpoint**: `POST /build`
- **Payload** example (`task.json`):

```json
{
  "email": "you@example.com",
  "secret": "YOUR_SECRET",
  "task": "example-task-1234",
  "round": 1,
  "nonce": "nonce-abcd",
  "brief": "Generate a static site that…",
  "checks": [
    "Repo has MIT license",
    "README.md is professional"
  ],
  "evaluation_url": "https://httpbin.org/post",
  "attachments": []
}
```


***

## Deploy to Hugging Face Spaces

1. Create a new Space (SDK: Docker)
2. Push this repo to the Space (no `.env` or `venv`)
3. Add secrets under **Settings → Secrets**
4. Space runs at
`https://<username>-<space-name>.hf.space`

***

## Download \& Contribution

- Download a ZIP from GitHub or clone the repo.
- Feel free to open issues or submit PRs for improvements.

***

> Built with FastAPI, Gemini LLM, and PyGithub for seamless code deployment and hosting.

