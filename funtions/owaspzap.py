import os
import subprocess

def owaspscan(target):
    reports_dir = os.path.join(os.getcwd(), "reports")
    os.makedirs(reports_dir, exist_ok=True)  # make sure it exists
    report_file = os.path.join(reports_dir, "scan-report.html")

    command = [
        "docker", "run",
        "-v", f"{reports_dir}:/zap/wrk:rw",   # mount correct folder
        "--network=host",
        "zaproxy/zap-stable",
        "zap-baseline.py",
        "-r", "scan-report.html",  # saved inside /zap/wrk
        "-t", target
    ]

    try:
        result = subprocess.run(
            command,
            check=True,
            text=True,
            capture_output=True
        )
        print("Scan completed successfully!")
        print(result.stdout)
        return report_file   # <-- this is now guaranteed path on host
    except subprocess.CalledProcessError as e:
        print(f"❌ Scan failed: {e.stderr}")
        return None
