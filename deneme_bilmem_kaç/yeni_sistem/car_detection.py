"""
Car Detection & SUMO Integration - 2. Aşama
Kalibrasyondan sonra sadece car araçlarını tespit edip SUMO'ya aktarma
"""
import argparse
import csv
import time
import json
import cv2
from pathlib import Path
from ultralytics import YOLO
import main_config as config

class CarDetector:
    def __init__(self, calibration_file=None):
        if calibration_file is None:
            calibration_file = config.CALIBRATION_FILE
        self.scale_factor = None
        self.offset = None
        self.load_calibration(calibration_file)
    
    def load_calibration(self, filepath):
        """Kalibrasyon verilerini yükle"""
        try:
            with open(filepath, 'r') as f:
                data = json.load(f)
            self.scale_factor = tuple(data["scale_factor"])
            self.offset = tuple(data["offset"])
            print(f"✅ Kalibrasyon yüklendi: ölçek={self.scale_factor}, offset={self.offset}")
            return True
        except Exception as e:
            print(f"⚠️ Kalibrasyon yüklenemedi: {e}")
            print("🔧 Önce traffic_light_calibration.py ile kalibrasyon yapın!")
            return False
    
    def transform_to_sumo(self, proto_x, proto_y):
        """Prototip koordinatlarını SUMO koordinatlarına dönüştür"""
        if not self.scale_factor or not self.offset:
            return proto_x, proto_y
            
        sumo_x = proto_x * self.scale_factor[0] + self.offset[0]
        sumo_y = proto_y * self.scale_factor[1] + self.offset[1]
        
        return int(sumo_x), int(sumo_y)
    
    def detect_cars(self, frame, model, conf_threshold=0.4):
        """Frame'den car araçlarını tespit et"""
        results = model.predict(frame, conf=conf_threshold, verbose=False)
        cars = []
        
        if results and len(results) > 0:
            boxes = results[0].boxes
            if boxes is not None:
                names = getattr(model.model, 'names', None) or getattr(model, 'names', None)
                if isinstance(names, list):
                    names = {i: n for i, n in enumerate(names)}
                elif not isinstance(names, dict):
                    names = {}
                
                for box, cls, conf in zip(boxes.xyxy.cpu().numpy(), 
                                        boxes.cls.cpu().numpy(), 
                                        boxes.conf.cpu().numpy()):
                    cls_id = int(cls)
                    cls_name = names.get(cls_id, f"class_{cls_id}")
                    
                    # Sadece car/araç sınıfını kabul et (main_config'den kontrol et)
                    if config.is_car_class(cls_name):
                        x1, y1, x2, y2 = box
                        center_x = int((x1 + x2) / 2)
                        center_y = int((y1 + y2) / 2)
                        
                        # SUMO koordinatlarına dönüştür
                        sumo_x, sumo_y = self.transform_to_sumo(center_x, center_y)
                        
                        cars.append({
                            'proto_coords': (center_x, center_y),
                            'sumo_coords': (sumo_x, sumo_y),
                            'confidence': float(conf),
                            'bbox': (int(x1), int(y1), int(x2), int(y2))
                        })
        
        return cars

def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', default=config.YOLO_MODEL_PATH, help='YOLO model dosyası')
    ap.add_argument('--conf', type=float, default=config.CAR_CONFIDENCE, help='Güven eşiği')
    ap.add_argument('--device', default='cpu', help='cpu veya 0 (GPU)')
    ap.add_argument('--source', default=str(config.DEFAULT_CAMERA_INDEX), help='Kamera indexi')
    ap.add_argument('--calibration', default=config.CALIBRATION_FILE, help='Kalibrasyon dosyası')
    ap.add_argument('--log', action='store_true', help='CSV log tutulsun mu')
    return ap.parse_args()

def main():
    args = parse_args()
    
    # Car detector ve model yükle
    detector = CarDetector(args.calibration)
    if not detector.scale_factor:
        print("❌ Kalibrasyon bulunamadı. Çıkılıyor...")
        return
    
    try:
        model = YOLO(args.model)
        print(f"✅ Model yüklendi: {args.model}")
        
        # Model sınıflarını kontrol et
        names = getattr(model.model, 'names', None) or getattr(model, 'names', None)
        if isinstance(names, list):
            names = {i: n for i, n in enumerate(names)}
        elif not isinstance(names, dict):
            names = {}
        print(f"🎯 Model sınıfları: {list(names.values())}")
        
    except Exception as e:
        print(f"❌ Model yüklenemedi: {e}")
        return
    
    # Kamera aç
    cap = cv2.VideoCapture(int(args.source) if args.source.isdigit() else args.source)
    if not cap.isOpened():
        print(f"❌ Kamera açılamadı: {args.source}")
        return
    
    print("✅ Kamera açıldı")
    
    # Log dosyası ayarla
    log_path = None
    if args.log:
        log_path = Path(config.CAR_DETECTION_LOG)
        if not log_path.exists():
            with log_path.open('w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['timestamp', 'frame_id', 'car_count', 
                               'proto_x', 'proto_y', 'sumo_x', 'sumo_y', 'confidence'])
    
    print("🚗 Car Detection başladı...")
    print("📋 Tuşlar: q(çıkış), l(log aç/kapat)")
    
    frame_count = 0
    logging_enabled = args.log
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("⚠️ Frame okunamadı")
                break
            
            frame_count += 1
            
            # Car tespiti yap
            cars = detector.detect_cars(frame, model, args.conf)
            
            # Tespit edilen araçları çiz
            for car in cars:
                proto_x, proto_y = car['proto_coords']
                sumo_x, sumo_y = car['sumo_coords']
                x1, y1, x2, y2 = car['bbox']
                conf = car['confidence']
                
                # Bounding box çiz
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                
                # Merkez noktayı işaretle
                cv2.circle(frame, (proto_x, proto_y), 5, (0, 0, 255), -1)
                
                # Bilgi metni
                info_text = f"Car {conf:.2f}"
                coord_text = f"Proto:({proto_x},{proto_y})"
                sumo_text = f"SUMO:({sumo_x},{sumo_y})"
                
                cv2.putText(frame, info_text, (x1, y1-40), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                cv2.putText(frame, coord_text, (x1, y1-20), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
                cv2.putText(frame, sumo_text, (x1, y1-5), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
            
            # Üst bilgi
            status_text = f"Cars: {len(cars)} | Frame: {frame_count}"
            if logging_enabled:
                status_text += " | LOG: ON"
            
            cv2.putText(frame, status_text, (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            # Log kaydet
            if logging_enabled and log_path and len(cars) > 0:
                timestamp = time.time()
                with log_path.open('a', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    for car in cars:
                        proto_x, proto_y = car['proto_coords']
                        sumo_x, sumo_y = car['sumo_coords']
                        writer.writerow([timestamp, frame_count, len(cars),
                                       proto_x, proto_y, sumo_x, sumo_y, 
                                       car['confidence']])
            
            cv2.imshow('Car Detection for SUMO', frame)
            
            # Tuş kontrolü
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('l'):
                logging_enabled = not logging_enabled
                print(f"📝 Logging: {'ON' if logging_enabled else 'OFF'}")
    
    except KeyboardInterrupt:
        print("\n🛑 Kullanıcı tarafından durduruldu")
    
    finally:
        cap.release()
        cv2.destroyAllWindows()
        print("🏁 Program sonlandı")

if __name__ == "__main__":
    main()