# SUMO ↔ ESP32 Trafik Işığı Senkronizasyonu

Bu proje, SUMO’daki 4 kollu bir kavşağın trafik ışıklarını gerçek donanımdaki bir ESP32’ye WiFi (UDP) üzerinden aynalar. Kamera ile tespit edilen aracın kavşağa yaklaşması durumunda ilgili yön yeşile çekilir, diğer yönler kırmızı olur; ardından varsayılan programa dönülür.

## Neden? (Problem → Çözüm)
- Gerçek donanım üzerinde (ESP32 + LED/Role) trafik ışığı senaryolarını canlı simülasyonla doğrulamak istiyoruz.
- SUMO, kavşak mantığını ve zamanlamayı üretir; biz de bu durumu sahadaki donanıma aktarıp birebir gözlemlemek isteriz.
- Bu nedenle düşük gecikmeli, basit ve güvenilir bir köprüye ihtiyaç var → UDP ile anlık durum yayınlama.

## Ne işe yarar? (Hedef)
- SUMO’nun o anki sinyal durumunu ESP32’deki LED’lere yansıtır (EW/NS iki faz).
- Kameradan gelen araca göre “yaklaşan yönü” geçici olarak yeşile çeker; test/deney senaryolarını somutlaştırır.
- Sahada kablolama, pin doğrulama, gecikme ve güvenilirlik testlerini pratik hale getirir.

## Nasıl çalışır? (Akış ve Mantık)
1) SUMO GUI çalışır ve kavşak simülasyonu akar (varsayılan 5 sn EW↔NS döngüsü).
2) `sumo_car_controller.py` her simülasyon adımında TraCI ile sinyal durumunu okur.
3) Eğer kamera/CSV ile bir araç kavşağa yaklaşıyorsa, controller ilgili yönü yeşile çevirir (override) ve ESP32’ye yayınlar.
4) Override 3 sn sonra otomatik temizlenir; tekrar ağın varsayılan döngüsüne dönülür ve bu durum ESP32’ye yayınlanır.
5) ESP32, UDP mesajını ayrıştırır ve 12 GPIO çıkışıyla (R/Y/G × 4 yön) LED’leri sürer.

## İçindekiler
- Genel Mimari
- Yapılan Değişiklikler (Özet)
- Kurulum ve Çalıştırma
  - SUMO Ağı ve GUI
  - Controller (Python)
  - ESP32 (Arduino)
- Yapılandırma (Config)
- UDP Mesaj Formatı
- Hızlı Test Planı
- Sorun Giderme
- Sonraki Adımlar

---

## Genel Mimari
- 4 kollu kavşak (N/E/S/W) ve merkezde `traffic_light` kavşağı: `center`
- Varsayılan sinyal döngüsü ağ tarafından sağlanır (yüklü net’e göre). Controller, ihtiyaç halinde dinamik override yapar ve kısa süre sonra varsayılan döngüye geri bırakır.
- ESP32, UDP ile Python’dan gelen sinyal durumunu alır ve 12 GPIO (R/Y/G × 4 yön) pinini sürer.

```
Kamera → car_detection.py → car_detections.csv → sumo_car_controller.py → SUMO (TraCI)
                                                           │
                                 UDP (ew=G;ns=r) → ESP32 ←─┘
```

---

## Yapılan Değişiklikler (Özet)

Ağ / SUMO
- 4 yön için iki yönlü yol seti: `*_to_center`, `center_to_*`
- Kaynak dosyalar eklendi ve ağ `netconvert` ile yeniden üretildi:
  - `nodes.nod.xml`, `edges.edg.xml`, `connections.con.xml`
  - Çıktı: `sumo_network.net.xml`
- `sumo_routes.rou.xml`: Yeni kenar adlarına uygun rota güncellendi.

Controller (Python)
- `yeni_sistem/sumo_car_controller.py`:
  - Teleport: SUMO koordinatına göre en yakın yaklaşım kenarına taşır.
  - Dinamik TL: Yaklaşan yön EW ise `GGrr`, NS ise `rrGG` yapılır; ~3 sn sonra varsayılana dönüş.
  - ESP32 UDP yayın: Her override anında ve override yokken her adımda mevcut faz durumu gönderilir.

