"""Ford Kuga 2018 1.5 EcoBoost 4x4 (182 HP) ELM327 USB V1.5 simulator & serial transport."""

from __future__ import annotations

import math
import random
import threading
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, replace

from obd_protocol import encode_dtc


@dataclass(frozen=True)
class VehicleProfile:
    key: str
    name: str
    generation: str
    engine: str
    fuel: str
    drivetrain: str
    transmission: str
    vin: str
    protocol: str
    can_bus_note: str
    idle_rpm: float
    max_rpm: float
    normal_coolant: float
    base_map_kpa: float
    max_boost_kpa: float
    maf_idle: float
    maf_peak: float
    rail_pressure_idle_kpa: float
    rail_pressure_peak_kpa: float
    ecu_name: str
    torque_nm: int
    default_dtcs: tuple[str, ...] = ()
    default_pending: tuple[str, ...] = ()
    brand: str = ""
    model: str = ""


VEHICLE_PROFILES: dict[str, VehicleProfile] = {
    "kuga_2018_ecoboost_182": VehicleProfile(
        key="kuga_2018_ecoboost_182",
        name="Ford Kuga 2018 1.5 EcoBoost 4x4",
        generation="MK2.5 Makyajlı (C520 — 2018)",
        engine="1.5L EcoBoost Turbo GDI — 182 HP / 240 Nm",
        fuel="Benzin",
        drivetrain="Intelligent AWD (4x4)",
        transmission="6 İleri Otomatik (6F35)",
        vin="WF0AXXWPMAJS48219",
        protocol="ISO 15765-4 (CAN 11/500)",
        can_bus_note="HS-CAN: PCM/TCM(6F35)/AWD/ABS  •  MS-CAN: BCM/IPC/APIM",
        idle_rpm=750.0,
        max_rpm=6500.0,
        normal_coolant=92.0,
        base_map_kpa=34.0,
        max_boost_kpa=232.0,
        maf_idle=2.8,
        maf_peak=148.0,
        rail_pressure_idle_kpa=4200.0,
        rail_pressure_peak_kpa=19800.0,
        ecu_name="BOSCH MEDG17.0 / PCM",
        torque_nm=240,
        default_dtcs=("P0299", "P0171"),
        default_pending=("P0302",),
    ),
    # --- Otomobil Modelleri ---
    "fiesta_2019_10_ecoboost": VehicleProfile(
        key="fiesta_2019_10_ecoboost",
        name="Ford Fiesta 2019 1.0 EcoBoost",
        generation="MK8 (B479 — 2019)",
        engine="1.0L EcoBoost 3 Silindir Turbo — 100 HP / 170 Nm",
        fuel="Benzin",
        drivetrain="Önden Çekiş (FWD)",
        transmission="6 İleri Manuel (6MX65)",
        vin="WF0JXXGAHJKS12041",
        protocol="ISO 15765-4 (CAN 11/500)",
        can_bus_note="HS-CAN: PCM/ABS/PSCM  •  MS-CAN: BCM/IPC/APIM",
        idle_rpm=800.0,
        max_rpm=6500.0,
        normal_coolant=90.0,
        base_map_kpa=32.0,
        max_boost_kpa=210.0,
        maf_idle=2.1,
        maf_peak=88.0,
        rail_pressure_idle_kpa=4000.0,
        rail_pressure_peak_kpa=18500.0,
        ecu_name="BOSCH MED17.0.1 / PCM",
        torque_nm=170,
        default_dtcs=("P0420",),
        default_pending=(),
    ),
    "focus_2021_15_ecoblue": VehicleProfile(
        key="focus_2021_15_ecoblue",
        name="Ford Focus 2021 1.5 EcoBlue",
        generation="MK4 (C519 — 2021)",
        engine="1.5L EcoBlue Turbo Dizel — 120 HP / 300 Nm",
        fuel="Dizel",
        drivetrain="Önden Çekiş (FWD)",
        transmission="8 İleri Otomatik (8F24)",
        vin="WF0NXXGCHNMB33108",
        protocol="ISO 15765-4 (CAN 11/500)",
        can_bus_note="HS-CAN: PCM/TCM(8F24)/ABS  •  MS-CAN: BCM/IPC/SYNC3",
        idle_rpm=780.0,
        max_rpm=5000.0,
        normal_coolant=88.0,
        base_map_kpa=98.0,
        max_boost_kpa=245.0,
        maf_idle=6.5,
        maf_peak=132.0,
        rail_pressure_idle_kpa=28000.0,
        rail_pressure_peak_kpa=180000.0,
        ecu_name="BOSCH MD1CS005 / PCM",
        torque_nm=300,
        default_dtcs=("P2002",),
        default_pending=("P0401",),
    ),
    "focus_2018_15_ecoboost": VehicleProfile(
        key="focus_2018_15_ecoboost",
        name="Ford Focus 2018 1.5 EcoBoost",
        generation="MK3.5 Makyajlı (C346 — 2018)",
        engine="1.5L EcoBoost Turbo GDI — 150 HP / 240 Nm",
        fuel="Benzin",
        drivetrain="Önden Çekiş (FWD)",
        transmission="6 İleri Otomatik (6F35)",
        vin="WF05XXGCC5JR77214",
        protocol="ISO 15765-4 (CAN 11/500)",
        can_bus_note="HS-CAN: PCM/TCM(6F35)/ABS  •  MS-CAN: BCM/IPC/APIM",
        idle_rpm=750.0,
        max_rpm=6500.0,
        normal_coolant=92.0,
        base_map_kpa=34.0,
        max_boost_kpa=220.0,
        maf_idle=2.7,
        maf_peak=128.0,
        rail_pressure_idle_kpa=4200.0,
        rail_pressure_peak_kpa=19500.0,
        ecu_name="BOSCH MEDG17.0 / PCM",
        torque_nm=240,
        default_dtcs=(),
        default_pending=("P0171",),
    ),
    "mondeo_2019_20_tdci": VehicleProfile(
        key="mondeo_2019_20_tdci",
        name="Ford Mondeo 2019 2.0 TDCi",
        generation="MK5 (CD391 — 2019)",
        engine="2.0L TDCi Duratorq Turbo Dizel — 180 HP / 400 Nm",
        fuel="Dizel",
        drivetrain="Önden Çekiş (FWD)",
        transmission="6 İleri PowerShift (MPS6)",
        vin="WF0EXXWPCEKS55412",
        protocol="ISO 15765-4 (CAN 11/500)",
        can_bus_note="HS-CAN: PCM/TCM(MPS6)/ABS  •  MS-CAN: BCM/IPC/APIM",
        idle_rpm=780.0,
        max_rpm=4800.0,
        normal_coolant=89.0,
        base_map_kpa=99.0,
        max_boost_kpa=255.0,
        maf_idle=8.2,
        maf_peak=175.0,
        rail_pressure_idle_kpa=30000.0,
        rail_pressure_peak_kpa=185000.0,
        ecu_name="DELPHI DCM6.1 / PCM",
        torque_nm=400,
        default_dtcs=("P0401",),
        default_pending=(),
    ),
    "cmax_2017_15_tdci": VehicleProfile(
        key="cmax_2017_15_tdci",
        name="Ford C-Max 2017 1.5 TDCi",
        generation="MK2 Makyajlı (C344 — 2017)",
        engine="1.5L TDCi Duratorq — 120 HP / 270 Nm",
        fuel="Dizel",
        drivetrain="Önden Çekiş (FWD)",
        transmission="6 İleri PowerShift (6DCT250)",
        vin="WF0VXXGCEVHR88123",
        protocol="ISO 15765-4 (CAN 11/500)",
        can_bus_note="HS-CAN: PCM/TCM/ABS  •  MS-CAN: BCM/IPC",
        idle_rpm=790.0,
        max_rpm=4800.0,
        normal_coolant=88.0,
        base_map_kpa=98.0,
        max_boost_kpa=235.0,
        maf_idle=6.4,
        maf_peak=128.0,
        rail_pressure_idle_kpa=27000.0,
        rail_pressure_peak_kpa=170000.0,
        ecu_name="BOSCH EDC17C70 / PCM",
        torque_nm=270,
        default_dtcs=(),
        default_pending=(),
    ),
    "bmax_2016_10_ecoboost": VehicleProfile(
        key="bmax_2016_10_ecoboost",
        name="Ford B-Max 2016 1.0 EcoBoost",
        generation="JK8 (2016)",
        engine="1.0L EcoBoost Turbo — 100 HP / 170 Nm",
        fuel="Benzin",
        drivetrain="Önden Çekiş (FWD)",
        transmission="5 İleri Manuel (IB5)",
        vin="WF0KXXERJKGR29405",
        protocol="ISO 15765-4 (CAN 11/500)",
        can_bus_note="HS-CAN: PCM/ABS/EPS  •  MS-CAN: BCM/IPC",
        idle_rpm=800.0,
        max_rpm=6500.0,
        normal_coolant=91.0,
        base_map_kpa=33.0,
        max_boost_kpa=205.0,
        maf_idle=2.1,
        maf_peak=86.0,
        rail_pressure_idle_kpa=3900.0,
        rail_pressure_peak_kpa=18000.0,
        ecu_name="BOSCH MED17.0.1 / PCM",
        torque_nm=170,
        default_dtcs=(),
        default_pending=(),
    ),
    "smax_2018_20_tdci": VehicleProfile(
        key="smax_2018_20_tdci",
        name="Ford S-Max 2018 2.0 TDCi",
        generation="MK2 (CD539 — 2018)",
        engine="2.0L TDCi Duratorq — 180 HP / 400 Nm",
        fuel="Dizel",
        drivetrain="Önden Çekiş (FWD)",
        transmission="6 İleri PowerShift (MPS6)",
        vin="WF0JXXWPCJJS64021",
        protocol="ISO 15765-4 (CAN 11/500)",
        can_bus_note="HS-CAN: PCM/TCM(MPS6)/ABS  •  MS-CAN: BCM/IPC/APIM",
        idle_rpm=780.0,
        max_rpm=4800.0,
        normal_coolant=89.0,
        base_map_kpa=99.0,
        max_boost_kpa=255.0,
        maf_idle=8.4,
        maf_peak=178.0,
        rail_pressure_idle_kpa=30000.0,
        rail_pressure_peak_kpa=185000.0,
        ecu_name="DELPHI DCM6.1 / PCM",
        torque_nm=400,
        default_dtcs=(),
        default_pending=(),
    ),
    "galaxy_2018_20_tdci": VehicleProfile(
        key="galaxy_2018_20_tdci",
        name="Ford Galaxy 2018 2.0 TDCi",
        generation="MK3 (CD390 — 2018)",
        engine="2.0L TDCi Duratorq — 180 HP / 400 Nm",
        fuel="Dizel",
        drivetrain="Önden Çekiş (FWD)",
        transmission="6 İleri PowerShift (MPS6)",
        vin="WF0KXXWPCKJS71033",
        protocol="ISO 15765-4 (CAN 11/500)",
        can_bus_note="HS-CAN: PCM/TCM(MPS6)/ABS  •  MS-CAN: BCM/IPC",
        idle_rpm=780.0,
        max_rpm=4800.0,
        normal_coolant=89.0,
        base_map_kpa=99.0,
        max_boost_kpa=252.0,
        maf_idle=8.5,
        maf_peak=178.0,
        rail_pressure_idle_kpa=30000.0,
        rail_pressure_peak_kpa=185000.0,
        ecu_name="DELPHI DCM6.1 / PCM",
        torque_nm=400,
        default_dtcs=(),
        default_pending=(),
    ),
    "mustang_2020_23_ecoboost": VehicleProfile(
        key="mustang_2020_23_ecoboost",
        name="Ford Mustang 2020 2.3 EcoBoost",
        generation="S550 Makyajlı (2020)",
        engine="2.3L EcoBoost Turbo GDI — 290 HP / 440 Nm",
        fuel="Benzin",
        drivetrain="Arkadan İtiş (RWD)",
        transmission="10 İleri Otomatik (10R80)",
        vin="1FA6P8TH4L5109284",
        protocol="ISO 15765-4 (CAN 11/500)",
        can_bus_note="HS-CAN: PCM/TCM(10R80)/ABS  •  MS-CAN: BCM/IPC/SYNC3",
        idle_rpm=720.0,
        max_rpm=6500.0,
        normal_coolant=93.0,
        base_map_kpa=35.0,
        max_boost_kpa=248.0,
        maf_idle=3.6,
        maf_peak=235.0,
        rail_pressure_idle_kpa=4800.0,
        rail_pressure_peak_kpa=21000.0,
        ecu_name="BOSCH MEDG17.0 / PCM",
        torque_nm=440,
        default_dtcs=(),
        default_pending=("P0300",),
    ),
    "kaplus_2018_12_tivct": VehicleProfile(
        key="kaplus_2018_12_tivct",
        name="Ford Ka+ 2018 1.2 Ti-VCT",
        generation="MK3 (2018)",
        engine="1.2L Ti-VCT Atmosferik — 85 HP / 112 Nm",
        fuel="Benzin",
        drivetrain="Önden Çekiş (FWD)",
        transmission="5 İleri Manuel (IB5)",
        vin="WF0UXXGAFUJT44109",
        protocol="ISO 15765-4 (CAN 11/500)",
        can_bus_note="HS-CAN: PCM/ABS/EPS  •  MS-CAN: BCM/IPC",
        idle_rpm=780.0,
        max_rpm=6300.0,
        normal_coolant=90.0,
        base_map_kpa=31.0,
        max_boost_kpa=101.0,
        maf_idle=1.9,
        maf_peak=68.0,
        rail_pressure_idle_kpa=380.0,
        rail_pressure_peak_kpa=420.0,
        ecu_name="BOSCH ME17.0.3 / PCM",
        torque_nm=112,
        default_dtcs=(),
        default_pending=(),
    ),
    "escort_1998_16_zetec": VehicleProfile(
        key="escort_1998_16_zetec",
        name="Ford Escort 1998 1.6 Zetec",
        generation="MK6 (1998)",
        engine="1.6L Zetec 16V Atmosferik — 90 HP / 134 Nm",
        fuel="Benzin",
        drivetrain="Önden Çekiş (FWD)",
        transmission="5 İleri Manuel (IB5)",
        vin="WF0NXXGCANWM18234",
        protocol="SAE J1850 PWM (41.6 kbaud)",
        can_bus_note="J1850 PWM: EEC-V PCM",
        idle_rpm=850.0,
        max_rpm=6200.0,
        normal_coolant=91.0,
        base_map_kpa=33.0,
        max_boost_kpa=101.0,
        maf_idle=2.6,
        maf_peak=78.0,
        rail_pressure_idle_kpa=300.0,
        rail_pressure_peak_kpa=380.0,
        ecu_name="FORD EEC-V / PCM",
        torque_nm=134,
        default_dtcs=("P0171",),
        default_pending=(),
    ),
    "taunus_1993_20_gls": VehicleProfile(
        key="taunus_1993_20_gls",
        name="Ford Taunus 1993 2.0 GLS",
        generation="Otosan (1993)",
        engine="2.0L Pinto OHC — 105 HP / 157 Nm",
        fuel="Benzin / LPG",
        drivetrain="Arkadan İtiş (RWD)",
        transmission="5 İleri Manuel (Type 9)",
        vin="NL0TAUNUS93P01042",
        protocol="ISO 9141-2 (K-Line Simülasyon)",
        can_bus_note="K-Line: Analog / Erken EFI Simülasyon",
        idle_rpm=850.0,
        max_rpm=5800.0,
        normal_coolant=88.0,
        base_map_kpa=36.0,
        max_boost_kpa=101.0,
        maf_idle=3.2,
        maf_peak=88.0,
        rail_pressure_idle_kpa=280.0,
        rail_pressure_peak_kpa=320.0,
        ecu_name="FORD EEC-IV / Sim",
        torque_nm=157,
        default_dtcs=(),
        default_pending=(),
    ),
    # --- SUV, Arazi & Pick-up Modelleri ---
    "puma_2022_10_ecoboost_mhev": VehicleProfile(
        key="puma_2022_10_ecoboost_mhev",
        name="Ford Puma 2022 1.0 EcoBoost mHEV",
        generation="J2K (2022)",
        engine="1.0L EcoBoost 48V mHEV — 125 HP / 210 Nm",
        fuel="Benzin / Mild Hibrit",
        drivetrain="Önden Çekiş (FWD)",
        transmission="7 İleri Otomatik (7DCT300)",
        vin="WF02XXERK2NY51822",
        protocol="ISO 15765-4 (CAN 11/500)",
        can_bus_note="HS-CAN: PCM/TCM(7DCT)/SOBDM  •  MS-CAN: BCM/IPC/SYNC3",
        idle_rpm=750.0,
        max_rpm=6500.0,
        normal_coolant=91.0,
        base_map_kpa=32.0,
        max_boost_kpa=218.0,
        maf_idle=2.2,
        maf_peak=104.0,
        rail_pressure_idle_kpa=4100.0,
        rail_pressure_peak_kpa=19200.0,
        ecu_name="BOSCH MG1CS016 / PCM",
        torque_nm=210,
        default_dtcs=(),
        default_pending=(),
    ),
    "ecosport_2020_10_ecoboost": VehicleProfile(
        key="ecosport_2020_10_ecoboost",
        name="Ford EcoSport 2020 1.0 EcoBoost",
        generation="MK2 Makyajlı (2020)",
        engine="1.0L EcoBoost Turbo — 125 HP / 170 Nm",
        fuel="Benzin",
        drivetrain="Önden Çekiş (FWD)",
        transmission="6 İleri Otomatik (6F15)",
        vin="WF01XXERK1LA30291",
        protocol="ISO 15765-4 (CAN 11/500)",
        can_bus_note="HS-CAN: PCM/TCM(6F15)/ABS  •  MS-CAN: BCM/IPC/SYNC3",
        idle_rpm=780.0,
        max_rpm=6500.0,
        normal_coolant=92.0,
        base_map_kpa=33.0,
        max_boost_kpa=215.0,
        maf_idle=2.3,
        maf_peak=102.0,
        rail_pressure_idle_kpa=4000.0,
        rail_pressure_peak_kpa=19000.0,
        ecu_name="BOSCH MED17.0.1 / PCM",
        torque_nm=170,
        default_dtcs=(),
        default_pending=(),
    ),
    "edge_2018_20_tdci_awd": VehicleProfile(
        key="edge_2018_20_tdci_awd",
        name="Ford Edge 2018 2.0 TDCi AWD",
        generation="MK2 (CD539 — 2018)",
        engine="2.0L TDCi Bi-Turbo Dizel — 210 HP / 450 Nm",
        fuel="Dizel",
        drivetrain="Intelligent AWD (4x4)",
        transmission="6 İleri PowerShift (MPS6)",
        vin="2FMTK4K35JBB19402",
        protocol="ISO 15765-4 (CAN 11/500)",
        can_bus_note="HS-CAN: PCM/TCM/AWD/ABS  •  MS-CAN: BCM/IPC/SYNC3",
        idle_rpm=780.0,
        max_rpm=4800.0,
        normal_coolant=90.0,
        base_map_kpa=99.0,
        max_boost_kpa=268.0,
        maf_idle=8.6,
        maf_peak=195.0,
        rail_pressure_idle_kpa=32000.0,
        rail_pressure_peak_kpa=200000.0,
        ecu_name="DELPHI DCM6.1 / PCM",
        torque_nm=450,
        default_dtcs=(),
        default_pending=("P2002",),
    ),
    "ranger_2022_20_ecoblue_wildtrak": VehicleProfile(
        key="ranger_2022_20_ecoblue_wildtrak",
        name="Ford Ranger 2022 2.0 EcoBlue Wildtrak 4x4",
        generation="T6.2 (2022)",
        engine="2.0L EcoBlue Bi-Turbo Dizel — 213 HP / 500 Nm",
        fuel="Dizel",
        drivetrain="Seçilebilir 4x4 (AWD/4H/4L)",
        transmission="10 İleri Otomatik (10R80)",
        vin="6FPPXXMJ2PNB66418",
        protocol="ISO 15765-4 (CAN 11/500)",
        can_bus_note="HS-CAN: PCM/TCM(10R80)/TCCU/ABS  •  MS-CAN: BCM/IPC",
        idle_rpm=780.0,
        max_rpm=4500.0,
        normal_coolant=90.0,
        base_map_kpa=99.0,
        max_boost_kpa=272.0,
        maf_idle=9.2,
        maf_peak=210.0,
        rail_pressure_idle_kpa=34000.0,
        rail_pressure_peak_kpa=205000.0,
        ecu_name="SIEMENS SID212EVO / PCM",
        torque_nm=500,
        default_dtcs=(),
        default_pending=(),
    ),
    "explorer_2021_30_ecoboost_phev": VehicleProfile(
        key="explorer_2021_30_ecoboost_phev",
        name="Ford Explorer 2021 3.0 EcoBoost PHEV 4x4",
        generation="U625 (2021)",
        engine="3.0L V6 EcoBoost PHEV — 457 HP / 825 Nm",
        fuel="Benzin / Plug-in Hibrit",
        drivetrain="Intelligent AWD (4x4)",
        transmission="10 İleri Otomatik (10R60)",
        vin="1FM5K8GC1MGA22105",
        protocol="ISO 15765-4 (CAN 11/500)",
        can_bus_note="HS-CAN: PCM/TCM/BECM/SOBDM/AWD  •  MS-CAN: BCM/IPC",
        idle_rpm=700.0,
        max_rpm=6500.0,
        normal_coolant=91.0,
        base_map_kpa=36.0,
        max_boost_kpa=255.0,
        maf_idle=4.2,
        maf_peak=285.0,
        rail_pressure_idle_kpa=5200.0,
        rail_pressure_peak_kpa=22000.0,
        ecu_name="BOSCH MG1CS015 / PCM",
        torque_nm=825,
        default_dtcs=(),
        default_pending=(),
    ),
    # --- Minivan, Panelvan & Ticari Modeller ---
    "tourneo_courier_2022_15_tdci": VehicleProfile(
        key="tourneo_courier_2022_15_tdci",
        name="Ford Tourneo Courier 2022 1.5 TDCi",
        generation="B460 Makyajlı (2022)",
        engine="1.5L TDCi Turbo Dizel — 100 HP / 215 Nm",
        fuel="Dizel",
        drivetrain="Önden Çekiş (FWD)",
        transmission="6 İleri Manuel (6MX65)",
        vin="NM0XXXTACXNY81203",
        protocol="ISO 15765-4 (CAN 11/500)",
        can_bus_note="HS-CAN: PCM/ABS/EPS  •  MS-CAN: BCM/IPC/SYNC3",
        idle_rpm=800.0,
        max_rpm=4800.0,
        normal_coolant=88.0,
        base_map_kpa=98.0,
        max_boost_kpa=228.0,
        maf_idle=6.1,
        maf_peak=115.0,
        rail_pressure_idle_kpa=26000.0,
        rail_pressure_peak_kpa=165000.0,
        ecu_name="BOSCH EDC17C70 / PCM",
        torque_nm=215,
        default_dtcs=(),
        default_pending=(),
    ),
    "transit_courier_2021_15_tdci": VehicleProfile(
        key="transit_courier_2021_15_tdci",
        name="Ford Transit Courier 2021 1.5 TDCi",
        generation="B460 Panelvan (2021)",
        engine="1.5L TDCi Turbo Dizel — 75 HP / 190 Nm",
        fuel="Dizel",
        drivetrain="Önden Çekiş (FWD)",
        transmission="6 İleri Manuel (6MX65)",
        vin="NM0XXXTTCXMY44910",
        protocol="ISO 15765-4 (CAN 11/500)",
        can_bus_note="HS-CAN: PCM/ABS/EPS  •  MS-CAN: BCM/IPC",
        idle_rpm=800.0,
        max_rpm=4600.0,
        normal_coolant=88.0,
        base_map_kpa=98.0,
        max_boost_kpa=215.0,
        maf_idle=5.8,
        maf_peak=98.0,
        rail_pressure_idle_kpa=25000.0,
        rail_pressure_peak_kpa=160000.0,
        ecu_name="BOSCH EDC17C70 / PCM",
        torque_nm=190,
        default_dtcs=("P0401",),
        default_pending=(),
    ),
    "tourneo_connect_2020_15_ecoblue": VehicleProfile(
        key="tourneo_connect_2020_15_ecoblue",
        name="Ford Tourneo Connect 2020 1.5 EcoBlue",
        generation="MK2 Makyajlı (C482 — 2020)",
        engine="1.5L EcoBlue Turbo Dizel — 120 HP / 270 Nm",
        fuel="Dizel",
        drivetrain="Önden Çekiş (FWD)",
        transmission="8 İleri Otomatik (8F35)",
        vin="WF0UXXWPGULB50321",
        protocol="ISO 15765-4 (CAN 11/500)",
        can_bus_note="HS-CAN: PCM/TCM(8F35)/ABS  •  MS-CAN: BCM/IPC",
        idle_rpm=790.0,
        max_rpm=4800.0,
        normal_coolant=88.0,
        base_map_kpa=98.0,
        max_boost_kpa=242.0,
        maf_idle=6.5,
        maf_peak=130.0,
        rail_pressure_idle_kpa=28000.0,
        rail_pressure_peak_kpa=178000.0,
        ecu_name="BOSCH MD1CS005 / PCM",
        torque_nm=270,
        default_dtcs=(),
        default_pending=(),
    ),
    "transit_connect_2018_15_tdci": VehicleProfile(
        key="transit_connect_2018_15_tdci",
        name="Ford Transit Connect 2018 1.5 TDCi",
        generation="MK2 (2018)",
        engine="1.5L TDCi Turbo Dizel — 100 HP / 250 Nm",
        fuel="Dizel",
        drivetrain="Önden Çekiş (FWD)",
        transmission="6 İleri Manuel (B6)",
        vin="WF0SXXWPGSJR62140",
        protocol="ISO 15765-4 (CAN 11/500)",
        can_bus_note="HS-CAN: PCM/ABS  •  MS-CAN: BCM/IPC",
        idle_rpm=790.0,
        max_rpm=4800.0,
        normal_coolant=88.0,
        base_map_kpa=98.0,
        max_boost_kpa=230.0,
        maf_idle=6.2,
        maf_peak=118.0,
        rail_pressure_idle_kpa=26500.0,
        rail_pressure_peak_kpa=168000.0,
        ecu_name="BOSCH EDC17C70 / PCM",
        torque_nm=250,
        default_dtcs=(),
        default_pending=(),
    ),
    "tourneo_custom_2022_20_ecoblue": VehicleProfile(
        key="tourneo_custom_2022_20_ecoblue",
        name="Ford Tourneo Custom 2022 2.0 EcoBlue",
        generation="V362 Makyajlı (2022)",
        engine="2.0L EcoBlue Turbo Dizel — 170 HP / 390 Nm",
        fuel="Dizel",
        drivetrain="Önden Çekiş (FWD)",
        transmission="6 İleri Otomatik (6F35)",
        vin="NM0XXXTTFXNB91204",
        protocol="ISO 15765-4 (CAN 11/500)",
        can_bus_note="HS-CAN: PCM/TCM/ABS/SCR  •  MS-CAN: BCM/IPC",
        idle_rpm=780.0,
        max_rpm=4500.0,
        normal_coolant=89.0,
        base_map_kpa=99.0,
        max_boost_kpa=255.0,
        maf_idle=8.6,
        maf_peak=172.0,
        rail_pressure_idle_kpa=31000.0,
        rail_pressure_peak_kpa=190000.0,
        ecu_name="SIEMENS SID212 / PCM",
        torque_nm=390,
        default_dtcs=(),
        default_pending=(),
    ),
    "transit_custom_2021_20_ecoblue": VehicleProfile(
        key="transit_custom_2021_20_ecoblue",
        name="Ford Transit Custom 2021 2.0 EcoBlue",
        generation="V362 Panelvan (2021)",
        engine="2.0L EcoBlue Turbo Dizel — 130 HP / 360 Nm",
        fuel="Dizel",
        drivetrain="Önden Çekiş (FWD)",
        transmission="6 İleri Manuel (VMT6)",
        vin="NM0XXXTTFXMY77412",
        protocol="ISO 15765-4 (CAN 11/500)",
        can_bus_note="HS-CAN: PCM/ABS/SCR  •  MS-CAN: BCM/IPC",
        idle_rpm=780.0,
        max_rpm=4500.0,
        normal_coolant=89.0,
        base_map_kpa=99.0,
        max_boost_kpa=240.0,
        maf_idle=8.2,
        maf_peak=152.0,
        rail_pressure_idle_kpa=30000.0,
        rail_pressure_peak_kpa=185000.0,
        ecu_name="SIEMENS SID212 / PCM",
        torque_nm=360,
        default_dtcs=("P2002",),
        default_pending=(),
    ),
    "transit_2022_20_ecoblue_350l": VehicleProfile(
        key="transit_2022_20_ecoblue_350l",
        name="Ford Transit 2022 2.0 EcoBlue 350L",
        generation="V363 Makyajlı (2022)",
        engine="2.0L EcoBlue Turbo Dizel — 170 HP / 390 Nm",
        fuel="Dizel",
        drivetrain="Arkadan İtiş (RWD)",
        transmission="6 İleri Manuel (MT82)",
        vin="NM0XXXTTGXNB30519",
        protocol="ISO 15765-4 (CAN 11/500)",
        can_bus_note="HS-CAN: PCM/ABS/SCR/NOx  •  MS-CAN: BCM/IPC",
        idle_rpm=780.0,
        max_rpm=4500.0,
        normal_coolant=90.0,
        base_map_kpa=99.0,
        max_boost_kpa=258.0,
        maf_idle=9.0,
        maf_peak=182.0,
        rail_pressure_idle_kpa=32000.0,
        rail_pressure_peak_kpa=195000.0,
        ecu_name="SIEMENS SID212 / PCM",
        torque_nm=390,
        default_dtcs=(),
        default_pending=("P0401",),
    ),
}


