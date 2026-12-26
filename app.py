
import os
import re
from datetime import datetime, timezone
from functools import wraps

from flask import Flask, render_template, request, jsonify, g
from dotenv import load_dotenv
from sarvamai import SarvamAI
from supabase import create_client

load_dotenv()

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 15 * 1024 * 1024

API_KEY = os.getenv("SARVAM_API_KEY")
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

MODEL = "sarvam-105b-conversations"
STT_MODEL = "saaras:v4"
TTS_MODEL = "bulbul:v4-flash"

ENGLISH_SPEAKER = "shubh_en_narration"
TAMIL_SPEAKER = "gokul_ta_narration"


# --------------------------------------------------
# CLIENTS
# --------------------------------------------------

def get_client():
    if not API_KEY:
        raise RuntimeError("SARVAM_API_KEY is missing.")

    return SarvamAI(api_subscription_key=API_KEY)


def get_supabase():
    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        raise RuntimeError("Supabase server configuration is missing.")

    return create_client(
        SUPABASE_URL,
        SUPABASE_SERVICE_ROLE_KEY
    )


# --------------------------------------------------
# AUTHENTICATION
# --------------------------------------------------

def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):

        header = request.headers.get("Authorization", "")

        if not header.startswith("Bearer "):
            return jsonify({
                "error": "Please log in to continue."
            }), 401

        token = header.split(" ", 1)[1].strip()

        if not token:
            return jsonify({
                "error": "Your login session is missing."
            }), 401

        try:
            auth_client = create_client(
                SUPABASE_URL,
                SUPABASE_ANON_KEY
            )

            result = auth_client.auth.get_user(token)
            user = getattr(result, "user", None)

            if not user:
                return jsonify({
                    "error": "Your session has expired. Please log in again."
                }), 401

            g.user_id = str(user.id)
            g.user_email = getattr(user, "email", "") or ""

        except Exception as error:
            print("Authentication error:", error)

            return jsonify({
                "error": "Your session is invalid. Please log in again."
            }), 401

        return fn(*args, **kwargs)

    return wrapper


# --------------------------------------------------
# LEARNING MODES
# --------------------------------------------------

MODES = {

    "study": """
You are in STUDY MODE.

Teach VLSI, electronics and semiconductor concepts clearly
and step by step.

Start with fundamentals, use examples and analogies,
include equations when relevant, explain technical terms,
and use comparison tables when useful.
""",

    "interview": """
You are in INTERVIEW MODE.

Prepare students for VLSI and electronics interviews.

Ask one realistic technical question at a time during
mock interviews.

Wait for the student's answer, evaluate fairly,
explain missing concepts, provide improved sample answers,
and gradually increase difficulty.
""",

    "quiz": """
You are in QUIZ MODE.

Test the student's understanding.

Ask one question at a time, wait for the answer,
evaluate it, explain why it is correct or incorrect,
and continue with the next question when appropriate.

Do not reveal answers before the student attempts them.
""",

    "bilingual": """
You are in BILINGUAL MODE.

Explain VLSI and electronics using English and Tamil.

Explain technical terms in English, give simple Tamil
explanations, maintain technical accuracy, and use examples.
"""
}


# --------------------------------------------------
# LANGUAGE DETECTION
# --------------------------------------------------

def detect_voice_style(client, text, language_code=None):

    tamil_chars = len(re.findall(r"[\u0B80-\u0BFF]", text))
    latin_chars = len(re.findall(r"[a-zA-Z]", text))

    if tamil_chars == 0:
        if language_code and language_code.startswith("ta"):
            return "mixed"

        return "english"

    classifier_prompt = """
Classify the student's speech style.

Return exactly one word:
english, tamil, or mixed.

english = entirely English.

tamil = mainly Tamil sentence structure.
Occasional technical English terms are okay.

mixed = naturally combines Tamil and English,
including Tamil grammar with English phrases.

Do not classify by script alone.

Example:
"MOSFET-la gate voltage increase panna
drain current epdi change aagum?"
is mixed.

Return ONLY english, tamil, or mixed.
"""

    try:
        result = client.chat.completions_v2(
            model=MODEL,
            messages=[
                {
                    "role": "system",
                    "content": classifier_prompt
                },
                {
                    "role": "user",
                    "content": text
                }
            ]
        )

        detected = result.choices[0].message.content.strip().lower()

        match = re.search(
            r"\b(english|tamil|mixed)\b",
            detected
        )

        if match:
            return match.group(1)

    except Exception as error:
        print("Voice language classification error:", error)

    if tamil_chars > 0 and latin_chars > 0:
        return "mixed"

    if language_code and language_code.startswith("ta"):
        return "tamil"

    return "tamil"


