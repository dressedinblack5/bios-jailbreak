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
└── uefi_extract/         # UEFITool/uefi-firmware extraction output (1700+ files, binary artifacts)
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