def _ford_model_for_profile(profile: VehicleProfile) -> str:
    for model in ("Tourneo Courier", "Transit Courier", "Tourneo Connect", "Transit Connect",
                  "Tourneo Custom", "Transit Custom", "EcoSport", "Explorer", "Mustang",
                  "Mondeo", "Galaxy", "Fiesta", "Fusion", "Focus", "Ranger", "Transit",
                  "Kuga", "Puma", "Edge", "S-Max", "C-Max", "B-Max", "Ka+", "Escort",
                  "Taunus"):
        if f"Ford {model} " in profile.name:
            return model
    return profile.name.replace("Ford ", "", 1).split()[0]


def _make_ford_variant(template: VehicleProfile, key: str, name: str, engine: str,
                        fuel: str, transmission: str, idle_rpm: float, max_rpm: float,
                        base_map_kpa: float, max_boost_kpa: float, rail_idle: float,
                        rail_peak: float, torque_nm: int, model: str) -> VehicleProfile:
    return replace(
        template,
        key=key,
        name=name,
        generation=template.generation,
        engine=engine,
        fuel=fuel,
        transmission=transmission,
        idle_rpm=idle_rpm,
        max_rpm=max_rpm,
        base_map_kpa=base_map_kpa,
        max_boost_kpa=max_boost_kpa,
        rail_pressure_idle_kpa=rail_idle,
        rail_pressure_peak_kpa=rail_peak,
        torque_nm=torque_nm,
        default_dtcs=(),
        default_pending=(),
        brand="Ford",
        model=model,
    )


