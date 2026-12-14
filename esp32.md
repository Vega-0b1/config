# ESP32 Documentation Dumps (`~/edu/zStore/scrapes/`)

Loaded through Uncertainty & Verification R1b in `AGENT.md`. These dumps are looked up with the rules in that section.

- `esp32_doit_devkit_v1.txt` — DOIT ESP32 DevKit V1 board page from espboards.dev (third-party), scraped 2026-10-28: the 30-pin header order (physical pin → GPIO), boot/strapping guidance per pin, board power and USB-serial notes. The only source for the header layout; chip-level facts belong to the Espressif datasheets
- `esp32_datasheet.txt` — ESP32 Series Datasheet v5.3 (Espressif), scraped 2026-10-28; one dump page per PDF page. Authoritative for chip pin functions, strapping pins, electrical limits and peripherals
- `esp32_wroom32_datasheet.txt` — ESP32-WROOM-32 module datasheet v3.8 (Espressif), scraped 2026-10-28; one dump page per PDF page. Module pin definitions, electrical characteristics, reference schematics
