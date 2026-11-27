# AG-10 Educational Content Studio

A local web interface for the four agents in agentic.ipynb: curriculum planning, educational content creation, assessment design, and content review. The responsive interface includes clear handling for Gemini quota errors.

## Open in Visual Studio Code

Open this folder: C:\Users\MANOJ KUMAR\OneDrive\Desktop\Agentic

## Run locally

1. Install Python.
2. Install dependencies with: python -m pip install -r requirements.txt
3. Copy .env.example to .env and add your Google AI Studio API key.
4. Start the app with: python app.py
5. Open http://127.0.0.1:8001 in your browser.

The API key stays on the Python server. Generated prompts and learner content are sent to Gemini when you submit a request. Daily quota errors are returned without automatic retries. Never commit your .env file.