_ford = VEHICLE_PROFILES["kuga_2018_ecoboost_182"]
_focus = VEHICLE_PROFILES["focus_2021_15_ecoblue"]
_fiesta = VEHICLE_PROFILES["fiesta_2019_10_ecoboost"]
_mondeo = VEHICLE_PROFILES["mondeo_2019_20_tdci"]
_mustang = VEHICLE_PROFILES["mustang_2020_23_ecoboost"]

VEHICLE_PROFILES.update({
    "kuga_2018_20_ecoboost": _make_ford_variant(
        _ford, "kuga_2018_20_ecoboost", "Ford Kuga 2018 2.0 EcoBoost 4x4",
        "2.0L EcoBoost Turbo GDI — 240 HP / 345 Nm", "Benzin", "6 İleri Otomatik (6F35)",
        750, 6500, 35, 248, 4800, 21000, 345, "Kuga"),
    "kuga_2018_20_tdci": _make_ford_variant(
        _ford, "kuga_2018_20_tdci", "Ford Kuga 2018 2.0 TDCi 4x4",
        "2.0L TDCi Bi-Turbo Dizel — 180 HP / 400 Nm", "Dizel", "6 İleri PowerShift (MPS6)",
        780, 4800, 99, 265, 32000, 195000, 400, "Kuga"),
    "focus_2021_10_ecoboost": _make_ford_variant(
        _focus, "focus_2021_10_ecoboost", "Ford Focus 2021 1.0 EcoBoost",
        "1.0L EcoBoost Turbo GDI — 125 HP / 210 Nm", "Benzin", "6 İleri Manuel (6MX65)",
        800, 6500, 33, 215, 4100, 19200, 210, "Focus"),
    "focus_2021_20_ecoblue": _make_ford_variant(
        _focus, "focus_2021_20_ecoblue", "Ford Focus 2021 2.0 EcoBlue",
        "2.0L EcoBlue Turbo Dizel — 190 HP / 400 Nm", "Dizel", "8 İleri Otomatik (8F24)",
        780, 4800, 99, 255, 30000, 185000, 400, "Focus"),
    "fiesta_2019_15_ecoboost": _make_ford_variant(
        _fiesta, "fiesta_2019_15_ecoboost", "Ford Fiesta 2019 1.5 EcoBoost",
        "1.5L EcoBoost Turbo GDI — 200 HP / 290 Nm", "Benzin", "6 İleri Manuel (6MX65)",
        780, 6500, 35, 230, 4500, 20500, 290, "Fiesta"),
    "fiesta_2019_11_tivct": _make_ford_variant(
        _fiesta, "fiesta_2019_11_tivct", "Ford Fiesta 2019 1.1 Ti-VCT",
        "1.1L Ti-VCT Atmosferik — 75 HP / 105 Nm", "Benzin", "5 İleri Manuel (IB5)",
        820, 6300, 31, 101, 380, 420, 105, "Fiesta"),
    "mondeo_2019_20_ecoboost": _make_ford_variant(
        _mondeo, "mondeo_2019_20_ecoboost", "Ford Mondeo 2019 2.0 EcoBoost",
        "2.0L EcoBoost Turbo GDI — 240 HP / 345 Nm", "Benzin", "6 İleri Otomatik (6F35)",
        730, 6500, 35, 248, 4800, 21000, 345, "Mondeo"),
    "mondeo_2019_15_ecoblue": _make_ford_variant(
        _mondeo, "mondeo_2019_15_ecoblue", "Ford Mondeo 2019 1.5 EcoBlue",
        "1.5L EcoBlue Turbo Dizel — 120 HP / 270 Nm", "Dizel", "8 İleri Otomatik (8F35)",
        790, 4800, 99, 242, 28000, 178000, 270, "Mondeo"),
    "mustang_2020_50_v8": _make_ford_variant(
        _mustang, "mustang_2020_50_v8", "Ford Mustang 2020 5.0 V8",
        "5.0L Ti-VCT V8 Atmosferik — 450 HP / 529 Nm", "Benzin", "10 İleri Otomatik (10R80)",
        700, 7500, 35, 101, 420, 460, 529, "Mustang"),
})


