import socket
from typing import Tuple


class ESP32UDPSender:
    """
    Basit UDP yayıncısı: SUMO trafik ışığı durumunu ESP32'ye yollar.
    Mesaj formatı (UTF-8 JSON değil, basit CSV):
      key=value;key=value;...
    Örnek:
      ew=G;ns=r
    veya üç renkli (R/Y/G) kanallar için:
      n=R;e=G;s=r;w=y
    Harfler: R=Red, Y=Yellow, G=Green, r=red(off), y=yellow(off), g=green(off)
    """

    def __init__(self, host: str, port: int):
        self.addr: Tuple[str, int] = (host, port)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    def send(self, payload: str) -> None:
        try:
            self.sock.sendto(payload.encode("utf-8"), self.addr)
        except OSError:
            pass

    def close(self) -> None:
        try:
            self.sock.close()
        except OSError:
            pass

def encode_two_phase(ew_green: bool) -> str:
    """EW yeşilse 'ew=G;ns=r', değilse 'ew=r;ns=G' döndür."""
    if ew_green:
        return "ew=G;ns=r"
    else:
        return "ew=r;ns=G"
