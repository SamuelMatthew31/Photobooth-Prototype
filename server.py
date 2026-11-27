import base64
import json
import os
import shutil
import struct
import subprocess
import tempfile
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
RAW_CAPTURE_DIR = BASE_DIR / "captures_raw"
RAW_CAPTURE_DIR.mkdir(exist_ok=True)

DIGICAM_CANDIDATES = [
    r"C:\Program Files (x86)\digiCamControl\CameraControlCmd.exe",
    r"C:\Program Files\digiCamControl\CameraControlCmd.exe",
]


def find_digicamcontrol_exe() -> str:
    in_path = shutil.which("CameraControlCmd.exe")
    if in_path:
        return in_path
    for candidate in DIGICAM_CANDIDATES:
        if os.path.isfile(candidate):
            return candidate
    return ""


def get_jpeg_dimensions(file_path: Path):
    """Membaca dimensi lebar x tinggi dari header SOF JPEG tanpa library eksternal."""
    try:
        with open(file_path, "rb") as f:
            if f.read(2) != b"\xff\xd8":
                return (0, 0)
            while True:
                marker_prefix = f.read(1)
                if not marker_prefix:
                    break
                if marker_prefix != b"\xff":
                    continue
                marker = f.read(1)
                while marker == b"\xff":
                    marker = f.read(1)
                if not marker or marker in (b"\xd8", b"\xd9"):
                    continue
                length_bytes = f.read(2)
                if len(length_bytes) < 2:
                    break
                seg_len = struct.unpack(">H", length_bytes)[0]
                if marker[0] in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                    sof = f.read(5)
                    if len(sof) == 5:
                        h, w = struct.unpack(">HH", sof[1:5])
                        return (w, h)
                    break
                f.seek(seg_len - 2, os.SEEK_CUR)
    except Exception:
        pass
    return (0, 0)


def run_powershell(script: str, timeout: int = 20):
    return subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def list_wia_cameras():
    ps_script = r"""
    $dm = New-Object -ComObject WIA.DeviceManager
    $names = @()
    foreach ($info in $dm.DeviceInfos) {
        if ($info.Type -eq 2) {
            $names += $info.Properties("Name").Value
        }
    }
    $names | ConvertTo-Json -Compress
    """
    try:
        res = run_powershell(ps_script, timeout=8)
        raw = (res.stdout or "").strip()
        if not raw:
            return []
        parsed = json.loads(raw)
        if isinstance(parsed, str):
            return [parsed]
        if isinstance(parsed, list):
            return [str(x) for x in parsed]
    except Exception:
        pass
    return []


def capture_via_digicamcontrol(out_path: Path, custom_path: str = ""):
    exe = custom_path.strip() if custom_path.strip() and os.path.isfile(custom_path.strip()) else find_digicamcontrol_exe()
    if not exe:
        return False, "digiCamControl (CameraControlCmd.exe) tidak ditemukan di komputer ini."

    cmd = [exe, "/capture", "/filename", str(out_path)]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=25)
        if out_path.is_file() and out_path.stat().st_size > 1024:
            return True, "Berhasil memicu shutter DSLR via digiCamControl."
        detail = (res.stderr or res.stdout or "").strip()
        return False, f"Shutter digiCamControl gagal atau kamera terkunci aplikasi lain. {detail}"
    except subprocess.TimeoutExpired:
        return False, "Waktu tunggu shutter DSLR habis (Timeout 25 detik). Periksa fokus lensa atau kabel USB."
    except Exception as exc:
        return False, f"Error menjalankan digiCamControl: {exc}"


