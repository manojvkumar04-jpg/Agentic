import os
from flask import Flask, jsonify, render_template, request
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1_000_000

AGENTS = {
    "curriculum": {
        "name": "Curriculum Planning Agent",
        "system": "You are an expert curriculum planner. Create clear, student-friendly lesson plans with learning objectives, topic sequence, teaching methods, activities, and realistic duration."
    },
    "content": {
        "name": "Content Creation Agent",
        "system": "You create accurate, level-appropriate educational material. Use clear headings, examples, practical activities, and concise revision notes. Avoid unsupported claims."
    },
    "assessment": {
        "name": "Assessment Agent",
        "system": "You design relevant educational assessments. Create multiple-choice questions with four options, correct answers, brief explanations, difficulty labels, and short-answer questions."
    },
    "review": {
        "name": "Educational Review Agent",
        "system": "Review relevance, completeness, clarity, factual accuracy, question quality, answer keys, and learner suitability. Return status (APPROVED or REVISION REQUIRED), strengths, issues, improvements, and a concise summary. Do not approve significant factual errors."
    },
}


def generate_with_gemini(agent_key, fields):
    load_dotenv(override=False)
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Gemini is not configured. Add GEMINI_API_KEY to your environment or local .env file.")

    from langchain_google_genai import ChatGoogleGenerativeAI
    from langchain_core.messages import HumanMessage, SystemMessage

    primary_model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip()
    fallback_model = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-3.6-flash").strip()
    prompt = "\n\n".join(
        label.upper() + ":\n" + value.strip()
        for label, value in fields.items()
        if value and value.strip()
    )
    messages = [
        SystemMessage(content=AGENTS[agent_key]["system"]),
        HumanMessage(content=prompt),
    ]

    def invoke(model):
        llm = ChatGoogleGenerativeAI(
            model=model,
            google_api_key=api_key,
            temperature=0.2,
            timeout=120,
            max_retries=0,
        )
        return llm.invoke(messages)

    try:
        answer = invoke(primary_model)
    except Exception as primary_error:
        primary_message = str(primary_error)
        is_unavailable = is_unavailable_error(primary_message)
        if not is_unavailable or not fallback_model or fallback_model == primary_model:
            raise
        try:
            answer = invoke(fallback_model)
        except Exception as fallback_error:
            fallback_message = str(fallback_error)
            if is_quota_error(fallback_message):
                raise RuntimeError(
                    f"{primary_model} was temporarily unavailable, and the fallback model "
                    f"{fallback_model} reached its quota. Wait for the quota reset or check "
                    "the project's AI Studio limits."
                ) from fallback_error
            if is_unavailable_error(fallback_message):
                raise RuntimeError(
                    f"Both {primary_model} and fallback model {fallback_model} are "
                    "temporarily unavailable. This is a Gemini service-capacity issue; "
                    "wait a little and try again."
                ) from fallback_error
            raise RuntimeError(
                f"{primary_model} was temporarily unavailable, and fallback model "
                f"{fallback_model} could not complete the request. Check the model and "
                "project settings in AI Studio, then try again."
            ) from fallback_error
    return answer.content


def is_quota_error(message):
    lowered = message.lower()
    return any(term in lowered for term in ("resource_exhausted", "quota", "429"))


def is_unavailable_error(message):
    lowered = message.lower()
    return any(term in lowered for term in ("503", "unavailable", "service unavailable"))


def is_timeout_error(message):
    lowered = message.lower()
    return any(term in lowered for term in ("504", "deadline_exceeded", "deadline expired", "timed out"))


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/status")
def status():
    load_dotenv(override=False)
    key = (os.getenv("GEMINI_API_KEY") or "").strip()
    configured = bool(key) and key not in {"your_key_here", "paste_your_key_here"}
    return jsonify(configured=configured)


@app.post("/api/generate")
def generate():
    payload = request.get_json(silent=True) or {}
    agent_key = str(payload.get("agent", "review"))
    if agent_key not in AGENTS:
        return jsonify(error="Choose a valid agent."), 400
    fields = payload.get("fields", {})
    if not isinstance(fields, dict):
        return jsonify(error="Invalid request fields."), 400
    if not any(str(value).strip() for value in fields.values()):
        return jsonify(error="Add project details before generating a result."), 400
    try:
        result = generate_with_gemini(agent_key, fields)
        return jsonify(agent=AGENTS[agent_key]["name"], result=result)
    except Exception as error:
        message = str(error)
        if is_quota_error(message):
            return jsonify(
                code="RESOURCE_EXHAUSTED",
                error="Gemini daily quota reached. The provider rejected this request with RESOURCE_EXHAUSTED (429). Check the project's active limits in Google AI Studio or wait for the quota reset. This app does not retry daily quota errors."
            ), 429
        if is_timeout_error(message):
            return jsonify(
                code="DEADLINE_EXCEEDED",
                error="Gemini took too long to respond. Wait briefly and try again. This app does not automatically repeat timed-out requests."
            ), 504
        return jsonify(error="Generation failed: " + message[:500]), 502


@app.errorhandler(413)
def request_too_large(_error):
    return jsonify(error="The submitted content is too large. Please shorten it and try again."), 413


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "8001")), debug=os.getenv("FLASK_DEBUG") == "1")





