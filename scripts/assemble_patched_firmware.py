#!/usr/bin/env python3
"""
assemble_patched_firmware.py

Replaces the Setup DXE PE32 module inside the compressed nested FV
of the G14 SF20GM6 UNLOCK.bin firmware.

Strategy:
1. Read the compressed nested FV from the original .bin at known offset
2. Decompress it (LZMA, section type 0x01)
3. Find the Setup PE32 inside the decompressed volume by matching the original PE32
4. Replace with patched PE32
5. Recompress and write back to a copy of the original .bin
"""

import struct
import sys
import os
import lzma
from uefi_firmware import efi_compressor

# ── Configuration ──────────────────────────────────────────────────
BIN_PATH = os.path.expanduser(
    "~/Descargas/Pack_Binarios_G1_G16/Generacion G14 - SF20GM6 - MF50GM 1.5/"
    "G14 SF20GM6 - MF50GM V1.5 UNLOCK.bin"
)

PATCHED_PE_PATH = os.path.expanduser(
    "~/Projects/binarios-tools/uefi_extract/g14/regions/region-bios/volume-0/"
    "file-9e21fd93-9c72-4c15-8c4b-e77f1db2d792/section0/section0/"
    "volume-9e21fd93-9c72-4c15-8c4b-e77f1db2d792/"
    "file-899407d7-99fe-43d8-9a21-79ec328cac21/section1.patched.pe"
)

ORIGINAL_PE_PATH = os.path.expanduser(
    "~/Projects/binarios-tools/uefi_extract/g14/regions/region-bios/volume-0/"
    "file-9e21fd93-9c72-4c15-8c4b-e77f1db2d792/section0/section0/"
    "volume-9e21fd93-9c72-4c15-8c4b-e77f1db2d792/"
    "file-899407d7-99fe-43d8-9a21-79ec328cac21/section1.pe"
)

# In original .bin: FFS container starts at 0x3830a8
# Section data (compressed) starts at 0x3830c4, size = 3235613
COMPRESSED_OFFSET = 0x3830c4
COMPRESSED_SIZE = 3235613  # bytes of section data (after 4B section header)


def decompress_nested_fv(data: bytes) -> bytes:
    """Decompress section type 0x01 (COMPRESSION) data.
    
    Format: 4B uncompressed_size + 1B algo + compressed_payload
    algo: 0x01 = Tiano compression, 0x02 = LZMA
    """
    if len(data) < 5:
        raise ValueError(f"Data too short: {len(data)}")
    
    uncompressed_size = struct.unpack('<I', data[:4])[0]
    algo = data[4]
    compressed = data[5:]
    
    print(f"  Decompress header: uncompressed_size=0x{uncompressed_size:x} ({uncompressed_size})")
    print(f"  Algorithm: 0x{algo:02x}")
    print(f"  Compressed payload: {len(compressed)} bytes")
    
    if algo == 0x01:
        decomp = efi_compressor.EfiDecompress(compressed, uncompressed_size)  # Tiano: internal 8B header
        print(f"  → Tiano decompressed to {len(decomp)} bytes")
        return decomp
    
    elif algo == 0x02:
        decomp = efi_compressor.LzmaDecompress(compressed, uncompressed_size)
        print(f"  → LZMA (algo=0x02) decompressed to {len(decomp)} bytes")
        return decomp
    else:
        raise ValueError(f"Unknown compression algorithm: 0x{algo:02x}")


def compress_nested_fv(data: bytes, algo: int = 2) -> bytes:
    """Compress using Python LZMA (FORMAT_ALONE, preset=6).
    
    algo=0x01 = Tiano (too slow/segfaults for 6MB data via uefi_firmware)
    algo=0x02 = LZMA (faster, smaller, works in Python stdlib)
    """
    if algo == 0x01:
        # Try Tiano via uefi_firmware — may segfault on large data
        import warnings
        warnings.warn("Tiano compression may segfault on large data")
        tiano = efi_compressor.TianoCompress(data, min(len(data), 65536))
        result = struct.pack('<I', len(data)) + b'\x01' + tiano
    elif algo == 0x02:
        lz = lzma.compress(data, format=lzma.FORMAT_ALONE, preset=6)
        result = struct.pack('<I', len(data)) + b'\x02' + lz
    else:
        raise ValueError(f"Unknown algo: {algo}")
    
    print(f"  Compressed: {len(data)} → {len(result)} bytes (ratio {len(result)/len(data):.1%})")
    return result


