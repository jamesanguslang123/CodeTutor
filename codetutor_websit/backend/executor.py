
import subprocess
import sys
import threading
import uuid

INPUT_MARKER = "\x1eCODETUTOR_INPUT\x1e"

sessions = {}
sessions_lock = threading.Lock()


def execute_code(code):
    session_id = str(uuid.uuid4())

    wrapper = r'''
import sys
import builtins

"""
def _codetutor_input(prompt=""):
    sys.stdout.write("\x1eCODETUTOR_INPUT\x1e" + str(prompt) + "\n")
    sys.stdout.flush()

    value = sys.stdin.readline()

    if value == "":
        raise EOFError("No input was supplied.")

    # Strip newline characters
    value = value.rstrip("\n").rstrip("\r")

    # If the caller wrapped the input with str(), disallow pure integers
    if value.isdigit():
        raise ValueError("Integer input not allowed for str(input()). Use a non‑numeric string.")

    return value
    """

safe_builtins = dict(vars(builtins))
safe_builtins["input"] = _codetutor_input

namespace = {"__builtins__": safe_builtins}

try:
    exec(compile(USER_CODE, "<string>", "exec"), namespace)
except Exception:
    import traceback
    traceback.print_exc()
    sys.exit(1)
'''

    wrapper = wrapper.replace("USER_CODE", repr(code))

    try:
        process = subprocess.Popen(
            [sys.executable, "-I", "-u", "-c", wrapper],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1
        )
    except Exception as error:
        return {
            "success": False,
            "error": str(error),
            "output": "",
            "error_line": None
        }

    session = {
        "process": process,
        "output": "",
        "waiting": False,
        "prompt": "",
        "finished": False,
        "success": None,
        "error": "",
        "lock": threading.Lock()
    }

    with sessions_lock:
        sessions[session_id] = session

    def read_output():
        marker_buffer = ""
        reading_prompt = False
        prompt = ""

        try:
            while True:
                char = process.stdout.read(1)

                if char == "":
                    break

                if reading_prompt:
                    if char == "\n":
                        with session["lock"]:
                            session["prompt"] = prompt
                            session["waiting"] = True
                        prompt = ""
                        reading_prompt = False
                    else:
                        prompt += char
                    continue

                marker_buffer += char

                if INPUT_MARKER.startswith(marker_buffer):
                    if marker_buffer == INPUT_MARKER:
                        marker_buffer = ""
                        reading_prompt = True
                        prompt = ""
                    continue

                with session["lock"]:
                    session["output"] += marker_buffer

                marker_buffer = ""

        except Exception as error:
            with session["lock"]:
                session["error"] = str(error)

        finally:
            # Wait until the process has actually exited before
            # checking its return code.
            return_code = process.wait()

            with session["lock"]:
                if marker_buffer:
                    session["output"] += marker_buffer

                session["finished"] = True
                session["waiting"] = False
                session["success"] = return_code == 0

    def enforce_timeout():
        try:
            process.wait(timeout=30)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()

            with session["lock"]:
                session["error"] = "Your code took too long to execute."
                session["finished"] = True
                session["waiting"] = False
                session["success"] = False

    threading.Thread(target=read_output, daemon=True).start()
    threading.Thread(target=enforce_timeout, daemon=True).start()

    return {
        "session_id": session_id,
        "success": None,
        "output": "",
        "waiting": False,
        "prompt": "",
        "finished": False
    }


def get_status(session_id):
    with sessions_lock:
        session = sessions.get(session_id)

    if not session:
        return {"error": "Session not found."}

    with session["lock"]:
        return {
            "output": session["output"],
            "waiting": session["waiting"],
            "prompt": session["prompt"],
            "finished": session["finished"],
            "success": session["success"],
            "error": session["error"]
        }


def send_input(session_id, value):
    with sessions_lock:
        session = sessions.get(session_id)

    if not session:
        return False

    with session["lock"]:
        if not session["waiting"] or session["finished"]:
            return False

        session["waiting"] = False
        session["prompt"] = ""

    try:
        session["process"].stdin.write(str(value) + "\n")
        session["process"].stdin.flush()
        return True

    except Exception:
        return False
