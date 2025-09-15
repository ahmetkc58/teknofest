"""
Trafik Işığı Kalibrasyonu - Manuel Tıklama Versiyonu
Fare ile tıklayarak 4 trafik ışığının konumunu seçin
"""
import cv2
import numpy as np
import json
from pathlib import Path
import main_config as config

class ManualTrafficLightCalibrator:
    def __init__(self):
        self.prototype_lights = []  # Manuel olarak seçilen noktalar
        self.sumo_lights = config.get_sumo_lights()  # main_config'den al
        self.scale_factor = None
        self.offset = None
        self.selected_points = []  # Tıklanan noktalar
        
    def mouse_callback(self, event, x, y, flags, param):
        """Fare tıklama olayını yakala"""
        if event == cv2.EVENT_LBUTTONDOWN:
            if len(self.selected_points) < 4:
                self.selected_points.append((x, y))
                print(f"✅ {len(self.selected_points)}. nokta seçildi: ({x}, {y})")
                
                if len(self.selected_points) == 4:
                    print("🎯 4 nokta tamamlandı! SPACE tuşuna basarak kalibrasyonu yapın.")
    
    def calibrate_from_4_points(self, prototype_points):
        """4 nokta ile kalibrasyonu hesapla"""
        if len(prototype_points) != 4 or len(self.sumo_lights) != 4:
            return False
            
        # Noktaları sırala (soldan sağa, yukarıdan aşağıya)
        prototype_sorted = sorted(prototype_points)
        sumo_sorted = sorted(self.sumo_lights)
        
        # Basit ölçeklendirme hesapla
        proto_x_range = max(p[0] for p in prototype_sorted) - min(p[0] for p in prototype_sorted)
        proto_y_range = max(p[1] for p in prototype_sorted) - min(p[1] for p in prototype_sorted)
        
        sumo_x_range = max(p[0] for p in sumo_sorted) - min(p[0] for p in sumo_sorted)
        sumo_y_range = max(p[1] for p in sumo_sorted) - min(p[1] for p in sumo_sorted)
        
        self.scale_factor = (
            (sumo_x_range / proto_x_range * 1) if proto_x_range > 0 else 1.0,
            (sumo_y_range / proto_y_range * 1) if proto_y_range > 0 else 1.0
        )
        
        # Offset hesapla
        proto_center = (
            sum(p[0] for p in prototype_sorted) / 4,
            sum(p[1] for p in prototype_sorted) / 4
        )
        sumo_center = (
            sum(p[0] for p in sumo_sorted) / 4,
            sum(p[1] for p in sumo_sorted) / 4
        )
        
        self.offset = (
            sumo_center[0] - proto_center[0] * self.scale_factor[0],
            sumo_center[1] - proto_center[1] * self.scale_factor[1]
        )
        
        print(f"✅ Kalibrasyon tamamlandı!")
        print(f"📏 Ölçek faktörü: {self.scale_factor}")
        print(f"📍 Offset: {self.offset}")
        
        return True
    
    def save_calibration(self, filepath=None):
        """Kalibrasyonu kaydet"""
        if filepath is None:
            filepath = config.CALIBRATION_FILE
        if self.scale_factor and self.offset:
            data = {
                "scale_factor": self.scale_factor,
                "offset": self.offset,
                "prototype_lights": self.selected_points,
                "sumo_lights": self.sumo_lights
            }
            with open(filepath, 'w') as f:
                json.dump(data, f, indent=2)
            print(f"💾 Kalibrasyon kaydedildi: {filepath}")
    
    def load_calibration(self, filepath=None):
        """Kalibrasyonu yükle"""
        if filepath is None:
            filepath = config.CALIBRATION_FILE
        try:
            with open(filepath, 'r') as f:
                data = json.load(f)
            self.scale_factor = tuple(data["scale_factor"])
            self.offset = tuple(data["offset"])
            self.selected_points = data["prototype_lights"]
            self.sumo_lights = data["sumo_lights"]
            print(f"📂 Kalibrasyon yüklendi: {filepath}")
            return True
        except:
            return False
    
    def transform_coordinates(self, proto_x, proto_y):
        """Prototip koordinatlarını SUMO koordinatlarına dönüştür"""
        if not self.scale_factor or not self.offset:
            return proto_x, proto_y
            
        sumo_x = proto_x * self.scale_factor[0] + self.offset[0]
        sumo_y = proto_y * self.scale_factor[1] + self.offset[1]
        
        return int(sumo_x), int(sumo_y)

