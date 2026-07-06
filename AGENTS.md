# PROJECT KNOWLEDGE BASE

**Generated:** 2026-07-06
**Commit:** $(git rev-parse --short HEAD 2>/dev/null || echo "unknown")
**Branch:** $(git branch --show-current 2>/dev/null || echo "unknown")

## OVERVIEW
Firmware analysis toolkit for Conectar Igualdad netbooks (generations G1–G16). Focus: UEFI BIOS unlocking via IFR opcode patching (SUPPRESS_IF/DISABLE_IF → NOP) and NVAR modification on Intel Apollo Lake platforms (SF20GM6, MF50GM).

## STRUCTURE
```
bios-jailbreak/
├── scripts/              # Core patching tools (3 Python scripts)
│   ├── patch_g14_setup.py      # Primary IFR patcher for G14 Setup DXE
│   ├── patch_rsrc_ifr.py       # Generic .rsrc IFR scanner/patcher
│   └── assemble_patched_firmware.py  # Nested FV decompress/replace/recompress
├── firmware/             # Binary firmware images (G1 EXO352 unlocked attempt)
├── logos/                # Custom boot logo (326x203 24bpp BMP)
├── audits/               # Firmware analysis docs (G14_AUDIT.md)
├── uefi_extract/         # UEFITool/uefi-firmware extraction output (1700+ files, binary artifacts)
└── external/             # Related Conectar Igualdad ecosystem repos
    ├── 3ll34ndr0-desbloqueoNetbooks/          # Theft Deterrent unlock web service (Python/CGI)
    ├── fermuch-Admin-Igualdad/                # Netbook admin panel (PHP/CodeIgniter)
    ├── Hackfun-Rosario-script-codigo-conectar-igualdad/ # HWID/SN parser (Node.js)
    ├── frenchiveruti-desbloqueonetbook/       # tdserver unlock form (static HTML/CSS)
    ├── Jotalea-TheftDeterrent/               # Theft Deterrent component installers
    ├── Njmcq-Intel-Classmate-Boot-Lock/       # tdserver architecture docs (Australia)
    └── numbpill3d-spi_flash_auto_unlocker/    # SPI flash automation + TPM pinout refs
```

## WHERE TO LOOK
| Task | Location | Notes |
|------|----------|-------|
| Patch IFR in Setup module | `scripts/patch_g14_setup.py` | Hardcoded paths — edit before run |
| Scan any PE32 .rsrc for IFR | `scripts/patch_rsrc_ifr.py` | CLI: `python3 patch_rsrc_ifr.py <section1.pe>` |
| Rebuild firmware with patched PE | `scripts/assemble_patched_firmware.py` | Hardcoded offsets — verify per firmware |
| Understand G14 NVAR layout | `audits/G14_AUDIT.md` | Setup NVAR at 0x1862A4, 7 backup copies |
| Locate extracted PE32 modules | `uefi_extract/g14/` | Deep nested FFS volumes |

## CODE MAP
| Symbol | Type | Location | Role |
|--------|------|----------|------|
| `parse_pe` | function | `patch_rsrc_ifr.py:10` | PE32 header + section parser |
| `parse_resource_dir` | function | `patch_rsrc_ifr.py:29` | Recursive PE resource directory walker |
| `find_ifr_in_data` | function | `patch_rsrc_ifr.py:59` | Locate FormSet (0x0E) in resource data |
| `scan_ifr_opcodes` | function | `patch_rsrc_ifr.py:85` | Find SUPPRESS_IF (0x1E) / DISABLE_IF (0x1F) |
| `decompress_nested_fv` | function | `assemble_patched_firmware.py:47` | LZMA/Tiano decompression (algo 0x01/0x02) |
| `compress_nested_fv` | function | `assemble_patched_firmware.py:101` | Recompress to section type 0x01 format |
| `find_and_replace_pe32` | function | `assemble_patched_firmware.py:114` | Signature-based PE32 replacement in FV |
| `main` (patch_g14) | function | `patch_g14_setup.py:16` | Memoryview-based HII package parser + NOP patcher |

