import os
import subprocess

   

def owaspscan(target):
  command = [
    "docker", "run",
    "-v", f"{os.getcwd()}:/zap/wrk/:rw",
    "--network=host",
    "zaproxy/zap-stable",
    "zap-baseline.py",
    "-r", "scan-report.html",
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
  except subprocess.CalledProcessError as e:
    print(f"Scan failed with error: {e.stderr}")


target=input(print("enter the target:\n" ))
scan_result=owaspscan(target)
