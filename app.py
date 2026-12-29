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

# All 11 supported languages
SUPPORTED_LANGUAGES = {
    "english": {
        "name": "English",
        "code": "en-IN"
    },
    "tamil": {
        "name": "Tamil",
        "code": "ta-IN"
    },
    "hindi": {
        "name": "Hindi",
        "code": "hi-IN"
    },
    "telugu": {
        "name": "Telugu",
        "code": "te-IN"
    },
    "kannada": {
        "name": "Kannada",
        "code": "kn-IN"
    },
    "malayalam": {
        "name": "Malayalam",
        "code": "ml-IN"
    },
    "bengali": {
        "name": "Bengali",
        "code": "bn-IN"
    },
    "gujarati": {
        "name": "Gujarati",
        "code": "gu-IN"
    },
    "marathi": {
        "name": "Marathi",
        "code": "mr-IN"
    },
    "punjabi": {
        "name": "Punjabi",
        "code": "pa-IN"
    },
    "odia": {
        "name": "Odia",
        "code": "od-IN"
    }
}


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

Explain concepts clearly and provide useful comparisons
or translations when the student explicitly requests them.

The automatic response-language instruction has priority.
"""
}


# --------------------------------------------------
# AUTOMATIC LANGUAGE DETECTION
# --------------------------------------------------

def fallback_language(text, language_code=None):

    """
    Used only if the AI language classifier fails.
    """

    code = (language_code or "").lower()

    code_map = {
        "en": "english",
        "ta": "tamil",
        "hi": "hindi",
        "te": "telugu",
        "kn": "kannada",
        "ml": "malayalam",
        "bn": "bengali",
        "gu": "gujarati",
        "mr": "marathi",
        "pa": "punjabi",
        "od": "odia"
    }

    for prefix, language in code_map.items():

        if code.startswith(prefix):
            return language

    script_ranges = {

        "tamil": r"[\u0B80-\u0BFF]",
        "hindi": r"[\u0900-\u097F]",
        "telugu": r"[\u0C00-\u0C7F]",
        "kannada": r"[\u0C80-\u0CFF]",
        "malayalam": r"[\u0D00-\u0D7F]",
        "bengali": r"[\u0980-\u09FF]",
        "gujarati": r"[\u0A80-\u0AFF]",
        "punjabi": r"[\u0A00-\u0A7F]",
        "odia": r"[\u0B00-\u0B7F]"
    }

    counts = {}

    for language, pattern in script_ranges.items():

        counts[language] = len(
            re.findall(pattern, text)
        )

    if counts and max(counts.values()) > 0:

        return max(
            counts,
            key=counts.get
        )

    return "english"


def detect_response_language(client, text, language_code=None):

    """
    Detects the language of the student's message.

    Pure supported language:
        Respond in that language.

    Mixed Indian language + English:
        Respond in English.

    English:
        Respond in English.

    Technical English words inside a native-language
    sentence do not automatically make it mixed.
    """

    classifier_prompt = """
You are SiliconSathi's multilingual language detector.

Identify the MAIN LANGUAGE AND SPEECH STYLE of the
student's latest message.

SUPPORTED OUTPUT LABELS:

english
tamil
hindi
telugu
kannada
malayalam
bengali
gujarati
marathi
punjabi
odia
mixed

CLASSIFICATION RULES:

1. If the message is entirely English, return english.

2. If the message is primarily Tamil, return tamil.

3. If the message is primarily Hindi, return hindi.

4. If the message is primarily Telugu, return telugu.

5. If the message is primarily Kannada, return kannada.

6. If the message is primarily Malayalam, return malayalam.

7. If the message is primarily Bengali, return bengali.

8. If the message is primarily Gujarati, return gujarati.

9. If the message is primarily Marathi, return marathi.

10. If the message is primarily Punjabi, return punjabi.

11. If the message is primarily Odia, return odia.

12. If the student naturally mixes English sentences or
phrases with an Indian language, return mixed.

13. Mixed-language examples include:
Tanglish, Hinglish, English + Telugu,
English + Kannada, English + Malayalam,
and other combinations of supported languages.

14. Do NOT classify a sentence as mixed merely because
it contains technical English words such as:
MOSFET, CMOS, VLSI, transistor, voltage,
threshold voltage or drain current.

15. Native-language grammar with technical English
terms should remain classified as that native language.

16. Romanized Indian-language words must be recognized.
Do not classify by script alone.

17. When a message genuinely combines languages,
return mixed.

EXAMPLES:

"MOSFET எப்படி வேலை செய்கிறது?"
=> tamil

"Explain how a MOSFET works."
=> english

"MOSFET-la gate voltage increase panna drain current
epdi change aagum?"
=> mixed

"MOSFET कैसे काम करता है?"
=> hindi

"मुझे CMOS समझाइए"
=> hindi

"CMOS అంటే ఏమిటి?"
=> telugu

"CMOS ಎಂದರೇನು?"
=> kannada

"CMOS എന്താണ്?"
=> malayalam

"আপনি কেমন আছেন?"
=> bengali

