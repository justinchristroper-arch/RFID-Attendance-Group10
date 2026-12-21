# Implementasi dan verifikasi

```mermaid
flowchart LR
 A["Perception · Kartu 13,56 MHz"] --> B["RC522"]
 B -->|SPI| C["ESP32"]
 C --> D["Transport · Wi-Fi HTTP JSON"]
 D --> E["Processing · FastAPI"]
 E <--> F[(SQLite)]
 E -->|hasil| C
 C -->|GPIO| G["LED hijau, kuning, merah"]
 H["Application · Dashboard"] -->|GET /state setiap 1,5 s| E
```

## Diagram blok dan skema listrik

![Diagram blok CampusTap](diagram-blok.png)

![Skema listrik CampusTap](skema-listrik.png)

## Pemeriksaan perangkat

Prototipe menggunakan ESP32-D0WD-V3, flash 4 MB, CP2102 dan RC522 melalui SPI.

| Komponen | Referensi terdahulu | Terverifikasi fisik |
|---|---|---|
| SCK / MISO / MOSI | 18 / 19 / 23 | UID terbaca |
| SDA atau SS / RST | 5 / 22 | Dikonfirmasi pengguna, boot berhasil |
| VCC / GND RC522 | 3,3 V / GND | Dikonfirmasi pengguna, belum diukur |
| Hijau | 4 | Lulus uji visual |
| Kuning / merah | 16 (RX2) / 17 (TX2) | Lulus uji visual |
| Buzzer aktif | 21 | Tidak terdengar pada 95 ms dan 1 detik. GPIO21 tidak digunakan firmware absensi |

Diagram pengguna 14 Desember menunjukkan IRQ kosong, tiga resistor LED 220 atau 330 ohm dan penggerak buzzer NPN melalui resistor basis 1 kiloohm. Foto menunjukkan LED daya reader menyala. Jalur kabel, tipe transistor dan urutan kaki belum dapat dipastikan. Daftar belanja mencantumkan buzzer aktif. Jangan mengaktifkan jalur buzzer sebelum memeriksa penggeraknya.

Build diagnostik terpisah dengan perintah `.venv\Scripts\pio run -d firmware -e reader_check` hanya memakai pin RC522 sesuai tabel. Kompilasi tidak menulis ke perangkat. Setelah verifikasi pin dan persetujuan upload, periksa VersionReg dan dua kali pembacaan kartu yang sama di 115200 baud. Angkat kartu di antara percobaan. Ulangi dengan gantungan biru dan cek UID berbeda. Mode ini tidak mengirim absensi atau mengendalikan LED dan buzzer.

Cabut USB dan semua sumber daya sebelum menelusuri kabel. Pastikan ground bersama, resistor seri per LED, polaritas aktif tinggi sesuai diagram. Nilai dalam blok UNCONFIGURED hanya untuk kompilasi. Build itu berhenti sebelum mengaktifkan GPIO. hardware.h mengelola SPI, pembacaan UID dan LED. main.cpp mengatur Wi-Fi dan keputusan berdasarkan respons. Kuning tetap berarti siap, kuning berkedip berarti pendaftaran, tiga kedipan kuning saat terdaftar, hijau satu detik saat diterima, merah satu detik saat ditolak, merah dan kuning bergantian saat gangguan. Status reader memeriksa register versi, bukan bukti kartu terbaca.

## Kontrak REST

Pada uji COM3, enam pembacaan kartu putih dan tujuh pembacaan gantungan biru menghasilkan dua UID berbeda, masing-masing konsisten sepanjang empat byte. Tidak ada data mahasiswa yang didaftarkan. Build led_check mempertahankan pembacaan kartu sambil menyalakan hijau, kuning, merah dan mematikan semua LED secara bergantian setiap dua detik. GPIO21 tidak digunakan dalam uji ini.

Dashboard lokal memakai GET /health dan /state. POST lokal memerlukan X-Campus bernilai 1. Semua isi permintaan berupa JSON. Konflik menghasilkan HTTP 409, input tidak valid 422, dan akses ditolak 403.