BRAND_MODELS: dict[str, dict[str, list[tuple[str, str]]]] = {
    "Toyota": {"Corolla": [("1.8L Benzin", "Benzin"), ("2.0L Hibrit", "Hibrit")],
               "RAV4": [("2.5L Hibrit", "Hibrit"), ("2.0L Dizel", "Dizel")]},
    "Volkswagen": {"Golf": [("1.5L TSI Benzin", "Benzin"), ("2.0L TDI Dizel", "Dizel")],
                   "Tiguan": [("1.5L TSI Benzin", "Benzin"), ("2.0L TDI Dizel", "Dizel")]},
    "BMW": {"3 Serisi": [("320i 2.0L Benzin", "Benzin"), ("320d 2.0L Dizel", "Dizel")],
            "X3": [("xDrive20i 2.0L Benzin", "Benzin"), ("xDrive30d 3.0L Dizel", "Dizel")]},
    "Mercedes-Benz": {"C-Class": [("C200 1.5L Benzin", "Benzin"), ("C220d 2.0L Dizel", "Dizel")],
                      "GLC": [("GLC200 2.0L Benzin", "Benzin"), ("GLC220d 2.0L Dizel", "Dizel")]},
    "Renault": {"Clio": [("1.0L TCe Benzin", "Benzin"), ("1.5L dCi Dizel", "Dizel")],
                "Megane": [("1.3L TCe Benzin", "Benzin"), ("1.5L dCi Dizel", "Dizel")]},
    "Hyundai": {"i20": [("1.0L T-GDi Benzin", "Benzin"), ("1.4L MPI Benzin", "Benzin")],
                "Tucson": [("1.6L T-GDi Benzin", "Benzin"), ("2.0L CRDi Dizel", "Dizel")]},
    "Peugeot": {"208": [("1.2L PureTech Benzin", "Benzin"), ("1.5L BlueHDi Dizel", "Dizel")],
                "3008": [("1.2L PureTech Benzin", "Benzin"), ("1.5L BlueHDi Dizel", "Dizel")]},
    "Fiat": {"Egea": [("1.4L Fire Benzin", "Benzin"), ("1.6L MultiJet Dizel", "Dizel")],
             "Panda": [("1.0L FireFly Benzin", "Benzin"), ("1.3L MultiJet Dizel", "Dizel")]},
    "Honda": {"Civic": [("1.5L VTEC Turbo Benzin", "Benzin"), ("2.0L i-VTEC Benzin", "Benzin")],
              "CR-V": [("1.5L VTEC Turbo Benzin", "Benzin"), ("2.0L i-MMD Hibrit", "Hibrit")]},
    "Nissan": {"Qashqai": [("1.3L DIG-T Benzin", "Benzin"), ("1.7L dCi Dizel", "Dizel")],
               "Juke": [("1.0L DIG-T Benzin", "Benzin"), ("1.6L DIG-T Benzin", "Benzin")]},
    "Opel": {"Astra": [("1.2L Turbo Benzin", "Benzin"), ("1.5L Dizel", "Dizel")],
             "Corsa": [("1.2L Turbo Benzin", "Benzin"), ("1.5L Dizel", "Dizel")]},
    "Audi": {"A3": [("1.5L TFSI Benzin", "Benzin"), ("2.0L TDI Dizel", "Dizel")],
             "Q5": [("2.0L TFSI Benzin", "Benzin"), ("2.0L TDI Dizel", "Dizel")]},
}