## CONVENTIONS
- **Python 3.10+**, stdlib only (`struct`, `lzma`, `sys`, `os`)
- **No packaging**: scripts are standalone, not importable modules
- **Hardcoded paths**: User must edit `SETUP_PE`, `BIN_PATH`, `PATCHED_PE_PATH` before running
- **Binary-first**: Work on raw bytes (`bytearray`, `memoryview`), avoid string decoding
- **FFS/UEFI offsets**: Fixed per firmware version — documented in script constants

## ANTI-PATTERNS (THIS PROJECT)
- **No `pyproject.toml` / `requirements.txt` / `setup.py`** — not a distributable package
- **No tests** — validation is manual (inspect output .pe/.bin, flash to hardware)
- **No CI/CD** — firmware flashing requires physical hardware
- **Never add abstractions** for one-off firmware versions — each generation differs
- **Never assume standard IFWI** — G14 uses non-standard SPI descriptor (`5aa5f00f`)

## UNIQUE STYLES
- `memoryview` for in-place `.rsrc` patching (avoids full PE copy)
- LZMA `FORMAT_ALONE` for recompression (matches AMI firmware format)
- 4-byte signature matching (`MZ` + 14 bytes) for PE32 location in FV
- Hardcoded `COMPRESSED_OFFSET` / `COMPRESSED_SIZE` per firmware image

## COMMANDS
```bash
# Patch G14 Setup IFR (edit paths first)
python3 scripts/patch_g14_setup.py

# Scan any PE32 .rsrc for IFR opcodes
python3 scripts/patch_rsrc_ifr.py path/to/section1.pe [--output patched.pe] [--list-only]

# Assemble patched firmware (edit paths/offsets first)
python3 scripts/assemble_patched_firmware.py
```

## NOTES
- G14 SF20GM6: Intel PTT fTPM (no discrete TPM) → hardware bypass (R112) does NOT apply
- IFWI is non-standard: no FV headers, bare PE32 modules at 0x1000+
- SecureBoot default: OFF (`00 00 01` at NVAR offset)
- 7 Setup NVAR backups — 2 are runtime-modified (different attrs)
- UEFITool/UTK required for full FV repackaging; scripts handle nested FV only

## EXTERNAL ECOSYSTEM
| Repo | Path | Language | Purpose |
|------|------|----------|---------|
| `3ll34ndr0-desbloqueoNetbooks` | `external/3ll34ndr0-desbloqueoNetbooks/` | Python/CGI | Theft Deterrent unlock web service — proxies to tdserver for unlock codes |
| `fermuch-Admin-Igualdad` | `external/fermuch-Admin-Igualdad/` | PHP/CodeIgniter | Netbook admin panel — inventory/SQLite/unlock tracking |
| `Hackfun-Rosario-script-codigo-conectar-igualdad` | `external/Hackfun-Rosario-script-codigo-conectar-igualdad/` | Node.js | HWID/SN parser — normalizes hardware ID and serial number formats |
| `frenchiveruti-desbloqueonetbook` | `external/frenchiveruti-desbloqueonetbook/` | HTML/CSS | Static tdserver unlock form — HWID+BootTick → opens tdserver URL |
| `Jotalea-TheftDeterrent` | `external/Jotalea-TheftDeterrent/` | Catalog | Theft Deterrent component installer repo (.exe + .deb packages + docs) |
| `Njmcq-Intel-Classmate-Boot-Lock` | `external/Njmcq-Intel-Classmate-Boot-Lock/` | Docs | tdserver architecture docs for Australian classmate netbooks |
| `numbpill3d-spi_flash_auto_unlocker` | `external/numbpill3d-spi_flash_auto_unlocker/` | Python 3 | CH341A SPI flash automation — clears AMITSESetup BIOS password |

