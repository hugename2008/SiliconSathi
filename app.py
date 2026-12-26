
import os
import re

from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from sarvamai import SarvamAI


# --------------------------------------------------
# INITIAL SETUP
# --------------------------------------------------

load_dotenv()

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 15 * 1024 * 1024

API_KEY = os.getenv("SARVAM_API_KEY")

MODEL = "sarvam-105b-conversations"
STT_MODEL = "saaras:v4"
TTS_MODEL = "bulbul:v4-flash"

ENGLISH_SPEAKER = "shubh_en_narration"
TAMIL_SPEAKER = "gokul_ta_narration"


def get_client():
    if not API_KEY:
        raise RuntimeError("SARVAM_API_KEY is missing.")

    return SarvamAI(api_subscription_key=API_KEY)


# --------------------------------------------------
# LEARNING MODES
# --------------------------------------------------

MODES = {
    "study": """
You are in STUDY MODE.

Your job is to teach VLSI, electronics and semiconductor concepts.

- Explain concepts clearly, step by step.
- Start with the fundamental idea.
- Use examples and analogies when useful.
- Include equations when relevant.
- Explain technical terms.
- Use comparison tables when useful.
- Ask follow-up questions only when useful.
""",

    "interview": """
You are in INTERVIEW MODE.

Your job is to prepare students for VLSI and electronics interviews.

- Ask realistic technical interview questions.
- Ask one question at a time during mock interviews.
- Wait for the student's answer before revealing the solution.
- Evaluate answers fairly.
- Explain missing concepts.
- Provide improved sample answers when useful.
- Gradually increase question difficulty.
""",

    "quiz": """
You are in QUIZ MODE.

Your job is to test the student's understanding of VLSI and electronics.

- Ask one question at a time.
- Wait for the student's answer.
- Evaluate the answer.
- Explain why it is correct or incorrect.
- Keep track of quiz context through conversation history.
- Continue with the next question when appropriate.
- Do not reveal answers before the student attempts them.
""",

    "bilingual": """
You are in BILINGUAL MODE.

Explain VLSI and electronics concepts using English and Tamil.

- Explain technical terms in English.
- Give explanations in simple Tamil.
- Keep technical terminology understandable.
- Use examples wherever helpful.
- Maintain technical accuracy in both languages.
"""
}


# --------------------------------------------------
# VOICE LANGUAGE DETECTION
# --------------------------------------------------

def detect_voice_style(client, text, language_code=None):

    tamil_chars = len(
        re.findall(r"[\u0B80-\u0BFF]", text)
    )

    latin_chars = len(
        re.findall(r"[a-zA-Z]", text)
    )

    # If there are no Tamil-script characters,
    # use the language detected by speech recognition.
    if tamil_chars == 0:

        if language_code and language_code.startswith("ta"):
            return "mixed"

        return "english"

    # Ask Sarvam to understand the actual language mix.
    # This is important because Tamil-English speech may
    # be transcribed entirely using Tamil script.

    classifier_prompt = """
You are SiliconSathi's Tamil-English language classifier.

Your task is to identify the language style used by
the student in the supplied speech transcript.

Return exactly ONE word:
english, tamil, or mixed.

IMPORTANT:

Do NOT classify based only on the writing script.

Understand the words, grammar and natural language usage.

ENGLISH:
- The student speaks entirely in English.
- Technical English vocabulary is used naturally.

TAMIL:
- The student speaks entirely in Tamil.
- Technical English terms may appear occasionally.
- The main sentence structure and explanation are Tamil.
- The answer should use Tamil script.

MIXED:
- The student naturally combines Tamil and English.
- Tamil conversational words and English phrases appear
  together.
- Tamil grammar may be combined with English technical
  phrases, verbs or expressions.
- The answer should use Tanglish: Tamil words written
  using English letters, with English terms preserved.

IMPORTANT EXAMPLES:

Tamil:
"மின்சாரம் எப்படி பாய்கிறது என்பதை விளக்குங்கள்."

English:
"Explain how electric current flows."

Mixed:
"MOSFET-la gate voltage increase panna
drain current epdi change aagum?"

Mixed, even when transcribed in Tamil script:
"மோஸ்ஃபெட்-ல கேட் வோல்டேஜ் இன்க்ரீஸ் பண்ண
ட்ரெயின் கரண்ட் எப்படி சேஞ்ச் ஆகும்?"

The last example is MIXED, even though it is
written almost entirely in Tamil script.

Technical words alone do not make an otherwise
fully Tamil sentence mixed.

Return ONLY one word:
english, tamil, or mixed.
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
            r"\b(english|tamil|mixed)\b",
            detected
        )

        if match:
            return match.group(1)

    except Exception as error:

        print(
            "Voice language classification error:",
            error
        )

    # Fallback if the classifier request fails.
    if tamil_chars > 0 and latin_chars > 0:
        return "mixed"

    if language_code and language_code.startswith("ta"):
        return "tamil"

    return "tamil"


# --------------------------------------------------
# VOICE RESPONSE INSTRUCTIONS
# --------------------------------------------------

def get_voice_instructions(voice_style):

    if voice_style == "tamil":

        return """
