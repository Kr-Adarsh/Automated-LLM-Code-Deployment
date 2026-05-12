# Automated LLM Code Deployment

This is an Automated App Deployer and as the name suggests, it takes a plain English description of what you want built, hands it off to Google Gemini, and deploys the generated application live on GitHub Pages. You send a POST request with your prompt, and a few seconds later there's a working website sitting on a fresh GitHub repo with Pages enabled. No manual steps, no copy-pasting code, no fiddling with git commands.

The entire thing runs on FastAPI and handles everything in the background so the response comes back instantly while the actual work happens behind the scenes. One more thing, once the app is built, you can use `round = 2` to improvise or make corrections on the previously built app.

![demo.GIF](./demo.gif)

`It can build most of the things from a captcha solver to a markdown previewer to a decently complex game app (basically whatever GitHub Pages can handle, so anything that's purely client-side).`

## working:

1. You hit the `/build` endpoint with your task description, evaluation criteria, and a secret key.
2. The server validates your secret, returns a quick acknowledgement, and kicks off a background job.
3. That background job sends your prompt to the Gemini API, which returns structured JSON containing the `index.html`, `style.css`, and `script.js` for your application.
4. A second Gemini call generates a proper `README.md` for the project.
5. All four files get pushed to a new GitHub repo in a single atomic commit (no half-deployed states).
6. GitHub Pages gets enabled on the repo automatically.
7. Finally, a webhook fires back to your evaluation URL with the repo link, commit SHA, and the live Pages URL.


## Workflow

```text
┌───────────────────────────────────────────────┐
│                 User Prompt                   │
│         "Build a Snake Game App"              │
└───────────────────────────────────────────────┘
                        │
                        ▼
┌───────────────────────────────────────────────┐
│                FastAPI Server                 │
│                POST /build                    │
│     Handles pipeline orchestration/jobs       │
└───────────────────────────────────────────────┘
                        │
                        ▼
┌───────────────────────────────────────────────┐
│                 Gemini LLM                    │
│  • Generates application source files         │
│  • Generates README.md                        │
│  • Returns structured project output          │
└───────────────────────────────────────────────┘
                        │
                        ▼
┌───────────────────────────────────────────────┐
│                  GitHub API                   │
│  • Atomic commit of generated files           │
│  • Creates repository updates                 │
│  • Enables GitHub Pages deployment            │
└───────────────────────────────────────────────┘
                        │
                        ▼
┌───────────────────────────────────────────────┐
│               Deployment Output               │
│  • Live GitHub Pages URL                      │
│  • Repository URL                             │
│  • Commit SHA                                 │
└───────────────────────────────────────────────┘
                        │
                        ▼
┌───────────────────────────────────────────────┐
│                 Evaluator Hook                │
│        Receives deployment metadata           │
└───────────────────────────────────────────────┘
```
## Setup

### 1. Clone and install

```bash
git clone https://github.com/Kr-Adarsh/Automated-LLM-Code-Deployment.git
cd Automated-LLM-Code-Deployment
pip install -r requirements.txt
```

### 2. Configure environment variables

Create a `.env` file in the project root:
```env
GEMINI_API_KEY=your_gemini_api_key
GITHUB_TOKEN=your_github_personal_access_token   # Requires 'repo' scope (just give the workflow scope for classic key)
GITHUB_USERNAME=your_github_username
MY_SECRET=your_custom_secret                      # Used to authenticate incoming requests
```

### 3. Start the server

```bash
uvicorn app:app --reload --port 7860
```

***

## API Reference

### `POST /build`

Triggers a full code generation and deployment pipeline.

**Example request:**

```bash
curl -X POST http://localhost:7860/build \
  -H "Content-Type: application/json" \
  -d '{
    "email": "you@example.com",
    "secret": "your_custom_secret",
    "task": "my-awesome-project",
    "round": 1,
    "nonce": "unique-id-123",
    "brief": "Build a responsive Pomodoro timer with start, pause, and reset buttons.",
    "checks": [
      "Must be fully responsive",
      "Must include working timer logic in JavaScript"
    ],
    "evaluation_url": "https://httpbin.org/post",
    "attachments": []
  }'
```

**Parameters:**

| Field | Description |
|---|---|
| `secret` | Must match your `MY_SECRET` environment variable. |
| `task` | Project name, also used as the GitHub repository name. |
| `round` | `1` to create a new repo, `2` to update an existing one. |
| `brief` | Natural language description of the app to build. |
| `checks` | List of strict requirements the generated code must satisfy. |
| `evaluation_url` | Webhook URL that receives deployment metadata when the pipeline finishes. |
| `nonce` | Unique identifier for this request. |
| `attachments` | Optional list of file attachments (pass `[]` if unused). |

***

## Design Decisions

**Atomic deployments** - All files (`index.html`, `style.css`, `script.js`, `README.md`) are committed in a single Git Tree operation. This avoids partial-state pushes that can cause GitHub Pages to serve incomplete builds.

**Graceful failure handling** - If Gemini returns malformed or unparseable JSON, the pipeline catches the error and deploys a descriptive error page instead of crashing. The webhook still fires so evaluation isn't blocked.

**Resilient webhooks** - The final notification uses exponential backoff, so transient network errors don't silently swallow delivery of the deployment URLs.

***

## Requirements

- Python 3.9+
- A Google Gemini API key
- A GitHub personal access token with `repo` scope or Classic token with workflow scope

***

## Note:
*This is a personal project built while learning FastAPI, GitHub API, GitHub Workflows and prompt engineering. I've tried to make it as robust as possible.*

*~Adarsh*