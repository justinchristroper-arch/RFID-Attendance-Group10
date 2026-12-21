# CampusTap

Bina Nusantara University · Embedded Systems · Group 10  
CampusTap mencatat kehadiran mahasiswa melalui kartu RFID. ESP32 mengirim UID melalui Wi-Fi ke FastAPI. SQLite mencegah presensi ganda per sesi dan dashboard menampilkan hasil secara otomatis.

![Tampilan dashboard dengan data uji](documentation/dashboard.png)

## Diagram blok dan skema listrik

![Diagram blok CampusTap](documentation/diagram-blok.png)

![Skema listrik CampusTap](documentation/skema-listrik.png)

## Persiapan pertama

1. Gunakan Windows dengan Python 3.10, Git, driver CP210x dan koneksi internet untuk instalasi. Unduh atau clone repository ini, lalu jalankan SETUP.bat.
2. Untuk melihat dashboard saja, jalankan START.bat. Database kosong dan kunci perangkat dibuat otomatis di laptop.
3. Untuk demo fisik, cek [tabel pin ESP32 dan RC522](documentation/technical.md), sambungkan satu ESP32 DevKit 4 MB dengan USB dan hubungkan laptop ke hotspot 2,4 GHz. Jalankan FLASH_ESP32.bat hanya saat perlu memasang firmware. Masukkan nama dan sandi hotspot di dialog lokal. Setelah konfirmasi, launcher mencadangkan flash sebelum mengganti firmware. Jangan cabut USB selama proses ini.
4. Jalankan START.bat dan tunggu **Alat online**. Untuk pemakaian berikutnya cukup gunakan jaringan yang sama dan START.bat.

## Pengujian

Jalankan `.venv\Scripts\python -m pytest -q` untuk menguji API dan `.venv\Scripts\python -m tests.browser` untuk menguji dashboard menggunakan Microsoft Edge. Keduanya menggunakan database uji. Gambar di atas memakai data simulasi.

## Demo dan pengaturan kartu

1. Setelah upload firmware absensi, hubungkan laptop dan ESP32 ke jaringan yang sama. Jalankan START.bat dan tunggu Alat online.
2. Buka Mahasiswa. Masukkan nama dan NIM, klik Tambah mahasiswa lalu Daftarkan kartu. Pastikan nama pada pemberitahuan benar. Tempelkan satu kartu dan angkat. Tunggu Kartu terdaftar dan cek UID di baris mahasiswa. Ulangi untuk mahasiswa kedua. Mode ini berlaku untuk tap berikutnya, termasuk setelah restart. Batal membatalkannya. Kartu yang sudah terdaftar menghasilkan Kartu sudah terpakai dan mode berakhir.
3. Pada Mahasiswa klik Nonaktifkan untuk kartu pertama. Di Presensi masukkan Embedded Systems dan kelas, lalu Mulai sesi. Tap kartu pertama. Aktivitas harus menampilkan Kartu nonaktif dan jumlah hadir tidak bertambah.
4. Klik Aktifkan, tap ulang, periksa Hadir dan waktu WIB di Rekap. Tap lagi untuk Sudah hadir. Kartu mahasiswa kedua harus menambah jumlah menjadi dua. Coba kartu yang belum terdaftar untuk Kartu belum terdaftar.
5. Untuk mengulang atau berpindah kelas, pilih **Sesi baru**. Pertahankan nama kelas atau ketik kelas lain, lalu pilih **Mulai sesi baru**. Hitungan kembali ke nol dan rekap sebelumnya tetap tersimpan.
6. Klik Akhiri sesi, lalu tap kartu aktif untuk Sesi belum dibuka. Buka Sesi kelas dan Rekap, pilih sesi dan cari NIM. Menonaktifkan kartu mempertahankan riwayat dan tidak membatalkan absensi yang sudah dicatat.

**Terbaca dan diterima berbeda.** Nonaktifkan menolak UID di server. Kartu masih memancarkan respons ke reader. Jika tidak ada peristiwa baru, cek Perangkat, log serial 115200, jaringan, dan kartu 13,56 MHz yang kompatibel dengan RC522. Angkat kartu sebelum tap ulang. Bila koneksi hilang setelah tap, periksa Rekap sebelum mencoba lagi.

## Perangkat dan jaringan

Untuk demo cukup hubungkan laptop ke hotspot yang dikonfigurasi (2,4 GHz), colok ESP32 lewat kabel data USB, lalu jalankan START.bat. Tunggu Alat online sebelum tap. CampusTap hanya meneruskan alamat laptop saat tersambung ke yang dikonfigurasi. Tunggu LED kuning stabil. Tutup monitor serial lain agar port serial tersedia.

Gunakan hotspot pribadi 2,4 GHz yang mengizinkan komunikasi antarklien bila jaringan kampus memblokirnya. Server mengirim nama jaringan aktif dan IPv4 laptop lewat USB. Heartbeat dan absensi tetap menggunakan Wi-Fi. Jika nama atau sandi jaringan berubah, gunakan FLASH_ESP32.bat untuk mengisi ulang profil hotspot pada board yang sama. Cadangan flash disimpan di folder backups. Jangan bagikan backups, database, firmware/.pio atau local.h. HTTP tanpa enkripsi ditujukan untuk jaringan demo tepercaya. Jika perlu, batasi aturan masuk TCP 8765 ke IP ESP32 dan profil Private. Belum ada aturan khusus yang dibuat. Jika port terpakai, periksa logs/server.log dan aplikasi pemilik port. Jangan menghentikan proses lain secara paksa.

Lihat [arsitektur, API dan hasil uji](documentation/technical.md).

## Mengganti kartu atau pemilik

Di menu **Mahasiswa**, tambahkan mahasiswa tujuan terlebih dahulu. Pilih **Pindahkan kartu** pada pemilik lama, pilih nama dan NIM penerima, lalu konfirmasi. Status aktif atau nonaktif kartu tetap sama.

Pilih **Lepas kartu** jika kartu belum memiliki pemilik baru. Setelah dilepas, kartu tidak bisa mencatat kehadiran sampai didaftarkan kembali. Untuk memasangkan kartu pengganti, pilih **Daftarkan kartu** pada baris mahasiswa yang sesuai dan tap sekali. Riwayat lama tetap tercatat atas nama mahasiswa semula.
