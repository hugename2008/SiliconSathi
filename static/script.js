const $ = id => document.getElementById(id);

const authScreen = $("auth-screen");
const appShell = $("app-shell");

const authForm = $("auth-form");
const authTitle = $("auth-title");
const authDescription = $("auth-description");
const authSubmit = $("auth-submit");
const authMessage = $("auth-message");
const authSwitch = $("auth-switch");

const nameField = $("name-field");
const authSwitchText = $("auth-switch-text");

const chatForm = $("chat-form");
const userInput = $("user-input");
const messages = $("messages");

const sendButton = $("send-button");
const micButton = $("mic-button");
const voiceStatus = $("voice-status");

const learningMode = $("learning-mode");
const newChatButton = $("new-chat");
const historyList = $("history-list");

let supabaseClient = null;
let authMode = "login";
let session = null;

let currentConversationId = null;
let conversationHistory = [];

let mediaRecorder = null;
let recordedChunks = [];
let isRecording = false;
let currentAudio = null;

marked.setOptions({
    breaks: true,
    gfm: true
});


// --------------------------------------------------
// AUTHENTICATION SCREEN
// --------------------------------------------------

function setAuthMode(signup) {

    authMode = signup ? "signup" : "login";

    authTitle.textContent = signup
        ? "Create your account"
        : "Welcome back";

    authDescription.textContent = signup
        ? "Create an account to save your learning journey and access it from any device."
        : "Log in to continue learning and access your saved conversations from any device.";

    authSubmit.textContent = signup
        ? "Create account"
        : "Log in";

    nameField.hidden = !signup;

    $("auth-name").required = signup;

    $("auth-password").autocomplete = signup
        ? "new-password"
        : "current-password";

    authSwitchText.textContent = signup
        ? "Already have an account?"
        : "New to SiliconSathi?";

    authSwitch.textContent = signup
        ? "Log in"
        : "Create account";

    authMessage.textContent = "";
    authMessage.classList.remove("error");
}


function showAuthMessage(message, error = false) {

    authMessage.textContent = message;
    authMessage.classList.toggle("error", error);
}


function showWorkspace() {

    authScreen.hidden = true;
    appShell.hidden = false;

    $("account-email").textContent =
        session?.user?.email || "Signed in";
}


function showLogin() {

    appShell.hidden = true;
    authScreen.hidden = false;

    setAuthMode(false);
}


// --------------------------------------------------
// AUTHENTICATED API REQUESTS
// --------------------------------------------------

function authHeaders() {

    const token = session?.access_token;

    if (!token) {
        throw new Error("Please log in again.");
    }

    return {
        "Authorization": `Bearer ${token}`
    };
}


