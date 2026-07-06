# bios-jailbreak

Tools and analysis for Conectar Igualdad netbook firmware binaries (G1–G16). Focus: UEFI BIOS unlocking via IFR opcode patching (SUPPRESS_IF/DISABLE_IF → NOP) and NVAR modification on Intel Apollo Lake platforms (SF20GM6, MF50GM).

## Structure

```
bios-jailbreak/
├── scripts/              # Core patching tools (3 Python scripts)
│   ├── patch_g14_setup.py      # Primary IFR patcher for G14 Setup DXE
│   ├── patch_rsrc_ifr.py       # Generic .rsrc IFR scanner/patcher
│   └── assemble_patched_firmware.py  # Nested FV decompress/replace/recompress
├── firmware/             # Binary firmware images (G1 EXO352 unlocked attempt)
├── logos/                # Custom boot logo (326x203 24bpp BMP)
├── audits/               # Firmware analysis docs (G14_AUDIT.md)
├── uefi_extract/         # UEFITool/uefi-firmware extraction output (1700+ files)
└── external/             # Related Conectar Igualdad ecosystem repos
    ├── 3ll34ndr0-desbloqueoNetbooks/          # Theft Deterrent unlock web service (Python/CGI)
    ├── fermuch-Admin-Igualdad/                # Netbook admin panel (PHP/CodeIgniter)
    ├── Hackfun-Rosario-script-codigo-conectar-igualdad/ # HWID/SN parser (Node.js)
    ├── frenchiveruti-desbloqueonetbook/       # tdserver unlock form (static HTML/CSS)
    ├── Jotalea-TheftDeterrent/               # Theft Deterrent component installers
    ├── Njmcq-Intel-Classmate-Boot-Lock/       # tdserver architecture docs (Australia)
    └── numbpill3d-spi_flash_auto_unlocker/    # SPI flash automation + TPM pinout refs
```

## Scripts

| Script | Purpose | Usage |
|--------|---------|-------|
| `patch_g14_setup.py` | NOPs IFR in G14 Setup DXE `.rsrc` (hardcoded paths) | Edit `SETUP_PE`, then `python3 patch_g14_setup.py` |
| `patch_rsrc_ifr.py` | Scans any PE32 `.rsrc` for IFR opcodes | `python3 patch_rsrc_ifr.py <section1.pe> [--output patched.pe] [--list-only]` |
| `assemble_patched_firmware.py` | Replaces PE32 in compressed nested FV | Edit paths/offsets, then `python3 assemble_patched_firmware.py` |

## Conventions

- **Python 3.10+**, stdlib only (`struct`, `lzma`, `sys`, `os`)
- **No packaging**: scripts are standalone, not importable modules
- **Hardcoded paths**: User must edit constants before running
- **Binary-first**: Work on raw bytes (`bytearray`, `memoryview`)
- **FFS/UEFI offsets**: Fixed per firmware version — documented in script constants

## Notes

- G14 SF20GM6: Intel PTT fTPM (no discrete TPM) → hardware bypass (R112) does NOT apply
- IFWI is non-standard: no FV headers, bare PE32 modules at 0x1000+
- SecureBoot default: OFF (`00 00 01` at NVAR offset)
- 7 Setup NVAR backups — 2 are runtime-modified (different attrs)
- UEFITool/UTK required for full FV repackaging; scripts handle nested FV only
- No tests, no CI/CD — validation is manual (inspect output, flash to hardware)

## External Ecosystem

### Cloned Repos

#### `3ll34ndr0-desbloqueoNetbooks` (Python/CGI)
CGI web service that proxies student unlock requests to the school's Theft Deterrent Server:
- `ifdcvm.py` — CGI entry point: form → submit HWID+BootTick → return unlock code
- `desbloqueoNetbook.py` — tdserver proxy: POST to `login_deal.jsp` → `boot_tick.jsp` → `fetch_key_deal.jsp`
- tdserver at `http://172.16.0.2/tdserver/` (internal school network)
- Admin credentials in `configuration.py` (must configure before deploy)
- **⚠️ Python 2 only** — uses `print` statement, not Python 3 compatible
- **⚠️ Broken**: `checkMAC()` function is imported but never defined (crashes on submission)
- **⚠️ No HTTPS**: credentials sent plaintext

