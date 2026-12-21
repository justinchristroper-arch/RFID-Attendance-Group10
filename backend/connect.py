"""Local setup for the verified Group 10 board, with explicit upload consent."""
import json
import re
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, simpledialog
from serial.tools.list_ports import comports
from backend.app import key

def main():
    port, host = sys.argv[1:]
    if not any(p.device==port and (p.vid,p.pid)==(0x10c4,0xea60) for p in comports()):
        sys.exit("Board missing")
    board=next(p for p in comports() if p.device==port)
    network=subprocess.check_output(["netsh","wlan","show","interfaces"]).decode(errors="replace")
    match=re.search(r"^\s*SSID\s*:\s*(.+)$",network,re.M)
    root=tk.Tk()
    root.withdraw()
    root.attributes("-topmost",True)
    ssid=simpledialog.askstring("CampusTap · 1/2","Nama hotspot HP (2,4 GHz)",initialvalue=match[1].strip() if match else "",parent=root)
    if not ssid: return
    password=simpledialog.askstring("CampusTap · 2/2","Sandi hotspot HP",show="*",parent=root)
    if not password: return
    if not messagebox.askyesno("CampusTap · Upload",f"Pasang firmware satu hotspot di {port}?\nHotspot: {ssid}\nFirmware saat ini akan diganti. Data presensi tetap tersimpan.",parent=root):
        return
    root.destroy()
    import time
    config="constexpr int CLK=18,MI=19,MO=23,SS_PIN=5,RESET_PIN=22,GREEN=4,YELLOW=16,RED=17;\n"

    for k,v in dict(SSID=ssid,PASSWORD=password,HOST=host,KEY=key).items():
        config+=f"const char *{k}="+json.dumps(v,ensure_ascii=False)+";\n"
    Path("logs").mkdir(exist_ok=True)
    header=Path("firmware/src/local.h")
    with header.open("x",encoding="utf8") as out:
        out.write(config)
    try:
        Path("logs/flashing").touch()
        time.sleep(5)
        from datetime import datetime
        Path("backups").mkdir(exist_ok=True)
        backup=Path("backups")/datetime.now().strftime("before-upload-%Y%m%d-%H%M%S.bin")
        esp=[sys.executable,str(Path.home()/".platformio/packages/tool-esptoolpy/esptool.py"),"--chip","esp32","--port",port]
        info=subprocess.check_output(esp+["flash_id"],text=True)
        if "Detected flash size: 4MB" not in info:
            sys.exit("Expected a 4 MB ESP32")
        subprocess.run(esp+["--baud","460800","read_flash","0","0x400000",str(backup)],check=True,timeout=300)
        if backup.stat().st_size!=4194304:
            sys.exit("Backup incomplete")
        print("Backup complete. Upload approved.",flush=True)
        subprocess.run([str(Path(sys.executable).with_name("pio.exe")),"run","-d","firmware","-e","esp32dev","-t","upload","--upload-port",port],check=True)
        Path("database/hotspot").write_text(ssid,encoding="utf8")
        Path("database/reader-port").write_text(board.hwid.split(" LOCATION=")[0])
    finally:
        header.unlink(missing_ok=True)
        Path("logs/flashing").unlink(missing_ok=True)

if __name__=="__main__":
    main()
