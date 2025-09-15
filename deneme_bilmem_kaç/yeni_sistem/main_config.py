"""
Ana Konfigürasyon Dosyası
Trafik ışığı koordinatları ve sistem ayarları
cd yeni_sistem
.\baslat.bat
"""

# ========================================
# TRAFİK IŞIĞI KOORDİNATLARI
# ========================================

# Prototip (Kamera) Trafik Işığı Koordinatları
# Bu koordinatları kameranızda gördüğünüz gerçek trafik ışığı konumlarına göre güncelleyin
PROTOTYPE_TRAFFIC_LIGHTS = [
    (627, 207),  # 1. Trafik ışığı - Sol üst
    (497, 366),  # 2. Trafik ışığı - Sol alt  
    (810, 420),  # 3. Trafik ışığı - Sağ alt
    (886, 290)   # 4. Trafik ışığı - Sağ üst
]

# SUMO Trafik Işığı Koordinatları  
# Bu koordinatları SUMO haritanızdaki gerçek trafik ışığı konumlarına göre güncelleyin
SUMO_TRAFFIC_LIGHTS = [
    (500, 380),  # 1. Trafik ışığı - SUMO koordinatı
    (480, 400),  # 2. Trafik ışığı - SUMO koordinatı
    (500, 420),  # 3. Trafik ışığı - SUMO koordinatı
    (520, 400)   # 4. Trafik ışığı - SUMO koordinatı
]

# ========================================
# MODEL AYARLARI
# ========================================

# YOLO Model Dosyası
YOLO_MODEL_PATH = "../best.pt"

# Model Sınıf İsimleri (modelinize göre güncelleyin)
# Örnek: ["car", "traffic_light"] veya ["araç", "trafik"]
MODEL_CLASSES = {
    "traffic_light": ["trafik", "traffic", "traffic_light"],  # Trafik ışığı için kabul edilecek sınıf isimleri
    "car": ["acil", "car", "araç", "araba", "vehicle", "otomobil"]   # Araç için kabul edilecek sınıf isimleri (acil = ambulans/araç)
}

# ========================================
# SUMO AYARLARI  
# ========================================

# SUMO Konfigürasyon Dosyası
SUMO_CONFIG_FILE = "../sumo_config.sumocfg"

# SUMO Ağ Dosyası
SUMO_NETWORK_FILE = "../sumo_network.net.xml"

# SUMO Rota Dosyası
SUMO_ROUTES_FILE = "../sumo_routes.rou.xml"

# Test aracı bilgileri
SUMO_VEHICLE_ID = "detected_car"
SUMO_ROUTE_ID = "main_route"
SUMO_VEHICLE_TYPE = "controlled_car"

# ========================================
# KAMERA AYARLARI
# ========================================

# Varsayılan kamera indexi (0 = birincil kamera)
DEFAULT_CAMERA_INDEX = 0

# Varsayılan güven eşikleri
DEFAULT_CONFIDENCE_THRESHOLD = 0.5
TRAFFIC_LIGHT_CONFIDENCE = 0.4
CAR_CONFIDENCE = 0.5

# ========================================
# LOG AYARLARI
# ========================================

# Log dosyası isimleri
CALIBRATION_FILE = "calibration.json"
CAR_DETECTION_LOG = "car_detections.csv"
TRAFFIC_LIGHT_LOG = "traffic_lights.csv"

# Log kayıt aralığı (frame)
LOG_INTERVAL_FRAMES = 5

# ========================================
# TELEPORT AYARLARI
# ========================================

# Teleport minimum aralığı (saniye)
TELEPORT_MIN_INTERVAL = 3.0  # Çok daha yavaş (çarpışma önleme)

# Teleport maksimum mesafesi (piksel - ani sıçramaları önlemek için)
MAX_TELEPORT_DISTANCE = 100

# ========================================
# GÖRSELLEŞTİRME AYARLARI
# ========================================

