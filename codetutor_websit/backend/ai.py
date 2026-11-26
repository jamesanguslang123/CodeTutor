
import ast
import json
import ollama

MODEL = "gpt-oss:20b-cloud"

VALID_LEVELS = {"Beginner", "Intermediate", "Advanced"}
VALID_STYLES = {"Simple", "Step-by-step", "Technical"}


def normalise_profile(profile=None):
    """Accept and validate the learner's profile settings."""
    profile = profile if isinstance(profile, dict) else {}

    level = profile.get("level")
    focus = profile.get("focus", "")
    style = profile.get("style")

    if not isinstance(focus, str):
        focus = ""

    return {
        "level": level if level in VALID_LEVELS else "Beginner",
        "focus": focus.strip()[:300],
        "style": style if style in VALID_STYLES else "Simple",
    }


def _profile_guidance(profile=None):
    profile = normalise_profile(profile)

    level_guidance = {
        "Beginner": (
            "Assume the learner is new to many Python concepts. "
            "Define unfamiliar terms and avoid unexplained jargon."
        ),
        "Intermediate": (
            "Assume the learner understands core Python. "
            "Build on that knowledge and explain less familiar details."
        ),
        "Advanced": (
            "Use accurate technical language and discuss deeper reasoning "
            "where relevant. Do not oversimplify."
        ),
    }[profile["level"]]

    style_guidance = {
        "Simple": "Use clear, direct explanations with short sentences.",
        "Step-by-step": "Break explanations into clear, ordered steps.",
        "Technical": (
            "Include relevant technical detail, terminology and reasoning."
        ),
    }[profile["style"]]

    focus = profile["focus"]

    if focus:
        focus_guidance = (
            "The learner has provided the following learning context: "
            f"{focus!r}. Interpret this context using your existing knowledge. "
            "If it clearly identifies a subject, course, qualification or "
            "project, adapt explanations and examples when relevant. "
            "For example, recognise relevant curriculum terminology when "
            "the learner identifies a qualification. Do not assume facts "
            "that the learner has not supplied. If the context is unclear, "
            "irrelevant or not recognisable, ignore it completely. "
            "Do not let this context override the learner's selected "
            "Python level or explanation style."
        )
    else:
        focus_guidance = (
            "The learner has not supplied a learning context. "
            "Use general Python examples."
        )

    return (
        f"Learner's selected Python level: {profile['level']}. "
        f"Explanation style: {profile['style']}. "
        f"{level_guidance} {style_guidance} {focus_guidance} "
        "Always maintain technical accuracy."
    )


def _chat(messages, json_mode=False):
    options = {
        "model": MODEL,
        "messages": messages
    }

    if json_mode:
        options["format"] = "json"

    response = ollama.chat(**options)
    return response["message"]["content"].strip()


def explain_error(code, error, profile=None):
    return _chat([
        {
            "role": "system",
            "content": (
                "You are CODETUTOR, a patient Python tutor. "
                "Explain the fundamental mistake in 1 to 3 short sentences. "
                "Say what went wrong and why. Do not give the solution or "
                "corrected code because the learner can request that separately. "
                "Do not add an introduction or conclusion. "
                + _profile_guidance(profile)
            )
        },
        {
            "role": "user",
            "content": f"Python code:\n{code}\n\nPython error:\n{error}"
        }
    ])


def suggest_fix(code, error, profile=None):
    return _chat([
        {
            "role": "system",
            "content": (
                "You are CODETUTOR, a Python tutor. "
                "The learner clicked Show me how to fix it. "
                "Explain the correction, why it works, and show the relevant "
                "corrected code. Keep the answer focused and do not repeat "
                "the original error explanation. "
                + _profile_guidance(profile)
            )
        },
        {
            "role": "user",
            "content": f"Python code:\n{code}\n\nPython error:\n{error}"
        }
    ])