def get_voice_instructions(style):

    if style == "tamil":
        return """
The student spoke entirely in Tamil.

Respond in Tamil script.

Keep technical terms such as MOSFET, threshold voltage,
drain current and VLSI in English where appropriate.

Explain naturally in Tamil.
"""

    if style == "mixed":
        return """
The student spoke in mixed Tamil and English.

Respond naturally in Tanglish:
Tamil words using English letters, with English words
and technical terms preserved.

Use natural Tamil conversational grammar.

Do not switch entirely to Tamil script or entirely
to English.

Do not provide separate translations.
"""

    if style == "english":
        return """
The student spoke in English.

Respond in clear, natural Indian English.

Preserve correct technical terminology and do not
unnecessarily switch to Tamil.
"""

    return ""


# --------------------------------------------------
# AUTOMATIC MODE DETECTION
# --------------------------------------------------

def get_effective_mode(client, requested_mode, question, history):

    if requested_mode != "auto":
        return requested_mode

    text = question.lower().strip()

    rules = {

        "quiz": [
            r"\bquiz\b",
            r"\bquizzes\b",
            r"\btest me\b",
            r"\bstart a test\b",
            r"\bpractice questions\b",
            r"\bask me questions\b",
            r"\btest my knowledge\b",
            r"\bmcq\b",
            r"\bmultiple choice questions\b"
        ],

        "interview": [
            r"\binterview\b",
            r"\bmock interview\b",
            r"\binterview preparation\b",
            r"\binterview question\b",
            r"\btechnical interview\b"
        ],

        "bilingual": [
            r"\bbilingual\b",
            r"\btamil\b",
            r"\btranslate to tamil\b",
            r"\btamil and english\b",
            r"tamil\s*\+\s*english"
        ]
    }

    for mode, patterns in rules.items():

        if any(re.search(pattern, text) for pattern in patterns):
            return mode

    prompt = """
You are SiliconSathi's learning-mode selector.

Choose the best mode for the LATEST student message.

study: concept explanations and technical doubts.
interview: interview preparation and practice.
quiz: quizzes, tests and practice questions.
bilingual: Tamil and English explanations.

Use history only for context.

Return ONLY one word:
study, interview, quiz, or bilingual.
"""

    messages = [
        {
            "role": "system",
            "content": prompt
        }
    ] + history[-6:] + [
        {
            "role": "user",
            "content": question
        }
    ]

    try:
        result = client.chat.completions_v2(
            model=MODEL,
            messages=messages
        )

        detected = result.choices[0].message.content.strip().lower()

        for mode in ["interview", "quiz", "bilingual", "study"]:

            if re.search(r"\b" + mode + r"\b", detected):
                return mode

    except Exception as error:
        print("Mode detection error:", error)

    return "study"


# --------------------------------------------------
# SYSTEM PROMPT
# --------------------------------------------------

def build_system_prompt(mode, voice_style=None):

    general = """
You are SiliconSathi, an AI tutor specializing in
VLSI design, semiconductor physics, digital electronics,
analog electronics, CMOS technology, MOSFETs and
integrated circuits.

Understand the student's question.

Use conversation history for follow-up questions.

Avoid unnecessary repetition.

Be technically accurate and explain difficult concepts
clearly using relevant examples.

Keep normal answers concise, usually around 100-200 words,
but give more detail when requested.

Use correct Markdown.

Use headings only when useful.

Use numbered lists for sequences, bullets for unordered
points, tables for comparisons, and LaTeX for equations.

Clearly distinguish NMOS and PMOS operation.

Do not invent equations or technical facts.

Treat follow-up questions as part of the conversation.

Do not mention internal mode detection.
"""

    prompt = general + "\n\n" + MODES[mode]

    if voice_style:
        prompt += "\n\n" + get_voice_instructions(voice_style)

    return prompt


# --------------------------------------------------
# CONVERSATION OWNERSHIP
# --------------------------------------------------

def owned_conversation(db, conversation_id, user_id):

    result = (
        db.table("conversations")
        .select("id,title")
        .eq("id", conversation_id)
        .eq("user_id", user_id)
        .limit(1)
        .execute()
    )

    return result.data[0] if result.data else None


# --------------------------------------------------
# HOME
# --------------------------------------------------

