from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from quickscan import main as quickscan_main
from deepscan import main as deepscan_main
from RAG import answer_question
from owaspzap import owaspscan 
import threading
import uuid
from collections import defaultdict
import os
app = Flask(__name__)
CORS(app)

# In-memory stores (use Redis/DB for production)
partial_results_store = defaultdict(list)   # For QuickScan
deepscan_results_store = defaultdict(list)  # For DeepScan
session_messages = defaultdict(list)        # Chatbot messages

# ========== SESSION MANAGEMENT ==========
@app.route("/start-session", methods=["POST"])
def start_session():
    # Generic chatbot session (no prefix)
    session_id = str(uuid.uuid4())
    session_messages[session_id] = []
    app.logger.debug(f"Started new chatbot session: {session_id}")
    return jsonify({"session_id": session_id})

@app.route("/clear-session", methods=["POST"])
def clear_session():
    data = request.get_json()
    session_id = data.get("session_id")
    if session_id:
        session_messages.pop(session_id, None)
        partial_results_store.pop(session_id, None)
        deepscan_results_store.pop(session_id, None)
        app.logger.debug(f"Cleared session: {session_id}")
        return jsonify({"success": True})
    app.logger.error("Invalid session_id in clear-session")
    return jsonify({"error": "Invalid session_id"}), 400

@app.route("/get-messages", methods=["GET"])
def get_messages():
    session_id = request.args.get("session_id")
    if not session_id or session_id not in session_messages:
        app.logger.error(f"Invalid session_id: {session_id}")
        return jsonify({"error": "Invalid session_id"}), 400
    messages = session_messages[session_id].copy()
    complete = any(msg.get("sender") == "bot" for msg in messages)
    app.logger.debug(f"Messages for session {session_id}: {messages}, complete: {complete}")
    return jsonify({"messages": messages, "complete": complete})

# ========== QUICKSCAN ==========
@app.route("/quickscan", methods=["POST"])
def quickscan():
    try:
        data = request.get_json()
        target = data.get("target")
        session_id = data.get("session_id") or f"quickscan-{uuid.uuid4()}"
        
        if not target:
            return jsonify({"status": "error", "message": "Missing 'target'"}), 400

        partial_results_store[session_id] = []
        threading.Thread(target=quickscan_main, args=(target, session_id), daemon=True).start()
        return jsonify({"status": "started", "session_id": session_id})

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/partial-results", methods=["POST"])
def receive_partial_result():
    try:
        data = request.get_json()
        session_id = data.get("session_id")
        result = data.get("result")

        if not session_id or not result:
            return jsonify({"status": "error", "message": "Missing parameters"}), 400

        partial_results_store[session_id].append(result)
        return jsonify({"status": "success"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/get-results", methods=["GET"])
def get_results():
    try:
        session_id = request.args.get("session_id")
        if not session_id or not session_id.startswith("quickscan-"):
            return jsonify({"status": "error", "message": "Invalid or missing session_id"}), 400

        results = partial_results_store.get(session_id, [])
        return jsonify({
            "status": "success",
            "results": results,
            "complete": any(r.get("section") == "complete" for r in results)
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

# ========== DEEPSCAN ==========
@app.route("/deepscan", methods=["POST"])
def deepscan_entry():
    data = request.get_json()
    target = data.get("target")

    if not target:
        return jsonify({"error": "Target not provided"}), 400

    session_id = f"deepscan-{uuid.uuid4()}"
    deepscan_results_store[session_id] = []

    threading.Thread(target=deepscan_main, args=(target, session_id), daemon=True).start()
    return jsonify({"message": "DeepScan started", "session_id": session_id}), 202

@app.route("/deepscan-partial-results", methods=["POST"])
def receive_deepscan_partial_result():
    data = request.get_json()
    session_id = data.get("session_id")
    result = data.get("result")

    if not session_id or not result:
        return jsonify({"error": "Missing parameters"}), 400

    deepscan_results_store[session_id].append(result)
    return jsonify({"status": "ok"}), 200

@app.route("/get-deepscan-results/<session_id>", methods=["GET"])
def get_deepscan_results(session_id):
    if not session_id.startswith("deepscan-"):
        return jsonify({"error": "Invalid DeepScan session ID"}), 400

    results = deepscan_results_store.get(session_id, [])
    return jsonify({
        "results": results,
        "complete": any(r.get("complete") is True for r in results)
    })


@app.route("/scan", methods=["POST"])
def scan():
    data = request.get_json()
    target = data.get("target")

 
    report_path = owaspscan(target)

    # Build absolute path inside reports/ folder
    report_file = os.path.abspath(os.path.join("reports", "scan-report.html"))

    if os.path.exists(report_file):
        return send_file(
            report_file,
            as_attachment=True,
            download_name="scan-report.html",
            mimetype="text/html"
        )
    else:
        return jsonify({"error": f"Report missing at {report_file}"}), 500
    


@app.route('/chat', methods=['POST'])
def chat():
    if not request.is_json:
        return jsonify({"error": "Invalid request, JSON expected"}), 400

    data = request.get_json()
    question = data.get("question", "").strip()

    if question == "":
        return jsonify({"error": "Empty question"}), 400

    try:
        # Call your backend function to get the answer
        answer = answer_question(question)  # your function from backend code
        return jsonify({"answer": answer})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)