| POST | Isi dan hasil |
|---|---|
| /students | name dan nim unik sebagai teks |
| /sessions | course untuk membuka sesi |
| /close/{sid} | menutup sesi dengan ID tersebut |
| /enroll/{nim}, /cancel | siapkan atau batalkan registrasi |
| /cards/{uid}/enable atau /disable | atur izin UID terdaftar |
| /heartbeat | device dan reader, hasil ready atau register |
| /tap | device, reader, uid heksadesimal 8, 14 atau 20 karakter |

Dua endpoint perangkat memakai X-Key dari database/device.key. Hasil tap pada properti result berupa accepted, duplicate, closed, unknown, registered, card_taken, disabled atau reader_error. Tidak ada pengiriman ulang otomatis. Heartbeat setiap 5 detik dan kedaluwarsa setelah 16 detik. Dashboard memuat hingga 60 peristiwa terakhir dan seluruh riwayat absensi. Sistem dirancang untuk satu reader dan operator lokal.

## Tanya jawab dan pengujian

Mengapa dua tap bersamaan aman? Transaksi BEGIN IMMEDIATE mengurutkan perubahan. Kunci gabungan session dan nim pada records mencegah dua kehadiran walaupun mahasiswa memiliki beberapa kartu. Indeks unik parsial membatasi sesi terbuka. Lihat [skema SQL](../backend/schema.sql). Pendaftaran diproses sebelum absensi dalam transaksi yang sama. UID mengidentifikasi kartu dan tidak membuktikan identitas pemegang.

- Lulus pada laptop ini — SETUP, START, STOP, DIAGNOSTIC, kompilasi PlatformIO tanpa konfigurasi, deteksi chip dan pembacaan flash.
- Lulus dengan database sementara — .venv\Scripts\python -m pytest -q menguji input, sesi ganda, registrasi, kartu nonaktif, delapan tap bersamaan, dua mahasiswa, kartu asing, penutupan dan riwayat.
- Lulus di Edge — .venv\Scripts\python -m tests.browser menguji formulir, aktivasi kartu, pembaruan otomatis, server terputus dan pulih, pencarian dan lebar layar 375 piksel.
- Lulus — upload reader_check COM3, verifikasi hash dan pembacaan UID 4 byte berulang meski VersionReg 0x82 tidak dikenali library.
- Lulus — firmware absensi tanpa buzzer, koneksi Wi-Fi pada port 8765 dan heartbeat HTTP 200 setelah restart ESP32.
- Tertunda — respons indikator terhadap hasil absensi dan putus Wi-Fi. Jalankan skenario README dengan dua kartu nyata, ulangi sesudah restart dan periksa riwayat sebelum menyatakan siap demo.

### Uji perangkat 14 Desember 2026

Kartu putih terdaftar lewat ESP32. Tap tanpa sesi menghasilkan closed. Sesi uji #2 menerima satu kehadiran pukul 23.02.28 WIB. Tap ulang menghasilkan duplicate dan gantungan biru menghasilkan unknown. Jumlah kehadiran tetap satu. Setelah sesi ditutup lewat Edge, filter Records untuk sesi #2 masih menampilkan kehadiran itu. Gantungan biru sengaja belum dipasangkan. Uji dua mahasiswa baru lulus pada database sementara.
POST /restart/{sid} menerima course. Dalam satu transaksi, server menutup sesi aktif yang sesuai dan membuka sesi baru. Konflik sesi atau pendaftaran yang belum selesai menghasilkan HTTP 409.

### Perubahan pemilik kartu

POST /ownership/{uid} menerima owner (NIM saat ini) dan target (NIM penerima atau null untuk melepas kartu). Server memeriksa pemilik lama dalam transaksi yang sama dengan perubahan. Jika pendaftaran sedang aktif, pemilik sudah berubah, atau penerima tidak valid, server mengembalikan 409. Pelepasan mengosongkan relasi pemilik dan mempertahankan referensi UID pada records. Rekap menggunakan NIM saat kehadiran dicatat.
