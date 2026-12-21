"""Open the local hotspot installer for the verified CampusTap board."""
import sys
from serial.tools.list_ports import comports
from backend.network import wifi
from backend import connect

def main():
    ports=[p.device for p in comports() if (p.vid,p.pid)==(0x10c4,0xea60)]
    if len(ports)!=1:
        sys.exit("Hubungkan satu ESP32 CP2102 sebelum upload.")
    profile=wifi()
    if not profile:
        sys.exit("Hubungkan laptop ke hotspot 2,4 GHz dahulu.")
    sys.argv=[sys.argv[0],ports[0],profile["ip"]]
    connect.main()

if __name__=="__main__":
    main()
