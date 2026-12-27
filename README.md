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

**SiliconSathi** is an AI-powered learning companion designed to make VLSI, semiconductor technology and electronics education more accessible and interactive.

Powered by Sarvam AI, it helps students understand technical concepts through conversational AI, multilingual communication and voice interaction.

Students can ask questions using text or voice. SiliconSathi supports English and 10 Indian languages: Tamil, Hindi, Telugu, Kannada, Malayalam, Bengali, Gujarati, Marathi, Punjabi and Odia. It is designed to respond in the language used by the learner, including handling mixed-language input.

The application also provides individual user accounts and conversation history, allowing students to revisit previous learning conversations.

## Key Features

### AI-Powered Technical Learning
- Explanations of VLSI, semiconductor physics, MOSFETs, CMOS and digital electronics.
- Step-by-step explanations of technical concepts.
- Examples, equations and technical comparisons.

### Learning Modes
- **Study Mode:** Learn concepts through explanations.
- **Interview Mode:** Practise technical interview questions.
- **Quiz Mode:** Test knowledge through questions.
- **Automatic Mode:** Selects a suitable learning mode based on the question.

### 11-Language Support
SiliconSathi supports:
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

It is designed to understand mixed-language questions and provide responses in the language used by the learner.

### Voice Interaction
- Speech-to-text using Sarvam Saaras.
- Text-to-speech using Sarvam Bulbul.
- Ask questions by voice and listen to spoken responses.

### Accounts and Conversation History
- User registration and login.
- Supabase authentication.
- Conversation storage.
- Access previous conversations after signing in again.

### Interactive Learning Experience
- Markdown-formatted responses.
- Mathematical equations using MathJax.
- Tables, structured explanations and code examples.
- Responsive web interface.

## Technology Stack

| Component | Technology |
|---|---|
| AI Language Model | Sarvam AI |
| Backend | Python, Flask |
| Frontend | HTML, CSS, JavaScript |
| Speech Recognition | Sarvam Saaras |
| Voice Generation | Sarvam Bulbul |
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
        SUPABASE AUTH        FLASK BACKEND
        User Login           Python / Flask
                                 |
                    +------------+------------+
                    |            |            |
                    v            v            v
               SARVAM AI    SARVAM SAARAS  SARVAM BULBUL
               Responses    Speech-to-text Text-to-speech
                    |            |            |
                    +------------+------------+
                                 |
                                 v
                            AI RESPONSE
                                 |
                                 v
                         SUPABASE DATABASE
                          Conversations
                            Messages
                                 |
                                 v
                        CONVERSATION HISTORY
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
venv\\Scripts\\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root and add the variables required by your deployment:

```env
SARVAM_API_KEY=your_sarvam_api_key
SUPABASE_URL=your_supabase_project_url
SUPABASE_ANON_KEY=your_supabase_publishable_key
SUPABASE_SERVICE_ROLE_KEY=your_supabase_secret_key
```

Replace the placeholders with your own credentials. Check the application code for the exact variables used by your configuration.

**Security notice**
- Never upload `.env` to GitHub.
- Never expose your Sarvam API key.
- Never expose your Supabase service-role key in frontend JavaScript.
- Keep privileged keys on the backend only.

### 5. Configure Supabase

Create a Supabase project and configure the authentication and database resources used by the application, including the conversations and messages tables and appropriate Row Level Security (RLS) policies.

Ensure users can access only their own data.

### 6. Run SiliconSathi

```bash
python app.py
```

Open `http://127.0.0.1:5000` in your browser.

## Live Application

Try SiliconSathi: **https://siliconsathi.onrender.com/**

## Project Structure

```text
SiliconSathi/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
├── .env.example
├── templates/
│   └── index.html
└── static/
    ├── style.css
    └── script.js
```

## Security

SiliconSathi uses Supabase authentication and database access controls to protect user conversations. API credentials should be stored in environment variables and must not be committed to the repository.

## Future Improvements

- Interactive circuit diagrams.
- Visual semiconductor concept explanations.
- Personalised learning paths.
- Further improvements to multilingual voice conversations.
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
