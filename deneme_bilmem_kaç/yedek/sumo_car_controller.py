"""
SUMO Car Teleport - 3. Aşama
CSV'den car koordinatlarını okuyup SUMO'ya teleport                    if "already exists" in str(e):
                        # Araç aslında var, belirli yola yerleştir
                        traci.vehicle.moveToXY(self.vehicle_id, edge_id, lane_index, sumo_x, sumo_y, angle=0, keepRoute=2)
                        
                        # Aracın otomatik hareketini durdur
                        traci.vehicle.setSpeed(self.vehicle_id, 0)  # Hızı sıfırla
                        traci.vehicle.setSpeedMode(self.vehicle_id, 0)  # Otomatik hızlanmayı kapat
                        
                        self.last_teleport_time = current_time
                        return True
"""
import csv
import time
import json
from pathlib import Path
import traci
import main_config as config
from esp32_udp import ESP32UDPSender, encode_two_phase

class SumoCarController:
    def __init__(self, calibration_file=None):
        if calibration_file is None:
            calibration_file = config.CALIBRATION_FILE
        # Benzersiz araç ID'si oluştur
        import random
        self.vehicle_id = f"{config.SUMO_VEHICLE_ID}_{random.randint(1000,9999)}"
        self.last_teleport_time = 0
        self.teleport_interval = config.TELEPORT_MIN_INTERVAL
        self.last_tl_override_time = 0.0  # Son trafik ışığı manuel müdahale zamanı
        self.tl_id = getattr(config, "ESP32_TLS_ID", "center")
        self.tl_base_program_id = None  # Başlangıçta etkin olan program
        # ESP32 UDP yayıncısı
        self.udp = None
        if getattr(config, "ESP32_SYNC_ENABLED", False):
            try:
                self.udp = ESP32UDPSender(config.ESP32_UDP_HOST, config.ESP32_UDP_PORT)
            except Exception:
                self.udp = None
        
    def start_sumo(self, config_file=None):
        """SUMO'yu başlat"""
        if config_file is None:
            config_file = config.SUMO_CONFIG_FILE
        try:
            # SUMO'yu yavaş simülasyon ile başlat
            sumo_cmd = [
                "sumo-gui", "-c", config_file, 
                "--start", "--quit-on-end", "false",
                "--delay", "100",  # 100ms delay (en yavaş)
                "--step-length", "1.0"  # 1 saniye step
            ]
            traci.start(sumo_cmd)
            print("✅ SUMO başlatıldı (yavaş simülasyon, delay=100ms)")
            # TLS program bilgisini önbelleğe al
            try:
                current_prog = traci.trafficlight.getProgram(self.tl_id)
                self.tl_base_program_id = current_prog
                # Bilgi amaçlı mevcut programları listele
                try:
                    logics = traci.trafficlight.getCompleteRedYellowGreenDefinition(self.tl_id)
                    prog_ids = [getattr(l, 'programID', '?') for l in logics]
                    print(f"🛑 TLS '{self.tl_id}' programları: {prog_ids}, aktif='{current_prog}'")
                except Exception:
                    pass
            except Exception as e:
                print(f"⚠ TLS program bilgisi alınamadı: {e}")
            
            # Test aracı ekleme (devre dışı - çarpışma önleme için)
            print("ℹ Test aracı devre dışı - sadece algılanan araçlar kullanılacak")
            
            return True
        except Exception as e:
            print(f"❌ SUMO başlatılamadı: {e}")
            return False
    
    def teleport_vehicle(self, sumo_x, sumo_y):
        """Aracı belirtilen koordinata teleport et"""
        current_time = time.time()
        
        # Rate limiting - çok sık teleport etme
        if current_time - self.last_teleport_time < self.teleport_interval:
            return False
        
        try:
            # Koordinatları SUMO ağ sınırları içinde tut
            # SUMO koordinat sistemine uygun sınırlar
            min_x, min_y = 0, 0
            max_x, max_y = 1000, 800
            
            # Koordinatları sınırla
            sumo_x = max(min_x, min(max_x, sumo_x))
            sumo_y = max(min_y, min(max_y, sumo_y))
            
            # En yakın yaklaşım şeridini belirle (merkeze doğru gelen kenarlar)
            approach = None
            lane_index = 0
            # Soldan gelen
            if sumo_x < 500 and abs(sumo_y - 400) <= 20:
                edge_id = "left_to_center"
                sumo_y = 400
                approach = "EW"
            # Sağdan gelen
            elif sumo_x > 500 and abs(sumo_y - 400) <= 20:
                edge_id = "right_to_center"
                sumo_y = 400
                approach = "EW"
            # Alttan gelen
            elif sumo_y < 400 and abs(sumo_x - 500) <= 20:
                edge_id = "bottom_to_center"
                sumo_x = 500
                approach = "NS"
            # Üstten gelen
            elif sumo_y > 400 and abs(sumo_x - 500) <= 20:
                edge_id = "top_to_center"
                sumo_x = 500
                approach = "NS"
            else:
                # En yakına zorla: yatay mı dikey mi?
                if abs(sumo_y - 400) < abs(sumo_x - 500):
                    # Yatay yakın: sol/sağ seçimi x'e göre
                    sumo_y = 400
                    if sumo_x <= 500:
                        edge_id = "left_to_center"
                    else:
                        edge_id = "right_to_center"
                    approach = "EW"
                else:
                    # Dikey yakın: alt/üst seçimi y'ye göre
                    sumo_x = 500
                    if sumo_y <= 400:
                        edge_id = "bottom_to_center"
                    else:
                        edge_id = "top_to_center"
                    approach = "NS"
            
            print(f"🛣 Hedef yol: {edge_id}, Koordinat: ({sumo_x}, {sumo_y})")

            # Trafik ışığı kontrolü: yaklaşım yönüne yeşil, diğerlerine kırmızı
            try:
                if approach == "EW":
                    # East-West green
                    traci.trafficlight.setRedYellowGreenState(self.tl_id, "GGrr")
                    if self.udp:
                        self.udp.send(encode_two_phase(ew_green=True))
                else:
                    # North-South green
                    traci.trafficlight.setRedYellowGreenState(self.tl_id, "rrGG")
                    if self.udp:
                        self.udp.send(encode_two_phase(ew_green=False))
                self.last_tl_override_time = time.time()
            except Exception as e:
                print(f"⚠ TL state set hatası: {e}")
            
            # Güvenli teleport - aracın mevcut olup olmadığını kontrol et
            existing_vehicles = traci.vehicle.getIDList()
            
            if self.vehicle_id in existing_vehicles:
                # Araç mevcut, belirli yola yerleştir (moveToXY - edge ile)
                traci.vehicle.moveToXY(self.vehicle_id, edge_id, lane_index, sumo_x, sumo_y, angle=0, keepRoute=2)
                
                # Aracın otomatik hareketini durdur - sadece kamera koordinatlarına ışınlansın
                traci.vehicle.setSpeed(self.vehicle_id, 0)  # Hızı sıfırla
                traci.vehicle.setSpeedMode(self.vehicle_id, 0)  # Otomatik hızlanmayı kapat
                
                self.last_teleport_time = current_time
                return True
            else:
                # Çok fazla araç varsa yeni araç ekleme (çarpışma önleme)
                if len(existing_vehicles) >= 3:
                    print(f"⚠ Çok fazla araç var ({len(existing_vehicles)}), yeni araç eklenmiyor")
                    return False
                    
                # Araç yok, yeniden ekle (sadece gerektiğinde)
                try:
                    traci.vehicle.add(self.vehicle_id, config.SUMO_ROUTE_ID, typeID=config.SUMO_VEHICLE_TYPE)
                    # Kısa bekle ve teleport et (belirli yola zorla)
                    time.sleep(0.1)
                    traci.vehicle.moveToXY(self.vehicle_id, edge_id, lane_index, sumo_x, sumo_y, angle=0, keepRoute=2)
                    
                    # Aracın otomatik hareketini durdur
                    traci.vehicle.setSpeed(self.vehicle_id, 0)  # Hızı sıfırla
                    traci.vehicle.setSpeedMode(self.vehicle_id, 0)  # Otomatik hızlanmayı kapat
                    
                    print(f"🔄 Araç yeniden eklendi ve {edge_id} yoluna yerleştirildi (hareket durduruldu): {self.vehicle_id}")
                    self.last_teleport_time = current_time
                    return True
                except traci.exceptions.TraCIException as e:
                    if "already exists" in str(e):
                        # Araç aslında var, direkt yola yerleştir (moveToXY)
                        traci.vehicle.moveToXY(self.vehicle_id, "", 0, sumo_x, sumo_y, angle=0, keepRoute=1)
                        self.last_teleport_time = current_time
                        return True
                    else:
                        print(f"⚠ Araç ekleme hatası: {e}")
                        return False
                    
        except Exception as e:
            print(f"⚠ Teleport hatası: {e}")
        
        return False
    
    def process_csv_realtime(self, csv_file=None):
        """CSV dosyasını gerçek zamanlı takip et"""
        if csv_file is None:
            csv_file = config.CAR_DETECTION_LOG
        csv_path = Path(csv_file)
        if not csv_path.exists():
            print(f"❌ CSV dosyası bulunamadı: {csv_file}")
            return
        
        print(f"📂 CSV takip ediliyor: {csv_file}")
        last_line_count = 0
        
        try:
            while True:  # Sonsuz döngü
                try:
                    # Simulation step - hata olursa devam et
                    traci.simulationStep()
                    # Varsayılan programa dönmüş (override yok) durumda 5sn fazını ESP32'ye yansıt
                    try:
                        if self.udp and not self.last_tl_override_time:
                            state = traci.trafficlight.getRedYellowGreenState(self.tl_id)
                            # state uzunluğu 4: EW: indexes 0-1, NS: 2-3; 'G' varlığına göre karar ver
                            ew_green = ("G" in state[0:2]) and ("G" not in state[2:4])
                            self.udp.send(encode_two_phase(ew_green))
                    except Exception:
                        pass

                    # Eğer bir süredir manuel TL müdahalesi olmadıysa, varsayılan programa dön
                    try:
                        if self.last_tl_override_time and (time.time() - self.last_tl_override_time > 3.0):
                            # Başlangıçta okunan program ID'sine dön
                            if self.tl_base_program_id:
                                traci.trafficlight.setProgram(self.tl_id, self.tl_base_program_id)
                            # Reset override time ki tekrar tekrar çağırmayalım
                            self.last_tl_override_time = 0.0
                    except Exception as e:
                        print(f"⚠ TLS program geri alma hatası: {e}")
                    
                    # CSV'den yeni satırları oku
                    with open(csv_path, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                    
                    if len(lines) > last_line_count:
                        # Yeni satırları işle
                        new_lines = lines[last_line_count:]
                        for line in new_lines:
                            if line.strip() and not line.startswith('timestamp'):
                                try:
                                    parts = line.strip().split(',')
                                    if len(parts) >= 7:
                                        sumo_x = float(parts[5])
                                        sumo_y = float(parts[6])
                                        
                                        # Yola yerleştir (moveToXY)
                                        if self.teleport_vehicle(sumo_x, sumo_y):
                                            print(f"🚗 Araç yola yerleştirildi: ({sumo_x:.1f}, {sumo_y:.1f})")
                                
                                except ValueError:
                                    continue
                        
                        last_line_count = len(lines)
                
                except traci.exceptions.FatalTraCIError:
                    print("⚠ SUMO bağlantısı kesildi, yeniden bağlanmaya çalışıyor...")
                    time.sleep(2)
                    try:
                        traci.close()
                        if self.start_sumo():
                            print("✅ SUMO yeniden başlatıldı")
                        else:
                            break
                    except:
                        break
                
                except Exception as e:
                    print(f"⚠ CSV okuma hatası: {e}")
                
                time.sleep(1.0)  # 1000ms bekle (çok yavaş - çarpışma önleme)
        
        except KeyboardInterrupt:
            print("\n🛑 Kullanıcı tarafından durduruldu")
        
        finally:
            try:
                traci.close()
            except:
                pass
            print("🏁 SUMO kapatıldı")

def main():
    controller = SumoCarController()
    
    # SUMO'yu başlat
    if not controller.start_sumo():
        return
    
    print("🎯 CSV'den car koordinatları takip ediliyor...")
    print("📋 car_detection.py ile car tespiti yapın")
    print("📋 Ctrl+C ile durdurun")
    
    # CSV'yi gerçek zamanlı takip et
    controller.process_csv_realtime()

if __name__ == "__main__":
    main()
