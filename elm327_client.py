"""Threaded ELM327 diagnostic client built on PySide6 signals."""

from __future__ import annotations

import queue
import threading
import time
from dataclasses import dataclass

from PySide6.QtCore import QObject, Signal

from elm327_sim import ELM327Transport
from obd_protocol import (
    PIDS,
    decode_dtc_response,
    decode_mode01_response,
    decode_vin_response,
)


@dataclass
class EcuInfo:
    adapter: str = "—"
    protocol: str = "—"
    vin: str = "—"
    voltage: str = "—"
    supported_pid_count: int = 0
    mil_on: bool = False
    dtc_count: int = 0


# Fast PIDs polled every cycle; slow PIDs polled every 3rd cycle
FAST_PIDS = ["010C", "010D", "0111", "0104", "010B", "0110"]
ALL_PIDS = [p.code for p in PIDS]


class ELM327Client(QObject):
    connected = Signal(object)  # EcuInfo
    disconnected = Signal()
    connection_error = Signal(str)
    telemetry_updated = Signal(dict, float)  # ({pid_code: value}, poll_hz)
    dtcs_updated = Signal(list, list)  # (active_codes, pending_codes)
    dtcs_cleared = Signal(bool, str)
    raw_log = Signal(str, str)  # (direction "TX"|"RX"|"SYS"|"ERR", text)
    stats_updated = Signal(int, int, int)  # (tx_count, rx_count, err_count)
    manual_response = Signal(str, str)  # (cmd, response)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._transport: ELM327Transport | None = None
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()
        self._cmd_queue: queue.Queue[tuple[str, object]] = queue.Queue()
        self._tx = 0
        self._rx = 0
        self._err = 0
        self.ecu_info = EcuInfo()
        self._poll_enabled = True

    def is_connected(self) -> bool:
        return self._transport is not None and self._transport.is_open()

    def connect_transport(self, transport: ELM327Transport) -> None:
        if self.is_connected():
            self.disconnect_transport()
        self._transport = transport
        self._stop_event.clear()
        self._tx = self._rx = self._err = 0
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def disconnect_transport(self) -> None:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.5)
        self._thread = None
        if self._transport is not None:
            try:
                self._transport.close()
            except Exception:
                pass
            self._transport = None
        self.raw_log.emit("SYS", "Bağlantı kapatıldı.")
        self.disconnected.emit()

    def set_polling(self, enabled: bool) -> None:
        self._poll_enabled = enabled

    def request_read_dtcs(self) -> None:
        self._cmd_queue.put(("READ_DTC", None))

    def request_clear_dtcs(self) -> None:
        self._cmd_queue.put(("CLEAR_DTC", None))

    def request_refresh_info(self) -> None:
        self._cmd_queue.put(("READ_INFO", None))

    def send_manual_command(self, cmd: str) -> None:
        cmd = cmd.strip()
        if cmd:
            self._cmd_queue.put(("MANUAL", cmd))

    def _query(self, cmd: str, log_traffic: bool = True) -> str:
        assert self._transport is not None
        self._tx += 1
        if log_traffic:
            self.raw_log.emit("TX", cmd)
        try:
            resp = self._transport.query(cmd)
        except Exception as exc:
            self._err += 1
            self.raw_log.emit("ERR", f"{cmd} → {exc}")
            self.stats_updated.emit(self._tx, self._rx, self._err)
            return "ERROR"
        self._rx += 1
        if "NO DATA" in resp.upper() or resp.strip() == "?":
            self._err += 1
        if log_traffic:
            self.raw_log.emit("RX", resp.replace("\r\n", " | "))
        self.stats_updated.emit(self._tx, self._rx, self._err)
        return resp

    def _init_adapter(self) -> EcuInfo:
        self.raw_log.emit("SYS", f"Bağlanılıyor: {self._transport.label if self._transport else '—'}")
        info = EcuInfo()
        info.adapter = self._query("ATZ")
        self._query("ATE0")
        self._query("ATL0")
        self._query("ATH0")
        self._query("ATSP0")
        info.protocol = self._query("ATDP")
        info.voltage = self._query("ATRV")
        self._query("0100")
        vin_raw = self._query("0902")
        info.vin = decode_vin_response(vin_raw) or "—"
        info.supported_pid_count = len(PIDS)
        status_raw = self._query("0101")
        if "41 01" in status_raw or status_raw.replace(" ", "").startswith("4101"):
            hex_clean = "".join(c for c in status_raw.upper() if c in "0123456789ABCDEF")
            if len(hex_clean) >= 6:
                b_a = int(hex_clean[4:6], 16)
                info.mil_on = bool(b_a & 0x80)
                info.dtc_count = b_a & 0x7F
        return info

    def _read_dtcs(self) -> None:
        r03 = self._query("03")
        r07 = self._query("07")
        active = decode_dtc_response(r03, expected_mode=0x43)
        pending = decode_dtc_response(r07, expected_mode=0x47)
        self.ecu_info.mil_on = bool(active)
        self.ecu_info.dtc_count = len(active)
        self.dtcs_updated.emit(active, pending)

    def _run_loop(self) -> None:
        assert self._transport is not None
        try:
            self._transport.open()
            self.ecu_info = self._init_adapter()
            self.connected.emit(self.ecu_info)
            self._read_dtcs()
        except Exception as exc:
            self.raw_log.emit("ERR", str(exc))
            self.connection_error.emit(str(exc))
            try:
                self._transport.close()
            except Exception:
                pass
            self._transport = None
            return

        cycle = 0
        last_values: dict[str, float] = {}
        last_emit = time.monotonic()

        while not self._stop_event.is_set():
            # Process queued commands first
            while not self._cmd_queue.empty():
                kind, payload = self._cmd_queue.get_nowait()
                if kind == "READ_DTC":
                    self._read_dtcs()
                elif kind == "CLEAR_DTC":
                    resp = self._query("04")
                    ok = "44" in resp.upper()
                    if ok:
                        self.ecu_info.mil_on = False
                        self.ecu_info.dtc_count = 0
                        self.dtcs_updated.emit([], [])
                        self.dtcs_cleared.emit(True, "Arıza kodları ve MIL lambası başarıyla temizlendi (Mode 04 → 44).")
                    else:
                        self.dtcs_cleared.emit(False, f"Temizleme başarısız: {resp}")
                elif kind == "READ_INFO":
                    self.ecu_info.voltage = self._query("ATRV")
                    self.ecu_info.protocol = self._query("ATDP")
                    vin_raw = self._query("0902")
                    self.ecu_info.vin = decode_vin_response(vin_raw) or "—"
                    self.connected.emit(self.ecu_info)
                elif kind == "MANUAL":
                    cmd = str(payload)
                    resp = self._query(cmd, log_traffic=True)
                    self.manual_response.emit(cmd, resp)

            if self._poll_enabled:
                poll_list = ALL_PIDS if cycle % 3 == 0 else FAST_PIDS
                for code in poll_list:
                    if self._stop_event.is_set():
                        break
                    # Keep terminal readable: log slow full cycles selectively? We log every command cleanly via a cap in UI.
                    resp = self._query(code, log_traffic=False)
                    val = decode_mode01_response(code[2:], resp)
                    if val is not None:
                        last_values[code] = val

                now = time.monotonic()
                dt = max(0.05, now - last_emit)
                last_emit = now
                hz = 1.0 / dt
                self.telemetry_updated.emit(dict(last_values), hz)
                cycle += 1
                time.sleep(0.08)
            else:
                time.sleep(0.12)