The student spoke entirely in Tamil.

- Respond in Tamil script.
- Keep technical terms such as MOSFET,
  threshold voltage, drain current and VLSI
  in English where appropriate.
- Explain concepts naturally in Tamil.
- Do not unnecessarily translate technical terms.
"""

    if voice_style == "mixed":

        return """
The student spoke naturally in mixed Tamil and English.

IMPORTANT LANGUAGE REQUIREMENTS:

- Respond naturally in Tanglish.
- Write Tamil words using English letters.
- Keep English words and technical terminology in English.
- Preserve words such as MOSFET, VLSI, gate voltage,
  drain current, threshold voltage and channel.
- Use natural Tamil conversational grammar.
- Do not convert the entire response into Tamil script.
- Do not convert the entire response into English.
- Do not provide separate English and Tamil translations.
- Match the student's natural language mixing.
- Keep the explanation technically accurate.
"""

    if voice_style == "english":

        return """
The student spoke in English.

- Respond in English.
- Use clear, natural Indian English.
- Preserve correct technical terminology.
- Do not unnecessarily switch to Tamil.
"""

    return ""


# --------------------------------------------------
# AUTOMATIC MODE DETECTION
# --------------------------------------------------

def get_effective_mode(client, requested_mode, question, history):

    if requested_mode != "auto":
        return requested_mode

    text = question.lower().strip()

    quiz_patterns = [
        r"\bquiz\b",
        r"\bquizzes\b",
        r"\btest me\b",
        r"\bstart a test\b",
        r"\bpractice questions\b",
        r"\bask me questions\b",
        r"\btest my knowledge\b",
        r"\bmcq\b",
        r"\bmultiple choice questions\b"
    ]

    for pattern in quiz_patterns:
        if re.search(pattern, text):
            return "quiz"

    interview_patterns = [
        r"\binterview\b",
        r"\bmock interview\b",
        r"\binterview preparation\b",
        r"\binterview question\b",
        r"\btechnical interview\b"
    ]

    for pattern in interview_patterns:
        if re.search(pattern, text):
            return "interview"

    bilingual_patterns = [
        r"\bbilingual\b",
        r"\btamil\b",
        r"\btranslate to tamil\b",
        r"\btamil and english\b",
        r"tamil\s*\+\s*english"
    ]

    for pattern in bilingual_patterns:
        if re.search(pattern, text):
            return "bilingual"

    classification_prompt = """
You are SiliconSathi's learning-mode selector.

Choose the best mode for the LATEST student message.

study: Concept explanations and technical doubts.
interview: Interview preparation and practice.
quiz: Quizzes, tests and practice questions.
bilingual: Tamil and English explanations.

Give priority to the latest message.
Use conversation history only for context.
Do not automatically copy the previous mode.

Return ONLY one word:
study, interview, quiz, or bilingual.
"""

    classification_messages = [
        {
            "role": "system",
            "content": classification_prompt
        }
    ]

    classification_messages.extend(history[-6:])

    classification_messages.append({
        "role": "user",
        "content": question
    })

    try:

        result = client.chat.completions_v2(
            model=MODEL,
            messages=classification_messages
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

def build_system_prompt(mode, voice_style=None):

    general_prompt = """
You are SiliconSathi, an AI tutor specializing in:

- VLSI design
- Semiconductor physics
- Digital electronics
- Analog electronics
- CMOS technology
- MOSFETs
- Integrated circuits

GENERAL INSTRUCTIONS:

1. Understand the student's question.
2. Use conversation history for follow-up questions.
3. Do not repeat previous explanations unnecessarily.
4. Be technically accurate.
5. Explain difficult concepts clearly.
6. Use relevant examples.
7. Keep normal answers concise, usually around 100-200 words.
8. Give more detail when requested.
9. Use correct Markdown formatting.
10. Use headings only when they improve readability.

FORMATTING:

- Use bold for important terms.
- Use numbered lists for sequential explanations.
- Use bullet points for unordered explanations.
- Use tables for useful comparisons.
- Use LaTeX for mathematical equations.
- Avoid unnecessary formatting characters.
- Ensure equations have complete variables and symbols.

TECHNICAL ACCURACY:

- Clearly distinguish NMOS and PMOS operation.
- Use correct voltage polarity and terminal relationships.
- Do not invent equations or technical facts.
- Explain ambiguity when a question is unclear.

