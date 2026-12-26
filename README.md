# SiliconSathi – Your AI-Powered VLSI Learning Companion

<p align="center">
  <strong>Making VLSI and Electronics Learning Accessible, Interactive and Multilingual.</strong>
</p>

<p align="center">
  <a href="https://siliconsathi.onrender.com/">Live Application</a> |
  <a href="https://github.com/hugename2008/SiliconSathi">GitHub Repository</a>
</p>

## About SiliconSathi

**SiliconSathi** is an AI-powered, multilingual learning assistant designed to help students understand VLSI, semiconductor technology and electronics concepts through interactive, personalised explanations.

Powered by Sarvam AI, SiliconSathi provides an engaging learning experience through text and voice conversations in English, Tamil and naturally mixed Tamil-English.

The goal is to make complex semiconductor concepts easier to understand and make technical education more accessible to students.

## Key Features

- **AI-Powered Learning:** Understand VLSI, electronics, semiconductor physics, MOSFETs, CMOS and digital design.
- **Automatic Learning Mode:** Automatically adapts the response style to the user's question.
- **Multiple Learning Modes:** Study, Interview and Quiz modes.
- **Multilingual Conversations:** Supports English, Tamil and code-mixed Tamil-English.
- **Voice Interaction:** Speak questions and receive spoken responses.
- **Speech Recognition:** Converts voice questions into text using Sarvam AI.
- **Text-to-Speech:** Converts AI responses into speech.
- **Interactive Explanations:** Supports formatted explanations, tables, equations and code examples.
- **Conversation History:** Maintains conversational context while learning.

## Technology Stack

| Component | Technology |
|---|---|
| AI Model | Sarvam AI – sarvam-105b-conversations |
| Backend | Python, Flask |
| Frontend | HTML, CSS, JavaScript |
| Speech-to-Text | Sarvam Saaras |
| Text-to-Speech | Sarvam Bulbul |
| Mathematical Rendering | MathJax |
| Markdown Rendering | Marked.js |
| Deployment | Render |
| Version Control | Git and GitHub |

## System Architecture

```text
             USER
              |
              v
     SILICONSATHI WEB INTERFACE
          HTML / CSS / JS
              |
              v
        FLASK BACKEND
              |
       +------+------+
       |      |      |
       v      v      v
      AI     STT     TTS
    CHAT   SAARAS  BULBUL
       |      |      |
       +------|------+
              |
              v
          SARVAM AI
              |
              v
       RESPONSE TO USER
       TEXT + VOICE
```

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/hugename2008/SiliconSathi.git
cd SiliconSathi
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it:

**Linux / macOS:**
```bash
source venv/bin/activate
```

**Windows:**
```bash
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure the API key

Create a `.env` file in the project root:

```env
SARVAM_API_KEY=your_sarvam_api_key
```

Replace the placeholder with your own Sarvam API key.

**Important:** Never upload your `.env` file or expose your API key publicly.

### 5. Run the application

```bash
python app.py
```

Open your browser:

```text
http://127.0.0.1:5000
```

## Live Application

Try SiliconSathi here:

**https://siliconsathi.onrender.com/**

## Project Structure

```text
SiliconSathi/
│
├── app.py
├── requirements.txt
├── .gitignore
├── README.md
│
├── templates/
│   └── index.html
│
└── static/
    ├── style.css
    └── script.js
```

## Vision

SiliconSathi aims to bridge the gap between complex semiconductor concepts and student understanding by combining AI-powered explanations, multilingual interaction and voice-based learning.

It demonstrates how modern language models and speech technologies can make specialised technical education more accessible and interactive.

## Built For

**Sarvam Year-End Hackathon**

## Developer

**Sanjeevan K P**

GitHub: https://github.com/hugename2008

---

*SiliconSathi – Learn. Explore. Understand Silicon.*
