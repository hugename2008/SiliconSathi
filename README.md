# SiliconSathi – Your AI-Powered VLSI Learning Companion

<p align="center">
  <strong>Learn VLSI. Speak Your Language.</strong>
</p>

<p align="center">
  An AI-powered multilingual learning assistant for VLSI, semiconductor technology and electronics.
</p>

<p align="center">
  <a href="https://siliconsathi.onrender.com/">Live Application</a> |
  <a href="https://github.com/hugename2008/SiliconSathi">GitHub Repository</a>
</p>

---

## About SiliconSathi

**SiliconSathi** is an AI-powered multilingual learning companion designed to make VLSI, semiconductor technology and electronics education more accessible and interactive.

Powered by Sarvam AI, it helps students understand complex technical concepts through conversational AI, voice interaction and multilingual communication.

Students can interact with SiliconSathi using text or voice and learn in English, Tamil or naturally mixed Tamil-English.

The application also provides individual user accounts and permanent conversation history, allowing students to access their previous learning conversations across devices.

## Key Features

### AI-Powered Technical Learning
- Understand VLSI, semiconductor physics, MOSFETs, CMOS and digital electronics.
- Get step-by-step explanations of complex concepts.
- Receive examples, equations and technical comparisons.

### Intelligent Learning Modes
- **Study Mode:** Understand concepts through detailed explanations.
- **Interview Mode:** Practise technical interview questions.
- **Quiz Mode:** Test knowledge through interactive questions.
- **Automatic Mode:** Automatically selects a suitable learning mode based on the question.

### Multilingual Communication
- English conversations.
- Tamil conversations.
- Mixed Tamil-English (Tanglish) communication.
- Language-aware responses.

### Voice Interaction
- Speech-to-text using Sarvam AI.
- Text-to-speech responses.
- Voice-based technical learning.

### Permanent Chat History
- Individual user registration and login.
- Supabase authentication.
- Persistent conversation storage.
- Access previous conversations after refreshing or logging in again.

### Interactive Learning Experience
- Markdown-formatted responses.
- Mathematical equations using MathJax.
- Tables, structured explanations and code examples.
- Responsive web interface.

## Technology Stack

| Component | Technology |
|---|---|
| AI Language Model | Sarvam AI – sarvam-105b-conversations |
| Backend | Python, Flask |
| Frontend | HTML, CSS, JavaScript |
| Speech Recognition | Sarvam Saaras v4 |
| Voice Generation | Sarvam Bulbul v4 Flash |
| Authentication | Supabase Auth |
| Database | Supabase PostgreSQL |
| Markdown Rendering | Marked.js |
| Mathematical Rendering | MathJax |
| Deployment | Render |
| Version Control | Git and GitHub |

## System Architecture

```text
                 STUDENT
                    |
                    v
          SILICONSATHI WEB APP
             HTML / CSS / JS
                    |
          +---------+---------+
          |                   |
          v                   v
     SUPABASE AUTH       FLASK BACKEND
     User Login          Python / Flask
          |                   |
          |          +--------+--------+
          |          |        |        |
          |          v        v        v
          |        SARVAM   SARVAM   SARVAM
          |        CHAT     STT      TTS
          |          |        |        |
          |          +--------+--------+
          |                   |
          |                   v
          |             AI RESPONSE
          |                   |
          v                   v
       SUPABASE DATABASE
       Conversations
       Messages
          |
          v
    PERMANENT CHAT HISTORY
```

## Getting Started

### Prerequisites

- Python installed.
- Git installed.
- A Sarvam AI API key.
- A Supabase project.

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

**Linux / macOS**

```bash
source venv/bin/activate
```

**Windows**

```bash
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root.

Add the following variables:

```env
SARVAM_API_KEY=your_sarvam_api_key

SUPABASE_URL=your_supabase_project_url

SUPABASE_ANON_KEY=your_supabase_publishable_key

SUPABASE_SERVICE_ROLE_KEY=your_supabase_secret_key
```

Replace the placeholders with your own credentials.

**Security notice:**
- Never upload `.env` to GitHub.
- Never expose your Sarvam API key.
- Never expose your Supabase service-role key in frontend JavaScript.
- Use the Supabase publishable key in the frontend and keep the service-role key on the backend only.

### 5. Configure Supabase

Create a Supabase project and configure:

- Email authentication.
- A `conversations` table.
- A `messages` table.
- Appropriate Row Level Security (RLS) policies.

The database must restrict users to their own conversations and messages.

Configure the required environment variables before starting the application.

### 6. Run SiliconSathi

```bash
python app.py
```

Open the application:

```text
http://127.0.0.1:5000
```

## Live Application

Experience SiliconSathi:

**https://siliconsathi.onrender.com/**

The application is deployed using Render and connected to the GitHub repository.

## Project Structure

```text
SiliconSathi/
│
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
├── .env.example
│
├── templates/
│   └── index.html
│
└── static/
    ├── style.css
    └── script.js
```

## Security

SiliconSathi uses Supabase authentication to identify users and protect their conversations.

Database access is restricted using user ownership checks and Row Level Security policies.

API credentials are stored in environment variables rather than hardcoded into application source files.

## Future Improvements

- More Indian language support.
- Improved multilingual voice conversations.
- Interactive circuit diagrams.
- Visual semiconductor concept explanations.
- Personalised learning paths.
- Additional engineering subjects.

## Built For

**Sarvam Year-End Hackathon**

## Developer

**Sanjeevan K P**

GitHub: [hugename2008](https://github.com/hugename2008)

---

<p align="center">
  <strong>SiliconSathi – Learn. Explore. Understand Silicon.</strong>
</p>