[README.md](https://github.com/user-attachments/files/36637756/README.md)
# Bini Hearts: You're My Only Heart (AI backend)

The AI backend for **Bini Hearts**, a psychological visual novel where the player talks to a robot modelled on his late wife. It turns the main character into a Smart NPC: she replies in character, remembers the recent conversation, and reacts according to her emotional state.

This repository contains the backend only. The Unity game was built by other members of the team.

## Features

- **AI dialogue:** sends the conversation to GPT-OSS-120B through GroqCloud and returns an in-character reply.
- **Prompt building:** combines the character's persona, the current story day, recovered memories and her emotional state on every request.
- **Story limits:** a list of facts the character must not reveal helps keep the plot from being spoiled early.
- **Conversation history:** saves up to 100 messages per session and sends the latest 20 to the model.
- **Emotional state:** tracks trust (0-100), stability (0-100) and a current emotion for each session.
- **Response checking:** validates the model's JSON and falls back to a safe reply if it is broken or empty.
- **Profanity filter:** catches Indonesian and English swear words before they reach the model, including spellings such as `4nj1ng`.

## How it works

1. Unity sends the player's message and the story context to `POST /chat`.
2. The profanity filter checks the message. Blocked messages get an in-character reply and lower the character's trust.
3. The backend loads the recent history and emotional state, then builds the prompt.
4. GPT-OSS-120B returns a JSON reply through GroqCloud.
5. The backend checks the reply, saves the new state and sends the result to Unity.

## Tech stack

Python, FastAPI, Pydantic, GroqCloud (GPT-OSS-120B), JSON file storage

## Run it locally

You need Python 3.10 or later and a [GroqCloud](https://console.groq.com) API key.

```bash
git clone https://github.com/27StephenHG/VisualNovelDesember2.git
cd VisualNovelDesember2/backend
pip install -r requirements.txt
```

Create a file named `.env` inside `backend/`:

```
GROQ_API_KEY=your_key_here
```

Start the server:

```bash
uvicorn main:app --reload
```

Open http://127.0.0.1:8000/docs to try the API in your browser. Save files in `data/` are created automatically.

## API

| Method | Endpoint | What it does |
|---|---|---|
| POST | `/chat` | Sends a player message and returns the character's reply |
| GET | `/state` | Returns the game state and emotional state |
| GET | `/history` | Returns the last 20 messages of a session |
| GET | `/memories` | Returns saved end-of-day summaries |
| POST | `/reset_day` | Saves a summary and moves to the next day |
| POST | `/reset_all` | Resets all save data |

Example request for `/chat`:

```json
{
  "message": "Do you remember me?",
  "session_id": "player_001",
  "day": 1
}
```

## Current limitations

- End-of-day summaries are saved but not yet used in the character's replies.
- Save data is stored in JSON files, which suits a single-player prototype rather than many users at once.

## Credits

AI backend by Stephen Huang ([27StephenHG](https://github.com/27StephenHG)), Laopo Studio, as part of a five-person capstone team. Developed with ChatGPT and Claude as coding assistants.