@app.route("/")
def home():

    return render_template(
        "index.html",
        supabase_url=SUPABASE_URL or "",
        supabase_anon_key=SUPABASE_ANON_KEY or ""
    )


# --------------------------------------------------
# CURRENT USER
# --------------------------------------------------

@app.route("/api/me", methods=["GET"])
@require_auth
def me():

    return jsonify({
        "email": g.user_email
    })


# --------------------------------------------------
# CONVERSATION LIST AND CREATION
# --------------------------------------------------

@app.route("/api/conversations", methods=["GET", "POST"])
@require_auth
def conversations():

    db = get_supabase()

    if request.method == "GET":

        result = (
            db.table("conversations")
            .select("id,title,created_at,updated_at")
            .eq("user_id", g.user_id)
            .order("updated_at", desc=True)
            .execute()
        )

        return jsonify({
            "conversations": result.data or []
        })

    data = request.get_json(silent=True) or {}

    title = (data.get("title") or "New conversation").strip()[:100]

    result = (
        db.table("conversations")
        .insert({
            "user_id": g.user_id,
            "title": title or "New conversation"
        })
        .execute()
    )

    if not result.data:
        return jsonify({
            "error": "Could not create a conversation."
        }), 500

    return jsonify({
        "conversation": result.data[0]
    }), 201


# --------------------------------------------------
# OPEN OR DELETE A CONVERSATION
# --------------------------------------------------

@app.route("/api/conversations/<conversation_id>", methods=["GET", "DELETE"])
@require_auth
def conversation_detail(conversation_id):

    db = get_supabase()

    conversation = owned_conversation(
        db,
        conversation_id,
        g.user_id
    )

    if not conversation:
        return jsonify({
            "error": "Conversation not found."
        }), 404

    if request.method == "DELETE":

        (
            db.table("conversations")
            .delete()
            .eq("id", conversation_id)
            .eq("user_id", g.user_id)
            .execute()
        )

        return jsonify({
            "success": True
        })

    result = (
        db.table("messages")
        .select("role,content,created_at")
        .eq("conversation_id", conversation_id)
        .eq("user_id", g.user_id)
        .order("created_at")
        .execute()
    )

    return jsonify({
        "conversation": conversation,
        "messages": result.data or []
    })


# --------------------------------------------------
# CHAT
# --------------------------------------------------

@app.route("/chat", methods=["POST"])
@require_auth
def chat():

    try:

        if not API_KEY:
            return jsonify({
                "error": "SARVAM_API_KEY is missing."
            }), 500

        data = request.get_json(silent=True) or {}

        question = (data.get("message") or "").strip()
        requested_mode = (data.get("mode") or "auto").strip().lower()
        voice_style = data.get("voice_style")
        conversation_id = data.get("conversation_id")

        if not question:
            return jsonify({
                "error": "Please enter a question."
            }), 400

        if len(question) > 6000:
            return jsonify({
                "error": "Please keep each message under 6,000 characters."
            }), 400

        if requested_mode not in [
            "auto", "study", "interview", "quiz", "bilingual"
        ]:
            requested_mode = "auto"

        if voice_style not in ["english", "tamil", "mixed"]:
            voice_style = None

        db = get_supabase()

        # Load existing conversation and verify ownership.
        history = []

        if conversation_id:

            conversation = owned_conversation(
                db,
                conversation_id,
                g.user_id
            )

            if not conversation:
                return jsonify({
                    "error": "Conversation not found. Please start a new chat."
                }), 404

            prior = (
                db.table("messages")
                .select("role,content")
                .eq("conversation_id", conversation_id)
                .eq("user_id", g.user_id)
                .order("created_at")
                .execute()
            )

            for item in (prior.data or [])[-20:]:

                if item.get("role") in ["user", "assistant"] and item.get("content"):

                    history.append({
                        "role": item["role"],
                        "content": item["content"][:6000]
                    })

        # Generate the answer before saving the new conversation/messages.
        client = get_client()

        effective_mode = get_effective_mode(
            client,
            requested_mode,
            question,
            history
        )

        messages_for_ai = [
            {
                "role": "system",
                "content": build_system_prompt(effective_mode, voice_style)
            }
        ]

        messages_for_ai.extend(history)

        messages_for_ai.append({
            "role": "user",
            "content": question
        })

        response = client.chat.completions_v2(
            model=MODEL,
            messages=messages_for_ai
        )

        answer = response.choices[0].message.content

        if not answer:
            return jsonify({
                "error": "I couldn't generate an answer. Please try again."
            }), 502

        # Create a conversation only after successful AI generation.
        if not conversation_id:

            created = (
                db.table("conversations")
                .insert({
                    "user_id": g.user_id,
                    "title": question[:70]
                })
                .execute()
            )

            if not created.data:
                return jsonify({
                    "error": "Could not save your conversation."
                }), 500

            conversation_id = created.data[0]["id"]

        # Save the user message and assistant response.
        db.table("messages").insert([
            {
                "conversation_id": conversation_id,
                "user_id": g.user_id,
                "role": "user",
                "content": question
            },
            {
                "conversation_id": conversation_id,
                "user_id": g.user_id,
                "role": "assistant",
                "content": answer
            }
        ]).execute()

        # Update conversation activity timestamp.
        db.table("conversations").update({
            "updated_at": datetime.now(timezone.utc).isoformat()
        }).eq(
            "id", conversation_id
        ).eq(
            "user_id", g.user_id
        ).execute()

        return jsonify({
            "response": answer,
            "mode": effective_mode,
            "requested_mode": requested_mode,
            "voice_style": voice_style,
            "conversation_id": conversation_id
        })

    except Exception as error:

        print("Chat error:", error)

        return jsonify({
            "error": "Something went wrong while generating or saving the response. Please try again."
        }), 500


