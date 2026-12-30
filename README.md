# KugaDiag — Ford Kuga 2018 1.5 EcoBoost 4x4 (182 HP)

**Windows 11 Fluent** görünümünde (Açık/Koyu tema destekli), **2018 Ford Kuga MK2.5 1.5 EcoBoost Intelligent AWD 182 HP (6F35)** için özelleştirilmiş ELM327 USB V1.5 arıza tespit ve simülasyon arayüzü.

## Çalıştırma

```powershell
cd C:\Users\pc10\.gemini\antigravity\scratch\obd2_diagnostics
python main.py
```

## Araç Profili & Özellikler

- **Motor / ECU:** 1.5L EcoBoost Turbo GDI (182 HP / 240 Nm) — `BOSCH MEDG17.0 / PCM`
- **Şanzıman / Çekiş:** 6F35 6 İleri Otomatik — Intelligent AWD (4x4)
- **VIN:** `WF0AXXWPMAJS48219` (2018 Model Yılı — Ford Werke GmbH / Valencia)
- **Canlı Metrikler:** RPM (7000 rpm skala), Hız, ECT Hararet, **Turbo Takviye (bar)**, **Yüksek Basınç Yakıt Rayı / FRP (bar)**, Motor Yükü, **LTFT Yakıt Düzeltme (%)**, Akü/BMS (V), Ateşleme Avansı ve AWD Arka Tork Payı (simüle).
- **1.5 EcoBoost & 4x4 Arıza Kodları (Türkçe):** `P0300`, `P0302` (tekleme / soğutma suyu kontrolü), `P0299`, `P0234` (turbo / bypass valfi), `P0087` (HPFP/FRP), `P0171` (EVAP purge valfi / fakir karışım), `P0420`, `P0118`, `P0128`, `P0562` (BMS), `P0741` (6F35), `U0100`, `U0136` (RDU/AWD), `U0155` (IPC).
- **Gerçek ELM327 USB V1.5:** Kablo geldiğinde `pip install pyserial` kurup sol üstten `COMx` portunu seçmeniz yeterli.
