import subprocess
import re
import llamaintegration as llam
import requests  # For sending partial results
import threading
import time

agent = llam.PentestAIAgent(model="AutoPenModel")
FLASK_ENDPOINT = "http://localhost:5000/partial-results"  # Endpoint to send partial results

def send_partial_result(session_id, result):
    """Helper function to send partial results to Flask"""
    try:
        requests.post(FLASK_ENDPOINT, json={
            "session_id": session_id,
            "result": result
        }, timeout=2)
    except Exception as e:
        print(f"Failed to send partial result: {str(e)}")

def nmap_scan(target, session_id=None):
    if target in ("198.168.1.1", "rm -rf", "127.0.0.1", "", "rm"):
        return {"error": "please enter a valid target"}
    
    command = ["nmap", target]
    try:
        result = subprocess.run(
            command,
            text=True,
            capture_output=True,
            check=True
        )
        if session_id:
            send_partial_result(session_id, {
                "section": "nmap_raw",
                "content": result.stdout
            })
        return {"result": result.stdout}
    except subprocess.CalledProcessError as e:
        return {"error": f"Scan failed (code {e.returncode}): {e.stderr}"}
    except Exception as e:
        return {"error": f"Unexpected error: {str(e)}"}

def parse_services(scan_result):
    if not scan_result:
        return {"open_ports": []}
    open_ports = re.findall(r"(\d+)/tcp\s+open\s+([^\n]+)", scan_result)
    return {"open_ports": open_ports}

def run_nikto(target, port, session_id=None):
    try:
        command = ["nikto", "-h", target, "-Tuning", "123bde", "-p", str(port)]
        result = subprocess.run(command, capture_output=True, text=True)
        if session_id and result.stdout:
            send_partial_result(session_id, {
                "section": "nikto_raw",
                "content": result.stdout,
                "port": port
            })
        return {"result": result.stdout}
    except Exception as e:
        return {"error": f"Nikto failed: {str(e)}"}

def run_ai_analysis(prompt, session_id, section_name, port=None):
    """Run AI analysis fully and send result once"""
    analysis_content = ""
    for chunk in agent.query(prompt, stream=True):
        analysis_content += chunk

    result = {
        "section": section_name,
        "content": analysis_content,
        "done": True
    }
    if port:
        result["port"] = port

    if session_id:
        send_partial_result(session_id, result)

    return analysis_content

def main(target, session_id=None):
    if not target:
        return {"error": "No target specified"}
    
    output = []
    
    # --- Nmap scan ---
    scan_result = nmap_scan(target, session_id)
    if "error" in scan_result:
        return {"error": scan_result["error"]}
    
    output.append({"section": "nmap_raw", "content": scan_result["result"]})
    
    # --- AI Analysis of Nmap ---
    nmap_prompt = f"""Analyze this Nmap scan and:
1. List open ports and running services
2. Identify potential vulnerabilities
3. Recommend next steps
Each step should have its appropriate title.
Scan results:
{scan_result["result"]}"""
    
    if session_id:
        # Run AI analysis synchronously and send full result once
        run_ai_analysis(nmap_prompt, session_id, "nmap_analysis")
    else:
        nmap_analysis = ""
        for chunk in agent.query(nmap_prompt, stream=True):
            nmap_analysis += chunk
        output.append({"section": "nmap_analysis", "content": nmap_analysis})
    
    # --- Web scans (Nikto) ---
    services = parse_services(scan_result["result"])
    web_ports = [port for port, _ in services["open_ports"] 
                 if int(port) in {80, 443, 8000, 8080}]
    
    if web_ports:
        if session_id:
            send_partial_result(session_id, {
                "section": "web_start",
                "content": "Web ports detected. Running web scans..."
            })
        output.append({"section": "web_start", "content": "Web ports detected. Running web scans..."})
        
        for port in web_ports:
            nikto_result = run_nikto(target, port, session_id)
            if "error" in nikto_result:
                result = {"section": "nikto_error", "content": nikto_result["error"], "port": port}
                if session_id:
                    send_partial_result(session_id, result)
                output.append(result)
                continue
            
            result = {"section": "nikto_raw", "content": nikto_result["result"], "port": port}
            if session_id:
                send_partial_result(session_id, result)
            output.append(result)
            
            nikto_prompt = f"""Analyze these Nikto findings for {target}:{port}:
1. List critical vulnerabilities
2. Suggest exploitation methods
3. Provide remediation advice

Results:
{nikto_result["result"]}"""
            
            if session_id:
                # Run AI analysis synchronously and send full result once
                run_ai_analysis(nikto_prompt, session_id, "nikto_analysis", port)
            else:
                nikto_analysis = ""
                for chunk in agent.query(nikto_prompt, stream=True):
                    nikto_analysis += chunk
                output.append({
                    "section": "nikto_analysis",
                    "content": nikto_analysis,
                    "port": port
                })

    if session_id:
        send_partial_result(session_id, {
            "section": "complete",
            "content": "Scan completed"
        })
    output.append({"section": "complete", "content": "Scan completed"})

    return {"results": output}