ESP32 (Arduino)
- `esp32/esp32_sumo_tls_sync.ino`:
  - WiFi’ye bağlanır, UDP 4210’u dinler.
  - Mesajları ayrıştırır (`ew=G;ns=r`), W/E veya N/S yönlerini yeşil/kırmızı yapar.
  - 12 GPIO ile R/Y/G LED’leri sürer (pinler değiştirilebilir).

Tasarım Notları (Neden böyle?)
- UDP tercih edilme nedeni: düşük gecikme, basitlik ve tek yönlü bildirim yeterliliği. Paket kaybı olsa bile bir sonraki adımda güncel durum gelir.
- İki-faz (EW/NS) sadeleştirmesi: İlk sürümde basit, güvenilir ve anlaşılır ileti için; istersek tam yönlü `n/e/s/w` genişletmesi hazır.
- Override süresi (≈3 sn): Aracın yaklaşım tetiklemesinden sonra kısa bir “öncelik penceresi” sağlar; kavşak kilitlenmez, varsayılana geri döner.

Config
- `yeni_sistem/main_config.py`:
  - ESP32 ayarları eklendi: `ESP32_SYNC_ENABLED`, `ESP32_UDP_HOST`, `ESP32_UDP_PORT`, `ESP32_TLS_ID`.

---

## Kurulum ve Çalıştırma

### 1) SUMO Ağı ve GUI
- Ağı yeniden üretmek isterseniz (opsiyonel):
  ```powershell
  cd "D:\Users\matri\Downloads\deneme_bilmem_kaç\deneme_bilmem_kaç"
  netconvert -n nodes.nod.xml -e edges.edg.xml -x connections.con.xml -o sumo_network.net.xml
  ```
  veya VS Code Task olarak:
  - Run Task: `netconvert-build-net`

- SUMO GUI’yi çalıştırın:
  ```powershell
  cd "D:\Users\matri\Downloads\deneme_bilmem_kaç\deneme_bilmem_kaç"
  sumo-gui -c sumo_config.sumocfg --start --delay 100 --step-length 1.0
  ```

### 2) Controller (Python)
- Gerekli Python paketleri (TraCI vs.) kurulu olmalı.
- Controller’ı başlatın:
  ```powershell
  cd "D:\Users\matri\Downloads\deneme_bilmem_kaç\deneme_bilmem_kaç\yeni_sistem"
  python .\sumo_car_controller.py
  ```
- Opsiyonel: Kamera tespiti/CSV üretimi için:
  ```powershell
  python .\car_detection.py --log
  ```
#### Controller iç mantığı (özet)
- Yaklaşım kenarı seçimi: SUMO koordinatına göre en yakın `*_to_center` kenarı seçilir (EW mi NS mi olduğuna karar verilir).
- Işık kontrolü: EW ise `GGrr`, NS ise `rrGG` olarak ayarlanır ve UDP ile `ew=G;ns=r` / `ew=r;ns=G` gönderilir.
- Varsayılan döngü: Override aktif değilken TraCI’den anlık TL state okunur, EW’de `G` varlığına göre UDP paket üretilir.

### 3) ESP32 (Arduino)
- Arduino IDE → Board: `ESP32 Dev Module`
- Dosya: `esp32/esp32_sumo_tls_sync.ino`
- Aşağıdakileri düzenleyin:
  - `WIFI_SSID`, `WIFI_PASS`: WiFi bilgileri
  - `UDP_PORT`: Python ile aynı port (varsayılan 4210)
  - Gerekirse pin eşleşmeleri (R/Y/G):
    - North: `16,17,18`
    - East:  `19,21,22`
    - South: `23,25,26`
    - West:  `27,32,33`
- Port seçin ve Upload yapın.

---

## Yapılandırma (Config)
- `yeni_sistem/main_config.py` içinde:
  - `ESP32_SYNC_ENABLED = True`
  - `ESP32_UDP_HOST = "192.168.1.50"`  ← ESP32’nin aldığı IP (Arduino Serial Monitor’da görürsünüz)
  - `ESP32_UDP_PORT = 4210`
  - `ESP32_TLS_ID = "center"`

