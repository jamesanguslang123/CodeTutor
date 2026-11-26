from flask import Flask, request, jsonify
from flask_cors import CORS

from executor import execute_code, get_status, send_input
from ai import explain_error, suggest_fix, answer_question, edit_code

app = Flask(__name__)
CORS(app)


def get_profile(data):
    profile = data.get("profile", {})
    return profile if isinstance(profile, dict) else {}


@app.route("/run", methods=["POST"])
def run_code():
    data = request.get_json() or {}
    code = data.get("code", "")

    if not isinstance(code, str) or not code.strip():
        return jsonify({"error": "Please enter some Python code."}), 400

    result = execute_code(code)

    if "session_id" not in result:
        return jsonify(result), 500

    return jsonify(result)


@app.route("/status", methods=["POST"])
def check_status():
    data = request.get_json() or {}
    result = get_status(data.get("session_id", ""))

    if result.get("error"):
        return jsonify(result), 404

    return jsonify(result)


@app.route("/input", methods=["POST"])
def submit_input():
    data = request.get_json() or {}

    success = send_input(
        data.get("session_id", ""),
        data.get("value", "")
    )

    if not success:
        return jsonify({"error": "Could not submit that input."}), 400

    return jsonify({"success": True})


@app.route("/explain", methods=["POST"])
def explain():
    data = request.get_json() or {}
    code = data.get("code", "")
    error = data.get("error", "")

    if not isinstance(code, str) or not isinstance(error, str):
        return jsonify({"error": "Invalid code or error data."}), 400

    if not code.strip() or not error.strip():
        return jsonify({
            "answer": "I need your code and its error to explain it."
        }), 400

    answer = explain_error(code, error, get_profile(data))
    return jsonify({"answer": answer})


@app.route("/fix", methods=["POST"])
def fix_error():
    data = request.get_json() or {}
    code = data.get("code", "")
    error = data.get("error", "")

    if not isinstance(code, str) or not isinstance(error, str):
        return jsonify({"error": "Invalid code or error data."}), 400

    if not code.strip() or not error.strip():
        return jsonify({
            "answer": "I need your code and its error to help."
        }), 400

    answer = suggest_fix(code, error, get_profile(data))
    return jsonify({"answer": answer})


@app.route("/ask", methods=["POST"])
def ask_question():
    data = request.get_json() or {}
    question = data.get("question", "")
    code = data.get("code", "")

    if not isinstance(question, str) or not question.strip():
        return jsonify({"answer": "Please enter a Python question."}), 400

    answer = answer_question(question, code, get_profile(data))
    return jsonify({"answer": answer})


@app.route("/assist", methods=["POST"])
def assist():
    data = request.get_json() or {}
    question = data.get("question", "")
    code = data.get("code", "")

    if not isinstance(question, str) or not question.strip():
        return jsonify({"error": "Please enter a request."}), 400

    if not isinstance(code, str):
        return jsonify({
            "error": "The editor code was not received correctly."
        }), 400

    try:
        result = process_request(
            question,
            code,
            get_profile(data)
        )
        return jsonify(result)

    except ValueError as error:
        return jsonify({"error": str(error)}), 422

    except Exception:
        app.logger.exception("Assistant request failed")

        return jsonify({
            "error": (
                "CODETUTOR couldn't complete that request. "
                "Check that Ollama is running and try again."
            )
        }), 500


if __name__ == "__main__":
    import os
    import pathlib
    import socket
    import sys

    print(
        f"Starting CodeTutor backend from: "
        f"{pathlib.Path(__file__).resolve()}"
    )
    print(f"Flask PID: {os.getpid()}")

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    try:
        sock.bind(("127.0.0.1", 5000))

    except OSError:
        print(
            "Error: Port 5000 already in use – "
            "another Flask instance may be running.",
            file=sys.stderr
        )
        sys.exit(1)

    finally:
        sock.close()

    app.run(
        host="127.0.0.1",
        debug=False,
        use_reloader=False,
        port=5000
    )