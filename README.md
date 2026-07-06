# pack-binarios-tools

Tools y análisis para los binarios de firmware de netbooks del programa Conectar Igualdad (G1-G16).

## Estructura

```
pack-binarios-tools/
├── scripts/
│   ├── patch_g14_setup.py         # Parchea IFR SUPPRESS_IF/DISABLE_IF para menús ocultos (G14 SF20GM6)
│   └── patch_rsrc_ifr.py          # Versión anterior del patcher IFR
├── logos/
│   └── g14_logo_new.bmp           # Logo de boot custom 326x203 24bpp generado
├── firmware/
│   └── G1_EXO352_UNLOCKED_ATTEMPT.bin  # G1 EXO 352 con TPM-check NOPeado
├── audits/
│   └── AUDITORIA_G14.md           # Auditoría completa del G14 SF20GM6 UNLOCK.bin
└── uefi_extract/
    └── g14/                        # Extracción completa del DXE FV con uefi_firmware
```

## Scripts

### patch_g14_setup.py
Parchea el módulo **Setup** DXE del G14 SF20GM6: reemplaza opcodes `SUPPRESS_IF` (0x1E) y `DISABLE_IF` (0x1F) del HII IFR por NOPs (0x01), revelando opciones ocultas en el BIOS setup.

**Uso**: modificar la ruta al `section1.pe` dentro del script y ejecutar:
```bash
python3 patch_g14_setup.py
```
Genera `section1.patched.pe`. Para ensamblar el binario final se necesita re-empaquetar el FV con UEFITool/UTK.

## Firmwares

| Archivo | Generación | Método | Estado |
|---------|-----------|--------|--------|
| G1_EXO352_UNLOCKED_ATTEMPT.bin | G1 (EXO 352) | 6 JCC→NOP en BCPTCG | No verificado |

## Notas

- Los firmwares originales en `Pack_Binarios_G1_G16/` **no se modifican**
- `uefi_extract/` contiene 1766 archivos extraídos del DXE FV (176 DXE drivers, ~63MB)
- Extracción hecha con `uefi_firmware` v1.16