# Bounding box renkleri (BGR formatı)
COLORS = {
    "car": (0, 255, 0),          # Yeşil
    "traffic_light": (0, 0, 255), # Kırmızı
    "calibration": (255, 0, 0),   # Mavi
    "center": (0, 0, 255),        # Kırmızı (merkez noktalar)
}

# Font ayarları
FONT_SCALE = 0.6
FONT_THICKNESS = 2

# ========================================
# ESP32 / WIFI AYARLARI
# ========================================

# UDP ile ESP32'ye trafik ışığı durumu yayınlama
ESP32_SYNC_ENABLED = True
ESP32_UDP_HOST = "192.168.1.50"   # ESP32'nin IP adresi (örnek)
ESP32_UDP_PORT = 4210             # ESP32 UDP dinleme portu
ESP32_TLS_ID = "center"           # SUMO'daki trafik ışığı id'si

# ========================================
# FONKSİYONLAR
# ========================================

def get_prototype_lights():
    """Prototip trafik ışığı koordinatlarını döndür"""
    return PROTOTYPE_TRAFFIC_LIGHTS.copy()

def get_sumo_lights():
    """SUMO trafik ışığı koordinatlarını döndür"""
    return SUMO_TRAFFIC_LIGHTS.copy()

def set_prototype_lights(coordinates):
    """Prototip trafik ışığı koordinatlarını güncelle"""
    global PROTOTYPE_TRAFFIC_LIGHTS
    if len(coordinates) == 4:
        PROTOTYPE_TRAFFIC_LIGHTS = coordinates
        print(f"✅ Prototip koordinatları güncellendi: {coordinates}")
        return True
    else:
        print(f"❌ 4 koordinat gerekli, {len(coordinates)} verildi")
        return False

def set_sumo_lights(coordinates):
    """SUMO trafik ışığı koordinatlarını güncelle"""
    global SUMO_TRAFFIC_LIGHTS
    if len(coordinates) == 4:
        SUMO_TRAFFIC_LIGHTS = coordinates
        print(f"✅ SUMO koordinatları güncellendi: {coordinates}")
        return True
    else:
        print(f"❌ 4 koordinat gerekli, {len(coordinates)} verildi")
        return False

def is_traffic_light_class(class_name):
    """Sınıf isminin trafik ışığı olup olmadığını kontrol et"""
    class_name_lower = str(class_name).lower()
    return any(tl_name in class_name_lower for tl_name in MODEL_CLASSES["traffic_light"])

def is_car_class(class_name):
    """Sınıf isminin araç olup olmadığını kontrol et"""
    class_name_lower = str(class_name).lower()
    return any(car_name in class_name_lower for car_name in MODEL_CLASSES["car"])

def print_current_config():
    """Mevcut konfigürasyonu yazdır"""
    print("=" * 50)
    print("           MEVCUT KONFİGÜRASYON")
    print("=" * 50)
    print(f"📱 Prototip Trafik Işıkları:")
    for i, coord in enumerate(PROTOTYPE_TRAFFIC_LIGHTS, 1):
        print(f"   {i}. {coord}")
    print(f"\n🚦 SUMO Trafik Işıkları:")
    for i, coord in enumerate(SUMO_TRAFFIC_LIGHTS, 1):
        print(f"   {i}. {coord}")
    print(f"\n🎯 Model: {YOLO_MODEL_PATH}")
    print(f"📹 Kamera: {DEFAULT_CAMERA_INDEX}")
    print(f"🎚️ Güven Eşikleri: Car={CAR_CONFIDENCE}, Traffic={TRAFFIC_LIGHT_CONFIDENCE}")
    print("=" * 50)

# ========================================
# BAŞLATMA KOMUTU
# ========================================

if __name__ == "__main__":
    print("🔧 Ana Konfigürasyon Dosyası")
    print_current_config()
    
    print("\n📝 Koordinat güncelleme örneği:")
    print("from main_config import set_prototype_lights, set_sumo_lights")
    print("set_prototype_lights([(100,100), (200,200), (300,300), (400,400)])")
    print("set_sumo_lights([(500,500), (600,600), (700,700), (800,800)])")