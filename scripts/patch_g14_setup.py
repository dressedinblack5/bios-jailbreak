#!/usr/bin/env python3
"""
G14 SF20GM6 BIOS: NOP SUPPRESS_IF/DISABLE_IF in Setup module's HII IFR Forms package.
Patches the PE32 .rsrc section directly via memoryview to avoid copy issues.
"""
import struct
import sys

SETUP_PE = "/home/dressedinblack/uefi_extract/g14/regions/region-bios/volume-0/file-9e21fd93-9c72-4c15-8c4b-e77f1db2d792/section0/section0/volume-9e21fd93-9c72-4c15-8c4b-e77f1db2d792/file-899407d7-99fe-43d8-9a21-79ec328cac21/section1.pe"
OUTPUT_PE = SETUP_PE.replace("section1.pe", "section1.patched.pe")

RSRC_OFF = 0x18220
RSRC_SIZE = 0x2FA60
HII_OFF = 0x60

def main():
    with open(SETUP_PE, 'rb') as f:
        pe_data = bytearray(f.read())
    
    # Use memoryview for efficient slice modification (no copy)
    rsrc = memoryview(pe_data)[RSRC_OFF:RSRC_OFF + RSRC_SIZE]
    
    # Parse HII PackageList
    pkg_list_len = struct.unpack('<I', rsrc[HII_OFF+16:HII_OFF+20])[0]
    end_off = HII_OFF + pkg_list_len
    pkg_off = HII_OFF + 20
    pkg_idx = 0
    
    total_nop = 0
    
    while pkg_off < end_off:
        if pkg_off + 4 > RSRC_SIZE:
            break
            
        pkg_len = struct.unpack('<I', bytes(rsrc[pkg_off:pkg_off+3]) + b'\x00')[0]
        pkg_type = rsrc[pkg_off+3]
        
        if pkg_len < 4:
            break  # invalid package
            
        next_off = pkg_off + pkg_len
        if next_off > end_off or next_off <= pkg_off:
            break  # overflow guard
        
        if pkg_type == 0x02:  # FORMS (IFR)
            ifr_start = pkg_off + 4
            ifr_len = pkg_len - 4
            print(f"IFR package: {ifr_len} bytes at rsrc+0x{ifr_start:x}")
            
            pos = 0
            patched = 0
            while pos < ifr_len - 2:
                abs_pos = ifr_start + pos
                op = rsrc[abs_pos]
                
                if op in (0x1E, 0x1F):
                    op_len = rsrc[abs_pos + 1]
                    if op_len > 0:
                        total_size = op_len + 2
                        if total_size <= ifr_len - pos:
                            name = "SUPPRESS_IF" if op == 0x1E else "DISABLE_IF"
                            print(f"  {name} at ifr+0x{pos:04x} (rsrc+0x{abs_pos:x}) len={total_size}")
                            for i in range(abs_pos, abs_pos + total_size):
                                rsrc[i] = 0x01
                            pos += total_size
                            patched += 1
                            total_nop += 1
                            continue
                pos += 1
            
            print(f"  => {patched} opcodes NOPped in this package")
        
        pkg_off = next_off
        pkg_idx += 1
    
    # Write patched PE
    with open(OUTPUT_PE, 'wb') as f:
        f.write(pe_data)
    
    print(f"\nPatched PE: {OUTPUT_PE}")
    print(f"Total NOPped: {total_nop}")
    
    # Verify
    with open(OUTPUT_PE, 'rb') as f:
        v_data = f.read()
    v_rsrc = v_data[RSRC_OFF:RSRC_OFF + RSRC_SIZE]
    
    remaining = sum(1 for b in v_rsrc if b in (0x1E, 0x1F))
    print(f"Remaining 0x1E/0x1F in .rsrc: {remaining} (expected >0 since expressions may use these bytes)")
    
    return 0

if __name__ == '__main__':
    sys.exit(main())