async function apiFetch(url, options = {}) {

    const headers = {
        ...(options.headers || {}),
        ...authHeaders()
    };

    const response = await fetch(url, {
        ...options,
        headers
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {

        if (response.status === 401) {
            await logout(false);
        }

        throw new Error(data.error || "Request failed.");
    }

    return data;
}


// --------------------------------------------------
// LOGIN AND SIGNUP
// --------------------------------------------------

authSwitch.addEventListener("click", () => {
    setAuthMode(authMode !== "signup");
});


authForm.addEventListener("submit", async event => {

    event.preventDefault();

    if (!supabaseClient) {

        showAuthMessage(
            "Supabase is not configured. Check the server environment variables.",
            true
        );

        return;
    }

    authSubmit.disabled = true;

    showAuthMessage(
        authMode === "signup"
            ? "Creating your account..."
            : "Logging in..."
    );

    const email = $("auth-email").value.trim();
    const password = $("auth-password").value;

    try {

        if (authMode === "signup") {

            const { data, error } =
                await supabaseClient.auth.signUp({

                    email,
                    password,

                    options: {
                        data: {
                            full_name: $("auth-name").value.trim()
                        }
                    }

                });

            if (error) throw error;

            if (data.session) {

                session = data.session;
                await enterWorkspace();

            } else {

                setAuthMode(false);

                showAuthMessage(
                    "Account created. Check your email for a confirmation link, then log in."
                );

            }

        } else {

            const { data, error } =
                await supabaseClient.auth.signInWithPassword({

                    email,
                    password

                });

            if (error) throw error;

            session = data.session;
            await enterWorkspace();
        }

    } catch (error) {

        showAuthMessage(
            error.message || "Authentication failed.",
            true
        );

    } finally {

        authSubmit.disabled = false;
    }

});


// --------------------------------------------------
// ENTER WORKSPACE
// --------------------------------------------------

async function enterWorkspace() {

    showWorkspace();

    try {

        await loadHistory();
        startFreshChat();

    } catch (error) {

        voiceStatus.textContent =
            "Could not load your saved conversations: " + error.message;

    }
}


// --------------------------------------------------
// LOGOUT
// --------------------------------------------------

async function logout(callSupabase = true) {

    if (callSupabase && supabaseClient) {

        try {
            await supabaseClient.auth.signOut();
        } catch (error) {
            console.error(error);
        }

    }

    session = null;
    currentConversationId = null;
    conversationHistory = [];

    if (currentAudio) {
        currentAudio.pause();
        currentAudio = null;
    }

    showLogin();
}


$("logout-button").addEventListener("click", () => logout());


// --------------------------------------------------
// MARKDOWN AND LATEX RENDERING
// --------------------------------------------------

function escapeHTML(value) {

    return String(value)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}


function renderMarkdown(text) {

    let source = String(text || "");
    const mathBlocks = [];

    function protectMath(expression) {

        const placeholder =
            `SILICONSATHIMATHPLACEHOLDER${mathBlocks.length}END`;

        mathBlocks.push(expression);

        return placeholder;
    }

    source = source.replace(
        /\\\[([\s\S]*?)\\\]/g,
        (match, equation) => protectMath(
            `\\[${equation}\\]`
        )
    );

    source = source.replace(
        /\$\$([\s\S]*?)\$\$/g,
        (match, equation) => protectMath(
            `\\[${equation}\\]`
        )
    );

    source = source.replace(
        /\\\(([\s\S]*?)\\\)/g,
        (match, equation) => protectMath(
            `\\(${equation}\\)`
        )
    );

    source = source.replace(
        /(^|[^$])\$([^$\n]+)\$(?!\$)/g,
        (match, before, equation) =>
            before + protectMath(`\\(${equation}\\)`)
    );

    let html = marked.parse(source);

    mathBlocks.forEach((equation, index) => {

        const placeholder =
            `SILICONSATHIMATHPLACEHOLDER${index}END`;

        html = html.replace(
            placeholder,
            escapeHTML(equation)
        );

    });

    return DOMPurify.sanitize(html);
}


async function typesetMath(element) {

    if (
        window.MathJax &&
        window.MathJax.typesetPromise
    ) {

        try {
            await window.MathJax.typesetPromise([element]);
        } catch (error) {
            console.error("MathJax rendering error:", error);
        }
    }
}


function scrollToBottom() {
    messages.scrollTop = messages.scrollHeight;
}


function removeWelcomeScreen() {

    const welcome = $("welcome-screen");

    if (welcome) {
        welcome.remove();
    }
}


// --------------------------------------------------
// DISPLAY MESSAGES
// --------------------------------------------------

function addMessage(text, sender, responseLanguage = "english") {

    removeWelcomeScreen();

    const message = document.createElement("div");

    message.className = sender === "user"
        ? "message user-message"
        : "message ai-message";

    const content = document.createElement("div");

    content.className = "message-content";

    if (sender === "user") {
        content.textContent = text;
    } else {
        content.innerHTML = renderMarkdown(text);
    }

    message.appendChild(content);

    if (sender === "assistant") {

        const actions = document.createElement("div");
        actions.className = "message-actions";

        const speakButton = document.createElement("button");

        speakButton.className = "speak-button";
        speakButton.textContent = "♫ Listen";
        speakButton.type = "button";

        speakButton.addEventListener("click", () => {

            speakText(
                text,
                speakButton,
                responseLanguage
            );

        });

        actions.appendChild(speakButton);
        message.appendChild(actions);
    }

    messages.appendChild(message);

    if (sender === "assistant") {
        typesetMath(message);
    }

    scrollToBottom();
}


// --------------------------------------------------
// TYPING INDICATOR
// --------------------------------------------------

function showTyping() {

    const typing = document.createElement("div");

    typing.className = "typing-indicator";
    typing.id = "typing-indicator";
    typing.textContent = "SiliconSathi is thinking...";

    messages.appendChild(typing);

    scrollToBottom();
}


function removeTyping() {

    const typing = $("typing-indicator");

    if (typing) {
        typing.remove();
    }
}


// --------------------------------------------------
// SEND MESSAGE
// --------------------------------------------------

async function sendMessage(message, responseLanguage = null) {

    message = message.trim();

    if (!message || sendButton.disabled) {
        return;
    }

    if (!session) {
        showLogin();
        return;
    }

    addMessage(message, "user");

    userInput.value = "";
    userInput.style.height = "auto";

    sendButton.disabled = true;

    showTyping();

    try {

        const data = await apiFetch("/chat", {

            method: "POST",

            headers: {
                "Content-Type": "application/json",
                ...authHeaders()
            },

            body: JSON.stringify({

                message,

                mode: learningMode.value,

                conversation_id: currentConversationId,

                // Typed messages are classified by the backend.
                // Voice messages pass their detected language.
                response_language: responseLanguage

            })

        });

        removeTyping();

        const answer =
            data.response ||
            data.answer ||
            data.message;

        if (!answer) {
            throw new Error("The server returned an empty response.");
        }

        currentConversationId = data.conversation_id;

        conversationHistory.push(
            {
                role: "user",
                content: message
            },
            {
                role: "assistant",
                content: answer
            }
        );

        const answerLanguage =
            data.response_language ||
            data.voice_style ||
            "english";

        addMessage(
            answer,
            "assistant",
            answerLanguage
        );

        voiceStatus.textContent =
            "Learning mode: " + data.mode +
            " · Response language: " +
            answerLanguage.charAt(0).toUpperCase() +
            answerLanguage.slice(1);

        await loadHistory();

    } catch (error) {

        removeTyping();

        addMessage(
            "Sorry, something went wrong: " + error.message,
            "assistant"
        );

        console.error("Chat error:", error);

    } finally {

        sendButton.disabled = false;
        userInput.focus();
    }
}


// --------------------------------------------------
// CHAT INPUT
// --------------------------------------------------

chatForm.addEventListener("submit", event => {

    event.preventDefault();

    sendMessage(userInput.value);

});


userInput.addEventListener("keydown", event => {

    if (event.key === "Enter" && !event.shiftKey) {

        event.preventDefault();
        chatForm.requestSubmit();
    }

});


userInput.addEventListener("input", () => {

    userInput.style.height = "auto";

    userInput.style.height =
        Math.min(userInput.scrollHeight, 140) + "px";

});


// --------------------------------------------------
// NEW CONVERSATION
// --------------------------------------------------

function startFreshChat() {

    currentConversationId = null;
    conversationHistory = [];

    messages.innerHTML = `

        <div class="welcome-screen" id="welcome-screen">

            <div class="welcome-icon">✦</div>

            <div class="chip-stage" aria-hidden="true">
                <div class="chip-orbit chip-orbit-one"></div>
                <div class="chip-orbit chip-orbit-two"></div>
                <div class="chip-core">
                    <div class="chip-top">
                        <span class="chip-mark">Si</span>
                        <span class="chip-label">SILICON</span>
                    </div>
                    <div class="chip-pins chip-pins-top"></div>
                    <div class="chip-pins chip-pins-bottom"></div>
                    <div class="chip-pins chip-pins-left"></div>
                    <div class="chip-pins chip-pins-right"></div>
                    <div class="chip-glow"></div>
                </div>
                <span class="chip-node chip-node-one"></span>
                <span class="chip-node chip-node-two"></span>
                <span class="chip-node chip-node-three"></span>
            </div>

            <p class="welcome-eyebrow">
                WELCOME TO SILICONSATHI
            </p>

            <h2>
                Let's make complex concepts <span>click.</span>
            </h2>

            <p class="welcome-description">
                I'm here to help you understand VLSI,
                electronics and semiconductor technology.
                <br>
                Ask me anything to get started.
            </p>

            <div class="prompt-grid">

                <button class="prompt-card"
                    data-prompt="Explain the working principle of a MOSFET with a simple example.">

                    <span class="prompt-icon cyan-bg">⌁</span>

                    <span class="prompt-text">
                        <strong>Understand MOSFETs</strong>
                        <small>Start with the fundamentals</small>
                    </span>

                    <span class="prompt-arrow">↗</span>

                </button>

                <button class="prompt-card"
                    data-prompt="Compare NMOS and PMOS transistors in a table.">

                    <span class="prompt-icon purple-bg">◇</span>

                    <span class="prompt-text">
                        <strong>Compare NMOS &amp; PMOS</strong>
                        <small>Explore their differences</small>
                    </span>

                    <span class="prompt-arrow">↗</span>

                </button>

                <button class="prompt-card"
                    data-prompt="Teach me CMOS logic with simple circuit examples.">

                    <span class="prompt-icon green-bg">⌘</span>

                    <span class="prompt-text">
                        <strong>Learn CMOS logic</strong>
                        <small>Explore digital circuits</small>
                    </span>

                    <span class="prompt-arrow">↗</span>

                </button>

                <button class="prompt-card"
                    data-prompt="Ask me beginner-level VLSI interview questions one by one.">

                    <span class="prompt-icon yellow-bg">◎</span>

                    <span class="prompt-text">
                        <strong>Practice interviews</strong>
                        <small>Test your understanding</small>
                    </span>

                    <span class="prompt-arrow">↗</span>

                </button>

            </div>

        </div>

    `;

    voiceStatus.textContent = "";
    userInput.value = "";

    attachPromptEvents();
}


newChatButton.addEventListener("click", startFreshChat);


// --------------------------------------------------
// QUICK PROMPTS
// --------------------------------------------------

function attachPromptEvents() {

    document.querySelectorAll("[data-prompt]").forEach(button => {

        if (button.dataset.bound === "1") {
            return;
        }

        button.dataset.bound = "1";

        button.addEventListener("click", () => {

            const prompt = button.dataset.prompt;

            userInput.value = prompt;

            sendMessage(prompt);

        });

    });

}


// --------------------------------------------------
// LOAD SAVED CONVERSATIONS
// --------------------------------------------------

async function loadHistory() {

    const data = await apiFetch("/api/conversations");

    const items = data.conversations || [];

    $("history-count").textContent =
        items.length ? String(items.length) : "";

    historyList.innerHTML = "";

    if (!items.length) {

        historyList.innerHTML = `
            <p class="history-empty">
                No saved conversations yet.
            </p>
        `;

        return;
    }

    items.forEach(item => {

        const row = document.createElement("div");

        row.className =
            "history-item" +
            (item.id === currentConversationId ? " active" : "");

        const open = document.createElement("button");

        open.className = "history-open";
        open.type = "button";
        open.textContent = item.title || "New conversation";
        open.title = open.textContent;

        open.addEventListener("click", () => {
            openConversation(item.id);
        });

        const del = document.createElement("button");

        del.className = "history-delete";
        del.type = "button";
        del.textContent = "×";
        del.title = "Delete conversation";

        del.addEventListener("click", async () => {

            if (!confirm("Delete this conversation permanently?")) {
                return;
            }

            try {

                await apiFetch(
                    `/api/conversations/${encodeURIComponent(item.id)}`,
                    {
                        method: "DELETE"
                    }
                );

                if (currentConversationId === item.id) {
                    startFreshChat();
                }

                await loadHistory();

            } catch (error) {

                voiceStatus.textContent = error.message;

            }

        });

        row.append(open, del);

        historyList.appendChild(row);

    });

}


// --------------------------------------------------
// OPEN SAVED CONVERSATION
// --------------------------------------------------

async function openConversation(id) {

    try {

        const data = await apiFetch(
            `/api/conversations/${encodeURIComponent(id)}`
        );

        currentConversationId = id;
        conversationHistory = [];

        messages.innerHTML = "";

        (data.messages || []).forEach(item => {

            if (!["user", "assistant"].includes(item.role)) {
                return;
            }

            conversationHistory.push({
                role: item.role,
                content: item.content
            });

            addMessage(
                item.content,
                item.role
            );

        });

        if (!conversationHistory.length) {
            startFreshChat();
        }

        await loadHistory();

        voiceStatus.textContent =
            "Conversation loaded from your account.";

    } catch (error) {

        voiceStatus.textContent =
            "Could not open conversation: " + error.message;

    }

}


// --------------------------------------------------
// VOICE INPUT
// --------------------------------------------------

micButton.addEventListener("click", async () => {

    if (isRecording) {
        stopRecording();
    } else {
        await startRecording();
    }

});


async function startRecording() {

    try {

        const stream =
            await navigator.mediaDevices.getUserMedia({
                audio: true
            });

        recordedChunks = [];

        let options = {};

        if (MediaRecorder.isTypeSupported("audio/webm;codecs=opus")) {
            options.mimeType = "audio/webm;codecs=opus";
        }

        mediaRecorder = new MediaRecorder(stream, options);

        mediaRecorder.ondataavailable = event => {

            if (event.data.size > 0) {
                recordedChunks.push(event.data);
            }

        };

        mediaRecorder.onstop = async () => {

            const blob = new Blob(
                recordedChunks,
                {
                    type: mediaRecorder.mimeType || "audio/webm"
                }
            );

            stream.getTracks().forEach(track => track.stop());

            if (blob.size > 0) {
                await transcribeAudio(blob);
            }

        };

        mediaRecorder.start();

        isRecording = true;

        micButton.classList.add("recording");
        micButton.textContent = "■";
        micButton.title = "Stop recording";

        voiceStatus.textContent =
            "● Listening... Speak in any of the 11 supported languages.";

    } catch (error) {

        console.error(error);

        voiceStatus.textContent =
            "Microphone access failed. Please allow microphone permission.";

    }

}


function stopRecording() {

    if (mediaRecorder && isRecording) {

        isRecording = false;

        mediaRecorder.stop();

        micButton.classList.remove("recording");
        micButton.textContent = "🎙";
        micButton.title = "Start voice input";

        voiceStatus.textContent = "Processing your speech...";

    }

}


// --------------------------------------------------
// SPEECH RECOGNITION
// --------------------------------------------------

async function transcribeAudio(blob) {

    try {

        const form = new FormData();

        form.append(
            "audio",
            blob,
            "recording.webm"
        );

        const response = await fetch("/speech-to-text", {

            method: "POST",
            headers: authHeaders(),
            body: form

        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                data.error || "Speech recognition failed."
            );
        }

        const transcript =
            data.transcript ||
            data.text ||
            data.transcription;

        if (!transcript) {
            throw new Error("No speech was detected.");
        }

        const detectedLanguage =
            data.response_language ||
            data.voice_style ||
            "english";

        userInput.value = transcript;

        userInput.style.height = "auto";

        userInput.style.height =
            Math.min(userInput.scrollHeight, 140) + "px";

        voiceStatus.textContent =
            "Speech recognised. Detected response language: " +
            detectedLanguage + ". Sending your question...";

        await sendMessage(
            transcript,
            detectedLanguage
        );

    } catch (error) {

        console.error(error);

        voiceStatus.textContent =
            "Voice recognition error: " + error.message;

    }

}


// --------------------------------------------------
// TEXT TO SPEECH
// --------------------------------------------------

async function speakText(text, button, responseLanguage = "english") {

    try {

        if (currentAudio) {

            currentAudio.pause();
            currentAudio = null;

        }

        button.textContent = "Preparing audio...";

        const response = await fetch("/text-to-speech", {

            method: "POST",

            headers: {
                "Content-Type": "application/json",
                ...authHeaders()
            },

            body: JSON.stringify({

                text,
                response_language: responseLanguage

            })

        });

        const data = await response.json();

        if (!response.ok) {

            throw new Error(
                data.error || "Text-to-speech failed."
            );

        }

        if (!data.audio) {
            throw new Error("No audio was returned.");
        }

        currentAudio = new Audio(
            "data:audio/mp3;base64," + data.audio
        );

        button.textContent = "♫ Playing...";

        currentAudio.onended = () => {

            button.textContent = "♫ Listen";
            currentAudio = null;

        };

        currentAudio.onerror = () => {

            button.textContent = "♫ Listen";

            voiceStatus.textContent =
                "Unable to play audio.";

        };

        await currentAudio.play();

    } catch (error) {

        console.error(error);

        button.textContent = "♫ Listen";

        voiceStatus.textContent =
            "Audio error: " + error.message;

    }

}


// --------------------------------------------------
// SIDEBAR NAVIGATION
// --------------------------------------------------

$("nav-tutor").addEventListener("click", () => {

    document.querySelector(".chat-panel")?.scrollIntoView({
        behavior: "smooth"
    });

});


$("nav-modes").addEventListener("click", () => {

    learningMode.focus();

    learningMode.scrollIntoView({
        behavior: "smooth",
        block: "center"
    });

});


$("nav-voice").addEventListener("click", () => {

    micButton.scrollIntoView({
        behavior: "smooth",
        block: "center"
    });

    micButton.focus();

});


// --------------------------------------------------
// INITIALIZE SUPABASE
// --------------------------------------------------

async function initialize() {

    if (
        !window.SILICONSATHI_SUPABASE_URL ||
        !window.SILICONSATHI_SUPABASE_ANON_KEY ||
        !window.supabase
    ) {

        showAuthMessage(
            "Supabase configuration is missing. Add the URL and publishable key to your server environment.",
            true
        );

        return;
    }

    supabaseClient = window.supabase.createClient(
        window.SILICONSATHI_SUPABASE_URL,
        window.SILICONSATHI_SUPABASE_ANON_KEY
    );

    const { data } =
        await supabaseClient.auth.getSession();

    session = data.session;

    supabaseClient.auth.onAuthStateChange(
        (_event, newSession) => {

            session = newSession;

            if (newSession && appShell.hidden) {
                enterWorkspace();
            }

        }
    );

    if (session) {
        await enterWorkspace();
    } else {
        showLogin();
    }

}


// --------------------------------------------------
// START APPLICATION
// --------------------------------------------------

attachPromptEvents();
initialize();