### 3ll34ndr0-desbloqueoNetbooks — Deep Analysis
```
desbloqueoNetbook.py  # CGI web service: tdserver proxy (163 lines)
ifdcvm.py             # CGI entry point: form handler (69 lines)
configuration.py      # Admin credentials + tdserver URL (9 lines)
```
- **Architecture**: Python **2** CGI (Apache/CGI) that proxies unlock requests to the school's Theft Deterrent Server at `http://172.16.0.2/tdserver/` — will NOT run on Python 3 (uses `print` statement, `raw_input` references)
- **Flow**: `ifdcvm.py` (CGI form) → `createKeyUnblock()` → POST login to `login_deal.jsp` → POST HWID+BootTick to `boot_tick.jsp` → GET unlock key from `fetch_key_deal.jsp` → saves to `/var/www/ddata/codigo<HWID>.html`
- **tdserver endpoints**: `login_deal.jsp` (admin auth), `Device Admin/boot_tick.jsp` (submit HWID+boot tick), `Device Admin/fetch_key_deal.jsp` (return unlock key)
- **CRITICAL BUG**: Imports `checkMAC(hwid)` from `desbloqueoNetbook`, but that function is **never defined** — `ImportError` on every submission. Also `createKeyUnblock` is defined twice (lines 82 and 140) — second overwrites first (dead code)
- **Dependencies**: `requests` (not stdlib — only ext dep), `cgi`, `re`, `string`
- **Credential**: Admin user/pass in `configuration.py` (currently blank — must configure before use)
- **Session**: Uses `requests.Session()` — cookie jar persists JSESSIONID across the 3 POSTs
- **No HTTPS**: Credentials and unlock codes sent in plaintext
- **Code quality**: Hardcoded HTML/CSS inline, raw `string.format()` injection, duplicate function definitions, commented-out old code, external image dependency to defunct `sytes.net` dynamic DNS. No input validation on HWID/bootTick.
- **Unfinished**: TODO in `configuration.py` — tdserver IP should be configurable, currently hardcoded to `172.16.0.2`

### fermuch-Admin-Igualdad — Deep Analysis
- **Architecture**: PHP 5 + CodeIgniter 1.x MVC framework, SQLite3 backend
- **Database**: SQLite3 at `system/sqlite/database.sqlite`
  - Tables: `usuario` (id, nombre, apellido, cuil, serie), `estado` (id, alumno, fecha, motivo, nota, estado → FK to estados), `estados` (id, nombre — 5 states), `users` (admin accounts), `feedback`
  - Netbook states: 1=ingresada (received), 2=revision (under repair), 3=st (s.t.?), 4=lista (ready), 5=retirada (collected)
- **Features**: CRUD student records, netbook tracking by serial number (`serie` field), state transitions with timestamps, search (by name/serial/CUIL), stats dashboard, admin user management, feedback page
- **Domain encoding**: Captures the physical lifecycle of netbooks in a school — tracks which student has which netbook (by serial), unlock/repair status, parent contact (CUIL)
- **Known issues**: SQL injection in search (raw string interpolation), `export()` function is a stub, deprecated `search_admin()`, TODO for ExtJS grid rewrite
- **Login**: Default root:toor, click Pi icon (bottom-right corner) to access

### Hackfun-Rosario-script-codigo-conectar-igualdad — Deep Analysis
```javascript
// index.js — 20 lines, 2 deps (prompt@^1.3.0)
var IDParseado = ID.split("-").join("");       // "01-02-03-01" → "01020301"
var codigoParseado = SN.split("-")              // "01-0A-03-55..." → ["01","0A","03",...]
  .map(e=>e.slice(1)).join("");                 // → ["1","A","3",...] → "1A35132"
```
- **HWID format**: 4 hex bytes, dash-separated (`01-02-03-04`) → normalized to 8-char hex (`01020304`). Raw hex — no encoding. The 4 bytes likely encode: OEM/manufacturer (byte 0), model/chassis (byte 1), hardware rev/generation (byte 2), region/batch (byte 3). Same format across ALL Conectar Igualdad generations.
- **SN encoding — tagged-nibble**: Each SN hex byte (`01`, `0A`, `03`) has its **first character stripped** — `01-0A-03-55` → `1A355`. This is NOT truncation — it's **decoding a tagged-nibble encoding** where:
  - High nibble (first hex char) = **type tag** or field selector (e.g., `0` = literal ASCII char, `1` = BCD digit)
  - Low nibble (second hex char) = **payload** (the actual character)
  - Purpose: Compact way to pack mixed-type fields (ASCII, BCD, hex codes) into fixed-width serial without delimiters