def capture_via_wia(out_path: Path):
    escaped_out = str(out_path).replace("'", "''")
    ps_script = rf"""
    $ErrorActionPreference = 'Stop'
    $dm = New-Object -ComObject WIA.DeviceManager
    $camInfo = $null
    foreach ($info in $dm.DeviceInfos) {{
        if ($info.Type -eq 2) {{
            $camInfo = $info
            break
        }}
    }}
    if ($null -eq $camInfo) {{
        Write-Error "Tidak ada kamera WIA/DSLR yang terdeteksi di USB Windows."
        exit 2
    }}
    $device = $camInfo.Connect()
    # wiaCommandTakePicture = {{AF933CAC-ACAD-11D2-A093-00C04F72DC3C}}
    $item = $device.ExecuteCommand("{{AF933CAC-ACAD-11D2-A093-00C04F72DC3C}}")
    if ($null -eq $item) {{
        Start-Sleep -Milliseconds 600
        $item = $device.Items[$device.Items.Count]
    }}
    # wiaFormatJPEG = {{B96B3CAE-0728-11D3-9D7B-0000F81EF32E}}
    $imgFile = $item.Transfer("{{B96B3CAE-0728-11D3-9D7B-0000F81EF32E}}")
    if (Test-Path '{escaped_out}') {{ Remove-Item '{escaped_out}' -Force }}
    $imgFile.SaveFile('{escaped_out}')
    Write-Output "OK"
    """
    try:
        res = run_powershell(ps_script, timeout=25)
        if res.returncode == 0 and out_path.is_file() and out_path.stat().st_size > 1024:
            return True, "Berhasil memicu shutter kamera via Windows WIA."
        err_msg = (res.stderr or res.stdout or "").strip()
        return False, f"Gagal mengambil foto via WIA: {err_msg}"
    except subprocess.TimeoutExpired:
        return False, "Waktu tunggu shutter WIA habis (Timeout 25 detik)."
    except Exception as exc:
        return False, f"Error WIA: {exc}"


def list_windows_printers():
    ps_script = r"""
    $defaultName = (Get-CimInstance Win32_Printer | Where-Object { $_.Default -eq $true } | Select-Object -First 1).Name
    $printers = Get-Printer | ForEach-Object {
        [PSCustomObject]@{
            name = $_.Name
            isDefault = ($_.Name -eq $defaultName)
        }
    }
    $printers | ConvertTo-Json -Compress
    """
    try:
        res = run_powershell(ps_script, timeout=10)
        raw = (res.stdout or "").strip()
        if not raw:
            return []
        parsed = json.loads(raw)
        if isinstance(parsed, dict):
            return [parsed]
        if isinstance(parsed, list):
            return parsed
    except Exception:
        pass
    return []


def print_image_to_windows_printer(image_path: Path, printer_name: str, copies: int, width_mm: float, height_mm: float):
    escaped_img = str(image_path).replace("'", "''")
    escaped_printer = printer_name.replace("'", "''")
    w_hundredths_inch = max(100, int(round((width_mm / 25.4) * 100)))
    h_hundredths_inch = max(100, int(round((height_mm / 25.4) * 100)))

    ps_script = rf"""
    $ErrorActionPreference = 'Stop'
    Add-Type -AssemblyName System.Drawing
    $img = [System.Drawing.Image]::FromFile('{escaped_img}')
    $doc = New-Object System.Drawing.Printing.PrintDocument
    $doc.PrinterSettings.PrinterName = '{escaped_printer}'
    $doc.PrinterSettings.Copies = {max(1, int(copies))}
    $paperSize = New-Object System.Drawing.Printing.PaperSize("BoothCustom", {w_hundredths_inch}, {h_hundredths_inch})
    $doc.DefaultPageSettings.PaperSize = $paperSize
    $doc.DefaultPageSettings.Margins = New-Object System.Drawing.Printing.Margins(0, 0, 0, 0)
    $doc.OriginAtMargins = $false

    $doc.add_PrintPage({{
        param($sender, $e)
        $bounds = $e.PageBounds
        $e.Graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
        $e.Graphics.DrawImage($img, 0, 0, $bounds.Width, $bounds.Height)
        $e.HasMorePages = $false
    }})
    $doc.Print()
    $img.Dispose()
    $doc.Dispose()
    Write-Output "PRINTED"
    """
    try:
        res = run_powershell(ps_script, timeout=30)
        if res.returncode == 0 and "PRINTED" in (res.stdout or ""):
            return True, "Terkirim ke antrean printer."
        return False, (res.stderr or res.stdout or "Gagal mencetak.").strip()
    except Exception as exc:
        return False, str(exc)


class LocalBoothHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(BASE_DIR), **kwargs)

    def _send_json(self, status_code: int, payload: dict):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path_only = self.path.split("?", 1)[0]
        if path_only == "/api/printers":
            printers = list_windows_printers()
            self._send_json(200, {"ok": True, "printers": printers})
            return

        if path_only == "/api/camera/status":
            dcc_path = find_digicamcontrol_exe()
            wia_cams = list_wia_cameras()
            self._send_json(
                200,
                {
                    "ok": True,
                    "digicamcontrolInstalled": bool(dcc_path),
                    "digicamcontrolPath": dcc_path,
                    "wiaCameras": wia_cams,
                },
            )
            return

        super().do_GET()

    def do_POST(self):
        path_only = self.path.split("?", 1)[0]
        content_len = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(content_len) if content_len > 0 else b"{}"
        try:
            data = json.loads(raw_body.decode("utf-8"))
        except Exception:
            self._send_json(400, {"ok": False, "message": "Payload JSON tidak valid."})
            return

        if path_only == "/api/camera/capture":
            engine = data.get("engine", "auto")
            custom_dcc = data.get("customDccPath", "")
            stamp = time.strftime("%Y%m%d_%H%M%S") + f"_{int((time.time() % 1) * 1000):03d}"
            out_file = RAW_CAPTURE_DIR / f"DSLR_{stamp}.jpg"

            if engine == "auto":
                if find_digicamcontrol_exe():
                    engine = "digicamcontrol"
                else:
                    engine = "wia"

            if engine == "digicamcontrol":
                ok, msg = capture_via_digicamcontrol(out_file, custom_dcc)
            elif engine == "wia":
                ok, msg = capture_via_wia(out_file)
            else:
                self._send_json(400, {"ok": False, "message": f"Engine kamera tidak dikenal: {engine}"})
                return

            if not ok or not out_file.is_file():
                self._send_json(500, {"ok": False, "message": msg})
                return

            w, h = get_jpeg_dimensions(out_file)
            img_b64 = base64.b64encode(out_file.read_bytes()).decode("ascii")
            self._send_json(
                200,
                {
                    "ok": True,
                    "engineUsed": engine,
                    "message": msg,
                    "width": w,
                    "height": h,
                    "filePath": str(out_file),
                    "image": f"data:image/jpeg;base64,{img_b64}",
                },
            )
            return

        if path_only == "/api/print":
            img_data_url = data.get("image", "")
            printer = data.get("printer", "")
            copies = int(data.get("copies", 1))
            width_mm = float(data.get("paperWidthMm", 102.0))
            height_mm = float(data.get("paperHeightMm", 152.0))

            if "," not in img_data_url or not printer:
                self._send_json(400, {"ok": False, "message": "Data gambar atau printer kosong."})
                return

            b64_part = img_data_url.split(",", 1)[1]
            with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as tmp:
                tmp.write(base64.b64decode(b64_part))
                tmp_path = Path(tmp.name)

            try:
                ok, msg = print_image_to_windows_printer(tmp_path, printer, copies, width_mm, height_mm)
                self._send_json(200 if ok else 500, {"ok": ok, "message": msg})
            finally:
                try:
                    tmp_path.unlink(missing_ok=True)
                except Exception:
                    pass
            return

        self._send_json(404, {"ok": False, "message": "Endpoint tidak ditemukan."})


if __name__ == "__main__":
    port = 8080
    server = ThreadingHTTPServer(("127.0.0.1", port), LocalBoothHandler)
    print(f"LocalBooth Pro Server berjalan di http://localhost:{port}")
    print(f"Folder backup foto asli kamera: {RAW_CAPTURE_DIR}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer dihentikan.")