from playwright.sync_api import sync_playwright
from backend import app as a
import tempfile, threading, uvicorn, time, httpx
from pathlib import Path
with tempfile.TemporaryDirectory() as folder, sync_playwright() as p:
    a.db=Path(folder)/"browser.db"
    a.initialize()
    server=uvicorn.Server(uvicorn.Config(a.app,port=18765,log_level="error"))
    thread=threading.Thread(target=server.run,daemon=True)
    thread.start()
    for _ in range(100):
        if server.started: break
        time.sleep(.05)
    browser=p.chromium.launch(channel="msedge")
    page=browser.new_page(viewport={"width":1150,"height":780})
    errors=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    url="http://127.0.0.1:18765"
    page.set_default_timeout(6000)
    page.goto(url)
    page.wait_for_selector("#sessions")
    page.screenshot(path="desk.png")
    def restart():
        global server,thread
        server.should_exit=True
        thread.join()
        server=uvicorn.Server(uvicorn.Config(a.app,port=18765,log_level="error"))
        thread=threading.Thread(target=server.run,daemon=True)
        thread.start()
        for _ in range(100):
            if server.started: break
            time.sleep(.05)
    def click(label):page.get_by_role("button",name=label,exact=True).click()
    page.fill("#sessions [name=course]","Lab")
    click("Mulai sesi")
    page.wait_for_selector("text=Akhiri sesi")
    click("Mahasiswa")
    page.fill("[name=name]","Test Student")
    page.fill("[name=nim]","01")
    click("Tambah mahasiswa")
    click("Daftarkan kartu")
    page.wait_for_selector("text=Batal")
    def tap():
        return httpx.post(url+"/tap",headers={"x-key":a.key},json={"uid":"00112233","device":"test"}).json()["result"]
    assert tap()=="registered"
    click("Nonaktifkan")
    page.wait_for_selector("text=Aktifkan",state="visible")
    assert tap()=="disabled"
    click("Aktifkan")
    page.get_by_role("button",name="Nonaktifkan",exact=True).wait_for()
    click("Presensi")
    assert tap()=="accepted"
    page.wait_for_selector(".tag:text-is('Hadir')")
    server.should_exit=True
    thread.join()
    page.wait_for_selector("text=Server terputus")
    restart()
    page.wait_for_selector("text=Alat online")
    page.reload()
    page.wait_for_selector(".tag:text-is('Hadir')")
    click("Sesi baru")
    page.fill("#transition input","Lab B")
    click("Mulai sesi baru")
    page.wait_for_selector("text=Lab B")
    assert tap()=="accepted"
    assert tap()=="duplicate"
    click("Akhiri sesi")
    click("Ya, akhiri")
    page.wait_for_selector("#sessions")
    for label in ["Aktivitas","Perangkat","Sesi kelas","Rekap"]:click(label)
    page.fill("#query","01")
    assert page.locator("tbody tr").count()==2
    page.select_option("#filter","1")
    page.wait_for_selector("text=Test Student")
    click("Mahasiswa")
    page.fill("[name=name]","Other Student")
    page.fill("[name=nim]","02")
    click("Tambah mahasiswa")
    page.get_by_text("Other Student",exact=True).wait_for()
    click("Pindahkan kartu")
    page.select_option("#ownership select","02")
    click("Konfirmasi pemindahan")
    page.locator("tbody tr").filter(has_text="Other Student").get_by_text("00112233").wait_for()
    click("Lepas kartu")
    click("Ya, lepas kartu")
    page.locator("tbody code").wait_for(state="hidden")
    assert tap()=="unknown"
    page.locator("tbody tr").filter(has_text="Test Student").get_by_text("Daftarkan kartu").click()
    page.locator("#mode button").wait_for()
    assert tap()=="registered"
    click("Rekap")
    assert page.locator("tbody tr").filter(has_text="Test Student").count()==2
    page.set_viewport_size({"width":375,"height":740})
    click("Presensi")
    assert page.evaluate("document.documentElement.scrollWidth<=375")
    assert not errors,errors
    browser.close()
    server.should_exit=True
    thread.join()
    print("Browser passed")
