import json
import re
import subprocess
import time
from pathlib import Path
import serial
from serial.tools.list_ports import comports

def output(*args):
    return subprocess.check_output(args,timeout=6,creationflags=subprocess.CREATE_NO_WINDOW).decode("utf8","replace")

def wifi():
    info=output("netsh","wlan","show","interfaces")
    ssid=re.search(r"^\s*SSID\s*:\s*(.+)$",info,re.M)
    name=re.search(r"^\s*(?:Name|Nama)\s*:\s*(.+)$",info,re.M)
    if not ssid or not name:
        return
    for section in re.split(r"(?m)(?=^[^\s])",output("ipconfig")):
        if not section.splitlines() or not section.splitlines()[0].strip().endswith(name[1].strip()+":"):
            continue
        ip=re.search(r"IPv4[^\n]*?:\s*([\d.]+)",section)
        if ip and not ip[1].startswith("169.254."):
            return dict(type="campus-host",ssid=ssid[1].strip(),ip=ip[1])

def watch(stop):
    marker=Path("database/reader-port")
    status=Path("logs/wifi-status.log")
    while not stop.exists():
        try:
            identity=marker.read_text().strip() if marker.exists() else ""
            ports=[p.device for p in comports() if identity and p.hwid.split(" LOCATION=")[0]==identity]
            if len(ports)==1 and not Path("logs/flashing").exists():
                with serial.Serial(ports[0],115200,timeout=.2,write_timeout=1) as link:
                    while not stop.exists() and not Path("logs/flashing").exists():
                        profile=wifi()
                        if profile and profile["ssid"]==Path("database/hotspot").read_text(encoding="utf8"):
                            link.write((json.dumps(profile,ensure_ascii=False)+"\n").encode())
                        until=time.monotonic()+3
                        while time.monotonic()<until and not stop.exists():
                            line=link.readline().decode(errors="ignore").strip()
                            if line.startswith("CampusTap link "):
                                status.write_text(line)
        except (OSError,subprocess.SubprocessError) as error:
            status.write_text(type(error).__name__)
        time.sleep(2)