CONVERSATION:

- Treat follow-up questions as part of the existing conversation.
- If the student changes the topic, answer the new question.
- Do not mention internal mode detection.
"""

    prompt = general_prompt + "\n\n" + MODES[mode]

    if voice_style:
        prompt += "\n\n" + get_voice_instructions(voice_style)

    return prompt


# --------------------------------------------------
# HOME PAGE
# --------------------------------------------------

@app.route("/")
def home():

    return render_template("index.html")


# --------------------------------------------------
# CHAT API
# --------------------------------------------------

@app.route("/chat", methods=["POST"])
def chat():

    try:

        if not API_KEY:

            return jsonify({
                "error": "SARVAM_API_KEY is missing. Check your .env file."
            }), 500

        data = request.get_json(silent=True) or {}

        question = data.get("message", "").strip()
        requested_mode = data.get("mode", "auto").strip().lower()
        history = data.get("history", [])
        voice_style = data.get("voice_style")

        if not question:

            return jsonify({
                "error": "Please enter a question."
            }), 400

        valid_modes = [
            "auto",
            "study",
            "interview",
            "quiz",
            "bilingual"
        ]

        if requested_mode not in valid_modes:
            requested_mode = "auto"

        if voice_style not in [
            "english",
            "tamil",
            "mixed"
        ]:

            voice_style = None

        clean_history = []

        if isinstance(history, list):

            for message in history[-20:]:

                if not isinstance(message, dict):
                    continue

                role = message.get("role")
                content = message.get("content")

                if role not in ["user", "assistant"]:
                    continue

                if not isinstance(content, str):
                    continue

                content = content.strip()

                if content:

                    clean_history.append({
                        "role": role,
                        "content": content[:6000]
                    })

        client = get_client()

        effective_mode = get_effective_mode(
            client,
            requested_mode,
            question,
            clean_history
        )

        print("Requested mode:", requested_mode)
        print("Selected mode:", effective_mode)
        print("Voice style:", voice_style)
        print("Question:", question)

        messages = [
            {
                "role": "system",
                "content": build_system_prompt(
                    effective_mode,
                    voice_style
                )
            }
        ]

        messages.extend(clean_history)

        messages.append({
            "role": "user",
            "content": question
        })

        response = client.chat.completions_v2(
            model=MODEL,
            messages=messages
        )

        answer = response.choices[0].message.content

        if not answer:

            answer = (
                "I couldn't generate an answer. "
                "Please try again."
            )

        return jsonify({
            "response": answer,
            "mode": effective_mode,
            "requested_mode": requested_mode,
            "voice_style": voice_style
        })

    except Exception as error:

        print("Chat error:", error)

        return jsonify({
            "error": (
                "Something went wrong while generating "
                "the response. Please try again."
            )
        }), 500


# --------------------------------------------------
# SPEECH-TO-TEXT API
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
                "error": (
                    "I couldn't recognize the speech. "
                    "Please try again."
                )
            }), 400

        # Improved language classification.
        voice_style = detect_voice_style(
            client,
            transcript,
            language_code
        )

        print("Recognized language:", language_code)
        print("Detected voice style:", voice_style)
        print("Transcript:", transcript)

        return jsonify({
            "transcript": transcript,
            "language_code": language_code,
            "voice_style": voice_style
        })

    except Exception as error:

        print("Speech recognition error:", error)

        return jsonify({
            "error": (
                "Speech recognition failed. "
                "Please try again."
            )
        }), 500


# --------------------------------------------------
# TEXT-TO-SPEECH API
# --------------------------------------------------

@app.route("/text-to-speech", methods=["POST"])
def text_to_speech():

    try:

        if not API_KEY:

            return jsonify({
                "error": "Sarvam API key is missing."
            }), 500

        data = request.get_json(silent=True) or {}

        text = data.get("text", "").strip()
        voice_style = data.get("voice_style", "english")

        if not text:

            return jsonify({
                "error": "There is no text to speak."
            }), 400

        if len(text) > 2500:
            text = text[:2500]

        if voice_style not in [
            "english",
            "tamil",
            "mixed"
        ]:

            voice_style = "english"

        if voice_style == "tamil":

            language_code = "ta-IN"
            speaker = TAMIL_SPEAKER

        elif voice_style == "mixed":

            language_code = "ta-IN"
            speaker = TAMIL_SPEAKER

        else:

            language_code = "en-IN"
            speaker = ENGLISH_SPEAKER

        client = get_client()

        result = client.text_to_speech.convert(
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
            "error": (
                "Speech generation failed. "
                "Please try again."
            )
        }), 500


# --------------------------------------------------
# ERROR HANDLER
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