"તમે કેમ છો?"
=> gujarati

"तुम्ही कसे आहात?"
=> marathi

"ਤੁਸੀਂ ਕਿਵੇਂ ਹੋ?"
=> punjabi

"ଆପଣ କେମିତି ଅଛନ୍ତି?"
=> odia

"நாளைக்கு interview இருக்கு, help me prepare"
=> mixed

Return ONLY one label from:
english, tamil, hindi, telugu, kannada, malayalam,
bengali, gujarati, marathi, punjabi, odia, mixed

Do not explain your choice.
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

        detected = (
            result.choices[0].message.content
            .strip()
            .lower()
        )

        match = re.search(
            r"\b(english|tamil|hindi|telugu|kannada|malayalam|bengali|gujarati|marathi|punjabi|odia|mixed)\b",
            detected
        )

        if match:

            language = match.group(1)

            # Mixed-language input receives English answers.
            if language == "mixed":
                return "english"

            return language

    except Exception as error:

        print("Language classification error:", error)

    return fallback_language(
        text,
        language_code
    )


# --------------------------------------------------
# LANGUAGE RESPONSE INSTRUCTIONS
# --------------------------------------------------

def get_language_instructions(language):

    instructions = {

        "english": """
Respond entirely in clear, natural Indian English.

Use English for explanations and preserve correct
VLSI and semiconductor terminology.
""",

        "tamil": """
Respond entirely in natural Tamil.

Use Tamil script for the explanation.

Keep established technical terms such as MOSFET,
CMOS, VLSI, threshold voltage, drain current,
gate voltage and transistor in English.

Explain the meaning of technical terms naturally
in Tamil when helpful.

Do not translate technical names unnecessarily.
""",

        "hindi": """
Respond entirely in natural Hindi.

Use Devanagari script for the explanation.

Keep established technical terms such as MOSFET,
CMOS, VLSI, threshold voltage, drain current,
gate voltage and transistor in English where appropriate.

Explain technical concepts clearly in Hindi.
""",

        "telugu": """
Respond entirely in natural Telugu.

Use Telugu script for the explanation.

Keep established technical terms such as MOSFET,
CMOS, VLSI, threshold voltage, drain current,
gate voltage and transistor in English where appropriate.

Explain technical concepts clearly in Telugu.
""",

        "kannada": """
Respond entirely in natural Kannada.

Use Kannada script for the explanation.

Keep established technical terms such as MOSFET,
CMOS, VLSI, threshold voltage, drain current,
gate voltage and transistor in English where appropriate.

Explain technical concepts clearly in Kannada.
""",

        "malayalam": """
Respond entirely in natural Malayalam.

Use Malayalam script for the explanation.

Keep established technical terms such as MOSFET,
CMOS, VLSI, threshold voltage, drain current,
gate voltage and transistor in English where appropriate.

Explain technical concepts clearly in Malayalam.
""",

        "bengali": """
Respond entirely in natural Bengali.

Use Bengali script for the explanation.

Keep established technical terms such as MOSFET,
CMOS, VLSI, threshold voltage, drain current,
gate voltage and transistor in English where appropriate.

Explain technical concepts clearly in Bengali.
""",

        "gujarati": """
Respond entirely in natural Gujarati.

Use Gujarati script for the explanation.

Keep established technical terms such as MOSFET,
CMOS, VLSI, threshold voltage, drain current,
gate voltage and transistor in English where appropriate.

Explain technical concepts clearly in Gujarati.
""",

        "marathi": """
Respond entirely in natural Marathi.

Use Devanagari script for the explanation.

Keep established technical terms such as MOSFET,
CMOS, VLSI, threshold voltage, drain current,
gate voltage and transistor in English where appropriate.

Explain technical concepts clearly in Marathi.
""",

        "punjabi": """
Respond entirely in natural Punjabi.

Use Gurmukhi script for the explanation.

Keep established technical terms such as MOSFET,
CMOS, VLSI, threshold voltage, drain current,
gate voltage and transistor in English where appropriate.

Explain technical concepts clearly in Punjabi.
""",

        "odia": """
Respond entirely in natural Odia.

Use Odia script for the explanation.

Keep established technical terms such as MOSFET,
CMOS, VLSI, threshold voltage, drain current,
gate voltage and transistor in English where appropriate.

Explain technical concepts clearly in Odia.
"""
    }

    return instructions.get(
        language,
        instructions["english"]
    )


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
            r"\btranslate to tamil\b",
            r"\btamil and english\b",
            r"tamil\s*\+\s*english"
        ]
    }

    for mode, patterns in rules.items():

        if any(
            re.search(pattern, text)
            for pattern in patterns
        ):
            return mode

    prompt = """
You are SiliconSathi's learning-mode selector.

Choose the best mode for the LATEST student message.

study: concept explanations and technical doubts.
interview: interview preparation and practice.
quiz: quizzes, tests and practice questions.
bilingual: explicit requests for bilingual explanations.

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

        detected = (
            result.choices[0].message.content
            .strip()
            .lower()
        )

        for mode in [
            "interview",
            "quiz",
            "bilingual",
            "study"
        ]:

            if re.search(
                r"\b" + mode + r"\b",
                detected
            ):
                return mode

    except Exception as error:

        print("Mode detection error:", error)

    return "study"


# --------------------------------------------------
# SYSTEM PROMPT
# --------------------------------------------------

def build_system_prompt(mode, response_language="english"):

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

Do not mention internal language or mode detection.

IMPORTANT LANGUAGE RULE:

Follow the response-language instruction at the end
of this system prompt.

The student's input language determines the response
language automatically.

Do not switch languages unnecessarily.

Technical terms may remain in English.
"""

    prompt = general + "\n\n" + MODES[mode]

    prompt += "\n\n" + get_language_instructions(
        response_language
    )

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

    title = (
        data.get("title") or "New conversation"
    ).strip()[:100]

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

