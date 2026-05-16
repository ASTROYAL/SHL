# SHL Assessment Recommender

This project provides a stateless conversational AI agent designed to recommend SHL assessments to hiring managers and recruiters. Utilizing a semantic retrieval layer over SHL's official product catalog, the system leverages Google's Gemini LLM to interact with users, progressively clarifying vague intent and recommending assessments in an intuitive, multi-turn chat interaction.

Built with FastAPI and FAISS for efficient in-memory vector searching, this service uses raw Google GenAI SDK calls to maintain precision according to strict conversational guidelines.

## How to Run Locally

1. **Clone the repository.**
2. **Install the dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
3. **Run the Scraper:**
   ```bash
   python scraper.py
   ```
   This will create a populated `data/catalog.json` file.
4. **Set up Environment Variables:**
   Copy `.env.example` to `.env` and fill in your Gemini API key:
   ```bash
   cp .env.example .env
   ```
   Open `.env` and add: `GEMINI_API_KEY=your_actual_key`
5. **Start the Application:**
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

## Setting Environment Variables

Set your `GEMINI_API_KEY` either in your `.env` file for local development or as a secret directly within your deployment platform (e.g. Render).

## API Usage Examples

**Check System Health:**
```bash
curl -X GET http://127.0.0.0:8000/health
```

**Chat with the Agent:**
```bash
curl -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [
      {"role": "user", "content": "I need an assessment for an executive software engineer."}
    ]
  }'
```
