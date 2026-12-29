# SiliconSathi

<p align="center">
  <strong>Learn VLSI. Explore Silicon. Speak Your Language.</strong>
</p>

<p align="center">
  An AI-powered, multilingual learning companion for VLSI, semiconductor technology and digital electronics.
</p>

<p align="center">
  <a href="https://siliconsathi.onrender.com/"><strong>Open the live app</strong></a> ·
  <a href="https://github.com/hugename2008/SiliconSathi">Source code</a> ·
  <a href="docs/DEMO_GUIDE.md">Demo guide</a>
</p>

---

## What is SiliconSathi?

SiliconSathi helps learners explore VLSI and semiconductor concepts through a conversational AI tutor and a collection of interactive visual labs. It combines Sarvam AI language and speech services with a Flask application, Supabase authentication and saved conversations.

The experience is designed around three activities:

1. **Ask** — learn through text or voice in a supported language.
2. **Explore** — interact with simplified visual models of digital logic, transistors, processors and semiconductor design.
3. **Practise** — use learning modes, guided experiments and short knowledge challenges.

## Explore the platform

| Area | What you can do |
|---|---|
| AI Tutor | Ask questions about VLSI, MOSFETs, CMOS, semiconductor concepts and digital electronics. |
| Study Mode | Get structured concept explanations. |
| Interview Mode | Practise technical interview questions. |
| Quiz Mode | Check your understanding with questions. |
| Automatic Mode | Let the tutor select a suitable learning mode. |
| Voice learning | Submit spoken questions with Sarvam Saaras and listen to responses with Sarvam Bulbul. |
| Conversation history | Sign in to save and revisit conversations. |
| Visual Lab | Explore logic gates, simplified transistor behaviour, CMOS concepts, circuit interactions and experiment explanations. |
| 3D Processor Studio | Rotate and inspect a conceptual processor model, explore its components, follow data flow and instruction stages, and try a small CPU simulator. |
| Semiconductor Design Universe | Explore an educational fabrication journey, NMOS/PMOS concepts, logic gates, a VLSI design flow, verification examples and learning challenges. |

### Direct links

- [SiliconSathi AI Tutor](https://siliconsathi.onrender.com/)
- [Visual Lab](https://siliconsathi.onrender.com/static/visual-lab.html)
- [3D Processor Studio](https://siliconsathi.onrender.com/static/processor-3d.html)
- [Semiconductor Design Universe](https://siliconsathi.onrender.com/static/design-universe.html)

> The visual labs are educational demonstrations. They use simplified conceptual models; they are not semiconductor fabrication instructions, transistor-level simulators, production EDA tools or engineering sign-off systems.

## Language and voice support

The tutor is configured for 11 languages:

- English
- Tamil
- Hindi
- Telugu
- Kannada
- Malayalam
- Bengali
- Gujarati
- Marathi
- Punjabi
- Odia

Speech recognition uses **Sarvam Saaras**. Speech generation uses **Sarvam Bulbul**. Voice selection and quality can vary by language; verify the actual experience in the deployed environment.

## Technology

| Layer | Technology |
|---|---|
| Backend | Python, Flask, Gunicorn |
| AI responses | Sarvam AI |
| Speech recognition | Sarvam Saaras |
| Speech generation | Sarvam Bulbul |
| Authentication | Supabase Auth |
| Data storage | Supabase PostgreSQL |
| Frontend | HTML, CSS, JavaScript |
| Rich text | Marked.js, DOMPurify |
| Equations | MathJax |
| 3D processor rendering | Three.js |
| Hosting | Render |
| Source control | Git and GitHub |

## Architecture

```text
Learner
  |
  v
Browser: HTML + CSS + JavaScript
  |                         |
  |                         +--> Supabase Auth
  |
  v
Flask application
  |             |                 |
  v             v                 v
Sarvam AI    Sarvam Saaras    Sarvam Bulbul
  |          speech-to-text   text-to-speech
  |
  v
Supabase database
  |
  v
Saved conversations and messages

Separate static learning experiences:
  Visual Lab
  3D Processor Studio (Three.js)
  Semiconductor Design Universe
```

The browser uses the Supabase public/anonymous key for sign-in. Authenticated API requests carry the user's access token; the Flask backend validates the user and uses its server-side database configuration for protected data operations. Keep privileged credentials on the server.

## Run locally

### Prerequisites

- Python 3.10 or newer (use the version supported by your installed dependencies).
- Git.
- A Sarvam AI API key.
- A Supabase project with the authentication and database resources expected by the application.

### 1. Clone the repository

```bash
git clone https://github.com/hugename2008/SiliconSathi.git
cd SiliconSathi
```

### 2. Create and activate a virtual environment

**Linux / macOS**
```bash
python -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell**
```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

Copy `.env.example` to `.env` and fill in your own project credentials:

```env
SARVAM_API_KEY=your_sarvam_api_key
SUPABASE_URL=https://your-project-ref.supabase.co
SUPABASE_ANON_KEY=your_supabase_publishable_or_anon_key
SUPABASE_SERVICE_ROLE_KEY=your_server_only_service_role_key
```

Use the exact key types and database configuration required by your Supabase project. Never commit real credentials.

### 5. Start the application

```bash
python app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000).

For a production WSGI server, the repository includes Gunicorn. A typical start command is:

```bash
gunicorn app:app
```

## Deployment notes

The public demo is hosted at [siliconsathi.onrender.com](https://siliconsathi.onrender.com/). Deployment configuration and secret values are managed in the hosting environment, not in this repository.

When configuring a deployment, provide the required environment variables securely and use a production WSGI server. Do not place private API keys or the Supabase service-role key in frontend files, screenshots or public logs.

## Project structure

```text
SiliconSathi/
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── docs/
│   └── DEMO_GUIDE.md
├── templates/
│   └── index.html
└── static/
    ├── favicon.svg
    ├── style.css
    ├── script.js
    ├── visual-lab.html
    ├── processor-3d.html
    └── design-universe.html
```

## Security and privacy basics

- Keep `.env` out of version control.
- Keep the Sarvam API key and Supabase service-role key on the backend only.
- Use Supabase Row Level Security policies so users can access only their own records.
- Validate authentication on protected API routes.
- Do not paste real credentials into bug reports, demo recordings or screenshots.

## Final demo checklist

- [ ] Open the live app and sign in with a test account.
- [ ] Ask one technical question in English.
- [ ] Try a question in another supported language.
- [ ] Test voice input and voice output where the browser and service support them.
- [ ] Switch between learning modes.
- [ ] Create a conversation and reopen it from history.
- [ ] Open each of the three visual experiences.
- [ ] Try at least one interaction in each visual experience.
- [ ] Check the experience at desktop and mobile widths.
- [ ] Confirm the live deployment reflects the latest GitHub commit.

For a timed walkthrough, see [docs/DEMO_GUIDE.md](docs/DEMO_GUIDE.md).

## Built for

**Sarvam Year-End Hackathon**

## Developer

**Sanjeevan K P** · [GitHub: @hugename2008](https://github.com/hugename2008)

---

<p align="center">
  <strong>SiliconSathi — Learn. Explore. Understand Silicon.</strong>
</p>