def _slug(text: str) -> str:
    return "".join(ch.lower() if ch.isalnum() else "_" for ch in text).strip("_")


def _make_generic_profile(brand: str, model: str, engine: str, fuel: str,
                          key: str) -> VehicleProfile:
    template = VEHICLE_PROFILES["kuga_2018_ecoboost_182"]
    diesel = "Dizel" in fuel
    hybrid = "Hibrit" in fuel
    return replace(
        template,
        key=key,
        name=f"{brand} {model} — {engine}",
        generation="Genel simülasyon profili",
        engine=engine,
        fuel=fuel,
        drivetrain="Önden Çekiş (FWD)",
        transmission="Otomatik / Manuel (Simülasyon)",
        vin=f"SIM{_slug(brand)[:4].upper()}{_slug(model)[:4].upper()}",
        protocol="ISO 15765-4 (CAN 11/500)",
        can_bus_note="HS-CAN: PCM/ABS/TCM  •  MS-CAN: BCM/IPC",
        idle_rpm=760.0,
        max_rpm=4800.0 if diesel else 6500.0,
        normal_coolant=90.0,
        base_map_kpa=99.0 if diesel else 35.0,
        max_boost_kpa=255.0 if diesel else 225.0,
        maf_idle=7.0 if diesel else 2.8,
        maf_peak=170.0 if diesel else 140.0,
        rail_pressure_idle_kpa=30000.0 if diesel else 5000.0 if hybrid else 4200.0,
        rail_pressure_peak_kpa=185000.0 if diesel else 22000.0 if hybrid else 20000.0,
        ecu_name="GENEL SIMÜLE ECU / PCM",
        torque_nm=300,
        default_dtcs=(),
        default_pending=(),
        brand=brand,
        model=model,
    )


