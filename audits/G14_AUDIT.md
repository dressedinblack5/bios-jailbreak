# Auditoría: G14 SF20GM6 - MF50GM V1.5 UNLOCK.bin

## Archivo
- **Ruta**: `Generacion G14 - SF20GM6 - MF50GM 1.5/G14 SF20GM6 - MF50GM V1.5 UNLOCK.bin`
- **Tamaño**: 8,388,608 bytes (8 MB)
- **Plataforma**: Intel Apollo Lake (SoC)
- **TPM**: Intel PTT fTPM (firmware TPM, no chip discreto)
- **Formato**: IFWI no-estándar (SPI descriptor `5aa5f00f` en 0x10)

## Estructura Flash

### Layout General
| Region | Offset | Tamaño | Descripción |
|--------|--------|--------|-------------|
| SPI Descriptor | 0x000000 | 4KB | `5aa5f00f` (no Intel std) |
| IFWI / PE modules | 0x001000+ | ~1.5MB | 50+ módulos PE32 sin FV headers |
| NVAR store (primary) | 0x18627C | ~3KB | Variables de configuración |
| NVAR backups | 0x21F000-0x250000 | ~200KB | 7 copias redundantes |
| BIOS data / defaults | 0x225268-0x250518 | | Región de datos (Setup backups) |
| 0xFF (vacio) | 0x186EEC-0x21F000 | ~364KB | Relleno |
| FSP ($AMIFSP$) | 0x7FE094 | | Intel Firmware Support Package |

### Firma
- BIOS Version: V1.02.00
- Intel FSP v2.2 ($AMIFSP$)
- No Intel BootGuard detectado

## Análisis NVAR

### Mapa de Variables

| Variable | Offset (primary) | Tipo | Valor |
|----------|------------------|------|-------|
| StdDefaults | 0x18627C | NVARI | Defaults de fábrica |
| **Setup** | **0x1862A4** | **NVARj** | **257 bytes de opciones BIOS** |
| PlatformLang | 0x1868FC | NVAR. | "en-US" |
| Timeout | 0x186920 | NVAR. | 0x0002 (2 seg) |
| AMITSESetup | 0x18693B | custom | Vacío (todo 0x00) |
| NewOptionPolicy | 0x18699C | NVAR. | — |
| UsbSupport | 0x1869B8 | NVARG | 0x01 |
| NetworkStackVar | 0x1869FC | NVAR$ | — |
| SecureBootSetup | 0x186A2A | NVAR" | 0x00 0x00 0x01 (SecureBoot=OFF) |
| FixedBootGroup | 0x186A4C | NVAR: | — |
| PCI_COMMON | 0x186A7C | NVAR. | — |
| FixedBoot | 0x186A9C | NVAR. | 669 bytes de orden de boot |

### Setup NVAR (257 bytes en 0x1862A4)

**Estructura**:
- Byte 0: versión (0x00)
- Bytes 1-255: valores de opciones BIOS

**Formato de valores**:
- `0x00` = Deshabilitado/Off
- `0x01` = Habilitado/On
- `0x02` = Auto/Detect
- `0xFE` = Default de fábrica
- `0xFF` = Reserved

**Patrones detectados** (sin IFR no se puede mapear byte→opción):
- Offset 0x00: Version byte (siempre 00)
- Offset 0x1B-0x23: Configuración de boot order/device
- Offset 0xC0-0xCF: Valores repetitivos 01 (grupo de opciones relacionadas)
- Offset 0xD0-0xD7: Alternancia 01/00 (opciones de features)
- Offset 0x164(0x): Valor 0x2C 0x01 0x64 (timers/delays)
- Notar: valores como `71 02 71 02 0F 0F` en offset ~0xC8 sugiere opciones numéricas (timeouts)

### Copias de Respaldo

Setup NVAR aparece en 7 ubicaciones:
1. **0x186293** (PRIMARY - defaults de fábrica)
2. **0x21F0A7** (backup 1 - defaults)
3. **0x21FBF0** (backup 2 - defaults)
4. **0x2233B7** (backup 3 - **runtime modified** - attrs `f3ea` vs `ff ff`)
5. **0x23F0A7** (backup 4 - defaults)
6. **0x23FBF0** (backup 5 - defaults)
7. **0x250106** (backup 6 - **runtime modified** - attrs `9306`)

Los backups 4 y 6 (con attrs diferentes) contienen valores **modificados en runtime**:
- Byte 15: 01 vs 00 en la default
- Byte 21: 01 vs 02 en la default

### Cross-Reference G14/G15/EJ20GM2

| Archivo | NVAR count | Setup offset | Defaults (first 16 bytes) |
|---------|-----------|-------------|--------------------------|
| G14 UNLOCK | 513 | 0x186293 | `00 01 01 01 01 01 00 00 01 01 00 01 01 00 01 00` |
| G15 UNLOCKED | 425 | 0x186453 | `00 01 01 01 01 01 00 00 01 01 00 01 01 00 01 00` |
| EJ20GM2 V2.0 | 655 | 0x1860D3 | `00 01 01 01 01 01 00 00 01 01 00 01 01 00 01 00` |

Los defaults Setup son **100% idénticos** entre los tres. EJ20GM2 tiene más entradas NVAR pero mismas defaults.

## Búsqueda de Logo de Boot

### Resultados
| Formato | Encontrado? | Detalle |
|---------|------------|---------|
| BMP | No (5 falsos positivos "BM" en código) |
| PNG | No |
| JPEG | No |
| GIF | No |
| EJA (AMI) | No |
| HII Package | No |
| BootLogo DXE | No |
| Strings "Logo" | No |
| Strings "Splash" | No |

### Conclusión
El logo de boot está embebido dentro de un módulo PE32 comprimido dentro del IFWI no-estándar. No se puede extraer sin las herramientas adecuadas (UEFITool, uefi-firmware-parser, UTK) ejecutadas en un entorno donde se puedan instalar.

## Opciones de Modificación Viables

### 1. Parcheo de defaults NVAR (recomendado)
- **Qué**: Modificar bytes del Setup NVAR en 0x1862A4 + backups
- **Riesgo**: Bajo (cambio en defaults, no en código)
- **Problema**: Sin IFR no sabemos qué byte controla qué opción
- **Workaround**: Usar referencia de máquina con opciones deseadas, o dump del Setup después de configurar manualmente

### 2. Reemplazo de logo de boot
- **Requiere**: UEFITool/uefi-firmware-parser para extraer PE32, modificar recurso BMP, re-ensamblar
- **No factible** sin entorno con herramientas

### 3. Desbloqueo de menús ocultos del BIOS
- **Requiere**: IFR patching dentro del módulo SetupBrowser DXE
- **No factible** sin extracción de PE32 comprimidos

## Notas Técnicas

- Intel PTT fTPM = no hay chip TPM físico → hardware bypass (R112) **no aplica**
- La única vía de unlock para G14 es flashear este .bin o su locked original
- IFR no accesible: estructura IFWI no usa FV headers estándar, los módulos PE32 están "sueltos" sin wrapping
- SecureBootSetup = `00 00 01` (SecureBoot deshabilitado en defaults)
- NETWORK_STACK habilitado por default
- Existen +500 referencias NVAR en total en el archivo