def main():
    calibrator = ManualTrafficLightCalibrator()
    
    # Önceki kalibrasyonu yükle
    calibrator.load_calibration()
    
    cap = cv2.VideoCapture(config.DEFAULT_CAMERA_INDEX)
    if not cap.isOpened():
        print("❌ Kamera açılamadı!")
        return
    
    print("✅ Kamera açıldı")
    print("🎯 Manuel Trafik Işığı Kalibrasyonu")
    print("=" * 50)
    print("📋 Talimatlar:")
    print("1. Kamerada 4 trafik ışığını göreceksiniz")
    print("2. Her trafik ışığının ORTASıNa SOL FARE tuşu ile tıklayın") 
    print("3. 4 nokta seçtikten sonra SPACE tuşuna basın")
    print("4. S tuşu ile kalibrasyonu kaydedin")
    print("5. ESC ile çıkın")
    print("=" * 50)
    
    # Mevcut konfigürasyonu göster
    config.print_current_config()
    
    # Pencere oluştur ve fare callback'i ayarla
    window_name = 'Manuel Trafik Isigi Kalibrasyonu - Tiklayarak Secin'
    cv2.namedWindow(window_name)
    cv2.setMouseCallback(window_name, calibrator.mouse_callback)
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("⚠️ Frame okunamadı")
                break
            
            # Seçilen noktaları çiz
            for i, point in enumerate(calibrator.selected_points):
                x, y = point
                # Büyük yeşil daire
                cv2.circle(frame, (x, y), 15, config.COLORS["traffic_light"], 3)
                # Merkez noktası
                cv2.circle(frame, (x, y), 3, (255, 255, 255), -1)
                # Numara
                cv2.putText(frame, str(i+1), (x+20, y), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1.0, config.COLORS["traffic_light"], 2)
            
            # SUMO koordinatlarını göster (referans için)
            for i, (x, y) in enumerate(calibrator.sumo_lights, 1):
                cv2.putText(frame, f"SUMO{i}:({x},{y})", (10, 50 + i*25), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, config.COLORS["calibration"], 2)
            
            # Talimatları ekrana yaz
            instructions = [
                f"Secilen nokta: {len(calibrator.selected_points)}/4",
                "Sol tiklama: Nokta sec",
                "SPACE: Kalibrasyon yap", 
                "S: Kaydet, ESC: Cik"
            ]
            
            for i, instruction in enumerate(instructions):
                color = (0, 255, 0) if i == 0 else (255, 255, 255)
                cv2.putText(frame, instruction, (10, frame.shape[0] - 100 + i*25), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
            
            # Kalibrasyon durumu
            if calibrator.scale_factor:
                cv2.putText(frame, "✅ Kalibrasyon OK!", (10, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            
            cv2.imshow(window_name, frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == 27:  # ESC
                break
            elif key == ord(' '):  # SPACE - Kalibrasyonu yap
                if len(calibrator.selected_points) == 4:
                    calibrator.prototype_lights = calibrator.selected_points
                    if calibrator.calibrate_from_4_points(calibrator.selected_points):
                        print("✅ 4 nokta kalibrasyonu başarılı!")
                    else:
                        print("❌ Kalibrasyon başarısız!")
                else:
                    print(f"⚠️ 4 nokta gerekli, {len(calibrator.selected_points)} seçildi")
            elif key == ord('s'):  # S - Kaydet
                calibrator.save_calibration()
            elif key == ord('c'):  # C - Config göster
                config.print_current_config()
            elif key == ord('r'):  # R - Reset
                calibrator.selected_points = []
                print("🔄 Seçilen noktalar sıfırlandı")
    
    except KeyboardInterrupt:
        print("\n🛑 Kullanıcı tarafından durduruldu")
    
    finally:
        cap.release()
        cv2.destroyAllWindows()
        print("🏁 Program sonlandı")

if __name__ == "__main__":
    main()