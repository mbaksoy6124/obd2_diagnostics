"""OBD-II PID definitions, frame decoders, and Ford Kuga 2018 1.5 EcoBoost AWD Turkish DTC database."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class PidSpec:
    pid: str  # 2-hex uppercase, e.g. "0C"
    code: str  # Full Mode 01 request, e.g. "010C"
    name: str
    short_name: str
    unit: str
    min_val: float
    max_val: float
    warn_high: float | None
    crit_high: float | None
    warn_low: float | None
    decimals: int
    category: str
    decoder: Callable[[list[int]], float]


def _dec_load(b: list[int]) -> float:
    return b[0] * 100.0 / 255.0


def _dec_temp(b: list[int]) -> float:
    return b[0] - 40.0


def _dec_trim(b: list[int]) -> float:
    return (b[0] - 128.0) * 100.0 / 128.0


def _dec_fuel_pressure(b: list[int]) -> float:
    return b[0] * 3.0


def _dec_byte(b: list[int]) -> float:
    return float(b[0])


def _dec_rpm(b: list[int]) -> float:
    return ((b[0] * 256) + b[1]) / 4.0


def _dec_timing(b: list[int]) -> float:
    return (b[0] / 2.0) - 64.0


def _dec_maf(b: list[int]) -> float:
    return ((b[0] * 256) + b[1]) / 100.0


def _dec_voltage_module(b: list[int]) -> float:
    return ((b[0] * 256) + b[1]) / 1000.0


def _dec_o2_volt(b: list[int]) -> float:
    return b[0] / 200.0


def _dec_rail_pressure(b: list[int]) -> float:
    return ((b[0] * 256) + b[1]) * 10.0


def _dec_u16(b: list[int]) -> float:
    return float((b[0] * 256) + b[1])


PIDS: list[PidSpec] = [
    PidSpec("0C", "010C", "Motor Devri", "RPM", "rpm", 0, 7000, 5600, 6200, None, 0, "Motor", _dec_rpm),
    PidSpec("0D", "010D", "Araç Hızı", "Hız", "km/h", 0, 240, 170, 210, None, 0, "Motor", _dec_byte),
    PidSpec("05", "0105", "Soğutma Suyu Sıcaklığı (ECT)", "Hararet", "°C", -40, 140, 104, 112, None, 0, "Sıcaklık", _dec_temp),
    PidSpec("04", "0104", "Hesaplanan Motor Yükü", "Yük", "%", 0, 100, 88, 96, None, 1, "Motor", _dec_load),
    PidSpec("11", "0111", "Gaz Kelebeği Konumu (TPS)", "TPS", "%", 0, 100, None, None, None, 1, "Hava/Yakıt", _dec_load),
    PidSpec("0B", "010B", "Emme Manifoldu / Turbo (MAP)", "MAP", "kPa", 0, 255, 225, 248, None, 0, "Turbo", _dec_byte),
    PidSpec("0F", "010F", "Emme Havası Sıcaklığı (IAT)", "IAT", "°C", -40, 100, 65, 80, None, 0, "Sıcaklık", _dec_temp),
    PidSpec("10", "0110", "Hava Akış Debisi (MAF)", "MAF", "g/s", 0, 200, None, None, None, 2, "Hava/Yakıt", _dec_maf),
    PidSpec("0E", "010E", "Ateşleme Avansı", "Avans", "°", -64, 64, 42, 55, -10, 1, "Ateşleme", _dec_timing),
    PidSpec("06", "0106", "Kısa Vadeli Yakıt Düzeltme (STFT B1)", "STFT", "%", -100, 99.2, 12, 22, -12, 1, "Hava/Yakıt", _dec_trim),
    PidSpec("07", "0107", "Uzun Vadeli Yakıt Düzeltme (LTFT B1)", "LTFT", "%", -100, 99.2, 10, 18, -10, 1, "Hava/Yakıt", _dec_trim),
    PidSpec("2F", "012F", "Yakıt Seviyesi", "Yakıt", "%", 0, 100, None, None, 15, 1, "Yakıt", _dec_load),
    PidSpec("23", "0123", "Yüksek Basınç Yakıt Rayı (FRP)", "FRP", "kPa", 0, 25000, 22000, 24000, 2500, 0, "Yakıt", _dec_rail_pressure),
    PidSpec("14", "0114", "O2 Sensörü (Bank 1 Sensör 1)", "O2 B1S1", "V", 0, 1.275, None, None, None, 3, "Emisyon", _dec_o2_volt),
    PidSpec("42", "0142", "Kontrol Modülü Voltajı (BMS)", "BMS Volt", "V", 0, 18, 15.0, 15.8, 11.8, 2, "Elektrik", _dec_voltage_module),
    PidSpec("1F", "011F", "Motor Çalışma Süresi", "Süre", "sn", 0, 65535, None, None, None, 0, "Motor", _dec_u16),
    PidSpec("33", "0133", "Barometrik Basınç", "Baro", "kPa", 0, 120, None, None, None, 0, "Turbo", _dec_byte),
    PidSpec("46", "0146", "Dış Ortam Sıcaklığı", "Ortam", "°C", -40, 80, None, None, None, 0, "Sıcaklık", _dec_temp),
    PidSpec("0A", "010A", "Düşük Basınç Yakıt Besleme", "LPFP", "kPa", 0, 765, None, None, 250, 0, "Yakıt", _dec_fuel_pressure),
]

PID_BY_CODE: dict[str, PidSpec] = {p.code: p for p in PIDS}
PID_BY_HEX: dict[str, PidSpec] = {p.pid: p for p in PIDS}


@dataclass(frozen=True)
class DtcInfo:
    code: str
    title: str
    system: str
    severity: str  # "critical" | "warning" | "info"
    causes: tuple[str, ...]
    checks: tuple[str, ...]


DTC_DATABASE: dict[str, DtcInfo] = {
    "P0300": DtcInfo(
        code="P0300",
        title="Rastgele / Çoklu Silindir Tekleme Algılandı",
        system="Ateşleme / EcoBoost",
        severity="critical",
        causes=(
            "Aşınmış bujiler veya zayıflamış ateşleme bobinleri (EcoBoost'ta 60 bin km kontrol)",
            "Yakıt enjektörü dengesizliği veya düşük yakıt rayı basıncı (HPFP)",
            "Soğuk ilk çalıştırmada 1.5 EcoBoost soğutma suyu kaçağı ihtimali",
            "Vakum / PCV kaçağı",
        ),
        checks=(
            "Bujilerin tırnak aralığını (~0.70 mm) ve bobinleri kontrol edin",
            "Soğutma suyu seviyesinde eksilme olup olmadığını kontrol edin",
            "STFT/LTFT ve FRP (PID 0123) canlı değerlerini inceleyin",
        ),
    ),
    "P0302": DtcInfo(
        code="P0302",
        title="2. Silindirde Tekleme Algılandı",
        system="Ateşleme / EcoBoost",
        severity="critical",
        causes=(
            "2. silindir buji veya bobin arızası",
            "2. silindir direkt enjektör tıkanıklığı",
            "1.5 EcoBoost silindir bloğu su kanalı / conta kaçağı (soğutma suyu eksiliyorsa)",
        ),
        checks=(
            "2. silindir bobinini başka silindirle yer değiştirip hatanın taşındığını test edin",
            "Buji ucunda ıslaklık/antifriz izi veya kurum birikimi kontrolü yapın",
            "Gerekirse basınçlı soğutma sistemi ve boroskop testi yaptırın",
        ),
    ),
    "P0299": DtcInfo(
        code="P0299",
        title="Turboşarj Düşük Takviye Basıncı",
        system="Turbo / Hava",
        severity="warning",
        causes=(
            "EcoBoost bypass (diverter) valfi diyafram yırtığı",
            "Intercooler veya charge pipe hortum kaçağı / gevşek kelepçe",
            "Wastegate aktüatörü veya boost kontrol selenoidi arızası",
            "MAP sensörü hatalı ölçümü",
        ),
        checks=(
            "Tam gazda MAP değerini hedef basınçla (~200-225 kPa) karşılaştırın",
            "Charge pipe ve intercooler hortumlarında yağ izi / kaçak arayın",
            "Bypass valfini ve vakum hortumlarını kontrol edin",
        ),
    ),
    "P0234": DtcInfo(
        code="P0234",
        title="Turboşarj Aşırı Takviye Basıncı (Overboost)",
        system="Turbo / Hava",
        severity="critical",
        causes=(
            "Takılı kalmış wastegate veya hatalı boost selenoid valfi",
            "Wastegate vakum hortumunda yırtık / çıkma",
            "Yanlış veya kirli MAP / TMAP sensör okuması",
        ),
        checks=(
            "Boost kontrol selenoidine giden hortumları inceleyin",
            "TMAP sensörünü uygun sensör spreyi ile temizleyin",
        ),
    ),
    "P0087": DtcInfo(
        code="P0087",
        title="Yüksek Basınç Yakıt Rayı (FRP) Basıncı Çok Düşük",
        system="Direkt Enjeksiyon",
        severity="critical",
        causes=(
            "Yüksek basınç yakıt pompası (HPFP) veya kam itici aşınması",
            "Depo içi düşük basınç pompası / yakıt pompası modülü (FPDM) arızası",
            "Tıkanmış yakıt hattı veya FRP basınç sensörü sapması",
        ),
        checks=(
            "Rölantide ve tam gazda PID 0123 (FRP) değerini izleyin (rölanti ~4.000 kPa)",
            "LPFP (PID 010A) besleme basıncını doğrulayın",
        ),
    ),
    "P0171": DtcInfo(
        code="P0171",
        title="Sistem Çok Fakir (Bank 1)",
        system="Hava / Yakıt",
        severity="warning",
        causes=(
            "EVAP kanister purge valfi açık kalması (Kuga EcoBoost'ta yaygın!)",
            "Emme manifoldu veya PCV hortumunda vakum kaçağı",
            "Kirli MAF / TMAP sensörü",
            "Düşük yakıt basıncı",
        ),
        checks=(
            "STFT + LTFT toplamını izleyin (+%15 üstü fakir karışım)",
            "EVAP purge valfini sızdırmazlık açısından test edin (özellikle yakıt dolum sonrası tekleme varsa)",
        ),
    ),
    "P0420": DtcInfo(
        code="P0420",
        title="Katalizör Sistemi Verimliliği Eşiğin Altında (Bank 1)",
        system="Emisyon / Egzoz",
        severity="warning",
        causes=(
            "Ömrünü tamamlamış katalitik konvertör",
            "Arka O2 (B1S2) sensörü arızası veya gecikmesi",
            "Uzun süreli tekleme / zengin karışım nedeniyle katalizör hasarı",
        ),
        checks=(
            "Ön ve arka O2 sensör sinyallerini karşılaştırın",
            "Varsa önce P030x tekleme ve P0171 karışım kodlarını çözün",
        ),
    ),
    "P0118": DtcInfo(
        code="P0118",
        title="Motor Soğutma Suyu Sıcaklık Sensörü Yüksek Giriş",
        system="Soğutma / ECT",
        severity="critical",
        causes=(
            "ECT sensörü arızası veya açık devre",
            "Sensör soketinde oksitlenme / kopuk kablo",
            "Gerçek aşırı ısınma (termostat, devirdaim, fan modülü)",
        ),
        checks=(
            "Soğuk motorda ECT ile dış ortam sıcaklığını karşılaştırın",
            "Radyatör fan kontrol modülünü ve antifriz seviyesini doğrulayın",
        ),
    ),
    "P0128": DtcInfo(
        code="P0128",
        title="Soğutma Suyu Termostatı (Regülasyon Sıcaklığı Altında)",
        system="Soğutma / ECT",
        severity="info",
        causes=(
            "Açık takılı kalmış termostat",
            "Düşük soğutma suyu sıcaklığı okuyan ECT sensörü",
        ),
        checks=(
            "15 dakikalık sürüşte ECT'nin 88-94°C bandına çıkıp çıkmadığını kontrol edin",
        ),
    ),
    "P0562": DtcInfo(
        code="P0562",
        title="Sistem Voltajı Düşük (Akü / BMS)",
        system="Elektrik / Şarj",
        severity="warning",
        causes=(
            "Zayıflamış Start-Stop EFB/AGM akü",
            "Akıllı şarj (BMS) sensörü veya alternatör sorunu",
            "Gevşek kutup başı / şase bağlantısı",
        ),
        checks=(
            "Kontak açık voltajı 12.4-12.7 V, motor çalışırken 13.8-14.6 V doğrulayın",
            "Akü değişimi sonrası BMS sıfırlaması (Battery Monitoring Reset) yapın",
        ),
    ),
    "P0741": DtcInfo(
        code="P0741",
        title="6F35 Otomatik Şanzıman — Tork Konvertörü Kavrama Performansı",
        system="Şanzıman (6F35)",
        severity="warning",
        causes=(
            "Eskimiş / yanmış ATF (Mercon LV) şanzıman yağı",
            "TCC kilitleme selenoidi veya valf gövdesi aşınması",
            "Tork konvertörü iç kaçağı",
        ),
        checks=(
            "6F35 şanzıman yağı seviyesini ve rengini kontrol edin",
            "FORScan ile TCM (HS-CAN) modülündeki ek şanzıman kodlarını tarayın",
        ),
    ),
    "U0100": DtcInfo(
        code="U0100",
        title="PCM İle İletişim Kaybı (HS-CAN)",
        system="CAN Ağı",
        severity="critical",
        causes=(
            "HS-CAN hattında kesinti veya kısa devre",
            "ELM327 V1.5 anahtarının MS-CAN konumunda unutulması",
            "Sigorta / röle temassızlığı veya düşük akü voltajı",
        ),
        checks=(
            "ELM327 V1.5 anahtarının HS-CAN konumunda olduğundan emin olun",
            "OBD pin 6-14 direncini kontrol edin (~60 Ohm)",
        ),
    ),
    "U0136": DtcInfo(
        code="U0136",
        title="Arka Diferansiyel / AWD Kontrol Modülü (RDU) İletişim Kaybı",
        system="4x4 / AWD",
        severity="warning",
        causes=(
            "4x4 arka kaplin (RDU) modülü soketinde nem / oksitlenme",
            "HS-CAN hattında kesinti veya AWD sigortası atması",
            "Düşük akü voltajı nedeniyle geçici modül düşmesi",
        ),
        checks=(
            "Bagaj/motor sigorta kutusundaki AWD sigortasını kontrol edin",
            "Akü voltajını ve RDU alt soketini inceleyin",
        ),
    ),
    "U0155": DtcInfo(
        code="U0155",
        title="Gösterge Paneli (IPC) İle İletişim Kaybı (MS-CAN)",
        system="CAN Ağı",
        severity="warning",
        causes=(
            "MS-CAN hattında kesinti veya yanlış ELM327 anahtar konumu",
            "IPC besleme veya soket temassızlığı",
        ),
        checks=(
            "IPC/BCM okuması için ELM327 V1.5 anahtarını MS-CAN konumuna alın",
        ),
    ),
}


def lookup_dtc(code: str) -> DtcInfo:
    code = code.strip().upper()
    if code in DTC_DATABASE:
        return DTC_DATABASE[code]
    prefix_map = {
        "P": "Güç Aktarma Organı (Powertrain)",
        "C": "Şasi / AWD Sistemi (Chassis)",
        "B": "Gövde Sistemi (Body)",
        "U": "Haberleşme Ağı (CAN)",
    }
    return DtcInfo(
        code=code,
        title=f"Genel Arıza Kodu ({code})",
        system=prefix_map.get(code[:1], "Bilinmeyen Sistem"),
        severity="warning" if code.startswith(("P", "U")) else "info",
        causes=("Üreticiye özel (Ford) veya standart dışı bir arıza kodu.",),
        checks=("Ford Kuga 2018 1.5 EcoBoost servis dokümanına veya FORScan'e başvurun.",),
    )


def encode_dtc(code: str) -> tuple[int, int]:
    code = code.strip().upper()
    cat_bits = {"P": 0b00, "C": 0b01, "B": 0b10, "U": 0b11}[code[0]]
    d1 = int(code[1], 16)
    d2 = int(code[2], 16)
    d3 = int(code[3], 16)
    d4 = int(code[4], 16)
    b1 = (cat_bits << 6) | (d1 << 4) | d2
    b2 = (d3 << 4) | d4
    return b1, b2


def decode_dtc_pair(b1: int, b2: int) -> str | None:
    if b1 == 0 and b2 == 0:
        return None
    cat = ["P", "C", "B", "U"][(b1 >> 6) & 0x03]
    d1 = (b1 >> 4) & 0x03
    d2 = b1 & 0x0F
    d3 = (b2 >> 4) & 0x0F
    d4 = b2 & 0x0F
    return f"{cat}{d1:X}{d2:X}{d3:X}{d4:X}"


def parse_hex_bytes(raw: str) -> list[int]:
    cleaned = "".join(ch for ch in raw.upper() if ch in "0123456789ABCDEF")
    if len(cleaned) % 2 != 0:
        cleaned = cleaned[:-1]
    return [int(cleaned[i : i + 2], 16) for i in range(0, len(cleaned), 2)]


def decode_mode01_response(pid_hex: str, response: str) -> float | None:
    spec = PID_BY_HEX.get(pid_hex.upper())
    if not spec:
        return None
    for line in response.replace("\r", "\n").splitlines():
        b = parse_hex_bytes(line)
        if len(b) >= 3 and b[0] == 0x41 and b[1] == int(pid_hex, 16):
            data = b[2:]
            try:
                return spec.decoder(data)
            except (IndexError, ValueError):
                return None
    return None


def decode_dtc_response(response: str, expected_mode: int = 0x43) -> list[str]:
    codes: list[str] = []
    cleaned = response.upper().replace("\r", " ").replace("\n", " ")
    if "NO DATA" in cleaned:
        return codes
    tokens = parse_hex_bytes(cleaned)
    idx = 0
    while idx < len(tokens):
        if tokens[idx] == expected_mode:
            idx += 1
            remaining = len(tokens) - idx
            if remaining % 2 == 1 and remaining >= 1:
                idx += 1
            while idx + 1 < len(tokens):
                code = decode_dtc_pair(tokens[idx], tokens[idx + 1])
                idx += 2
                if code and code not in codes:
                    codes.append(code)
            break
        idx += 1
    return codes


def decode_vin_response(response: str) -> str:
    if "NO DATA" in response.upper():
        return ""
    chars: list[str] = []
    for line in response.replace("\r", "\n").splitlines():
        line = line.strip()
        if not line or (":" not in line and len(line) <= 3):
            continue
        if ":" in line:
            _, line = line.split(":", 1)
        b = parse_hex_bytes(line)
        for val in b:
            if 0x20 <= val <= 0x7E:
                chars.append(chr(val))
    text = "".join(chars)
    if text.startswith("I"):
        text = text[1:]
    alnum = "".join(ch for ch in text if ch.isalnum() and ch not in "IOQ")
    return alnum[-17:] if len(alnum) >= 17 else alnum
