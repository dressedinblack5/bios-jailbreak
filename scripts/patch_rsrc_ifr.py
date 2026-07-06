#!/usr/bin/env python3
"""
Parse PE32 .rsrc section: find HII IFR packages, NOP SUPPRESS_IF/DISABLE_IF.
"""

import struct, sys, os

EFI_IFR_NOP = 0x01

def parse_pe(data):
    if data[:2] != b'MZ':
        raise ValueError("Not MZ")
    e_lfanew = struct.unpack('<I', data[0x3c:0x40])[0]
    if data[e_lfanew:e_lfanew+4] != b'PE\x00\x00':
        raise ValueError("Not PE")
    num_sections = struct.unpack('<H', data[e_lfanew+6:e_lfanew+8])[0]
    opt_hdr_size = struct.unpack('<H', data[e_lfanew+0x14:e_lfanew+0x16])[0]
    s_start = e_lfanew + 0x18 + opt_hdr_size
    for i in range(num_sections):
        s = s_start + i*40
        name = data[s:s+8].rstrip(b'\x00').decode('ascii', errors='replace')
        if name == '.rsrc':
            return {
                'raw_off': struct.unpack('<I', data[s+20:s+24])[0],
                'raw_size': struct.unpack('<I', data[s+16:s+20])[0],
            }
    return None

def parse_resource_dir(rsrc, base_off=0, depth=0):
    """Parse PE resource directory recursively. Returns list of (data_off, data_size, path)."""
    if base_off + 16 > len(rsrc):
        return []
    num_name_entries = struct.unpack('<H', rsrc[base_off+12:base_off+14])[0]
    num_id_entries = struct.unpack('<H', rsrc[base_off+14:base_off+16])[0]
    total = num_name_entries + num_id_entries
    
    results = []
    for i in range(total):
        e_off = base_off + 16 + i*8
        name_id = struct.unpack('<I', rsrc[e_off:e_off+4])[0]
        data_entry = struct.unpack('<I', rsrc[e_off+4:e_off+8])[0]
        is_dir = (data_entry & 0x80000000) != 0
        sub_off = data_entry & 0x7FFFFFFF
        
        entry_label = f"ID={name_id}" if not (name_id & 0x80000000) else f"name={name_id & 0x7FFFFFFF}"
        
        if is_dir:
            sub_results = parse_resource_dir(rsrc, sub_off, depth+1)
            for r in sub_results:
                results.append((r[0], r[1], f"{entry_label}/{r[2]}"))
        else:
            if sub_off + 16 <= len(rsrc):
                data_rva = struct.unpack('<I', rsrc[sub_off:sub_off+4])[0]
                data_size = struct.unpack('<I', rsrc[sub_off+4:sub_off+8])[0]
                results.append((data_rva, data_size, entry_label))
    
    return results

def find_ifr_in_data(data, offset, label):
    """Check if data contains IFR (search for FORM_SET 0x0E). 
    Returns list of (ifr_offset_in_rsrc, size) for IFR regions found."""
    results = []
    
    # Search for FormSet opcodes (0x0E) with valid length
    for i in range(len(data) - 3):
        if data[i] == 0x0E:
            # Check for narrow length with valid value (2+)
            len_b = data[i+1]
            if len_b & 0x80:
                if i+2 < len(data):
                    total = ((len_b & 0x7F) << 8) | data[i+2]
                else:
                    continue
            elif len_b >= 2:
                total = len_b
            else:
                continue
            
            # Verify: FORM_SET total is typically 20-2000 bytes for real IFR
            if 20 <= total <= 5000 and i + total <= len(data):
                results.append((offset + i, total))
    
    return results

def scan_ifr_opcodes(data, offset_in_rsrc, base_rsrc_off):
    """Within an IFR region, find SUPPRESS_IF (0x1E) and DISABLE_IF (0x1F)."""
    results = []
    i = 0
    while i < len(data):
        if i >= len(data):
            break
        opcode = data[i]
        
        # NOP is single byte
        if opcode == EFI_IFR_NOP:
            i += 1
            continue
        
        # Check for 2-byte minimal header
        if i + 1 >= len(data):
            break
        
        len_b = data[i+1]
        if len_b & 0x80:
            if i + 2 >= len(data):
                break
            total = ((len_b & 0x7F) << 8) | data[i+2]
        else:
            total = len_b
        
        total = max(total, 2)  # minimum: opcode + length
        
        if total > len(data) - i:
            break
        
        if opcode in (0x1E, 0x1F):
            name = "SUPPRESS_IF" if opcode == 0x1E else "DISABLE_IF"
            abs_off = offset_in_rsrc + i
            body_len = total - 2  # subtract opcode + length
            context = data[i:i+min(total+8, 24)].hex()
            results.append({
                'rsrc_off': abs_off,
                'pe_off': base_rsrc_off + abs_off,
                'opcode': opcode,
                'name': name,
                'total': total,
                'body_len': body_len,
                'context': context,
            })
        
        i += total
    
    return results

