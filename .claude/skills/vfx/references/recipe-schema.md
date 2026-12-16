# Recipe schema (AIVFX)

Recipe = `Assets/AIVFX/Recipes/NN_<ID>.json`, `name` = `<ID>`. Builder dựng prefab ở `Assets/AIVFX/Generated/Prefabs`. Không sửa tay prefab.

## Quy ước

- Trục Y hướng lên. Camera demo đặt ở (0, 1.6, -7.5), nhìn vào (0, 1, 0). Hiệu ứng nổ hoặc impact đặt `"position": [0,1,0]`.
- Kích thước tính theo đơn vị Unity. Nhân vật cao khoảng 1.8.
- Cho mobile: tổng `maxParticles` của một effect nên dưới 150. Hạn chế các lớp additive to phủ kín màn hình (overdraw).
- Hai shape `cone` và `hemisphere` mặc định phun theo +Z. Muốn phun lên trên thì thêm `"rotation": [-90,0,0]`.
  Shape `circle` nằm trên mặt XY. Muốn nằm trên mặt đất thì thêm `"rotation": [90,0,0]`.
- Effect loop (aura, khiên, lửa trại): đặt `"prewarm": true` để frame đầu đã đủ dày và chỗ nối loop không lộ. Layer loop phát 1 hạt kiểu burst ở t=0 thì cho `lifetime` dài hơn `duration` khoảng 10% và fade 2 đầu, nếu không cứ hết chu kỳ là chớp tắt.
- Layer khai báo sau sẽ được vẽ đè lên layer trước (sortingOrder = thứ tự khai báo). Nên đặt khói alpha trước, lửa hay chớp additive sau.

## Texture có sẵn (package `Packages/com.aivfx/Textures`; texture cùng tên trong `Assets/AIVFX/Textures` của game sẽ được ưu tiên)

| Tên | Mô tả | Gợi ý blend |
|---|---|---|
| T_Glow | vùng sáng tròn mềm | additive |
| T_Dot | chấm nhỏ có lõi | additive (glitter, ember) |
| T_Star | sao 4 cánh lấp lánh | additive |
| T_Ring | vòng / sóng xung kích | additive, có thể dùng render `horizontal` |
| T_Streak | vệt dọc, dùng cho render `stretched` | additive (tia lửa) |
| T_Smoke | cụm khói có noise | alpha |
| T_Swirl | vệt cong xoáy | additive |
| T_Heart | trái tim | alpha hoặc additive |
| T_Confetti_2x2 | 4 hình giấy (flipbook 2x2, randomFrame) | alpha |
| T_Flame_4x4 | flipbook lửa loop, 16 frame | additive, tô màu bằng `color` |
| T_Explosion_8x8 | flipbook cầu lửa có màu sẵn, 64 frame | alpha, để `color` trắng |

Texture mới của game: bỏ PNG vào `Assets/AIVFX/Textures`. Import settings (clamp, alpha) được áp tự động.
Hình toán học → `Packages/com.aivfx/Tools/gen_textures.py`. Hình cần vẽ → `scripts/gen_image.py` (API, phải hỏi trước).

Toàn bộ texture trên được sinh bằng `Tools/gen_textures.py` (chỉ cần numpy + pillow, không dùng model sinh ảnh).
Muốn đổi hình (ví dụ cho lửa to hơn, nổ nhiều cụm hơn) thì sửa tham số trong script rồi chạy
`python3 Tools/gen_textures.py` từ thư mục gốc project. Unity sẽ import lại, các material đang dùng texture đó tự nhận bản mới.
Muốn thêm texture mới thì viết thêm một hàm trong script, đừng vẽ tay.

## Schema recipe

```jsonc
{
  "name": "CoinBurst",            // tên prefab
  "description": "…",             // hiện trong demo
  "loop": false,                  // effect lặp hay one-shot
  "prewarm": false,               // loop: bắt đầu như đã chạy sẵn 1 chu kỳ (không bị trống/mỏng lúc đầu); layer có thể ghi đè
  "duration": 1.5,                // thời lượng mặc định cho mỗi layer (giây)
  "layers": [
    {
      "name": "Stars",
      "position": [0, 1, 0],      // vị trí local của layer
      "texture": "T_Star",
      "blend": "additive",        // "additive" | "alpha"
      "intensity": 1.5,           // nhân độ sáng RGB (glow)
      "maxParticles": 30,
      "duration": 1.0, "loop": false, "prewarm": false,   // tuỳ chọn, ghi đè giá trị của effect
      "startDelay": 0,
      // số -> hằng số, [a,b] -> ngẫu nhiên trong khoảng a..b
      "lifetime": [0.6, 1.0], "speed": [3, 6], "size": [0.2, 0.4],
      "rotation": [0, 360],       // góc ban đầu (độ)
      "gravity": 1.2,
      "simulationSpace": "world", // "world" | "local" (orbital nên dùng local)
      // màu: "#hex" | ["#a","#b"] (ngẫu nhiên giữa 2 màu) | ["#a","#b","#c",...] (bốc ngẫu nhiên 1 trong các màu)
      "color": ["#FFCB2E", "#FFF3B0"],
      "rate": 0,                  // số hạt mỗi giây
      "bursts": [{ "time": 0, "count": 20, "cycles": 1, "interval": 0.1 }],
      "shape": { "type": "sphere|hemisphere|cone|circle|box|edge|donut|none",
                 "radius": 0.2, "radiusThickness": 1, "angle": 25, "arc": 360,
                 "rotation": [-90,0,0], "box": [1,1,1], "randomDirection": 0 },
      "velocity": { "x": 0, "y": [1,2], "z": 0, "orbitalY": 0, "radial": 0, "space": "local|world" },
      "drag": 1.5,                // lực cản (Limit Velocity > Drag)
      "colorOverLifetime": [{ "t": 0, "color": "#FFFFFF", "alpha": 1 }, { "t": 1, "alpha": 0 }],
      "sizeOverLifetime": [{ "t": 0, "v": 1 }, { "t": 1, "v": 0 }],  // hệ số nhân với size
      "rotationOverLifetime": [-180, 180],   // độ mỗi giây
      "noise": { "strength": 0.5, "frequency": 1, "scrollSpeed": 0.3 },
      "flipbook": { "tilesX": 4, "tilesY": 4, "mode": "overLifetime|randomFrame", "cycles": 1 },
      "render": { "mode": "billboard|stretched|horizontal|vertical", "lengthScale": 1, "velocityScale": 0.1, "order": 0 }
    }
  ]
}
```