- **Example**: `0A-0B-0B-0C` → `ABBC` (each `0x` prefix tag is stripped, low nibble becomes the ASCII char)
- **Dependencies**: `prompt` (npm, CLI input)
- **Use case**: Quick CLI tool to decode lock-screen codes into the format needed for tdserver unlock

## UNLOCKING LANDSCAPE

Conectar Igualdad netbooks have **three independent lock layers**. bios-jailbreak targets ONE of them (BIOS Setup restrictions). Below is the complete ecosystem:

### The Three Lock Layers

| Layer | Lock Type | What It Blocks | Severity | Our Solution |
|-------|-----------|---------------|----------|--------------|
| **1** | Theft Deterrent (TPM) | Pre-boot black screen — "Contact school admin for unlock code" | Boot-preventing | External (CH341A / tdserver / HW bypass) |
| **2** | BIOS admin password | SPI NVRAM `AMITSESetup` var — blocks BIOS entry entirely | BIOS-access | SPI flash clear or `amisetup.txt` backdoor |
| **3** | Setup IFR restrictions (OUR TARGET) | Hidden/disabled BIOS menu items — SecureBoot, boot order, TPM grayed | Feature-restricting | **bios-jailbreak**: IFR opcode patching |

All three can coexist on the same device. Layer 1 blocks boot before anything else. Layer 2 blocks entering BIOS setup. Layer 3 controls what you see once inside.

### Generation-Specific Hardware Matrix

| Gen | Codename | CPU/SoC | Chips | TPM | SPI Flash | Notes |
|-----|----------|---------|-------|-----|-----------|-------|
| G1/G2 | — | Intel Atom N455/N475 | ICH7-M | Nuvoton NPCE285P (LPC) | MX25L3205D (4MB) | TPM pin short works (pins 6-10 on KG3/KG4) |
| G3 | Sarmiento BA | Intel Atom N455/N475 | ICH7-M | Nuvoton | MX25L3205D (4MB) | TPM removal common; E11IS2 board |
| G4 | Teclast X98 Air 3G | Intel Atom Z3735F | Bay Trail | Nuvoton | 25Q32 (4MB) | Tablet form factor |
| G5 | — | Intel Celeron N2807 | Bay Trail | Nuvoton | Winbond 25Q64FVSQ (8MB) | |
| G6/Mag | Maggiolly | Intel Celeron N2807 | Bay Trail | Nuvoton | MX25L6406E (8MB) | |
| G7 | — | Intel Celeron N2807 | Bay Trail | Nuvoton | MX25L6406E (8MB) | |
| G8 | — | Intel Celeron N2807 | Bay Trail | Nuvoton | W25Q64 (8MB) | |
| G9 | SF20BA | Intel Celeron N2807 | Bay Trail | Nuvoton | MX25L6406E (8MB) | |
| G10 | — | Intel Celeron N2807 | Bay Trail | Nuvoton | W25Q64 (8MB) | |
| G11 | — | Intel Celeron N2807 | Bay Trail | Nuvoton | W25Q64 (8MB) | |
| G12 | — | Intel Celeron N2807 | Bay Trail | Nuvoton | W25Q64 (8MB) | |
| G13 | — | Intel Celeron N2807 | Bay Trail | Nuvoton | W25Q64 (8MB) | |
| G14 | SF20GM6 | Intel Apollo Lake (N3350?) | — | Intel PTT fTPM (no discrete) | W25Q128 (or similar) | **bios-jailbreak's target** |
| G15 | MF50GM | Intel Gemini Lake (N4000/N4100?) | — | Intel PTT fTPM (no discrete) | — | Non-standard IFWI like G14 |

**Key insight**: G14+ use Intel PTT firmware TPM (no discrete Nuvoton chip). This means hardware bypasses (TPM pin short, TPM removal, R112 resistor) do NOT apply to G14/G15. Software methods (CH341A SPI flash, IFR patching) are the only option for newer generations.

### The 8 Unlocking Techniques (A–H)