#### `fermuch-Admin-Igualdad` (PHP/CodeIgniter)
Complete netbook inventory management for schools (CodeIgniter 1.x, SQLite3):
- Tracks netbook lifecycle: `ingresada → revision → st → lista → retirada`
- Student records: name, surname, CUIL (ID), netbook serial number
- Search by name/serial/CUIL, stats dashboard, admin user management
- `system/sqlite/database.sqlite` with tables: `usuario`, `estado`, `estados`, `users`, `feedback`
- Default login: root:toor (click Pi icon bottom-right)
- **⚠️ SQL injection**: raw string interpolation in search function

#### `Hackfun-Rosario-script-codigo-conectar-igualdad` (Node.js)
Minimal CLI tool decoding lock-screen HWID/SN into tdserver-ready format:
- Input: `ID=01-02-03-01 SN=01-0A-03-55-01-03-02` (from lock screen)
- Output: `ID=01020301 SN=1A35132` (dashes removed, SN bytes have first char stripped)
- **SN encoding**: Tagged-nibble — each byte's high nibble is a type tag (`0` = ASCII), low nibble is the payload. E.g. `0A-0B-0B-0C` → `ABBC`
- **HWID encoding**: Raw hex (4 bytes) — same format across ALL Conectar Igualdad generations
- Uses `npm prompt` package for interactive input

#### `frenchiveruti-desbloqueonetbook` (HTML/CSS)
Single static HTML page — opens tdserver unlock URL with HWID+BootTick:
- 53 lines, zero JS, CSS-only responsive table layout
- Opens `tds.educacion.gob.ar/tdserver/student/student_login.jsp?hwid=<HWID>&bootTick=<BOOTTICK>`
- Confirms tdserver query string params for direct unlock URL generation

#### `Jotalea-TheftDeterrent` (Catalog)
Distribution hub for all Theft Deterrent components:
- **tdserver**: `tdserver_setup_es_3.0.0.2.exe` (Windows Server 2008 R2+)
- **Guardian**: `Guardian_setup_es_1.0.0.26.exe` (Windows 7+)
- **Daemon**: `tdad_huayra_1.4.0.0_i386.deb` (Huayra GNU/Linux)
- **Agent**: `agente_huayra_1.5.7.5_i386.deb` / `Agent_setup_es_1.6.2.24.exe`
- Components hosted on Google Drive (repo is a catalog + install instructions)

#### `Njmcq-Intel-Classmate-Boot-Lock` (Docs)
Practical tdserver deployment and bypass documentation:
- **CTRL+INSERT+F11**: Bypass older TDA by pressing combo + setting year to 2000
- **tcopp.bin**: Admin exports temporary unlock via USB → 8-10 boot unlock
- **tp_sdt_override.cfg**: Create this file on FAT32 USB → triggers bypass on some TD versions
- **tdserver setup**: Windows Server 2008 R2 + IIS 7 + MySQL 5.1 only
- **IPv6 issue**: tdserver admin panel breaks if IPv6 is enabled on host

#### `numbpill3d-spi_flash_auto_unlocker` (Python 3)
CH341A/FT2232H SPI flash unlocker targeting AMI Aptio BIOS admin passwords:
- 549 lines, `flashrom`-based dump → parse → zero / reflash
- Targets **AMITSESetup** variable (same as G14 SF20GM6!) and Lenovo cE! backdoor
- Parses UEFI variable store: `0x55AA` headers, GUID scan, UTF-16LE variable names
- Two clearing strategies: zero password bytes or mark variable as deleted (0x3F→0x3D)
- **Limitation**: Only clears first matching variable — G14 has 7 NVAR backups
- **Pipeline fit**: auto_unlocker clears Layer 2 (BIOS password) → our tools patch Layer 3 (IFR restrictions)

### Unlocking Landscape

Conectar Igualdad netbooks have **three independent lock layers**. bios-jailbreak targets Layer 3 (BIOS Setup restrictions):