for _brand, _models in BRAND_MODELS.items():
    for _model, _engines in _models.items():
        for _engine, _fuel in _engines:
            _key = f"{_slug(_brand)}_{_slug(_model)}_{_slug(_engine)}"
            VEHICLE_PROFILES[_key] = _make_generic_profile(
                _brand, _model, _engine, _fuel, _key)


VEHICLE_CATALOG: dict[str, dict[str, list[str]]] = {}
for _key, _profile in VEHICLE_PROFILES.items():
    _brand = _profile.brand or ("Ford" if _profile.name.startswith("Ford ") else "")
    _model = _profile.model or (_ford_model_for_profile(_profile) if _brand == "Ford" else "")
    if not _brand or not _model:
        continue
    VEHICLE_CATALOG.setdefault(_brand, {}).setdefault(_model, []).append(_key)


def profile_catalog_location(key: str) -> tuple[str, str] | None:
    for brand, models in VEHICLE_CATALOG.items():
        for model, keys in models.items():
            if key in keys:
                return brand, model
    return None

SCENARIOS: dict[str, str] = {
    "idle": "Rölanti",
    "city": "Şehir İçi Sürüş",
    "highway": "Otoyol (120 km/h)",
    "awd_sport": "Performans / 4x4 Yük",
    "overheat": "Aşırı Isınma Testi",
    "manual": "Manuel Kontrol",
    "dyno": "Dyno Modu",
}


class ELM327Transport(ABC):
    @abstractmethod
    def open(self) -> None: ...

    @abstractmethod
    def close(self) -> None: ...

    @abstractmethod
    def is_open(self) -> bool: ...

    @abstractmethod
    def query(self, command: str, timeout: float = 1.5) -> str: ...

    @property
    @abstractmethod
    def label(self) -> str: ...


@dataclass
class SimState:
    profile: VehicleProfile = field(default_factory=lambda: VEHICLE_PROFILES["kuga_2018_ecoboost_182"])
    scenario: str = "city"
    noise_enabled: bool = True
    latency_ms: int = 18
    drop_rate: float = 0.0
    can_switch: str = "HS-CAN"

    rpm: float = 780.0
    speed: float = 0.0
    coolant: float = 90.0
    load: float = 22.0
    throttle: float = 14.0
    map_kpa: float = 36.0
    iat: float = 29.0
    maf: float = 3.1
    timing: float = 12.0
    stft: float = 1.2
    ltft: float = 2.4
    fuel_level: float = 64.0
    rail_pressure: float = 4200.0
    o2_b1s1: float = 0.46
    voltage: float = 14.24
    runtime: float = 210.0
    baro: float = 101.0
    ambient: float = 22.0
    fuel_pressure_man: float = 430.0
    awd_rear_pct: float = 15.0

    manual_rpm: float = 2400.0
    manual_speed: float = 80.0
    manual_coolant: float = 92.0
    manual_throttle: float = 32.0
    manual_voltage: float = 14.2
    dyno_throttle: float = 0.0
    dyno_brake: float = 0.0
    dyno_gear: int = 1

    active_dtcs: list[str] = field(default_factory=lambda: ["P0299", "P0171"])
    pending_dtcs: list[str] = field(default_factory=lambda: ["P0302"])

    echo: bool = True
    linefeed: bool = True
    spaces: bool = True
    headers: bool = False
    protocol_num: str = "0"


