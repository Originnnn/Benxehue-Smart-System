# Hướng dẫn Khôi phục (Rollback) Weights ALPR về Bản v2

Tài liệu này dùng để khôi phục nhanh `best_hue_gate.pt` và `best_hue_gate.onnx` từ bản **v3 (`hue_gate_v3_nightboost/seed_42`)** về bản **Baseline v2 (`08/12/2026`)** nếu phát hiện bất thường khi vận hành thực địa.

## 1. Kiểm tra mã SHA-256 tham chiếu
Xem đầy đủ tại `ai_service/weights/backup/CHECKSUMS.txt`:
- **Baseline v2 (`.pt`)**: `21f6f974b441c4b36b630a660e6ef183f299df88810a1863a5fff2dc2978aa67`
- **Baseline v2 (`.onnx`)**: `7aa853fb05303ae30bc5139a959438f652a178fef1538ca725ec31923731aa2c`
- **Production v3 (`seed_42`, `.pt`)**: `ae2a7dfb608385d8bafbbf094266d2235988ff292cf450495a781ea4f2dea5c7`
- **Production v3 (`seed_42`, `.onnx`)**: `9a0b63dbb1978b52c6b7dbeebd46e2f53e985099c7b1306efb25ba6a4ae598f5`

## 2. Lệnh khôi phục nhanh (PowerShell — chạy tại thư mục gốc dự án)
```powershell
Copy-Item ai_service/weights/backup/best_hue_gate_v2_backup.pt ai_service/weights/best_hue_gate.pt -Force
Copy-Item ai_service/weights/backup/best_hue_gate_v2_backup.onnx ai_service/weights/best_hue_gate.onnx -Force
Copy-Item ai_service/weights/backup/hue_gate_training_metrics_v2_backup.json ai_service/weights/hue_gate_training_metrics.json -Force
```

## 3. Xác minh sau khi khôi phục
```powershell
Get-FileHash ai_service/weights/best_hue_gate.pt, ai_service/weights/best_hue_gate.onnx -Algorithm SHA256
powershell -ExecutionPolicy Bypass -File ./scripts/harness_check.ps1 -Service AI
```

Nếu đang chạy service Windows NSSM cho camera (`ALPR_CAM_IN_01`, `ALPR_CAM_OUT_01`), khởi động lại service để nạp lại file `.onnx` vừa khôi phục:
```powershell
nssm restart ALPR_CAM_IN_01
nssm restart ALPR_CAM_OUT_01
```