@app.route(
    "/api/conversations/<conversation_id>",
    methods=["GET", "DELETE"]
)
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

        question = (
            data.get("message") or ""
        ).strip()

        requested_mode = (
            data.get("mode") or "auto"
        ).strip().lower()

        # Voice input may already have been classified.
        response_language = (
            data.get("response_language")
            or data.get("voice_style")
        )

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
            "auto",
            "study",
            "interview",
            "quiz",
            "bilingual"
        ]:
            requested_mode = "auto"

        if response_language not in SUPPORTED_LANGUAGES:
            response_language = None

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

                if (
                    item.get("role") in ["user", "assistant"]
                    and item.get("content")
                ):

                    history.append({
                        "role": item["role"],
                        "content": item["content"][:6000]
                    })

        client = get_client()

        # Detect language for typed messages.
        # Voice messages can reuse their STT classification.
        if not response_language:

            response_language = detect_response_language(
                client,
                question
            )

        effective_mode = get_effective_mode(
            client,
            requested_mode,
            question,
            history
        )

        messages_for_ai = [
            {
                "role": "system",
                "content": build_system_prompt(
                    effective_mode,
                    response_language
                )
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
            "response_language": response_language,
            "voice_style": response_language,
            "conversation_id": conversation_id
        })

    except Exception as error:

        print("Chat error:", error)

        return jsonify({
            "error": "Something went wrong while generating or saving the response. Please try again."
        }), 500




# --------------------------------------------------
# VISUAL LAB AI EXPERIMENT EXPLANATIONS
# --------------------------------------------------

@app.route("/api/visual-lab/explain", methods=["POST"])
@require_auth
def visual_lab_explain():

    data = request.get_json(silent=True) or {}
    experiment = str(data.get("experiment") or "").strip()[:120]
    observation = str(data.get("observation") or "").strip()[:1800]
    language = str(data.get("language") or "english").lower()

    if not experiment or not observation:
        return jsonify({"error": "Please provide an experiment and its observation."}), 400

    if language not in SUPPORTED_LANGUAGES:
        language = "english"

    try:
        client = get_client()
        prompt = (
            "You are SiliconSathi's VLSI lab tutor. Explain the student's "
            "educational circuit experiment accurately and clearly. "
            "Distinguish idealised teaching models from real device behaviour. "
            "Do not claim the simulation is SPICE-accurate. "
            "Use concise step-by-step reasoning and preserve standard technical terms. "
            + get_language_instructions(language)
        )
        result = client.chat.completions_v2(
            model=MODEL,
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": (
                    "Experiment: " + experiment + "\\nObserved state: " + observation
                )}
            ]
        )
        answer = result.choices[0].message.content.strip()
        return jsonify({"explanation": answer, "language": language})

    except Exception as error:
        print("Visual Lab explanation error:", error)
        return jsonify({"error": "Could not generate an experiment explanation right now."}), 500

# --------------------------------------------------
# SPEECH TO TEXT
# --------------------------------------------------

@app.route("/speech-to-text", methods=["POST"])
@require_auth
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

        response_language = detect_response_language(
            client,
            transcript,
            language_code
        )

        return jsonify({
            "transcript": transcript,
            "language_code": language_code,
            "response_language": response_language,
            "voice_style": response_language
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
@require_auth
def text_to_speech():

    try:

        if not API_KEY:

            return jsonify({
                "error": "Sarvam API key is missing."
            }), 500

        data = request.get_json(silent=True) or {}

        text = (
            data.get("text") or ""
        ).strip()

        response_language = (
            data.get("response_language")
            or data.get("voice_style")
            or "english"
        )

        if not text:

            return jsonify({
                "error": "There is no text to speak."
            }), 400

        text = text[:2500]

        if response_language not in SUPPORTED_LANGUAGES:
            response_language = "english"

        language_code = SUPPORTED_LANGUAGES[
            response_language
        ]["code"]

        # Keep the existing Tamil voice.
        # Other languages use the existing English persona.
        # Actual voice support must be verified by testing.
        if response_language == "tamil":
            speaker = TAMIL_SPEAKER
        else:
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
            "response_language": response_language,
            "voice_style": response_language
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