class SimulatedELM327Transport(ELM327Transport):
    """Emulates ELM327 USB V1.5 (HS/MS-CAN) on a 2018 Ford Kuga 1.5 EcoBoost AWD 182 HP."""

    def __init__(self, initial_profile: str = "kuga_2018_ecoboost_182") -> None:
        self._lock = threading.Lock()
        self._open = False
        self._t0 = time.monotonic()
        self._last_tick = time.monotonic()
        self.state = SimState()
        self.set_profile(initial_profile, reset_dtcs=True)

    @property
    def label(self) -> str:
        return f"Simülasyon ({self.state.profile.name})"

    def open(self) -> None:
        with self._lock:
            self._open = True
            self._last_tick = time.monotonic()

    def close(self) -> None:
        with self._lock:
            self._open = False

    def is_open(self) -> bool:
        return self._open

    def set_profile(self, key: str, reset_dtcs: bool = True) -> None:
        profile = VEHICLE_PROFILES.get(key, VEHICLE_PROFILES["kuga_2018_ecoboost_182"])
        with self._lock:
            self.state.profile = profile
            self.state.coolant = profile.normal_coolant - 2.5
            self.state.rail_pressure = profile.rail_pressure_idle_kpa
            self.state.rpm = profile.idle_rpm
            self.state.manual_coolant = profile.normal_coolant
            if reset_dtcs:
                self.state.active_dtcs = list(profile.default_dtcs)
                self.state.pending_dtcs = list(profile.default_pending)

    def set_scenario(self, scenario: str) -> None:
        if scenario in SCENARIOS:
            with self._lock:
                self.state.scenario = scenario

    def set_can_switch(self, bus: str) -> None:
        with self._lock:
            self.state.can_switch = bus

    def set_noise(self, enabled: bool) -> None:
        with self._lock:
            self.state.noise_enabled = enabled

    def set_latency(self, ms: int) -> None:
        with self._lock:
            self.state.latency_ms = max(0, min(500, ms))

    def set_drop_rate(self, pct: float) -> None:
        with self._lock:
            self.state.drop_rate = max(0.0, min(0.8, pct))

    def set_manual_targets(
        self,
        rpm: float | None = None,
        speed: float | None = None,
        coolant: float | None = None,
        throttle: float | None = None,
        voltage: float | None = None,
    ) -> None:
        with self._lock:
            if rpm is not None:
                self.state.manual_rpm = rpm
            if speed is not None:
                self.state.manual_speed = speed
            if coolant is not None:
                self.state.manual_coolant = coolant
            if throttle is not None:
                self.state.manual_throttle = throttle
            if voltage is not None:
                self.state.manual_voltage = voltage

    def set_dyno_controls(self, throttle: float | None = None,
                          brake: float | None = None,
                          gear: int | None = None) -> None:
        with self._lock:
            if throttle is not None:
                self.state.dyno_throttle = max(0.0, min(100.0, throttle))
            if brake is not None:
                self.state.dyno_brake = max(0.0, min(100.0, brake))
            if gear is not None:
                self.state.dyno_gear = max(1, min(6, gear))

    def inject_dtc(self, code: str, pending: bool = False) -> None:
        code = code.strip().upper()
        if not code or len(code) != 5:
            return
        with self._lock:
            target = self.state.pending_dtcs if pending else self.state.active_dtcs
            if code not in target:
                target.append(code)

    def clear_all_dtcs(self) -> None:
        with self._lock:
            self.state.active_dtcs.clear()
            self.state.pending_dtcs.clear()

    def _noise(self, amp: float) -> float:
        return random.uniform(-amp, amp) if self.state.noise_enabled else 0.0

    def _advance_physics(self) -> None:
        now = time.monotonic()
        dt = max(0.01, min(1.0, now - self._last_tick))
        self._last_tick = now
        t = now - self._t0
        s = self.state
        p = s.profile
        s.runtime += dt

        if s.scenario == "idle":
            tgt_rpm = p.idle_rpm + 20 * math.sin(t * 1.1)
            tgt_speed = 0.0
            tgt_thr = 12.2 + 0.8 * math.sin(t * 0.7)
            tgt_coolant = p.normal_coolant
            tgt_volt = 14.18
            tgt_awd = 5.0
        elif s.scenario == "city":
            wave = 0.5 + 0.5 * math.sin(t * 0.35)
            gear_cycle = (t * 0.25) % 4.0
            tgt_speed = max(0.0, 24.0 + 44.0 * wave + 8.0 * math.sin(t * 0.9))
            ratio = 1.0 + 0.30 * (gear_cycle % 1.0)
            tgt_rpm = p.idle_rpm + (tgt_speed / 72.0) * (p.max_rpm * 0.42) * ratio
            tgt_thr = 17.0 + 26.0 * wave + 7.0 * max(0.0, math.cos(t * 0.35))
            tgt_coolant = p.normal_coolant + 2.0 * wave
            tgt_volt = 14.26
            tgt_awd = 12.0 + 22.0 * wave
        elif s.scenario == "highway":
            tgt_speed = 120.0 + 5.0 * math.sin(t * 0.25)
            tgt_rpm = 2480.0 + 95 * math.sin(t * 0.25)
            tgt_thr = 31.0 + 5.0 * math.sin(t * 0.4)
            tgt_coolant = p.normal_coolant + 2.5
            tgt_volt = 14.34
            tgt_awd = 4.0
        elif s.scenario == "awd_sport":
            pulse = 0.5 + 0.5 * math.sin(t * 0.75)
            tgt_speed = 78.0 + 82.0 * pulse
            tgt_rpm = 2800.0 + 3100.0 * pulse
            tgt_thr = 48.0 + 46.0 * pulse
            tgt_coolant = p.normal_coolant + 8.0 + 2.5 * pulse
            tgt_volt = 14.12
            tgt_awd = 28.0 + 22.0 * pulse
        elif s.scenario == "overheat":
            tgt_rpm = p.idle_rpm + 950 * (0.5 + 0.5 * math.sin(t * 0.4))
            tgt_speed = 28.0 + 12.0 * math.sin(t * 0.3)
            tgt_thr = 25.0 + 10.0 * math.sin(t * 0.4)
            tgt_coolant = 114.0 + 3.0 * math.sin(t * 0.2)
            tgt_volt = 13.72
            tgt_awd = 18.0
        elif s.scenario == "dyno":
            gear = s.dyno_gear
            gear_ratio = 180.0 - 28.0 * (gear - 1)
            speed_limit = min(240.0, (p.max_rpm - p.idle_rpm) / gear_ratio)
            drive = s.dyno_throttle / 100.0 * (18.0 / (gear ** 0.65))
            brake = s.dyno_brake / 100.0 * 45.0
            drag = 1.2 + s.speed * 0.018
            delta_speed = (drive - brake - drag) * dt
            tgt_speed = max(0.0, min(speed_limit, s.speed + delta_speed))
            tgt_rpm = p.idle_rpm + tgt_speed * gear_ratio
            tgt_thr = s.dyno_throttle
            tgt_coolant = p.normal_coolant
            tgt_volt = 14.25
            tgt_awd = 5.0
        else:
            tgt_rpm = s.manual_rpm
            tgt_speed = s.manual_speed
            tgt_thr = s.manual_throttle
            tgt_coolant = s.manual_coolant
            tgt_volt = s.manual_voltage
            tgt_awd = min(50.0, 5.0 + s.manual_throttle * 0.45)

        if "P0562" in s.active_dtcs and s.scenario not in ("manual", "dyno"):
            tgt_volt = min(tgt_volt, 11.45 + self._noise(0.15))
        if "P0118" in s.active_dtcs and s.scenario not in ("manual", "dyno"):
            tgt_coolant = 116.0
        if "P0128" in s.active_dtcs and s.scenario not in ("manual", "dyno"):
            tgt_coolant = 72.0

        alpha = min(1.0, dt * 3.2)
        s.rpm = max(0.0, min(p.max_rpm + 250, s.rpm + (max(0.0, tgt_rpm) - s.rpm) * alpha + self._noise(16.0)))
        s.speed = max(0.0, min(240.0, s.speed + (max(0.0, tgt_speed) - s.speed) * alpha + self._noise(0.4)))
        s.throttle = max(0.0, min(100.0, s.throttle + (max(0.0, min(100.0, tgt_thr)) - s.throttle) * alpha + self._noise(0.3)))
        s.coolant = max(-40.0, min(130.0, s.coolant + (tgt_coolant - s.coolant) * min(1.0, dt * 0.6) + self._noise(0.15)))
        s.voltage += (tgt_volt - s.voltage) * min(1.0, dt * 1.5) + self._noise(0.04)
        s.awd_rear_pct += (tgt_awd - s.awd_rear_pct) * alpha

        rpm_frac = max(0.0, min(1.0, (s.rpm - p.idle_rpm) / max(1.0, p.max_rpm - p.idle_rpm)))
        thr_frac = s.throttle / 100.0

        s.load = max(8.0, min(99.0, 14.0 + 55.0 * thr_frac + 28.0 * rpm_frac + self._noise(1.0)))
        boost_scale = 0.60 if "P0299" in s.active_dtcs else (1.16 if "P0234" in s.active_dtcs else 1.0)
        s.map_kpa = max(
            24.0,
            min(
                255.0,
                p.base_map_kpa
                + (p.max_boost_kpa - p.base_map_kpa) * (0.64 * thr_frac + 0.36 * rpm_frac) * boost_scale
                + self._noise(1.5),
            ),
        )
        s.maf = max(1.0, p.maf_idle + (p.maf_peak - p.maf_idle) * (0.55 * rpm_frac + 0.45 * thr_frac) + self._noise(0.25))
        s.iat = 25.0 + 22.0 * thr_frac + (9.0 if s.scenario == "overheat" else 0.0) + self._noise(0.3)
        s.timing = max(-10.0, min(44.0, 10.0 + 24.0 * rpm_frac - 11.0 * thr_frac + self._noise(0.5)))

        if "P0171" in s.active_dtcs:
            s.ltft = 15.8 + self._noise(0.4)
            s.stft = 7.4 + 2.6 * math.sin(t * 1.3) + self._noise(0.7)
        else:
            s.ltft = 1.4 + self._noise(0.3)
            s.stft = 1.8 * math.sin(t * 1.4) + self._noise(0.5)

        s.o2_b1s1 = max(0.05, min(0.95, 0.48 + 0.34 * math.sin(t * 3.8) + self._noise(0.03)))
        rail_scale = 0.50 if "P0087" in s.active_dtcs else 1.0
        s.rail_pressure = (
            p.rail_pressure_idle_kpa
            + (p.rail_pressure_peak_kpa - p.rail_pressure_idle_kpa) * (0.55 * thr_frac + 0.45 * rpm_frac)
        ) * rail_scale + self._noise(90.0)
        s.fuel_pressure_man = 410.0 + 80.0 * thr_frac + self._noise(4.0)
        s.fuel_level = max(8.0, s.fuel_level - dt * 0.006 * (1.0 + 2.4 * thr_frac))

    def _fmt(self, b: list[int]) -> str:
        sep = " " if self.state.spaces else ""
        return sep.join(f"{x:02X}" for x in b)

    def _u16(self, val: float) -> list[int]:
        v = max(0, min(65535, int(round(val))))
        return [(v >> 8) & 0xFF, v & 0xFF]

    def _u8(self, val: float) -> list[int]:
        return [max(0, min(255, int(round(val))))]

    def query(self, command: str, timeout: float = 1.5) -> str:
        if not self._open:
            raise ConnectionError("ELM327 bağlantısı açık değil.")

        cmd = command.strip().upper().replace(" ", "")
        with self._lock:
            latency = self.state.latency_ms
            drop = self.state.drop_rate
        if latency > 0:
            time.sleep(latency / 1000.0)
        if drop > 0 and random.random() < drop:
            return "NO DATA"

        with self._lock:
            self._advance_physics()
            s = self.state
            if not cmd:
                return "?"

            if cmd == "ATZ":
                s.echo = True
                s.spaces = True
                s.headers = False
                return "ELM327 v1.5"
            if cmd == "ATI":
                return "ELM327 v1.5"
            if cmd == "AT@1":
                return f"{s.profile.name} (SIM)"
            if cmd == "ATE0":
                s.echo = False
                return "OK"
            if cmd == "ATE1":
                s.echo = True
                return "OK"
            if cmd == "ATL0":
                s.linefeed = False
                return "OK"
            if cmd == "ATS0":
                s.spaces = False
                return "OK"
            if cmd == "ATS1":
                s.spaces = True
                return "OK"
            if cmd == "ATH0":
                s.headers = False
                return "OK"
            if cmd == "ATH1":
                s.headers = True
                return "OK"
            if cmd.startswith("ATSP"):
                s.protocol_num = cmd[4:] or "0"
                return "OK"
            if cmd == "ATDP":
                return f"AUTO, {s.profile.protocol}"
            if cmd == "ATDPN":
                return "A6"
            if cmd == "ATRV":
                return f"{s.voltage:.1f}V"
            if cmd.startswith("AT"):
                return "OK"

            if cmd == "0100":
                return self._fmt([0x41, 0x00, 0xBE, 0x3F, 0xA8, 0x13])
            if cmd == "0101":
                mil = 0x80 if s.active_dtcs else 0x00
                return self._fmt([0x41, 0x01, mil | min(127, len(s.active_dtcs)), 0x07, 0x65, 0x04])
            if cmd == "010C":
                return self._fmt([0x41, 0x0C, *self._u16(s.rpm * 4.0)])
            if cmd == "010D":
                return self._fmt([0x41, 0x0D, *self._u8(s.speed)])
            if cmd == "0105":
                return self._fmt([0x41, 0x05, *self._u8(s.coolant + 40.0)])
            if cmd == "0104":
                return self._fmt([0x41, 0x04, *self._u8(s.load * 255.0 / 100.0)])
            if cmd == "0111":
                return self._fmt([0x41, 0x11, *self._u8(s.throttle * 255.0 / 100.0)])
            if cmd == "010B":
                return self._fmt([0x41, 0x0B, *self._u8(s.map_kpa)])
            if cmd == "010F":
                return self._fmt([0x41, 0x0F, *self._u8(s.iat + 40.0)])
            if cmd == "0110":
                return self._fmt([0x41, 0x10, *self._u16(s.maf * 100.0)])
            if cmd == "010E":
                return self._fmt([0x41, 0x0E, *self._u8((s.timing + 64.0) * 2.0)])
            if cmd == "0106":
                return self._fmt([0x41, 0x06, *self._u8((s.stft * 128.0 / 100.0) + 128.0)])
            if cmd == "0107":
                return self._fmt([0x41, 0x07, *self._u8((s.ltft * 128.0 / 100.0) + 128.0)])
            if cmd == "012F":
                return self._fmt([0x41, 0x2F, *self._u8(s.fuel_level * 255.0 / 100.0)])
            if cmd == "0123":
                return self._fmt([0x41, 0x23, *self._u16(s.rail_pressure / 10.0)])
            if cmd == "0114":
                return self._fmt([0x41, 0x14, *self._u8(s.o2_b1s1 * 200.0), 0x80])
            if cmd == "0142":
                return self._fmt([0x41, 0x42, *self._u16(s.voltage * 1000.0)])
            if cmd == "011F":
                return self._fmt([0x41, 0x1F, *self._u16(s.runtime)])
            if cmd == "0133":
                return self._fmt([0x41, 0x33, *self._u8(s.baro)])
            if cmd == "0146":
                return self._fmt([0x41, 0x46, *self._u8(s.ambient + 40.0)])
            if cmd == "010A":
                return self._fmt([0x41, 0x0A, *self._u8(s.fuel_pressure_man / 3.0)])

            if cmd == "03":
                if not s.active_dtcs:
                    return self._fmt([0x43, 0x00])
                payload = [0x43, len(s.active_dtcs)]
                for dtc in s.active_dtcs:
                    b1, b2 = encode_dtc(dtc)
                    payload.extend([b1, b2])
                return self._fmt(payload)

            if cmd == "04":
                s.active_dtcs.clear()
                s.pending_dtcs.clear()
                return "44"

            if cmd == "07":
                if not s.pending_dtcs:
                    return self._fmt([0x47, 0x00])
                payload = [0x47, len(s.pending_dtcs)]
                for dtc in s.pending_dtcs:
                    b1, b2 = encode_dtc(dtc)
                    payload.extend([b1, b2])
                return self._fmt(payload)

            if cmd == "0902":
                vin_bytes = [ord(c) for c in s.profile.vin.ljust(17)[:17]]
                raw = [0x49, 0x02, 0x01] + vin_bytes
                lines = ["014"]
                idx = 0
                frame = 0
                while idx < len(raw):
                    chunk = raw[idx : idx + 7]
                    lines.append(f"{frame}: {self._fmt(chunk)}")
                    idx += 7
                    frame += 1
                return "\r\n".join(lines)

            return "NO DATA"


