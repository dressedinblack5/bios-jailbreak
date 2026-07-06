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
└── uefi_extract/         # UEFITool/uefi-firmware extraction output (1700+ files)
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