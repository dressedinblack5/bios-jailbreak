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
    ├── 3ll34ndr0-desbloqueoNetbooks/    # Theft Deterrent unlock web service
    ├── fermuch-Admin-Igualdad/          # Netbook admin panel (PHP/CodeIgniter)
    └── Hackfun-Rosario-script-codigo-conectar-igualdad/  # HWID/SN parser (Node.js)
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

Conectar Igualdad netbooks have **multiple independent lock layers**. bios-jailbreak targets ONE of them (BIOS Setup restrictions). Below is the complete ecosystem:

### Lock Type 1: Theft Deterrent (tdserver)
- **What it does**: Pre-boot black screen with white text — "This computer is protected by Intel Theft Deterrent. Contact your school administrator for an unlock code."
- **Unlock methods**:
  - **Online code**: School admin generates unlock code via tdserver web UI (needs HWID + Boot Tick) → user enters 16-char code on lock screen
  - **tcopp.bin USB**: Admin exports temporary unlock file from tdserver → user copies to USB → inserts while locked → presses CTRL+INS → 8-10 boot temporary unlock
  - **CH341A SPI programmer**: Flash a pre-patched or generic BIOS directly via SOIC8 clip (bypasses both locks)
  - **TPM removal**: Desolder Nuvoton TPM chip or bridge specific pins (G2/G3/Sarmiento BA E11IS2 board)
  - **R112 resistor bypass**: Bridge resistor R112 on some models (bypasses boot lock entirely)
- **tdserver URLs**: `citd.dgp.educ.ar` (old), `tds.educacion.gob.ar` (new, 2023+), `jacaranda.ceibal.edu.uy` (Uruguay Ceibal)
- **Registration flow**: `.../student/activation.jsp?HWID=<ID>` → `.../student/student_login.jsp?hwid=<HWID>`

### Lock Type 2: BIOS Setup Restrictions (OUR TARGET)
- **What it does**: BIOS menu items hidden/disabled — SecureBoot toggle, boot device priority, BIOS password, TPM settings grayed out
- **Method**: IFR opcode patching — NOP out SUPPRESS_IF (0x1E) / DISABLE_IF (0x1F) conditional opcodes in Setup DXE `.rsrc` HII packages
- **Requires**: Physical access to firmware (SPI flash read/write or software dump)

### Related Projects (not cloned)
| Repo | Description |
|------|-------------|
| `frenchiveruti/desbloqueonetbook` | HTML/CSS static web UI for tdserver (no backend — static form for HWID entry) |
| `Jotalea/TheftDeterrent` | Download links for all Intel Theft Deterrent components + Huayra GNU/Linux .deb packages (Agent, Guardian, Daemon, Client lib, Server) |
| `Njmcq/Intel-Classmate-Boot-Lock` | Documentation of tdserver architecture for Australian classmate netbooks (same Intel Learning Series stack) |
| `tdops-unlocker` (desbloqueo.sarmientoba.net) | Online unlock code generator v3.0.4 by EXO — web-based tdserver unlock code calculator |

### Theft Deterrent Component Stack
| Component | Role |
|-----------|------|
| **Agent** | Client software on netbook — manages lock state, displays lock screen |
| **Guardian** | Windows service — ensures theft protection is always active |
| **Daemon** | Linux equivalent — runs on Huayra/Ubuntu installations |
| **Client** (library) | API library for communicating with tdserver |
| **Server** (tdserver) | School server — manages HWID database, generates unlock keys |

### How Unlock Codes Work
1. Netbook boots → Agent checks lock status with tdserver
2. If locked: displays HWID (12-char hex) + Boot Tick (single digit/letter, changes on each boot)
3. User reads HWID + Boot Tick from screen
4. Admin enters HWID + Boot Tick into tdserver → returns 16-char unlock code
5. User enters code on lock screen → temporary unlock (1 boot) or permanent unlock
6. **tcopp.bin**: Admin exports temporary unlock file → USB → netbook reads it at boot → 8-10 boots

### Complementary Relationship
- **bios-jailbreak**: Removes BIOS Setup restrictions (disables BIOS menu hiding)
- **tdserver unlock**: Removes Theft Deterrent boot lock (pre-boot black screen)
- **Both are needed** for a fully unlocked device
- Our IFR patching approach is lower-level (direct firmware manipulation) and works without network access to tdserver
  