def find_and_replace_pe32(volume: bytes, original_pe: bytes, patched_pe: bytes) -> bytes:
    """Find the Setup PE32 in the decompressed volume and replace it.
    
    Searches by Setup module GUID {899407d7-99fe-43d8-9a21-79ec328cac21}
    in the FFS file header, then locates the PE32 section (type 0x10).
    """
    # Setup module GUID {899407d7-99fe-43d8-9a21-79ec328cac21}
    # FFS stores GUID in mixed-endian: Data1 LE + Data2 LE + Data3 LE + Data4 BE
    # So: d7 07 94 89 | fe 99 | d8 43 | 9a 21 79 ec 32 8c ac 21
    guid_bytes = bytes([
        0xd7, 0x07, 0x94, 0x89,  # Data1 (LE)
        0xfe, 0x99,              # Data2 (LE)
        0xd8, 0x43,              # Data3 (LE)
        0x9a, 0x21, 0x79, 0xec, 0x32, 0x8c, 0xac, 0x21  # Data4 (BE)
    ])
    
    # FFS file header: 16B GUID + 1B integrity + 1B type + 3B attr + 3B size
    # Type 0x0B = RAW, 0x07 = FIRMWARE_VOLUME_IMAGE, etc.
    # For DXE driver: type 0x06 = EFI_FV_FILETYPE_DRIVER or 0x07 = FV_IMAGE
    
    idx = volume.find(guid_bytes)
    if idx < 0:
        raise ValueError(f"Setup module GUID not found in decompressed volume!")
    print(f"  GUID found at volume offset 0x{idx:x}")
    
    # Parse FFS header to find sections
    hdr = idx
    ffs_type = volume[hdr + 17]  # byte 17 = type
    ffs_size_raw = struct.unpack('<I', volume[hdr + 20:hdr + 24])[0] & 0x00FFFFFF
    print(f"  FFS file: type=0x{ffs_type:02x}, header_size=24, declared_size={ffs_size_raw}")
    
    # Sections start after 24B FFS header
    sec_off = hdr + 24
    
    # Scan sections: each section has 4B header (3B size LE + 1B type)
    pe32_off = None
    while sec_off + 4 < len(volume):
        sec_size_raw = struct.unpack('<I', volume[sec_off:sec_off + 4])[0] & 0x00FFFFFF
        sec_type = volume[sec_off + 3]
        sec_body = sec_off + 4
        
        sec_name = {0x10: 'PE32', 0x13: 'DEPEX', 0x14: 'VERSION', 0x15: 'UI', 
                    0x19: 'RAW', 0x01: 'COMPRESSION'}.get(sec_type, f'0x{sec_type:02x}')
        
        if sec_type == 0x10:  # PE32 section
            pe32_off = sec_body
            # Verify it matches the original PE32
            actual_end = min(sec_body + len(original_pe), len(volume))
            vol_pe = volume[sec_body:sec_body + min(32, len(original_pe))]
            match_pct = sum(1 for i in range(min(32, len(original_pe))) 
                          if vol_pe[i] == original_pe[i]) / min(32, len(original_pe)) * 100
            print(f"    Section: {sec_name} at 0x{sec_body:x}, size={sec_size_raw}, match={match_pct:.0f}%")
            
            if match_pct > 90:
                pe32_off = sec_body
                break
            else:
                print(f"    (low match, continuing scan)")
        
        if sec_size_raw == 0:
            break
        sec_off += sec_size_raw
        # Align to 4 bytes
        if sec_off % 4:
            sec_off += 4 - (sec_off % 4)
    
    if pe32_off is None:
        raise ValueError("PE32 section not found in Setup FFS file!")
    
    print(f"  PE32 found at volume offset 0x{pe32_off:x}")
    
    # Verify size
    if len(original_pe) != len(patched_pe):
        raise ValueError(f"Size mismatch: original={len(original_pe)} patched={len(patched_pe)}")
    
    # Replace
    patched_volume = bytearray(volume)
    patched_volume[pe32_off:pe32_off + len(patched_pe)] = patched_pe
    print(f"  ✓ Replaced {len(patched_pe)} bytes at offset 0x{pe32_off:x}")
    
    return bytes(patched_volume)


