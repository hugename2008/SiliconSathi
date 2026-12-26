const chatForm = document.getElementById("chat-form");
const userInput = document.getElementById("user-input");
const messages = document.getElementById("messages");
const sendButton = document.getElementById("send-button");
const micButton = document.getElementById("mic-button");
const voiceStatus = document.getElementById("voice-status");
const learningMode = document.getElementById("learning-mode");
const newChatButton = document.getElementById("new-chat");
const welcomeScreen = document.getElementById("welcome-screen");

let conversationHistory = [];
let mediaRecorder = null;
let recordedChunks = [];
let isRecording = false;
let currentAudio = null;

marked.setOptions({
    breaks: true,
    gfm: true
});

// -----------------------------
// MARKDOWN RENDERING
// -----------------------------

function renderMarkdown(text) {
    const html = marked.parse(text);
    return DOMPurify.sanitize(html);
}

function scrollToBottom() {
    messages.scrollTop = messages.scrollHeight;
}

function removeWelcomeScreen() {
    const welcome = document.getElementById("welcome-screen");
    if (welcome) welcome.remove();
}

// -----------------------------
// MESSAGE DISPLAY
// -----------------------------

function addMessage(text, sender) {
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
            speakText(text, speakButton);
        });

        actions.appendChild(speakButton);
        message.appendChild(actions);
    }

    messages.appendChild(message);

    if (sender === "assistant" && window.MathJax) {
        MathJax.typesetPromise([message]).catch(error => {
            console.error("MathJax error:", error);
        });
    }

    scrollToBottom();
}

function showTyping() {
    const typing = document.createElement("div");
    typing.className = "typing-indicator";
    typing.id = "typing-indicator";
    typing.textContent = "SiliconSathi is thinking...";
    messages.appendChild(typing);
    scrollToBottom();
}

function removeTyping() {
    const typing = document.getElementById("typing-indicator");
    if (typing) typing.remove();
}

// -----------------------------
// CHAT REQUEST
// -----------------------------

async function sendMessage(message) {
    message = message.trim();

    if (!message || sendButton.disabled) return;

    addMessage(message, "user");

    conversationHistory.push({
        role: "user",
        content: message
    });

    userInput.value = "";
    userInput.style.height = "auto";

    sendButton.disabled = true;
    showTyping();

    try {
        const response = await fetch("/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                message: message,
                mode: learningMode.value,
                history: conversationHistory.slice(0, -1)
            })
        });

        const data = await response.json();

        removeTyping();

        if (!response.ok) {
            throw new Error(data.error || "Unable to get a response.");
        }

        const answer = data.answer || data.response || data.message;

        if (!answer) {
            throw new Error("The server returned an empty response.");
        }

        addMessage(answer, "assistant");

        conversationHistory.push({
            role: "assistant",
            content: answer
        });

        if (data.mode_used) {
            voiceStatus.textContent = "Learning mode: " + data.mode_used;
        } else {
            voiceStatus.textContent = "";
        }

    } catch (error) {
        removeTyping();

        addMessage(
            "Sorry, something went wrong: " + error.message +
            "\n\nPlease check that the Flask server is running and try again.",
            "assistant"
        );

        console.error("Chat error:", error);

    } finally {
        sendButton.disabled = false;
        userInput.focus();
    }
}

// -----------------------------
// FORM EVENTS
// -----------------------------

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

// -----------------------------
// QUICK PROMPTS
// -----------------------------

document.querySelectorAll("[data-prompt]").forEach(button => {
    button.addEventListener("click", () => {
        const prompt = button.dataset.prompt;
        userInput.value = prompt;
        sendMessage(prompt);
    });
});

// -----------------------------
// NEW CONVERSATION
// -----------------------------

newChatButton.addEventListener("click", () => {
    conversationHistory = [];
    messages.innerHTML = `
        <div class="welcome-screen" id="welcome-screen">
            <div class="welcome-icon">✦</div>
            <p class="welcome-eyebrow">WELCOME TO SILICONSATHI</p>
            <h2>Let's make complex concepts <span>click.</span></h2>
            <p class="welcome-description">
                I'm here to help you understand VLSI, electronics and semiconductor technology.
                <br>Ask me anything to get started.
            </p>
            <div class="prompt-grid">
                <button class="prompt-card" data-prompt="Explain the working principle of a MOSFET with a simple example.">
                    <span class="prompt-icon cyan-bg">⌁</span>
                    <span><strong>Understand MOSFETs</strong><small>Start with the fundamentals</small></span>
                    <span class="prompt-arrow">↗</span>
                </button>
                <button class="prompt-card" data-prompt="Compare NMOS and PMOS transistors in a table.">
                    <span class="prompt-icon purple-bg">◇</span>
                    <span><strong>Compare NMOS &amp; PMOS</strong><small>Explore their differences</small></span>
                    <span class="prompt-arrow">↗</span>
                </button>
                <button class="prompt-card" data-prompt="Teach me CMOS logic with simple circuit examples.">
                    <span class="prompt-icon green-bg">⌘</span>
                    <span><strong>Learn CMOS logic</strong><small>Explore digital circuits</small></span>
                    <span class="prompt-arrow">↗</span>
                </button>
                <button class="prompt-card" data-prompt="Ask me beginner-level VLSI interview questions one by one.">
                    <span class="prompt-icon yellow-bg">◎</span>
                    <span><strong>Practice interviews</strong><small>Test your understanding</small></span>
                    <span class="prompt-arrow">↗</span>
                </button>
            </div>
        </div>
    `;

    attachPromptEvents();
    voiceStatus.textContent = "";
    userInput.value = "";
    userInput.focus();
});

