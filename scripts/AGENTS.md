# SCRIPTS KNOWLEDGE BASE

**Generated:** 2026-07-06
**Commit:** $(git rev-parse --short HEAD 2>/dev/null || echo "unknown")

## OVERVIEW
Three standalone Python scripts for UEFI firmware patching on Conectar Igualdad netbooks. Each targets a different stage of the IFR patching pipeline.

## STRUCTURE
```
scripts/
├── patch_g14_setup.py           # Primary: NOPs IFR in G14 Setup DXE .rsrc
├── patch_rsrc_ifr.py            # Generic: scans any PE32 .rsrc for IFR
└── assemble_patched_firmware.py # Rebuild: nested FV decompress/replace/recompress
```

## WHERE TO LOOK
| Task | Script | Entry Point |
|------|--------|-------------|
| G14-specific IFR NOP | `patch_g14_setup.py` | `main()` line 16 |
| Scan arbitrary PE32 for IFR | `patch_rsrc_ifr.py` | `main()` line 135 |
| Replace PE32 in compressed FV | `assemble_patched_firmware.py` | `main()` line 202 |
| PE32 parsing | `patch_rsrc_ifr.py:10` | `parse_pe()` |
| Resource dir walker | `patch_rsrc_ifr.py:29` | `parse_resource_dir()` |
| IFR FormSet finder | `patch_rsrc_ifr.py:59` | `find_ifr_in_data()` |
| IFR opcode scanner | `patch_rsrc_ifr.py:85` | `scan_ifr_opcodes()` |
| FV decompress (LZMA/Tiano) | `assemble_patched_firmware.py:47` | `decompress_nested_fv()` |
| FV recompress (LZMA ALONE) | `assemble_patched_firmware.py:101` | `compress_nested_fv()` |
| PE32 signature match + replace | `assemble_patched_firmware.py:114` | `find_and_replace_pe32()` |

## CONVENTIONS
- **No imports between scripts** — each is self-contained
- **Hardcoded paths at top** — user edits before every run
- **`bytearray` + `memoryview`** for in-place binary mutation
- **`struct.unpack('<I', ...)`** for little-endian uint32 (UEFI standard)
- **Print progress to stdout** — no logging module

## ANTI-PATTERNS
- Don't add `argparse` for paths — hardcoded constants are intentional (per-firmware)
- Don't extract shared utils — each script targets different firmware generation
- Don't add type hints — stdlib-only, Python 3.10+, keep it simple

## UNIQUE STYLES
| Script | Technique |
|--------|-----------|
| `patch_g14_setup.py` | `memoryview(pe_data)[RSRC_OFF:RSRC_OFF+RSRC_SIZE]` — zero-copy `.rsrc` slice |
| `patch_rsrc_ifr.py` | Recursive resource dir parse + raw 0x0E scan (catches non-cataloged IFR) |
| `assemble_patched_firmware.py` | 4-byte PE signature match (`MZ` + 14B) in decompressed FV for replacement |

## COMMANDS
```bash
# Patch G14 Setup IFR (MUST edit SETUP_PE path first)
python3 patch_g14_setup.py

# Scan any PE32 .rsrc for IFR
python3 patch_rsrc_ifr.py path/to/section1.pe [--output patched.pe] [--list-only]

# Assemble patched firmware (MUST edit BIN_PATH, PATCHED_PE_PATH, ORIGINAL_PE_PATH, COMPRESSED_OFFSET, COMPRESSED_SIZE)
python3 assemble_patched_firmware.py
```

## NOTES
- **G14 only**: `patch_g14_setup.py` has hardcoded `RSRC_OFF=0x18220`, `RSRC_SIZE=0x2FA60`, `HII_OFF=0x60` for SF20GM6 Setup module
- **Generic**: `patch_rsrc_ifr.py` works on any PE32 with IFR in `.rsrc` — used for other generations
- **Reassembly**: `assemble_patched_firmware.py` expects exact `COMPRESSED_OFFSET`/`SIZE` from original firmware analysis
- **LZMA algo 0x01** (Tiano) uses `FORMAT_ALONE` — matches AMI's custom LZMA variant
- **Validation**: Output `.pe` size must match input; FV recompression must not exceed original compressed size