def main():
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} <section1.pe> [--output patched.pe] [--list-only]")
        sys.exit(1)
    
    input_path = sys.argv[1]
    list_only = '--list-only' in sys.argv
    output_path = None
    if '--output' in sys.argv:
        idx = sys.argv.index('--output')
        if idx + 1 < len(sys.argv):
            output_path = sys.argv[idx+1]
    if output_path is None and not list_only:
        output_path = input_path.replace('.pe', '_patched.pe')
    
    with open(input_path, 'rb') as f:
        pe_data = f.read()
    
    rsrc = parse_pe(pe_data)
    if not rsrc:
        print("No .rsrc section found!")
        return
    
    rsrc_data = pe_data[rsrc['raw_off']:rsrc['raw_off']+rsrc['raw_size']]
    print(f".rsrc: offset=0x{rsrc['raw_off']:x}, size=0x{rsrc['raw_size']:x} ({rsrc['raw_size']} bytes)")
    
    # Parse resource directory
    entries = parse_resource_dir(rsrc_data, 0)
    print(f"\nResource directory entries:")
    for rva, size, path in entries:
        print(f"  0x{rva:06x} ({size:>6}B) {path}")
    
    # Check each resource data entry for IFR
    print(f"\nLooking for IFR FormSets in resource entries...")
    all_ifr_ops = []
    
    for rva, size, path in entries:
        if rva + size > len(rsrc_data):
            continue
        entry_data = rsrc_data[rva:rva+size]
        
        form_sets = find_ifr_in_data(entry_data, rva, path)
        
        for fs_off, fs_size in form_sets:
            print(f"\n>>> IFR FormSet found: {path}")
            print(f"    .rsrc offset: 0x{fs_off:x}, size: {fs_size} bytes")
            
            # Calculate the offset within the entry data
            inner_off = fs_off - rva
            ifr_region = entry_data[inner_off:inner_off+fs_size]
            
            # Scan for SUPPRESS_IF / DISABLE_IF
            ops = scan_ifr_opcodes(ifr_region, fs_off, rsrc['raw_off'])
            
            if ops:
                print(f"    Found {len(ops)} SUPPRESS_IF/DISABLE_IF:")
                for op in ops:
                    print(f"      [0x{op['rsrc_off']:06x}] {op['name']}: total={op['total']}, body={op['body_len']}B ctx={op['context']}")
                all_ifr_ops.extend(ops)
            else:
                print(f"    WARNING: FormSet found but no SUPPRESS_IF/DISABLE_IF inside!")
                # Show first bytes of FormSet
                print(f"    FormSet start: {ifr_region[:min(64, fs_size)].hex()}")
    
    # Also scan entire .rsrc for standalone IFR regions (not in resource directory)
    # Some AMI BIOSes embed IFR directly without resource directory entries
    print(f"\n--- Additional scan: raw 0x0E (FormSet) search in full .rsrc ---")
    for i in range(len(rsrc_data) - 10):
        if rsrc_data[i] == 0x0E:
            len_b = rsrc_data[i+1]
            if len_b & 0x80:
                if i+2 < len(rsrc_data):
                    total = ((len_b & 0x7F) << 8) | rsrc_data[i+2]
                else:
                    continue
            else:
                total = len_b
            
            if 20 <= total <= 5000 and i+total <= len(rsrc_data):
                # Check if this FormSet is already in our found list
                already_found = any(abs(fs['rsrc_off'] - i) < fs['total'] for fs in all_ifr_ops)
                if not already_found:
                    print(f"\n>>> ADDITIONAL FormSet at .rsrc offset 0x{i:x}, size={total}")
                    # Check if in resource entry range
                    in_entry = False
                    for rva, sz, path in entries:
                        if rva <= i < rva+sz:
                            in_entry = True
                            print(f"    (inside {path} entry)")
                            break
                    if not in_entry:
                        print(f"    (OUTSIDE resource directory entries - direct IFR)")
                    
                    ifr_region = rsrc_data[i:i+total]
                    ops = scan_ifr_opcodes(ifr_region, i, rsrc['raw_off'])
                    if ops:
                        print(f"    Found {len(ops)} SUPPRESS_IF/DISABLE_IF:")
                        for op in ops:
                            print(f"      [0x{op['rsrc_off']:06x}] {op['name']}: total={op['total']}, body={op['body_len']}B ctx={op['context']}")
                        all_ifr_ops.extend(ops)
    
    if not all_ifr_ops:
        print("\nNo IFR SUPPRESS_IF/DISABLE_IF found in .rsrc.")
        return
    
    print(f"\n{'='*60}")
    print(f"TOTAL: {len(all_ifr_ops)} SUPPRESS_IF/DISABLE_IF opcodes found")
    
    if list_only:
        return
    
    # Apply patches: NOP each opcode (replace with 0x01 bytes)
    patched_rsrc = bytearray(rsrc_data)
    patches_applied = []
    
    for op in all_ifr_ops:
        off = op['rsrc_off']
        total = op['total']
        for j in range(total):
            patched_rsrc[off + j] = EFI_IFR_NOP
        patches_applied.append((off, op['name'], total))
    
    # Write modified PE
    pe_array = bytearray(pe_data)
    pe_array[rsrc['raw_off']:rsrc['raw_off']+rsrc['raw_size']] = bytes(patched_rsrc)
    
    with open(output_path, 'wb') as f:
        f.write(bytes(pe_array))
    
    print(f"\nPatched {len(patches_applied)} opcodes to NOPs:")
    for off, name, total in patches_applied:
        print(f"  0x{off:06x}: {name} ({total} bytes)")
    
    print(f"\nWrote: {output_path}")
    print(f"\nNext steps:")
    print(f"  1. Copy patched PE32 back to section1.pe")
    print(f"  2. Rebuild file.obj (FFS container)")
    print(f"  3. Rebuild firmware with uefi-firmware-parser -o")


if __name__ == '__main__':
    main()
