    import { EditorView, keymap } from "https://esm.sh/@codemirror/view";
    import { EditorState } from "https://esm.sh/@codemirror/state";
    import { basicSetup } from "https://esm.sh/codemirror";
    import { python } from "https://esm.sh/@codemirror/lang-python";
    import { indentWithTab } from "https://esm.sh/@codemirror/commands";
    import { oneDark } from "https://esm.sh/@codemirror/theme-one-dark";

    const API = "http://127.0.0.1:5000";
    const PROFILE_KEY = "codetutor-learner-profile-v1";

    const DEFAULT_PROFILE = {
        level: "Beginner",
        focus: "General Python",
        style: "Simple"
    };

    const runButton = document.getElementById("run-button");
    const characterCount = document.getElementById("character-count");
    const questionInput = document.getElementById("question-input");
    const sendButton = document.getElementById("send-button");
    const chatMessages = document.getElementById("chat-messages");

    const outputModal = document.getElementById("output-modal");
    const modalOutput = document.getElementById("modal-output");
    const closeModal = document.getElementById("close-modal");
    const doneButton = document.getElementById("done-button");

    const modalStatus = document.getElementById("modal-status");
    const modalTitle = document.getElementById("modal-title");
    const modalDescription = document.getElementById("modal-description");

    const profileOverlay = document.getElementById("profile-overlay");
    const openProfileButton = document.getElementById("open-profile");
    const closeProfileButton = document.getElementById("close-profile");
    const cancelProfileButton = document.getElementById("cancel-profile");
    const saveProfileButton = document.getElementById("save-profile");

    const levelSelect = document.getElementById("python-level");
    const focusSelect = document.getElementById("learning-focus");
    const styleSelect = document.getElementById("explanation-style");
    const profileSavedMessage = document.getElementById("profile-saved");

    let activeSession = null;
    let currentCode = "";
    let currentError = "";


    // LEARNER PROFILE

    function loadProfile() {
        try {
            const saved = JSON.parse(
                localStorage.getItem(PROFILE_KEY) || "{}"
            );

            return {
                level: ["Beginner", "Intermediate", "Advanced"].includes(saved.level)
                    ? saved.level
                    : DEFAULT_PROFILE.level,

                focus: [
                    "General Python",
                    "Higher Computing Science",
                    "Schoolwork",
                    "Personal projects"
                ].includes(saved.focus)
                    ? saved.focus
                    : DEFAULT_PROFILE.focus,

                style: ["Simple", "Step-by-step", "Technical"].includes(saved.style)
                    ? saved.style
                    : DEFAULT_PROFILE.style
            };

        } catch {
            return { ...DEFAULT_PROFILE };
        }
    }

    let learnerProfile = loadProfile();


    function openProfile() {
        levelSelect.value = learnerProfile.level;
        focusSelect.value = learnerProfile.focus;
        styleSelect.value = learnerProfile.style;

        profileSavedMessage.textContent = "";

        profileOverlay.classList.add("open");
        profileOverlay.setAttribute("aria-hidden", "false");

        levelSelect.focus();
    }


    function closeProfile() {
        profileOverlay.classList.remove("open");
        profileOverlay.setAttribute("aria-hidden", "true");
    }


    function saveProfile() {
        learnerProfile = {
            level: levelSelect.value,
            focus: focusSelect.value,
            style: styleSelect.value
        };

        localStorage.setItem(
            PROFILE_KEY,
            JSON.stringify(learnerProfile)
        );

        profileSavedMessage.textContent =
            "Preferences saved. Your AI tutor will use these settings.";
    }


    openProfileButton.addEventListener("click", openProfile);
    closeProfileButton.addEventListener("click", closeProfile);
    cancelProfileButton.addEventListener("click", closeProfile);
    saveProfileButton.addEventListener("click", saveProfile);


    profileOverlay.addEventListener("click", event => {
        if (event.target === profileOverlay) {
            closeProfile();
        }
    });


    document.addEventListener("keydown", event => {
        if (
            event.key === "Escape" &&
            profileOverlay.classList.contains("open")
        ) {
            closeProfile();
        }
    });


    // CODE EDITOR

    const editor = new EditorView({
        state: EditorState.create({
            doc: "",
            extensions: [
                basicSetup,
                python(),
                oneDark,
                keymap.of([indentWithTab]),

                EditorView.updateListener.of(update => {
                    if (update.docChanged) {
                        updateCharacterCount();
                    }
                })
            ]
        }),

        parent: document.getElementById("code-editor")
    });


    function getCode() {
        return editor.state.doc.toString();
    }


    function updateCharacterCount() {
        characterCount.textContent =
            "Characters: " + getCode().length;
    }


    updateCharacterCount();


    // MASCOT

    function createMascot() {
        const mascot = document.createElement("div");

        mascot.className = "mascot message-mascot";

        mascot.innerHTML = `
            <div class="mascot-body">
                <div class="mascot-eyes">
                    <div class="mascot-eye"></div>
                    <div class="mascot-eye"></div>
                </div>
                <div class="mascot-mouth"></div>
            </div>
        `;

        return mascot;
    }


    // CHAT MESSAGES

    async function streamMessage(message, sender = "ai-message") {
        const row = document.createElement("div");

        row.className = sender === "ai-message"
            ? "message-row ai-row"
            : "message-row user-row";

        if (sender === "ai-message") {
            row.appendChild(createMascot());
        }

        const element = document.createElement("p");

        element.className = sender;
        element.textContent = "";

        row.appendChild(element);
        chatMessages.appendChild(row);

        chatMessages.scrollTop = chatMessages.scrollHeight;

        const words = String(message).match(/\S+\s*/g) || [];

        for (const word of words) {
            element.textContent += word;
            chatMessages.scrollTop = chatMessages.scrollHeight;

            await new Promise(resolve => setTimeout(resolve, 18));
        }

        return element;
    }


    function addUserMessage(message) {
        const element = document.createElement("p");

        element.className = "user-message";
        element.textContent = "You: " + message;

        const row = document.createElement("div");

        row.className = "message-row user-row";
        row.appendChild(element);

        chatMessages.appendChild(row);

        chatMessages.scrollTop = chatMessages.scrollHeight;
    }


    // POPUP STATUS

    function setPopupRunning() {
        modalStatus.textContent = "● RUNNING";
        modalTitle.textContent = "Program executing";

        modalDescription.textContent =
            "Your Python program is running. Please wait...";
    }


    function setPopupSuccess() {
        modalStatus.textContent = "● SUCCESS";
        modalTitle.textContent = "Program executed";

        modalDescription.textContent =
            "Your Python program ran successfully. Here's the output:";

        modalStatus.classList.remove("error-indicator");
        modalStatus.classList.add("success-indicator");
    }


    function setPopupError() {
        modalStatus.textContent = "● ERROR";
        modalTitle.textContent = "Program encountered an error";

        modalDescription.textContent =
            "Your Python program could not run successfully. Here's the error output:";

        modalStatus.classList.remove("success-indicator");
        modalStatus.classList.add("error-indicator");
    }


    // SUCCESS MESSAGES

    const successMessages = [
        "Nice work! Your code runs perfectly.",
        "Well done! You've got it working.",
        "Excellent work! No errors this time.",
        "Brilliant! Your Python code works.",
        "Another successful run. Keep it up!",
        "Perfect! You're making progress.",
        "Great work! Your code did exactly what you wanted."
    ];


    function showSuccessMessage() {
        const message = successMessages[
            Math.floor(Math.random() * successMessages.length)
        ];

        streamMessage(message);
    }


    // ERROR LINE HIGHLIGHTING

    function highlightErrorLine(errorText) {
        const match = errorText.match(/line\s+(\d+)/i);

        if (!match) return;

        const lineNumber = Number(match[1]);

        if (
            !lineNumber ||
            lineNumber < 1 ||
            lineNumber > editor.state.doc.lines
        ) {
            return;
        }

        const line = editor.state.doc.line(lineNumber);

        editor.dispatch({
            selection: {
                anchor: line.from,
                head: line.to
            },

            effects: EditorView.scrollIntoView(line.from, {
                y: "center"
            })
        });

        editor.focus();
    }


    // FIX BUTTON

    function createFixButton(code, error, explanationElement) {
        const button = document.createElement("button");

        button.className = "fix-button";
        button.textContent = "Show me how to fix it →";

        button.addEventListener("click", async () => {
            button.disabled = true;
            button.textContent = "Getting explanation...";

            try {
                const response = await fetch(`${API}/fix`, {
                    method: "POST",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify({
                        code,
                        error,
                        profile: learnerProfile
                    })
                });

                const result = await response.json();

                if (!response.ok) {
                    throw new Error(
                        result.error || "Fix request failed."
                    );
                }

                button.remove();

                await streamMessage(
                    result.answer || "I couldn't generate a fix."
                );

            } catch (error) {
                button.disabled = false;
                button.textContent = "Try again";

                console.error(error);
            }
        });

        explanationElement
            .closest(".message-row")
            .insertAdjacentElement("afterend", button);
    }


    // OUTPUT MODAL

    function showOutput() {
        outputModal.classList.add("show");
    }


    function hideOutputModal() {
        outputModal.classList.remove("show");
    }


    closeModal.addEventListener("click", hideOutputModal);
    doneButton.addEventListener("click", hideOutputModal);


    outputModal.addEventListener("click", event => {
        if (event.target === outputModal) {
            hideOutputModal();
        }
    });


    // INTERACTIVE PYTHON INPUT

    function showInputForm(promptText, sessionId) {
        const oldForm = document.getElementById("python-input-form");

        if (oldForm) oldForm.remove();

        const form = document.createElement("form");

        form.id = "python-input-form";
        form.className = "python-input-form";

        const prompt = document.createElement("p");
        prompt.textContent = promptText;

        form.innerHTML = `
            <input
                id="python-input-value"
                type="text"
                placeholder="Enter your answer..."
                autocomplete="off"
            >

            <button type="submit">Submit</button>
        `;

        form.prepend(prompt);

        modalOutput.insertAdjacentElement("afterend", form);

        const input = form.querySelector("input");
        input.focus();

        form.onsubmit = async event => {
            event.preventDefault();

            const value = input.value;
            const submitButton = form.querySelector("button");

            submitButton.disabled = true;

            try {
                const response = await fetch(`${API}/input`, {
                    method: "POST",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify({
                        session_id: sessionId,
                        value
                    })
                });

                if (!response.ok) {
                    throw new Error("Input submission failed.");
                }

                form.remove();

                await pollSession(sessionId);

            } catch (error) {
                submitButton.disabled = false;
                console.error(error);
            }
        };
    }


    // AI ERROR EXPLANATION

    async function explainPythonError(result) {
        currentError =
            result.error ||
            result.output ||
            "Python reported an error.";

        const fullError =
            currentError + "\n" + (result.output || "");

        highlightErrorLine(fullError);

        try {
            const response = await fetch(`${API}/explain`, {
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    code: currentCode,
                    error: fullError,
                    profile: learnerProfile
                })
            });

            const explanationResult = await response.json();

            if (!response.ok) {
                throw new Error(
                    explanationResult.error || "Explanation request failed."
                );
            }

            const explanationElement = await streamMessage(
                explanationResult.answer || "I couldn't explain that error."
            );

            createFixButton(
                currentCode,
                fullError,
                explanationElement
            );

        } catch (error) {
            console.error(error);

            await streamMessage(
                "I couldn't get an explanation. Please check that the AI service is running."
            );
        }
    }


    // POLL RUNNING PROGRAM

    async function pollSession(sessionId) {
        if (activeSession !== sessionId) return;

        try {
            const response = await fetch(`${API}/status`, {
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    session_id: sessionId
                })
            });

            if (!response.ok) {
                throw new Error("Could not check program status.");
            }

            const result = await response.json();

            modalOutput.textContent = result.output || "";

            if (result.waiting) {
                showInputForm(result.prompt, sessionId);
                return;
            }

            if (result.finished === true) {
                activeSession = null;

                const form = document.getElementById("python-input-form");

                if (form) form.remove();

                if (result.success === true) {
                    setPopupSuccess();
                    showSuccessMessage();

                } else {
                    setPopupError();
                    await explainPythonError(result);
                }

                runButton.disabled = false;
                runButton.textContent = "▶  Run Code";

                return;
            }

            setTimeout(() => pollSession(sessionId), 250);

        } catch (error) {
            console.error(error);

            activeSession = null;

            runButton.disabled = false;
            runButton.textContent = "▶  Run Code";

            await streamMessage(
                "I lost connection to the Python server. Check that Flask is still running."
            );
        }
    }


    // RUN PYTHON CODE

    async function runCode() {
        const code = getCode();

        if (!code.trim()) {
            await streamMessage(
                "Please enter some Python code before running it."
            );
            return;
        }

        if (activeSession) {
            await streamMessage(
                "A program is already running. Finish that one first."
            );
            return;
        }

        currentCode = code;
        currentError = "";

        runButton.disabled = true;
        runButton.textContent = "Running...";

        modalOutput.textContent = "";

        setPopupRunning();

        const oldForm = document.getElementById("python-input-form");

        if (oldForm) oldForm.remove();

        showOutput();

        try {
            const response = await fetch(`${API}/run`, {
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({ code })
            });

            const result = await response.json();

            if (!response.ok) {
                throw new Error(result.error || "Run failed.");
            }

            if (!result.session_id) {
                setPopupError();

                modalOutput.textContent =
                    result.error || "Could not start program.";

                await streamMessage(
                    result.explanation || "I couldn't start that program."
                );

                runButton.disabled = false;
                runButton.textContent = "▶  Run Code";

                return;
            }

            activeSession = result.session_id;

            await pollSession(activeSession);

        } catch (error) {
            console.error(error);

            setPopupError();

            await streamMessage(
                error.message ||
                "I couldn't connect to the Python server. Check that Flask is running."
            );

            runButton.disabled = false;
            runButton.textContent = "▶  Run Code";
        }
    }


    runButton.addEventListener("click", runCode);


    // F5 SHORTCUT

    document.addEventListener("keydown", event => {
        if (event.key === "F5") {
            event.preventDefault();
            runCode();
        }
    });


    // AI ASSISTANT AND CODE EDITING

    async function askQuestion() {
        const question = questionInput.value.trim();

        if (!question) return;

        const code = getCode();

        addUserMessage(question);

        questionInput.value = "";

        sendButton.disabled = true;
        sendButton.textContent = "Thinking...";

        try {
            const response = await fetch(`${API}/assist`, {
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    question,
                    code,
                    profile: learnerProfile
                })
            });

            const result = await response.json();

            if (!response.ok) {
                throw new Error(
                    result.error || "I couldn't process that request."
                );
            }

            // AI CODE EDITING

            if (result.mode === "edit" && result.edited_code) {
                await streamMessage(
                    result.explanation ||
                    "I've prepared an updated version of your code. Review it below."
                );

                const editedMsg = await streamMessage(result.edited_code);

                const messageRow = editedMsg.closest(".message-row");

                const controls = document.createElement("div");
                controls.className = "code-edit-controls";


                const applyButton = document.createElement("button");

                applyButton.type = "button";
                applyButton.className = "apply-button";
                applyButton.textContent = "Apply changes";


                const rejectButton = document.createElement("button");

                rejectButton.type = "button";
                rejectButton.className = "reject-button";
                rejectButton.textContent = "Reject";


                applyButton.addEventListener("click", () => {
                    editor.dispatch({
                        changes: {
                            from: 0,
                            to: editor.state.doc.length,
                            insert: result.edited_code
                        }
                    });

                    controls.remove();

                    streamMessage(
                        "Changes applied to your editor. You can run the code when you're ready."
                    );
                });


                rejectButton.addEventListener("click", () => {
                    controls.remove();

                    streamMessage(
                        "No changes were made to your editor."
                    );
                });


                controls.append(applyButton, rejectButton);

                messageRow.insertAdjacentElement(
                    "afterend",
                    controls
                );

            } else {
                await streamMessage(
                    result.answer || "I couldn't answer that question."
                );
            }

        } catch (error) {
            console.error("CODETUTOR assistant error:", error);

            await streamMessage(
                error.message ||
                "I couldn't connect to the Python server. Check that Flask and Ollama are running."
            );

        } finally {
            sendButton.disabled = false;
            sendButton.textContent = "Send";
        }
    }


    sendButton.addEventListener("click", askQuestion);


    questionInput.addEventListener("keydown", event => {
        if (event.key === "Enter") {
            event.preventDefault();
            askQuestion();
        }
    });