| Method | Target Layer | Skill | Cost | Permanence | Works on |
|--------|-------------|-------|------|------------|----------|
| **A. Official tdserver unlock** | Layer 1 | Low (read code) | Free | Permanent | All (if admin cooperates) |
| **B. tcopp.bin offline cert** | Layer 1 | Low (copy file) | Free | Temporary (8-10 boots) | All (if admin exports) |
| **C. CTRL+INSERT+F11 date trick** | Layer 1 | Very low | Free | Temporary (1 boot) | Pre-2015 TDA versions |
| **D. TPM pin short / hardware bypass** | Layer 1 | Medium (soldering) | ~$0 | Permanent | G1–G9 with discrete Nuvoton TPM |
| **E. SPI flash — AMITSESetup patch** | Layer 2+3 | High (CH341A) | ~$5 | Permanent | All with SPI flash access |
| **F. Full BIOS reflash** | Layer 1+2+3 | High (CH341A + patched BIOS) | ~$5 | Permanent | All (most thorough) |
| **G. Huayra/Linux recovery** | Layer 2 | Medium (grub params) | Free | Temporary | Dual-boot systems |
| **H. TDA service removal** | Layer 1 | Low (terminal) | Free | Permanent | Active TDA installations |

#### Technique Details

**A — Official tdserver unlock**: School admin enters HWID + Boot Tick into tdserver → returns 16-char key → user types on lock screen. Needs admin cooperation. Same tdserver architecture across Argentina and Uruguay.

**B — tcopp.bin offline certificate**: Admin exports from tdserver as `.bin` file → user copies to USB → inserts USB while on lock screen → presses CTRL+INS → temporary unlock for 8-10 boots. No need to type codes. Cert is HWID-tied.

**C — CTRL+INSERT+F11 date trick**: On older TDA versions (pre-2015), set system date back before a certain threshold via recovery console/grub, then press CTRL+INSERT+F11 (or CTRL+INSERT alone depending on version) to bypass. Unreliable on newer firmware.

**D — TPM pin short / hardware bypass**: For discrete Nuvoton NPCE285P TPM (G1–G9, Sarmiento BA):
- **Nuvoton pin short**: Short specific pins (e.g., pins 6–10 on KG3/KG4 boards) to disable TPM communication — boot lock fails open
- **R112 resistor bypass**: Bridge resistor R112 (where present) to bypass boot lock entirely
- **TPM desolder**: Physically remove Nuvoton chip — boot lock fails open
- **Reference**: `numbpill3d/spi_flash_auto_unlocker` repo details TPM pinouts

**E — SPI flash AMITSESetup patch**: Read SPI flash via CH341A → locate `AMITSESetup` NVRAM variable → clear or patch the BIOS admin password bytes → reflash. This unlocks Layer 2 (BIOS entry). Can be combined with Layer 3 patching.

**F — Full BIOS reflash**: Read SPI flash via CH341A → apply IFR patches (our tools) + clear AMITSESetup → flash a pre-patched BIOS image. Most thorough — bypasses all 3 layers in one operation.

**G — Huayra/Linux recovery**: On dual-boot netbooks, add `single` or `init=/bin/bash` to grub kernel params → boot into recovery shell → remove or stop TDA services. Only works if TDA services are running in the installed OS, not the firmware-based lock.

**H — TDA service removal**: If the OS is accessible (netbook boots but TDA blocks after login): stop/disable TDA services (`systemctl disable tda` or equivalent), uninstall the Agent package.

### tdserver Architecture
- **Server URLs**: `citd.dgp.educ.ar` (old), `tds.educacion.gob.ar` (new, 2023+), `jacaranda.ceibal.edu.uy` (Uruguay Ceibal)
- **Registration flow**: `.../student/activation.jsp?HWID=<ID>` → `.../student/student_login.jsp?hwid=<HWID>`
- **Theft Deterrent stack**: Agent (netbook) → Guardian (Windows) / Daemon (Linux) ↔ Client library ↔ Server (school)