def main():
    print("=" * 60)
    print("G14 SF20GM6 - Patched Firmware Assembler")
    print("=" * 60)
    
    # Check files exist
    for path, label in [
        (BIN_PATH, "Original firmware"),
        (PATCHED_PE_PATH, "Patched PE32"),
        (ORIGINAL_PE_PATH, "Original PE32"),
    ]:
        if not os.path.exists(path):
            print(f"❌ {label} not found: {path}")
            sys.exit(1)
        print(f"✓ {label}: {os.path.getsize(path)} bytes")
    
    # Read inputs
    with open(BIN_PATH, 'rb') as f:
        firmware = bytearray(f.read())
    
    with open(PATCHED_PE_PATH, 'rb') as f:
        patched_pe = f.read()
    
    with open(ORIGINAL_PE_PATH, 'rb') as f:
        original_pe = f.read()
    
    print(f"\nOriginal firmware size: {len(firmware)} bytes")
    
    # ── Step 1: Extract compressed section data ──
    compressed_data = bytes(firmware[COMPRESSED_OFFSET:COMPRESSED_OFFSET + COMPRESSED_SIZE])
    print(f"\n1. Extracted compressed blob: {COMPRESSED_OFFSET:#x} - {COMPRESSED_OFFSET+COMPRESSED_SIZE:#x}")
    print(f"   Size: {len(compressed_data)} bytes")
    
    # ── Step 2: Decompress ──
    print(f"\n2. Decompressing...")
    decompressed = decompress_nested_fv(compressed_data)
    
    print(f"   Decompressed size: {len(decompressed)} bytes")
    
    # ── Step 3: Find and replace PE32 ──
    print(f"\n3. Replacing Setup PE32...")
    patched_volume = find_and_replace_pe32(decompressed, original_pe, patched_pe)
    
    # ── Step 4: Recompress ──
    print(f"\n4. Recompressing...")
    new_compressed = compress_nested_fv(patched_volume)
    
    # ── Step 5: Write back ──
    out_path = BIN_PATH.replace('.bin', '.PATCHED.bin')
    print(f"\n5. Writing patched firmware...")
    
    patched_firmware = bytearray(firmware)
    
    if len(new_compressed) > COMPRESSED_SIZE:
        print(f"   ⚠ New compressed data is LARGER ({len(new_compressed)} > {COMPRESSED_SIZE})")
        print(f"   This means the FFS size in the header needs updating too.")
        print(f"   Aborting to avoid corruption.")
        sys.exit(1)
    
    # Pad with 0xFF to maintain exact size
    patched_firmware[COMPRESSED_OFFSET:COMPRESSED_OFFSET + COMPRESSED_SIZE] = new_compressed.ljust(COMPRESSED_SIZE, b'\xff')
    
    with open(out_path, 'wb') as f:
        f.write(patched_firmware)
    
    print(f"   ✓ Written to: {out_path}")
    print(f"   Size: {len(patched_firmware)} bytes (unchanged)")
    print(f"   New compressed blob: {len(new_compressed)} bytes (was {COMPRESSED_SIZE})")
    if len(new_compressed) < COMPRESSED_SIZE:
        print(f"   Padded with 0xFF: {COMPRESSED_SIZE - len(new_compressed)} bytes")
    
    print(f"\n{'=' * 60}")
    print(f"DONE. Patched firmware at: {out_path}")
    print(f"{'=' * 60}")


if __name__ == '__main__':
    main()