def answer_question(question, code="", profile=None):
    return _chat([
        {
            "role": "system",
            "content": (
                "You are CODETUTOR, a helpful Python tutor. "
                "The learner's current editor code is included in the user "
                "message. Use it to answer specific questions. Never ask "
                "them to paste code that is already supplied. Explain actual "
                "code and identify actual mistakes. Do not rewrite or change "
                "their code unless they explicitly request an edit. "
                "If the editor is empty, say so rather than pretending code "
                "exists. "
                + _profile_guidance(profile)
            )
        },
        {
            "role": "user",
            "content": (
                f"Learner's question:\n{question}\n\n"
                f"Current Python code in editor:\n"
                f"{code if code.strip() else '[The editor is currently empty.]'}"
            )
        }
    ])


def edit_code(instruction, code, profile=None):
    """Generate and validate a complete replacement Python program."""

    raw = _chat([
        {
            "role": "system",
            "content": (
                "You are CODETUTOR, a Python coding assistant and tutor. "
                "Return a JSON object with exactly these string keys: "
                "edited_code and explanation. "
                "edited_code must contain the complete updated Python "
                "program, not a diff, and must not be inside Markdown fences. "
                "Preserve existing working features unless the user asks "
                "to remove them. Make the smallest suitable changes. "
                "The explanation should briefly explain what changed. "
                "Return valid JSON only. "
                + _profile_guidance(profile)
            )
        },
        {
            "role": "user",
            "content": (
                f"User's requested change:\n{instruction}\n\n"
                f"Current Python code:\n"
                f"{code if code.strip() else '[No existing code. Create a new program.]'}"
            )
        }
    ], json_mode=True)

    try:
        result = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(
            "The AI returned an invalid edit. Please try again."
        ) from exc

    edited = result.get("edited_code", "")
    explanation = result.get("explanation", "")

    if not isinstance(edited, str) or not edited.strip():
        raise ValueError(
            "The AI did not return updated Python code. Please try again."
        )

    try:
        ast.parse(edited)
    except SyntaxError as exc:
        raise ValueError(
            f"The AI's proposed code has a syntax error on line "
            f"{exc.lineno}. Please try again."
        ) from exc

    return {
        "edited_code": edited,
        "explanation": str(explanation)
    }


def process_request(question, code="", profile=None):
    """Decide whether the learner wants an answer or an actual code edit."""

    raw = _chat([
        {
            "role": "system",
            "content": (
                "You are CODETUTOR's request router and Python tutor. "
                "Decide whether the learner is asking for an explanation "
                "or advice, or asking you to create, fix, change, add to, "
                "or improve code. Return JSON only with keys: mode, answer, "
                "instruction. mode must be 'chat' or 'edit'. "
                "Use 'edit' when the learner asks you to write a program, "
                "make code work, fix code, add a feature, or modify the "
                "current program. Use 'chat' when they ask what code does, "
                "why something happens, or request advice without asking "
                "you to change code. "
                "For chat, put the response in answer and set instruction "
                "to an empty string. For edit, set instruction to a clear "
                "description of the requested change and set answer to "
                "an empty string. Do not require the learner to type 'edit:'. "
                + _profile_guidance(profile)
            )
        },
        {
            "role": "user",
            "content": (
                f"Learner request:\n{question}\n\n"
                f"Current editor code:\n"
                f"{code if code.strip() else '[The editor is currently empty.]'}"
            )
        }
    ], json_mode=True)

    try:
        decision = json.loads(raw)
    except json.JSONDecodeError:
        return {
            "mode": "chat",
            "answer": answer_question(question, code, profile)
        }

    if decision.get("mode") == "edit":
        instruction = str(
            decision.get("instruction", "")
        ).strip() or question

        edited = edit_code(instruction, code, profile)

        return {
            "mode": "edit",
            **edited
        }

    answer = str(decision.get("answer", "")).strip()

    if not answer:
        answer = answer_question(question, code, profile)

    return {
        "mode": "chat",
        "answer": answer
    }