### How Unlock Codes Work
1. Netbook boots → Agent checks lock status with tdserver
2. If locked: displays HWID (12-char hex) + Boot Tick (single digit/letter, changes on each boot)
3. User reads HWID + Boot Tick from screen
4. Admin enters HWID + Boot Tick into tdserver → returns 16-char unlock code
5. User enters code on lock screen → temporary unlock (1 boot) or permanent unlock
6. **tcopp.bin**: Admin exports temporary unlock file → USB → netbook reads it at boot → 8-10 boots

### frenchiveruti-desbloqueonetbook — Analysis
- **Stack**: Single static HTML page (`index.html`, 53 lines), zero backend
- **Format**: Pure HTML/CSS `<form>` — inputs for HWID (12 char) + Boot Tick (1 char)
- **Behavior**: On submit, opens `tds.educacion.gob.ar/tdserver/student/student_login.jsp?hwid=<HWID>&bootTick=<BOOTTICK>` in a new window
- **No unlock logic**: It's literally an <a> tag opener — relies entirely on tdserver being accessible on the school LAN
- **Styling**: CSS-only (no JS framework), responsive table layout, single-file
- **Use case**: Convenience form for tech admins who constantly need to generate unlock codes — bookmarks the 3-step tdserver flow into one click
- **Notable**: The URL format reveals the tdserver endpoint parameters: `hwid=XXXXXXXXXXXX` and `bootTick=X` — confirms the simple query string protocol

### Jotalea-TheftDeterrent — Analysis
- **Purpose**: Distribution hub for Theft Deterrent software components — `.exe` installers + `.deb` packages + docs
- **Components hosted on Google Drive/Mega** (not in-repo — repo is a catalog/instructions):
  - **tdserver** (Windows Server 2008 R2+): `tdserver_setup_es_3.0.0.2.exe` — Spanish, Conectar Igualdad specific
  - **Guardian** (Windows 7+): `Guardian_setup_es_1.0.0.26.exe` — Spanish
  - **Daemon** (Huayra GNU/Linux): `tdad_huayra_1.4.0.0_i386.deb` + `tdad_3.0.2.0_i386.deb` (older)
  - **Agent**: `agente_huayra_1.5.7.5_i386.deb` (Huayra) / `Agent_setup_es_1.6.2.24.exe` (Windows)
  - **Client library**: `libtdc_3.0.7.0_i386.deb` (Huayra)
- **Installation docs**: Step-by-step for Windows Server (IIS + MySQL) and Debian/Huayra (Apache + PostgreSQL)
- **Key insight**: The Daemon communicates with tdserver via SOAP XML over HTTP — uses ports 8080 (SOAP) and 80 (HTTP) typically
- **Architecture**: The Windows and Linux stacks are independent — a school can run tdserver on either OS, and netbooks with either OS can unlock against the same server
- **Relevance**: Shows that tdserver is deployable off-the-shelf — useful if building a standalone unlock server

### Njmcq-Intel-Classmate-Boot-Lock — Analysis
- **Scope**: Documentation-only repo (1 file: `_config.yml` + 6 markdown docs in `docs/`)
- **Hardware**: Intel Classmate PC (same Intel Learning Series stack as Conectar Igualdad)
- **Key techniques documented**:
  - **CTRL+INSERT+F11 bypass on older TDA**: While locked, press CTRL+INSERT+F11 simultaneously → bypasses the lock screen. If that fails, also set system clock to year 2000 before bypass (date-check bug in pre-2015 TDA)
  - **tcopp.bin USB method**: Admin generates `.bin` file through tdserver admin panel → saves to FAT32 USB → inserts while locked → CTRL+INSERT reads the file → unlocks for 8-10 boots. Cert is hardware-tied (HWID)
  - **tp_sdt_override.cfg**: Creating a file named `tp_sdt_override.cfg` on a FAT32 USB and inserting it at boot triggers bypass mode on some TDA versions
  - **tdserver setup**: Step-by-step for Windows Server 2008 R2 (IIS 7 + MySQL 5.1) — the only documented working configuration
- **Windows Server requirement**: The repo explicitly warns that tdserver WILL NOT install on Windows 7/10 — it requires Server 2008 R2 or 2012. This is because tdserver installs as a Windows Service and needs IIS with specific ISAPI filters
- **IPv6 issue**: tdserver admin panel breaks if IPv6 is enabled on the server — must disable IPv6 on the tdserver host
- **Relevance**: Documents all the practical pitfalls of running tdserver that the code-based repos miss

