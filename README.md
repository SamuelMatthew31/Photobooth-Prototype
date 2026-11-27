# LocalBooth Pro — Localhost DSLR Photobooth, Extended Display & Borderless Print System

**Versi Aplikasi:** `v17_large_preview_strict_usb`  
**Platform:** Windows 10 / Windows 11 (Localhost Offline-First)  
**Arsitektur:** Python Standard Library Backend (`server.py`) + Single-Page Application Frontend (`index.html`)

---

## Ringkasan Eksekutif

**LocalBooth Pro** adalah aplikasi photobooth berbasis web lokal (*localhost*) yang dirancang menyerupai alur kerja perangkat lunak komersial seperti *DSLRBooth*. Aplikasi ini memisahkan jalur **Live View** (melalui HDMI Capture Card / Webcam) dari jalur **Pengambilan Gambar Utama** (melalui pemicuan *shutter* fisik kamera DSLR/Mirrorless via kabel data USB), sehingga foto yang dihasilkan memiliki resolusi penuh sensor kamera (bukan tangkapan layar/*screenshot* video).

Selain pemotretan, sistem ini menyediakan layar kedua (*Extended Display*) untuk tamu, deteksi otomatis area transparan pada desain frame PNG, kompositor cetak beresolusi **300 DPI** untuk berbagai ukuran kertas foto, pencetakan langsung tanpa margin (*borderless*) ke printer Windows, serta ekspor otomatis ke USB Flashdisk melalui File Explorer.

---

# BAGIAN I — PRODUCT REQUIREMENTS DOCUMENT (PRD)

## 1. Latar Belakang & Masalah yang Diselesaikan

1. **Kualitas Foto Terbatas pada Screenshot Video:** Aplikasi photobooth berbasis browser standar umumnya hanya mengambil *frame* dari aliran video (*webcam* atau *HDMI capture card* 720p/1080p) sehingga hasil cetak kurang tajam. LocalBooth Pro mengatasi ini dengan memicu *shutter* fisik kamera lewat USB dan mengambil file JPEG asli langsung dari sensor kamera.
2. **Ketergantungan Internet & Lisensi Cloud:** Acara (*event*) sering berlangsung di lokasi dengan koneksi internet tidak stabil. Seluruh pemrosesan gambar, antarmuka tamu, dan pencetakan berjalan 100% secara lokal di komputer tanpa layanan *cloud*.
3. **Konfigurasi Layout Frame Manual yang Rumit:** Operator tidak perlu mengukur koordinat piksel secara manual. Sistem memindai lubang transparan pada file frame PNG yang diunggah dan otomatis mengatur jumlah jepretan serta tata letak kamera.
4. **Distribusi Softcopy Cepat:** Tamu atau panitia acara sering meminta salinan digital secara instan. Sistem menyediakan penyimpanan otomatis langsung ke folder USB Flashdisk setiap kali sesi foto selesai.

## 2. Persona Pengguna

* **Operator Booth (Admin):** Mengatur sumber kamera, mengunggah desain frame acara, memilih ukuran kertas serta printer, memantau preview hasil cetak, dan mengelola penyimpanan ke flashdisk.
* **Tamu Acara (Guest):** Melihat tampilan *live preview* (cermin/mirror) pada layar kedua (*Extended Display*), mengikuti hitung mundur (*countdown*), melihat konfirmasi foto tercapture, dan melihat hasil akhir berbingkai.

## 3. Kebutuhan Fungsional (Functional Requirements)

| ID | Fitur Utama | Deskripsi Kebutuhan Sistem |
| :--- | :--- | :--- |
| **FR-01** | **Strict Physical USB Camera Shutter** | Memicu *shutter* fisik kamera DSLR/Mirrorless melalui kabel USB menggunakan **digiCamControl** atau **Windows Image Acquisition (WIA)** dan mentransfer file foto asli beresolusi penuh tanpa *fallback* diam-diam ke *screenshot* video. |
| **FR-02** | **Dual-Screen Extended Display** | Membuka jendela layar tamu terpisah (`?mode=display`) yang tersinkronisasi secara *real-time* untuk *live view*, hitung mundur visual, indikator progres slot foto, dan tayangan hasil akhir (*result showcase*). |
| **FR-03** | **Auto-Detect Transparent Frame Spots** | Mendeteksi secara otomatis jumlah, posisi, dan dimensi area transparan (atau *white-key*) pada template frame PNG untuk menentukan jumlah foto dalam satu sesi (`1 spot = 1 foto` atau mode `Twin-Strip`). |
| **FR-04** | **Auto-Fit Camera Viewport** | Menyesuaikan ukuran dan posisi tampilan kamera secara otomatis agar pas ke dalam lubang transparan frame pada layar *preview* maupun layar tamu. |
| **FR-05** | **300 DPI Multi-Format Paper Compositor** | Menyusun foto dan frame ke dalam kanvas cetak **300 DPI** untuk ukuran **4R Landscape/Portrait**, **2R Photostrip**, **Photocard (5.5×8.5 cm)**, **3R**, **5R**, **Square**, **A4**, maupun ukuran **Custom (cm)** dengan mode *anti-potong frame* (`full_bleed_smart`), `twin_2up`, dan `grid_4up`. |
| **FR-06** | **Large Preview & Zoom Lightbox** | Menampilkan preview hasil frame lengkap beresolusi tinggi di panel operator lengkap dengan modal perbesaran layar penuh (*Zoom Lightbox*) dan garis bantu potong (*Cut Guide*). |
| **FR-07** | **Direct Borderless Windows Printing** | Mendeteksi seluruh printer yang terinstal di Windows dan mencetak hasil akhir tanpa margin tepi (`0 mm`) dengan dukungan cetak otomatis setelah sesi selesai atau melalui modal konfirmasi. |
| **FR-08** | **USB Flashdisk Auto-Export** | Menghubungkan folder pada USB Flashdisk melalui dialog File Explorer atau *Drag & Drop*, lalu menyimpan file cetak berbingkai dan/atau seluruh foto satuan secara otomatis setiap selesai sesi. |

## 4. Kebutuhan Non-Fungsional (Non-Functional Requirements)

* **Zero External Python Dependencies:** Backend berjalan murni menggunakan pustaka standar Python 3 tanpa memerlukan `pip install` paket pihak ketiga.
* **Offline-First & Privasi Data:** Seluruh foto mentah (`captures_raw/`) dan hasil olahan diproses di memori lokal dan penyimpanan perangkat operator.
* **Sinkronisasi Latensi Rendah:** Komunikasi antar jendela operator dan layar tamu berjalan di bawah `50 ms` melalui memori browser lokal.
* **Presisi Cetak 300 DPI:** Konversi dimensi fisik sentimeter/milimeter ke piksel kanvas dijaga pada standar cetak foto `300 DPI` (`(cm / 2.54) * 300`).

## 5. Alur Kerja Pengguna (End-to-End User Flow)

1. **Persiapan Perangkat:** Operator menghubungkan kabel **USB Data** kamera (mode PTP/MTP) untuk *shutter*, kabel **HDMI Capture Card** (opsional) untuk *live view* 60fps, serta printer foto ke laptop Windows.
2. **Konfigurasi Sesi:** Operator menjalankan `python server.py`, membuka `http://localhost:8080`, mengunggah desain frame PNG, memilih ukuran kertas, dan membuka jendela **Extended Display** ke monitor tamu.
3. **Eksekusi Sesi Foto:** Operator menekan **MULAI SESI FOTO**. Sistem menjalankan *countdown*, memicu *shutter* fisik kamera via USB untuk setiap spot transparan, menampilkan tanda **TERCAPTURE!**, dan menyusun hasil akhir.
4. **Output & Distribusi:** Sistem otomatis menyimpan file ke folder USB Flashdisk (jika aktif) dan menampilkan pratinjau cetak atau langsung mengirim perintah cetak *borderless* ke printer.

---

# BAGIAN II — TECHNICAL DOCUMENTATION

## 1. Arsitektur Sistem

```text
+-----------------------------------------------------------------------------------+
|                        BROWSER CLIENT (index.html - Port 8080)                    |
|                                                                                   |
|  +-----------------------------------+       +---------------------------------+  |
|  |   Operator Console (Main Tab)     |       |   Extended Display (?mode=display)|
|  | - Live View (WebRTC getUserMedia) |======>| - Guest Mirror Live View        |  |
|  | - BFS Spot Detector (Canvas 2D)   | sync  | - SVG Ring Countdown & HUD      |  |
|  | - 300 DPI Print Compositor        |       | - Capture Confirmation Badge    |  |
|  | - File System Access (USB Export) |       | - Final Framed Showcase         |  |
|  +-----------------+-----------------+       +---------------------------------+  |
+--------------------|--------------------------------------------------------------+
                     | HTTP REST API (JSON + Base64 JPEG)
                     v
+-----------------------------------------------------------------------------------+
|                    PYTHON LOCAL SERVER (server.py - 127.0.0.1:8080)               |
|                    ThreadingHTTPServer (Multi-threaded Request Handler)           |
|                                                                                   |
|  +-----------------------------------+       +---------------------------------+  |
|  |     USB Camera Shutter Bridge     |       |   Windows Borderless Print      |  |
|  | 1. digiCamControl (CLI / Remote)  |       | - PowerShell + .NET System.     |  |
|  | 2. Windows WIA (COM DeviceManager)|       |   Drawing.Printing.PrintDocument|  |
|  +-----------------+-----------------+       +----------------+----------------+  |
+--------------------|------------------------------------------|-------------------+
                     | USB PTP/MTP                              | Windows Print Spooler
                     v                                          v
          [ Kamera DSLR / Mirrorless ]                   [ Photo Printer ]
          (Menyimpan ke captures_raw/)               (Cetak Tanpa Margin 0mm)
```

## 2. Struktur Direktori & Penjelasan File

```text
DLSRBOOTH_COPY/
├── server.py          # Backend HTTP server lokal, jembatan shutter USB kamera, & layanan print Windows
├── index.html         # Antarmuka lengkap (Operator UI, Extended Display, Compositor 300 DPI, & USB Export)
├── README.md          # Dokumentasi produk (PRD) dan spesifikasi teknis sistem
└── captures_raw/      # Direktori otomatis tempat menyimpan file JPEG mentah resolusi asli dari kamera USB
```

### Rincian Peran Setiap File

1. **`server.py` (Backend Hardware Bridge)**
   * Dibangun di atas modul standar Python [`http.server.ThreadingHTTPServer`](https://docs.python.org/3/library/http.server.html) dan [`subprocess`](https://docs.python.org/3/library/subprocess.html) agar mampu melayani permintaan statis (`index.html`) sekaligus mengeksekusi perintah perangkat keras secara konkuren tanpa memblokir UI.
   * **Jalur Shutter digiCamControl:** Mendukung dua mode secara otomatis—menggunakan `CameraControlCmd.exe` saat aplikasi GUI tertutup, atau beralih otomatis ke `CameraControlRemoteCmd.exe` apabila `CameraControl.exe` terdeteksi sedang berjalan di Windows (`tasklist`) guna mencegah bentrok akses port USB (*USB port lock*).
   * **Jalur Shutter Windows WIA:** Menggunakan skrip PowerShell yang memanggil objek COM [`WIA.DeviceManager`](https://learn.microsoft.com/en-us/windows/win32/wia/-wia-startpage) dan mengeksekusi perintah standar PTP `wiaCommandTakePicture` (`{AF933CAC-ACAD-11D2-A093-00C04F72DC3C}`) sebagai alternatif bawaan Windows tanpa instalasi tambahan.
   * **Jalur Pencetakan Borderless:** Mengonversi ukuran kertas dari milimeter ke satuan *hundredths of an inch* (`round((mm / 25.4) * 100)`), mengatur `OriginAtMargins = $false` serta `Margins(0, 0, 0, 0)` pada `.NET System.Drawing.Printing.PrintDocument`, dan menggambar citra menggunakan interpolasi `HighQualityBicubic`.

2. **`index.html` (Frontend SPA & Dual-Display Engine)**
   * **Mode Ganda dalam Satu Berkas:** Mendeteksi parameter URL `?mode=display` untuk mengubah tata letak secara otomatis dari **Panel Kontrol Operator 3-Kolom** menjadi **Layar Tamu Fullscreen**.
   * **Sinkronisasi Lintas Jendela:** Menggunakan [`BroadcastChannel`](https://developer.mozilla.org/en-US/docs/Web/API/BroadcastChannel) (`localbooth_paper_v17`) disertai cadangan peristiwa `window.storage` pada `localStorage` untuk menyinkronkan status kamera, hitung mundur, dan hasil foto antar jendela.
   * **Deteksi Spot Transparan Otomatis (`extractTransparentSpots`):** Melakukan *downsampling* frame ke kisi maksimal `640px`, membuat *binary mask* berdasarkan kanal alpha (`alpha < 128`) atau *white-key* (`R,G,B >= 242`), lalu menjalankan algoritma **Breadth-First Search (BFS) Connected-Component Labeling** untuk menemukan setiap kotak lubang foto beserta koordinat persentasenya (`x%`, `y%`, `w%`, `h%`).
   * **Akses Langsung USB Flashdisk:** Menggunakan [File System Access API](https://developer.mozilla.org/en-US/docs/Web/API/Window/showDirectoryPicker) (`window.showDirectoryPicker()` dan `DataTransferItem.getAsFileSystemHandle()`) untuk menulis file JPEG hasil olahan langsung ke direktori flashdisk yang dipilih pengguna.

---

## 3. Spesifikasi API Backend (`server.py`)

Server berjalan pada alamat **`http://127.0.0.1:8080`**.

### `GET /api/camera/status`
Memeriksa ketersediaan jembatan *shutter* fisik kamera USB yang terpasang di sistem Windows.
* **Respons Sukses (`200 OK`):**
  ```json
  {
    "ok": true,
    "digicamcontrolInstalled": true,
    "digicamcontrolPath": "C:\\Program Files (x86)\\digiCamControl\\CameraControlCmd.exe",
    "wiaCameras": ["Canon EOS 1300D"]
  }
  ```

### `POST /api/camera/capture`
Memicu *shutter* fisik kamera melalui USB, menyimpan file mentah ke `captures_raw/`, dan mengembalikan citra dalam format Base64 Data URL.
* **Request Body:**
  ```json
  {
    "engine": "strict_usb_auto"
  }
  ```
  *Pilihan nilai `engine`: `"strict_usb_auto"`, `"digicamcontrol"`, atau `"wia"`.*
* **Respons Sukses (`200 OK`):**
  ```json
  {
    "ok": true,
    "engineUsed": "digicamcontrol",
    "filePath": "D:\\Working_Directory\\DLSRBOOTH_COPY\\captures_raw\\RAW_CAM_20261128_011200_120.jpg",
    "image": "data:image/jpeg;base64,/9j/4AAQSkZJRg..."
  }
  ```
* **Respons Gagal (`500 Internal Server Error`):** Mengembalikan `{ "ok": false, "message": "..." }` apabila kamera tidak terhubung kabel USB atau sedang dikunci aplikasi lain.

### `GET /api/printers`
Mengambil daftar seluruh printer aktif di Windows beserta status printer *default*.
* **Respons Sukses (`200 OK`):**
  ```json
  {
    "ok": true,
    "printers": [
      { "name": "Canon SELPHY CP1500", "isDefault": true },
      { "name": "Microsoft Print to PDF", "isDefault": false }
    ]
  }
  ```

### `POST /api/print`
Mencetak gambar hasil komposisi secara *borderless* ke printer Windows tujuan.
* **Request Body:**
  ```json
  {
    "image": "data:image/jpeg;base64,/9j/4AAQSkZJRg...",
    "printer": "Canon SELPHY CP1500",
    "copies": 1,
    "paperWidthMm": 152,
    "paperHeightMm": 102
  }
  ```
* **Respons Sukses (`200 OK`):** `{ "ok": true }`

---

## 4. Panduan Instalasi & Pengoperasian

### Prasyarat Perangkat Keras & Lunak
1. **Sistem Operasi:** Windows 10 atau Windows 11.
2. **Runtime:** Python 3.8 atau versi lebih baru.
3. **Bridge Kamera USB:** [digiCamControl](https://digicamcontrol.com/) terinstal di `C:\Program Files (x86)\digiCamControl\` (direkomendasikan untuk DSLR/Mirrorless Canon, Nikon, Sony, Fujifilm) atau kamera mendukung mode USB PTP/MTP.
4. **Koneksi Kamera:**
   * **Kabel Data USB** dari kamera ke laptop (wajib untuk memicu *shutter* dan transfer file asli).
   * **Kabel HDMI + HDMI Capture Card** (opsional/direkomendasikan untuk tampilan *Live View* yang mulus).
5. **Browser:** Google Chrome atau Microsoft Edge terbaru (diperlukan untuk dukungan *File System Access API* ke USB Flashdisk).

### Langkah Menjalankan Aplikasi
1. Buka Command Prompt / PowerShell di direktori proyek:
   ```bash
   cd D:\Working_Directory\DLSRBOOTH_COPY
   python server.py
   ```
2. Buka browser dan akses **`http://localhost:8080`**.
3. Pastikan status pada panel **1. Kamera & Metode Capture** berwarna hijau (*Siap Memotret Langsung dari Kamera*), lalu klik **Test Shutter Kamera** untuk memverifikasi bunyi *shutter* fisik kamera dan resolusi hasil tangkapan.
4. Klik **Buka Extended Display (OBS Mode)**, pindahkan jendela tersebut ke monitor kedua (layar tamu), lalu klik **Fullscreen Layar Tamu (F11)**.

---

## 5. Troubleshooting & Batasan Teknis

| Gejala / Masalah | Penyebab Teknis | Solusi |
| :--- | :--- | :--- |
| **Shutter gagal / kamera USB tidak terdeteksi** | Kamera hanya terhubung lewat kabel HDMI, mode USB diatur ke *Mass Storage*, atau Wi-Fi kamera aktif sehingga mengunci port USB. | Pasang kabel data USB, matikan Wi-Fi/Bluetooth di menu kamera, dan atur **USB Mode** ke **PC Remote / PTP / MTP**. |
| **Error bentrok USB pada digiCamControl** | Aplikasi lain (EOS Utility, Nikon NX Tether, atau browser tab lain) sedang mengunci koneksi USB kamera. | Tutup perangkat lunak tethering bawaan kamera lainnya sebelum menjalankan sesi foto. |
| **Gagal memilih root drive USB (`E:\`)** | Kebijakan keamanan browser Chromium melarang akses tulis langsung ke direktori akar (*root drive*). | Buat satu subfolder di dalam flashdisk (misalnya `E:\Photobooth`), lalu pilih subfolder tersebut. |
| **Live View HDMI tidak muncul** | Perangkat Capture Card sedang dipakai oleh aplikasi lain (OBS Studio / Zoom). | Tutup OBS/Zoom atau klik tombol **Refresh Live View** pada panel kiri. |