# Pitch Analyst AI

An AI-powered startup pitch analysis tool built for startup competition organizers and early-stage founders.

## What it does
- Upload a pitch deck (PDF or TXT) and get structured feedback instantly
- Scores pitches across 6 dimensions: problem clarity, solution differentiation, market size, team fit, traction, and overall
- Automatically searches the web for competitors and validates market claims
- Remembers previous pitches analyzed in the same session

## Tech Stack
- **Backend:** Python, FastAPI, Google Gemini 2.5 Flash
- **Frontend:** Vanilla HTML/CSS/JS
- **Tools:** googlesearch-python, pypdf

## Local Setup

1. Clone the repo
```
   git clone https://github.com/yourusername/pitch-analyst.git
   cd pitch-analyst
```

2. Install dependencies
```
   pip install -r requirements.txt
```

3. Set your Gemini API key
```
   setx GEMINI_API_KEY "your_key_here"
```

4. Run the backend
```
   python -m uvicorn backend:app --reload
```

5. Open `frontend.html` in your browser

## Project Structure
```
pitch-analyst/
    backend.py          # FastAPI server + Gemini agent logic
    frontend.html       # Chat UI
    requirements.txt    # Python dependencies
    README.md           # This file
```

## Built by
Kabir Bhatia 