class SerialELM327Transport(ELM327Transport):
    """Ready-to-use USB Serial transport for a real ELM327 USB V1.5 (HS/MS-CAN) cable."""

    def __init__(self, port: str, baudrate: int = 38400) -> None:
        self.port = port
        self.baudrate = baudrate
        self._ser = None

    @property
    def label(self) -> str:
        return f"USB Seri ({self.port} @ {self.baudrate})"

    def open(self) -> None:
        try:
            import serial  # type: ignore
        except ImportError as exc:
            raise RuntimeError(
                "Gerçek ELM327 USB bağlantısı için 'pyserial' kurulu olmalıdır: pip install pyserial"
            ) from exc
        self._ser = serial.Serial(self.port, self.baudrate, timeout=1.5, write_timeout=1.5)

    def close(self) -> None:
        if self._ser is not None:
            self._ser.close()
            self._ser = None

    def is_open(self) -> bool:
        return self._ser is not None and bool(self._ser.is_open)

    def query(self, command: str, timeout: float = 1.5) -> str:
        if not self.is_open():
            raise ConnectionError("Seri port açık değil.")
        assert self._ser is not None
        self._ser.timeout = timeout
        self._ser.reset_input_buffer()
        self._ser.write((command.strip() + "\r").encode("ascii", errors="ignore"))
        buf = bytearray()
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            chunk = self._ser.read(self._ser.in_waiting or 1)
            if chunk:
                buf.extend(chunk)
                if b">" in buf:
                    break
        text = buf.decode("ascii", errors="ignore").replace(">", "")
        lines = [ln.strip() for ln in text.replace("\r", "\n").splitlines() if ln.strip()]
        if lines and lines[0].upper().replace(" ", "") == command.strip().upper().replace(" ", ""):
            lines = lines[1:]
        return "\r\n".join(lines) or "NO DATA"


def list_serial_ports() -> list[str]:
    try:
        from serial.tools import list_ports  # type: ignore

        return [p.device for p in list_ports.comports()]
    except ImportError:
        return []