---

## UDP Mesaj Formatı
- Kısa iki-faz modu (varsayılan):
  - `ew=G;ns=r`  → East/West yeşil, North/South kırmızı
  - `ew=r;ns=G`  → North/South yeşil, East/West kırmızı
- İsteğe bağlı tam-yön modu:
  - `n=R;e=G;s=r;w=y`
- Büyük harf açık, küçük harf kapalı (örn. `R`=Red ON, `r`=red OFF).

Python tarafı gönderim (örnek):
```python
from esp32_udp import ESP32UDPSender, encode_two_phase
udp = ESP32UDPSender("192.168.1.50", 4210)
udp.send(encode_two_phase(ew_green=True))  # ew=G;ns=r
```

ESP32 tarafında işleyiş:
- `ew=G;ns=r` geldiğinde West/East `G` yanar, North/South `R` olur.
- `ew=r;ns=G` geldiğinde North/South `G` yanar, West/East `R` olur.
- Tam-yön modu kullanılırsa (örn. `n=R;e=G;s=r;w=y`) her yön ayrı ayrı ayarlanır.

---

## Hızlı Test Planı
1. ESP32’yi WiFi’ye bağlayın (Serial Monitor’da IP’yi not alın), LED’leri uygun pinlere bağlayın.
2. `main_config.py` → `ESP32_UDP_HOST`’u ESP32 IP’si ile değiştirin.
3. SUMO GUI’yi çalıştırın.
4. Controller’ı başlatın.
5. Kavşağın EW fazında W/E LED’leri yeşil; faz değişince N/S LED’leri yeşil yanmalı.
6. Kamera/CSV ile araç yaklaşımı simüle edilince ilgili yön anında yeşile çekilmeli; ~3 sn sonra varsayılan döngüye dönmeli.

---

## Sorun Giderme
- SUMO yüklenmiyor:
  - `sumo_network.net.xml`’i `netconvert` ile yeniden üretin.
  - `sumo_config.sumocfg`’de `net-file` ve `route-files` yollarını kontrol edin.
- ESP32 veri almıyor:
  - `ESP32_UDP_HOST` doğru IP mi? (Aynı LAN’da olmalı)
  - Windows Firewall UDP’yi engelliyor olabilir (4210’a izin verin veya geçici devre dışı bırakın).
  - Arduino Serial Monitor’da “Listening UDP on port 4210” görüyor musunuz?
  - Aynı portu başka bir uygulama kullanmıyor mu? Gerekirse `ESP32_UDP_PORT` değiştirin.
- LED’ler yanlış yönde yanıyor:
  - Pin eşleşmelerini ve kablolamayı kontrol edin.
  - İsterseniz tam-yön modu mesajlarıyla tek tek test edin: `n=R;e=r;s=r;w=r` vb.
 - Gecikme/yanıp sönme var:
   - UDP tek yönlüdür; yoğun ağda paket kaybı görülebilir ama bir sonraki adımda düzelir. Stabilite için kablolu bağlantı veya MQTT gibi alternatifler düşünülebilir.

---

## Sonraki Adımlar (Opsiyonel)
- Sarı ara faz (transition) eklemek için Python yayınında ve ESP32 tarafında `Y` durumu kullanın.
- Dönüş hareketleri ve ek fazlar (örn. sol dönüş) için SUMO bağlantıları ve faz planını genişletin.
- UDP yerine TCP/HTTP veya MQTT ile güvenilirlik/telemetri ekleyin.

---

Bu README, mevcut repo yapısına ve eklenen dosyalara göre günceldir:
- Ağ kaynakları: `nodes.nod.xml`, `edges.edg.xml`, `connections.con.xml`
- Ağ çıktısı: `sumo_network.net.xml`
- Rotalar: `sumo_routes.rou.xml`
- Controller: `yeni_sistem/sumo_car_controller.py`
- UDP Yardımcı: `yeni_sistem/esp32_udp.py`
- Config: `yeni_sistem/main_config.py`
- ESP32: `esp32/esp32_sumo_tls_sync.ino`
