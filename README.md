# AI Twitter Content Agent

End-to-end LLM pipeline that generates and auto-publishes Twitter threads. Built in 3-4 weeks as a first Python project while learning APIs from scratch.

**Live:** [@ParabolaHuman](https://x.com/ParabolaHuman) — 13 posts, 4 threads published

---

## Demo

Watch the bot in action: [Loom Demo](https://www.loom.com/share/9dfd2c4c13c34a66a4b36dc5c4fee949)

---

## How It Works

6-step pipeline with clear separation of concerns:

1. **Idea Generation** - GPT-4o-mini generates 5 raw ideas
2. **Selection** - Second LLM call picks 3 strongest ideas (quality filtering)
3. **Thread Generation** - Generate 3 complete threads (4-7 tweets each) as structured JSON
4. **Self-Scoring** - LLM scores threads 1-10 and re-ranks by quality
5. **User Selection** - Telegram UI for choosing 1, 2, or 3 threads (or request 3 new ones)
6. **Auto-Publish** - Tweepy posts entire thread to Twitter API v2 with retry logic

**Result:** Content creation time reduced from 30-60 min → under 2 minutes

---

## Architecture

```
User (Telegram) 
    ↓
[Idea Generation] (5 ideas)
    ↓
[Quality Filter] (3 best ideas)
    ↓
[Thread Generation] (3 complete threads)
    ↓
[Self-Scoring] (ranked by LLM)
    ↓
[User Selection] (Telegram UI)
    ↓
[Twitter API v2] (auto-post with retry)
```

---

## Stack

- **Python** - core logic
- **OpenAI API** (GPT-4o-mini) - content generation + self-scoring
- **Telegram Bot API** - user interface
- **Twitter API v2** - publishing via Tweepy
- **python-dotenv** - environment variable management

---

## File Structure

```
telegram_agent.py      # Main bot logic + 6-step pipeline
system_prompt.txt      # Detailed LLM instructions for content generation
env.example            # Environment variables template
```

---

## Setup

1. Clone the repo
2. Copy `env.example` to `.env` and fill in your API keys:
   - `OPENAI_API_KEY`
   - `TELEGRAM_TOKEN`
   - `TWITTER_CONSUMER_KEY`, `TWITTER_CONSUMER_SECRET`
   - `TWITTER_ACCESS_TOKEN`, `TWITTER_ACCESS_TOKEN_SECRET`

3. Install dependencies:
   ```bash
   pip install openai python-telegram-bot tweepy python-dotenv
   ```

4. Run:
   ```bash
   python telegram_agent.py
   ```

---

## Key Features

- **Modular design** - each step has one responsibility
- **Memory** - system prompt + knowledge base isolated from code
- **Quality control** - LLM self-scores threads before publishing
- **Retry logic** - handles Twitter API rate limits
- **User control** - Telegram UI for final approval before posting

---

## Learning Outcome

First Python project. Built to understand:
- LLM pipeline architecture
- API integrations (OpenAI, Telegram, Twitter)
- JSON handling and structured outputs
- Async programming (telegram.ext)
- Separation of concerns (prompts in files, secrets in .env)

---

**Contact:** [maksymlysogora@gmail.com](mailto:maksymlysogora@gmail.com) | [LinkedIn](https://linkedin.com/in/maksym-lysogora)
