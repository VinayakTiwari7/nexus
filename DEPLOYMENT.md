# Nexus Deployment Guide 🚀

This guide provides step-by-step instructions to deploy Nexus to cloud hosting platforms (**Render**, **Railway**, **Hugging Face Spaces**, or **Vercel**).

---

## 🌟 Option 1: Render (Recommended — 1-Click Unified Fullstack)

Render provides free Docker-based web service hosting. Because Nexus uses a multi-stage Dockerfile that bundles both the React UI and FastAPI backend, you only need **one single service**.

### Steps:
1. Go to [Render Dashboard](https://dashboard.render.com/) and click **New +** $\to$ **Web Service**.
2. Connect your GitHub repository: `https://github.com/VinayakTiwari7/nexus`.
3. Choose **Docker** as the runtime (Render will automatically detect `Dockerfile`).
4. Set the following Environment Variables in the Render UI:
   - `GEMINI_API_KEY`: *(Your Google Gemini API Key)*
   - `GEMINI_MODEL`: `gemini-1.5-flash`
   - `EMBEDDING_MODEL`: `models/text-embedding-004`
   - `CHROMA_PERSIST_DIRECTORY`: `./data/chroma_db`
5. Click **Create Web Service**.
6. Once deployed, Render will provide a live URL (e.g. `https://nexus-ai-assistant.onrender.com`) where both the Web UI and API are live.

---

## 🚂 Option 2: Railway (1-Click Docker Deployment)

1. Go to [Railway.app](https://railway.app/) and click **New Project**.
2. Select **Deploy from GitHub repo** and choose `VinayakTiwari7/nexus`.
3. Railway automatically detects `Dockerfile` and `railway.json`.
4. Add the environment variable:
   - `GEMINI_API_KEY`: `your_gemini_api_key_here`
5. Click **Deploy**. Railway will generate a public domain for your service.

---

## 🤗 Option 3: Hugging Face Spaces (Free Cloud Demo)

1. Go to [Hugging Face Spaces](https://huggingface.co/spaces) and click **Create new Space**.
2. Set Space SDK to **Docker** (Blank Docker template).
3. Connect your GitHub repo or push this codebase to your HF space.
4. In Space Settings $\to$ **Variables and secrets**, add secret `GEMINI_API_KEY`.
5. Hugging Face will build the container and provide an instant shareable demo link.

---

## ▲ Option 4: Split Deployment (Vercel Frontend + Render/Railway Backend)

If you prefer hosting the React frontend on Vercel:

### 1. Deploy Backend (FastAPI):
- Follow Option 1 or 2 above to deploy the backend to Render/Railway.
- Copy your live backend URL (e.g. `https://nexus-backend.onrender.com`).

### 2. Deploy Frontend to Vercel:
- Go to [Vercel](https://vercel.com/) and import the `VinayakTiwari7/nexus` repository.
- Set **Root Directory** to `frontend`.
- Add Environment Variable:
  - `VITE_API_URL`: `https://nexus-backend.onrender.com/api`
- Click **Deploy**.

---

## 🐳 Option 5: Local / VPS Docker Compose

To run the containerized application on your local machine or a cloud VPS:

```bash
# Clone the repository
git clone https://github.com/VinayakTiwari7/nexus.git
cd nexus

# Run with Docker Compose
docker compose up --build
```
Open `http://localhost:8000` in your browser.

---

## ⚙️ Automated CI/CD (GitHub Actions + Render Deploy Hook)

The workflow in `.github/workflows/ci-cd.yml` runs on every push and pull request:
1. **Backend**: Installs `backend/requirements.txt` + `ruff`, runs `ruff check app tests`, and runs `pytest -v`.
2. **Frontend**: Runs `npm ci`, `npx tsc --noEmit`, and `npm run build`.
3. **Docker**: Builds the multi-stage `Dockerfile` after both checks pass.
4. **Deploy (on merge/push to `main`)**: Sends a `POST` request to your Render Deploy Hook.

### One-Time Setup for CI-Gated Render Deploys:
1. In **Render Dashboard → Your Service → Settings**:
   - Set **Auto-Deploy** to **No** (so broken commits aren't deployed before CI passes).
   - Copy the **Deploy Hook** URL.
2. In **GitHub Repository → Settings → Secrets and variables → Actions**:
   - Create a new repository secret named `RENDER_DEPLOY_HOOK_URL` and paste the URL.