function attachPromptEvents() {
    document.querySelectorAll("[data-prompt]").forEach(button => {
        button.addEventListener("click", () => {
            const prompt = button.dataset.prompt;
            userInput.value = prompt;
            sendMessage(prompt);
        });
    });
}

// -----------------------------
// VOICE INPUT - SARVAM STT
// -----------------------------

micButton.addEventListener("click", async () => {
    if (isRecording) {
        stopRecording();
    } else {
        await startRecording();
    }
});

async function startRecording() {
    try {
        const stream = await navigator.mediaDevices.getUserMedia({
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
            const audioBlob = new Blob(recordedChunks, {
                type: mediaRecorder.mimeType || "audio/webm"
            });

            stream.getTracks().forEach(track => track.stop());

            if (audioBlob.size > 0) {
                await transcribeAudio(audioBlob);
            }
        };

        mediaRecorder.start();

        isRecording = true;
        micButton.classList.add("recording");
        micButton.textContent = "■";
        micButton.title = "Stop recording";

        voiceStatus.textContent =
            "● Listening... Speak in English, Tamil, or a mixture of both.";

    } catch (error) {
        console.error("Microphone error:", error);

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

async function transcribeAudio(audioBlob) {
    try {
        const formData = new FormData();

        formData.append("audio", audioBlob, "recording.webm");

        const response = await fetch("/speech-to-text", {
            method: "POST",
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Speech recognition failed.");
        }

        const transcript =
            data.transcript || data.text || data.transcription;

        if (!transcript) {
            throw new Error("No speech was detected.");
        }

        userInput.value = transcript;
        userInput.style.height = "auto";
        userInput.style.height =
            Math.min(userInput.scrollHeight, 140) + "px";

        voiceStatus.textContent = "Speech recognised. Sending your question...";

        await sendMessage(transcript);

    } catch (error) {
        console.error("STT error:", error);
        voiceStatus.textContent = "Voice recognition error: " + error.message;
    }
}

// -----------------------------
// TEXT TO SPEECH - SARVAM TTS
// -----------------------------

async function speakText(text, button) {
    try {
        if (currentAudio) {
            currentAudio.pause();
            currentAudio = null;
        }

        button.textContent = "Preparing audio...";

        const response = await fetch("/text-to-speech", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                text: text
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Text-to-speech failed.");
        }

        const audioBase64 = data.audio || data.audio_base64;

        if (!audioBase64) {
            throw new Error("No audio was returned.");
        }

        const audioUrl = "data:audio/mp3;base64," + audioBase64;

        currentAudio = new Audio(audioUrl);

        button.textContent = "♫ Playing...";

        currentAudio.onended = () => {
            button.textContent = "♫ Listen";
            currentAudio = null;
        };

        currentAudio.onerror = () => {
            button.textContent = "♫ Listen";
            voiceStatus.textContent = "Unable to play audio.";
        };

        await currentAudio.play();

    } catch (error) {
        console.error("TTS error:", error);
        button.textContent = "♫ Listen";
        voiceStatus.textContent = "Audio error: " + error.message;
    }
}

// -----------------------------
// SIDEBAR NAVIGATION
// -----------------------------

document.getElementById("nav-tutor").addEventListener("click", () => {
    document.querySelector(".chat-panel").scrollIntoView({
        behavior: "smooth"
    });
});

document.getElementById("nav-modes").addEventListener("click", () => {
    learningMode.focus();
    learningMode.scrollIntoView({
        behavior: "smooth",
        block: "center"
    });
});

document.getElementById("nav-voice").addEventListener("click", () => {
    micButton.scrollIntoView({
        behavior: "smooth",
        block: "center"
    });
    micButton.focus();
});

// -----------------------------
// INITIAL SETUP
// -----------------------------

attachPromptEvents();
userInput.focus();
