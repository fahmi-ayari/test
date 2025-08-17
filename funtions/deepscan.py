import subprocess
import sys
import requests
import json
import time
import os

def send_partial_result(session_id, result, section=None, complete=False):
    """Send partial results to the Flask server with logging and retry"""
    max_retries = 3
    retry_delay = 2
    payload = {
        "session_id": session_id,
        "result": {
            "output": result,
            "section": section,
            "complete": complete
        }
    }

    for attempt in range(max_retries):
        try:
            print(f"[Attempt {attempt+1}] Sending: {payload}", file=sys.stdout)
            response = requests.post(
                "http://localhost:5000/deepscan-partial-results",
                json=payload,
                timeout=10
            )
            if response.status_code == 200:
                print(f"Partial result sent successfully for session {session_id}", file=sys.stdout)
                return
            else:
                print(f"Failed to send: {response.text}", file=sys.stderr)
        except requests.RequestException as e:
            print(f"Send error (attempt {attempt+1}): {str(e)}", file=sys.stderr)
            if attempt < max_retries - 1:
                time.sleep(retry_delay)
            else:
                print(f"Max retries exceeded for session {session_id}", file=sys.stderr)

def get_command_from_sgpt(target, session_id):
    """Generate command from SGPT"""
    try:
        
        result = subprocess.run(
            ["sgpt", "--shell", "--no-interaction", target],
            capture_output=True,
            text=True,
            timeout=10
        )
        stdout, stderr = result.stdout.strip(), result.stderr.strip()
        print(f"[SGPT] stdout: {stdout} | stderr: {stderr} | returncode: {result.returncode}", file=sys.stdout)

        if not stdout and result.returncode != 0:
            send_partial_result(session_id, f"SGPT failed: {stderr}", "error")
            return None

        send_partial_result(session_id, f"Generated command: {stdout}", "command_generation")
        return stdout

    except subprocess.TimeoutExpired as e:
        send_partial_result(session_id, f"Timeout generating command", "error")
        return None
    except FileNotFoundError:
        fallback = "/usr/bin/nmap -oN - localhost"
        send_partial_result(session_id, f"SGPT not found, using fallback: {fallback}", "error")
        return fallback
    except Exception as e:
        send_partial_result(session_id, f"Unexpected error in SGPT: {str(e)}", "error")
        return None

def execute_command(command, session_id):
    """Execute shell command and stream output"""
    try:
        
        process = subprocess.Popen(
            command,
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1
        )

        output_lines = []
        for line in process.stdout:
            line = line.strip()
            if line:
                send_partial_result(session_id, line, "execution")
                output_lines.append(line + "\n")

        returncode = process.wait(timeout=30)
        full_output = ''.join(output_lines).strip()

        if returncode == 0:
            send_partial_result(session_id, f"Command completed successfully", "completion", True)
        else:
            send_partial_result(session_id, f"Command failed with exit code {returncode}", "error", True)

        return full_output, returncode

    except subprocess.TimeoutExpired:
        process.kill()
        send_partial_result(session_id, "Command timed out", "error", True)
        return None, 1
    except PermissionError as e:
        send_partial_result(session_id, f"Permission denied: {str(e)}", "error", True)
        return None, 1
    except Exception as e:
        send_partial_result(session_id, f"Execution error: {str(e)}", "error", True)
        return None, 1

def main(target, session_id):
    """Main entry point"""
    print(f"🛠️ DeepScan started for session {session_id} with target: {target}", file=sys.stdout)

    command = get_command_from_sgpt(target, session_id)
    if not command or not command.strip():
        send_partial_result(session_id, "Aborted: Invalid command", "error", True)
        return None, 1

    output, returncode = execute_command(command, session_id)

    if returncode == 1:
        send_partial_result(session_id, f"DeepScan failed", "error", True)

    print(f"✅ DeepScan done for session {session_id}, returncode={returncode}", file=sys.stdout)
    return output, returncode

if __name__ == "__main__":
    test_session = "test_session_" + str(int(time.time()))
    target = input("Enter target command: ")
    main(target, test_session)
