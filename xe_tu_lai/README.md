# Xe Tự Lái Dò Vạch (Raspberry Pi 5 & Mô Phỏng Laptop)

Dự án nhận diện vạch đường màu vàng bằng OpenCV (ROI nửa dưới, HSV + erode/dilate, lọc contour), điều khiển lái servo bằng bộ PD có làm mượt và nhớ hướng khi mất vạch, đồng thời tự động giảm ga khi vào cua.

Toàn bộ phần thị giác (`vision.py`) và điều khiển (`control.py`) độc lập hoàn toàn với phần cứng GPIO, cho phép phát triển và kiểm thử đầy đủ trên laptop trước khi đưa lên Raspberry Pi 5.

## Cấu trúc thư mục

```text
xe_tu_lai/
├── config.py          # Toàn bộ tham số (HSV, PD, PWM, GPIO, an toàn), đọc biến môi trường
├── sources.py         # Nguồn hình: camera, video file (tự lặp), synthetic
├── vision.py          # make_mask, find_lines, lane_error, process(frame)
├── control.py         # Lớp LaneController (PD + làm mượt + giữ hướng khi mất vạch)
├── hardware.py        # Lớp Car (GPIO/lgpio, module duy nhất import lgpio)
├── main.py            # Vòng lặp chính và cơ chế dừng an toàn
├── tools/tune_hsv.py  # Công cụ chỉnh ngưỡng HSV bằng thanh trượt
├── tests/             # Bộ kiểm thử pytest với ảnh tổng hợp
├── requirements.txt
└── .gitignore
```

## 1. Cài đặt trên laptop

Yêu cầu Python 3.10+.

