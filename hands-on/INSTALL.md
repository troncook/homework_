## Installation and Setup

### Prerequisites
- Docker Desktop (includes Docker Compose)
- Make (optional on Windows; you can run compose commands directly)
- API key(s) for at least one GenAI provider (Gemini, OpenAI, or Grok)

### 1) Clone the repository
```bash
git clone <your-repo-url>
cd hands-on
```

### 2) Configure Streamlit secrets (optional for GenAI features)
```bash
mkdir -p .streamlit
cat > .streamlit/secrets.toml <<'EOF'
OPENAI_API_KEY = "sk-..."
GEMINI_API_KEY = "AIza..."
GROK_API_KEY = "gsk_..."
EOF
```

### 3) Build and run with Docker Compose
```bash
make up
# or
docker compose up --build -d
```

Open the app at http://localhost:8501

### 4) View logs
```bash
make logs
# or
docker compose logs -f
```

### 5) Stop and clean
```bash
make down
make clean  # also removes generated models/data
```

### Notes
- On first run, the container trains the classifier and clustering model, saves them under `models/`, and starts Streamlit.
- If you change dependencies, rebuild the image.