### numbpill3d-spi_flash_auto_unlocker — Deep Analysis
```
spi_flash_auto_unlocker.py  # Main tool (549 lines)
```
- **Language**: Python 3 (stdlib-only except `flashrom` CLI dependency)
- **Purpose**: Read SPI flash → detect and clear BIOS admin passwords by zeroing NVRAM variables — targets AMI Aptio AMITSESetup variable and Lenovo cE! backdoor
- **Direct relevance to G14 SF20GM6**: Same AMI Aptio firmware stack, same `AMITSESetup` variable, same W25Q128FV SPI flash chip → this code can clear the BIOS admin password on our target hardware
- **Architecture**:
  ```
  main() → detect_chip() → dump_flash() → read_uefi_variables() → zero_bios_password() → write_flash()
  ```
  - `detect_chip()`: Runs `flashrom --programmer <prog> --chip <chip>` to identify SPI flash geometry
  - `dump_flash()`: `flashrom -r dump.bin` — reads entire flash to file
  - `read_uefi_variables()`: Parses raw SPI dump for UEFI variable store structures:
    1. Scans for known GUIDs (`AMITSESetup` = `DBB1F9A3-3F2C-4E0B-8D7C-7A6C6F8B3C4D`, `cE!` = Lenovo backdoor)
    2. When GUID found, walks backward tracking `0x55AA` variable header markers
    3. Validates variable state flags (`VAR_ADDED` = 0x3F, `VAR_DELETED` = 0x3D)
    4. Extracts variable name (UTF-16LE) and data
  - `zero_bios_password()`: Two strategies:
    - **Zeroing**: Overwrites password data bytes with `\x00` — leaves variable intact but password field is cleared
    - **Mark deleted**: Sets state flag to 0x3D (`VAR_DELETED` + `VAR_ADDED`) — OS skips the variable on next boot
  - `write_flash()`: `flashrom -w patched.bin` — writes modified dump back
- **UEFI variable parsing details**:
  - Variable store header: `0x55AA` magic at 4KB-aligned offset
  - State flags: byte at [0x04] — `0x3F` = active, `0x3D` = deleted
  - Variable name: UTF-16LE null-terminated after header
  - GUID: 16 bytes at fixed offset from header
  - Data: immediately after name + padding, size from header field
- **CLI**: `argparse` — `--programmer ch341a_spi --chip W25Q128FV` (or auto-detect)
- **Dependencies**: `flashrom` binary (must be installed separately, in PATH)
- **Quality**: Well-structured argparse CLI, informative error messages, cleanup on interrupt (SIGINT handler removes temp files), verbose option (`-v`) for debugging
- **Limitation**: Only handles the first matching variable found — if there are duplicates (backup copies like G14's 7 Setup NVAR backups), it only clears the first. Would need modification for G14's multi-backup layout
- **Relevance to bipos-jailbreak**: Together with our IFR patching, this creates a complete unlock pipeline:
  1. CH341A → flashrom dump → auto_unlocker clears AMITSESetup → reflash → **Layer 2 unlocked**
  2. Extract Setup PE32 → patch IFR → recompress → assemble_patched_firmware → reflash → **Layer 3 unlocked**

### Complementary Relationship
- **bios-jailbreak** (technique F): Removes Layers 2+3 via direct firmware manipulation — works without network access to tdserver
- **tdserver unlock** (technique A/B): Removes Layer 1 only — requires admin cooperation + LAN access
- **CH341A SPI flash** (technique E/F): Can clear all 3 layers by flashing a fully patched BIOS
- **Hardware bypass** (technique D): Removes Layer 1 via TPM manipulation — works on G1–G9 with discrete Nuvoton TPM only
- **For a fully unlocked device**: You may need techniques from multiple categories

### Related Projects (not cloned)
| Repo | Description |
|------|-------------|
| `tdops-unlocker` (desbloqueo.sarmientoba.net) | Online unlock code generator v3.0.4 by EXO — web-based tdserver unlock calculator |
  