```bash
cd xe_tu_lai
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 2. Chạy kiểm thử tự động (pytest)

```bash
pytest -v tests
```

## 3. Chạy mô phỏng trên laptop

### Nguồn ảnh giả lập (`synthetic`)

Không cửa sổ đồ họa (chạy được qua SSH / CI):

```bash
SIM=1 SRC=synthetic HEADLESS=1 MAX_SECONDS=15 python main.py
```

Có cửa sổ debug (yêu cầu có màn hình / `DISPLAY`, bấm `q` để thoát):

```bash
SIM=1 SRC=synthetic HEADLESS=0 python main.py
```

### Nguồn video mẫu (tự lặp khi hết file)

```bash
SIM=1 SRC=duong.mp4 HEADLESS=1 MAX_SECONDS=30 python main.py
```

Khi kết thúc, chương trình in thống kê tỷ lệ khung hình nhận diện được `0 / 1 / 2` vạch.

### Nguồn webcam laptop

```bash
SIM=1 SRC=0 HEADLESS=0 python main.py
```

### Biến môi trường hỗ trợ

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `SIM` | `0` | `1` để chạy mô phỏng, không chạm GPIO |
| `SRC` | `synthetic` nếu `SIM=1`, ngược lại `0` | `synthetic`, chỉ số camera (`0`, `1`...), hoặc đường dẫn video |
| `HEADLESS` | Tự bật trên Linux nếu thiếu `DISPLAY` | `1` tắt `cv2.imshow`, `0` bật cửa sổ debug |
| `MAX_SECONDS` | `0` | Giới hạn thời gian chạy (giây), `0` là chạy vô hạn |

## 4. Chỉnh ngưỡng màu vàng HSV

Chạy trên máy có màn hình (đã có `DISPLAY`):

```bash
SIM=1 SRC=0 HEADLESS=0 python tools/tune_hsv.py
# hoặc với video:
SIM=1 SRC=duong.mp4 HEADLESS=0 python tools/tune_hsv.py
```

Kéo 6 thanh trượt `H_min/S_min/V_min/H_max/S_max/V_max` sao cho chỉ giữ lại vạch vàng sạch trong cửa sổ `Mask vang`. Bấm `q` để thoát, công cụ sẽ in `HSV_LOWER` và `HSV_UPPER` để dán vào `config.py`.

## 5. Đưa lên Raspberry Pi 5

### Phần cứng đích

- **Servo lái**: GPIO `18` (PWM 50 Hz, giữa `1500 us`, trái tối đa `1150 us`, phải tối đa `1850 us`)
- **ESC ga**: GPIO `13` (PWM 50 Hz, dừng `1500 us`, cua chậm `1530 us`, chạy chậm `1555 us`)
- **GPIO chip**: `gpiochip4` (`GPIO_CHIP = 4`)
- **Camera**: USB hoặc CSI ở độ phân giải `640x480`

### Cài đặt trên Pi

```bash
git clone <url-repo-cua-ban>
cd <ten-repo>/xe_tu_lai
sudo apt update
sudo apt install -y python3-opencv python3-lgpio python3-numpy python3-pytest
```

Kiểm tra nhanh unit test trên Pi:

```bash
pytest -v tests
```

### Chạy thử an toàn (BẮT BUỘC nâng bánh khỏi đất trước)

1. Kê xe sao cho **bánh truyền động không chạm đất**.
2. Kiểm tra dây nối GPIO 18 (servo), GPIO 13 (ESC), dây GND chung giữa Pi và ESC.
3. Chạy thử có giới hạn thời gian:

```bash
SIM=0 SRC=0 MAX_SECONDS=10 python3 main.py
```

4. Kiểm tra chiều quay:
   - Nếu đưa vạch vàng lệch phải mà bánh lái quay sang **trái**, đổi `STEER_SIGN = -1` trong `config.py`.
   - Nếu động cơ ga chạy **lùi** khi PWM > 1500, kiểm tra hiệu chuẩn (calibration) ESC.
5. Thử dừng khẩn bằng file `STOP` từ một terminal SSH khác:

```bash
touch STOP
```

Xác nhận xe dừng ga, lái về giữa và chương trình in `Ngat xung an toan`. Xóa file `STOP` trước lần chạy sau (`rm -f STOP`).

## 6. Lưu ý kỹ thuật

- **Logic 1 vạch (`SAFE_MARGIN = 140`)**: khi chỉ thấy 1 vạch tại `x`, mục tiêu đặt tại `x + SAFE_MARGIN` (nếu vạch ở bên trái) hoặc `x - SAFE_MARGIN` (nếu vạch ở bên phải). Nếu vạch nằm rất xa tâm (ví dụ `x < 320 - 140 = 180`), xe sẽ hơi kéo lại gần để giữ đúng khoảng cách `140 px` thay vì tránh thêm ra ngoài biên. Nên tinh chỉnh `SAFE_MARGIN` theo bề rộng làn thực tế và góc đặt camera.
- **Tốc độ xử lý**: tham số `LOOP_DELAY = 0.03` chỉ áp dụng khi `SIM=1` hoặc `SRC=synthetic`. Khi chạy thật trên Pi, vòng lặp bám theo tốc độ camera.

## 7. Danh sách kiểm tra an toàn trước khi hạ xe xuống đường

- [ ] Đã kiểm tra nâng bánh khỏi đất thành công.
- [ ] Servo về đúng tâm ở `1500 us`, không kẹt cơ khí ở `1150 us` và `1850 us`.
- [ ] ESC đứng yên hoàn toàn ở `1500 us` (không rít/giật bánh).
- [ ] Chiều quay lái đúng (`STEER_SIGN` phù hợp với cách gắn servo).
- [ ] Đã tinh chỉnh `HSV_LOWER` / `HSV_UPPER` dưới ánh sáng thực tế nơi chạy xe.
- [ ] Lệnh `touch STOP` dừng xe ngay lập tức (< 1 giây).
- [ ] Thử ngắt camera (hoặc che kín camera / rút nguồn hình > 10 khung) để xác nhận xe tự dừng.
- [ ] Luôn có người theo sát xe khi thử lần đầu ở tốc độ thấp (`ESC_CRUISE = 1555`).