| Layer | Lock Type | What It Blocks | Severity | Solution |
|-------|-----------|---------------|----------|----------|
| **1** | Theft Deterrent (TPM) | Pre-boot black screen | Boot-preventing | CH341A / tdserver / HW bypass |
| **2** | BIOS admin password (`AMITSESetup`) | Blocks BIOS entry | BIOS-access | SPI flash clear or `amisetup.txt` backdoor |
| **3** | Setup IFR restrictions (OUR TARGET) | Hidden/disabled BIOS menu items | Feature-restricting | **bios-jailbreak**: IFR opcode patching |

All three can coexist on the same device.

#### Generation Hardware Matrix

| Gen | SoC | TPM | SPI Flash | Notes |
|-----|-----|-----|-----------|-------|
| G1–G2 | Atom N455/N475 | Nuvoton NPCE285P (discrete) | MX25L3205D (4MB) | TPM pin short works (pins 6-10) |
| G3 (Sarmiento BA) | Atom N455/N475 | Nuvoton NPCE285P (discrete) | MX25L3205D (4MB) | E11IS2 board; TPM removal common |
| G4 | Atom Z3735F | Nuvoton (discrete) | 25Q32 (4MB) | Tablet form factor |
| G5–G13 | Celeron N2807 (Bay Trail) | Nuvoton (discrete) | W25Q64 / MX25L6406E (8MB) | All share same Bay Trail arch |
| **G14** (SF20GM6) | **Apollo Lake** | **Intel PTT fTPM** (no discrete) | W25Q128 (16MB?) | **bios-jailbreak target**; non-standard IFWI |
| **G15** (MF50GM) | **Gemini Lake** | **Intel PTT fTPM** (no discrete) | — | Similar to G14 |

> **Key insight**: G14+ use Intel PTT firmware TPM — hardware bypasses (TPM pin short, R112, TPM removal) do NOT apply. Software methods (CH341A SPI flash, IFR patching) are the only option.

#### The 8 Unlocking Techniques

| # | Method | Target | Skill | Cost | Permanence | Works On |
|---|--------|--------|-------|------|------------|----------|
| A | Official tdserver unlock | Layer 1 | Low | Free | Permanent | All (needs admin) |
| B | tcopp.bin offline cert | Layer 1 | Low | Free | 8-10 boots | All (needs admin) |
| C | CTRL+INSERT+F11 date trick | Layer 1 | Very low | Free | 1 boot | Pre-2015 TDA |
| D | TPM pin short / HW bypass | Layer 1 | Medium (solder) | ~$0 | Permanent | G1–G9 discrete TPM |
| E | SPI flash AMITSESetup patch | Layer 2 | High (CH341A) | ~$5 | Permanent | All with SPI access |
| **F** | **Full BIOS reflash** | **All 3** | **High (CH341A+patch)** | **~$5** | **Permanent** | **All (most thorough)** |
| G | Huayra/Linux recovery | Layer 2 | Medium (grub) | Free | Temporary | Dual-boot systems |
| H | TDA service removal | Layer 1 | Low (terminal) | Free | Permanent | Active OS installs |

#### tdserver Architecture
- **Server URLs**: `citd.dgp.educ.ar` (old) / `tds.educacion.gob.ar` (new 2023+) / `jacaranda.ceibal.edu.uy` (Uruguay)
- **Stack**: Agent (netbook) → Guardian (Windows) / Daemon (Linux) ↔ Client library ↔ Server (school)
- **Registration**: `.../student/activation.jsp?HWID=<ID>` → `student_login.jsp?hwid=<HWID>`
- **How unlock codes work**: HWID (12-char hex) + Boot Tick (single char) → tdserver → 16-char unlock code

#### Related Projects
| Repo | Description |
|------|-------------|
| `tdops-unlocker v3.0.4` | Online unlock code generator by EXO (desbloqueo.sarmientoba.net) |

> **Note**: bios-jailbreak (technique F) and tdserver unlock (A/B) are **complementary**. Our approach is lower-level (direct firmware manipulation) and works without network access. For a fully unlocked device you may need both.
