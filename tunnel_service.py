"""
VendoX Tunnel Supervisor & Keep-Alive Daemon
Maintains a persistent, auto-reconnecting public HTTPS tunnel for VendoX.
"""

import subprocess
import time
import re
import sys
import os
import urllib.request

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass

LOCAL_SERVER_URL = "http://127.0.0.1:8000"

def check_local_server():
    try:
        req = urllib.request.Request(f"{LOCAL_SERVER_URL}/health", headers={"User-Agent": "VendoX-Monitor"})
        with urllib.request.urlopen(req, timeout=3) as response:
            return response.status == 200
    except Exception:
        return False

def start_tunnel():
    print("[VendoX Supervisor] Initializing public cloud tunnel via localhost.run...")
    cmd = [
        "ssh",
        "-o", "StrictHostKeyChecking=no",
        "-o", "ServerAliveInterval=15",
        "-o", "ServerAliveCountMax=3",
        "-o", "ExitOnForwardFailure=yes",
        "-R", "80:127.0.0.1:8000",
        "nokey@localhost.run"
    ]
    
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        universal_newlines=True
    )
    
    tunnel_url = None
    url_pattern = re.compile(r"https://[a-zA-Z0-9\.\-]+\.lhr\.life")
    
    start_time = time.time()
    while time.time() - start_time < 20:
        line = proc.stdout.readline()
        if not line and proc.poll() is not None:
            break
        if line:
            print(f"[Tunnel Log] {line.strip()}")
            match = url_pattern.search(line)
            if match:
                tunnel_url = match.group(0)
                break
    
    return proc, tunnel_url

def main():
    print("=" * 60)
    print("  VendoX High-Availability Tunnel & Local Server Supervisor")
    print("=" * 60)
    
    while True:
        if not check_local_server():
            print("[Warning] Local server on port 8000 is not responding. Waiting...")
            time.sleep(2)
            continue
        
        proc, url = start_tunnel()
        if url:
            print("\n" + "=" * 60)
            print(f"  🚀 VENDOX IS LIVE AT: {url}")
            print(f"  🏠 LOCAL ACCESS:      {LOCAL_SERVER_URL}")
            print("=" * 60 + "\n")
            
            with open("LIVE_URL.txt", "w", encoding="utf-8") as f:
                f.write(url)
            
            # Keepalive loop
            while proc.poll() is None:
                time.sleep(10)
                try:
                    req = urllib.request.Request(f"{url}/health", headers={"User-Agent": "VendoX-KeepAlive"})
                    with urllib.request.urlopen(req, timeout=8) as r:
                        if r.status != 200:
                            print(f"[Keepalive] Non-200 status: {r.status}")
                except Exception as e:
                    print(f"[Keepalive Ping Notice] {e}")
        
        print("[Supervisor] Tunnel disconnected. Re-establishing in 3 seconds...")
        if proc:
            proc.kill()
        time.sleep(3)

if __name__ == "__main__":
    main()