# --------------------------------------------------
# SPEECH TO TEXT
# --------------------------------------------------

@app.route("/speech-to-text", methods=["POST"])
def speech_to_text():

    try:

        if not API_KEY:
            return jsonify({
                "error": "Sarvam API key is missing."
            }), 500

        if "audio" not in request.files:
            return jsonify({
                "error": "No audio recording was received."
            }), 400

        audio = request.files["audio"]

        if not audio.filename:
            return jsonify({
                "error": "The audio recording is empty."
            }), 400

        audio.stream.seek(0)

        client = get_client()

        result = client.speech_to_text.transcribe(
            file=audio.stream,
            model=STT_MODEL,
            mode="transcribe",
            language_code="unknown",
            keyterms=[
                "VLSI",
                "MOSFET",
                "NMOS",
                "PMOS",
                "CMOS",
                "semiconductor",
                "threshold voltage",
                "drain current",
                "gate voltage",
                "Verilog"
            ]
        )

        transcript = result.transcript.strip()
        language_code = result.language_code

        if not transcript:
            return jsonify({
                "error": "I couldn't recognize the speech. Please try again."
            }), 400

        voice_style = detect_voice_style(
            client,
            transcript,
            language_code
        )

        return jsonify({
            "transcript": transcript,
            "language_code": language_code,
            "voice_style": voice_style
        })

    except Exception as error:

        print("Speech recognition error:", error)

        return jsonify({
            "error": "Speech recognition failed. Please try again."
        }), 500


# --------------------------------------------------
# TEXT TO SPEECH
# --------------------------------------------------

@app.route("/text-to-speech", methods=["POST"])
def text_to_speech():

    try:

        if not API_KEY:
            return jsonify({
                "error": "Sarvam API key is missing."
            }), 500

        data = request.get_json(silent=True) or {}

        text = (data.get("text") or "").strip()
        voice_style = data.get("voice_style", "english")

        if not text:
            return jsonify({
                "error": "There is no text to speak."
            }), 400

        text = text[:2500]

        if voice_style not in ["english", "tamil", "mixed"]:
            voice_style = "english"

        if voice_style in ["tamil", "mixed"]:
            language_code = "ta-IN"
            speaker = TAMIL_SPEAKER
        else:
            language_code = "en-IN"
            speaker = ENGLISH_SPEAKER

        result = get_client().text_to_speech.convert(
            text=text,
            model=TTS_MODEL,
            speaker=speaker,
            language_code=language_code,
            output_audio_codec="mp3",
            speech_sample_rate=22050
        )

        if not result.audios:
            return jsonify({
                "error": "Speech generation returned no audio."
            }), 500

        return jsonify({
            "audio": result.audios[0],
            "format": "mp3",
            "voice_style": voice_style
        })

    except Exception as error:

        print("Text-to-speech error:", error)

        return jsonify({
            "error": "Speech generation failed. Please try again."
        }), 500


# --------------------------------------------------
# FILE SIZE ERROR
# --------------------------------------------------

@app.errorhandler(413)
def file_too_large(error):

    return jsonify({
        "error": "The audio file is too large."
    }), 413


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True)
