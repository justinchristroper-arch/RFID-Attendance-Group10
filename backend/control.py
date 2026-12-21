import sys, time, subprocess, webbrowser, json, socket
from pathlib import Path
from urllib.request import urlopen
import uvicorn
from serial.tools.list_ports import comports

url="http://127.0.0.1:8765"
logs=Path("logs")
logs.mkdir(exist_ok=True)
stop=logs/"stop.request"
def healthy():
    try:
        with urlopen(url+"/health",timeout=1) as r:
            return json.load(r)["service"]=="CampusTap"
    except Exception:
        return False

def main(action):
    if action=="serve":
        import threading
        from backend.network import watch as follow_wifi
        threading.Thread(target=follow_wifi,args=(stop,),daemon=True).start()
        server=uvicorn.Server(uvicorn.Config("backend.app:app",host="0.0.0.0",port=8765))
        def watch():
            while not stop.exists(): time.sleep(.3)
            server.should_exit=True
        threading.Thread(target=watch,daemon=True).start()
        server.run()
    elif action=="START":
        if not healthy():
            with socket.socket() as s:
                if s.connect_ex(("127.0.0.1",8765))==0: sys.exit("Port 8765 is busy. Close the conflicting application.")
            stop.unlink(missing_ok=True)
            with open(logs/"server.log","a") as out:
                proc=subprocess.Popen([sys.executable,"-m","backend.control","serve"],stdout=out,stderr=out,stdin=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
            for _ in range(80):
                if healthy(): break
                if proc.poll()!=None: break
                time.sleep(.25)
            if not healthy(): sys.exit("Startup failed. Check logs/server.log")
        print(url)
        webbrowser.open(url)
    elif action=="STOP":
        if healthy():
            stop.touch()
            for _ in range(40):
                time.sleep(.25)
                if not healthy(): break
            if healthy(): sys.exit("Shutdown pending. Check logs/server.log")
        print("CampusTap stopped")
    elif action=="DIAGNOSTIC":
        print("CampusTap",url,"healthy:",healthy())
        print("IPv4",socket.gethostbyname_ex(socket.gethostname())[2])
        print("USB", [str(p) for p in comports()])
        print("Database exists:",Path("database/campus.sqlite").exists())
        print("Firmware configured:",Path("firmware/src/local.h").exists())

if __name__=="__main__": main(sys.argv[1])
