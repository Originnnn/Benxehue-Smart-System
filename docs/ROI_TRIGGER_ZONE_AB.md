# ROI TRIGGER ZONE A/B - mo barie som hon (2026-12-13)

> Muc tieu: tang dien tich `trigger_zone` (giu nguyen 100% `detection_roi`) de chot mo barie
> som hon cho ca `CAM_IN_01` va `CAM_OUT_01`, **khong** giam do chinh xac nhan dien.
> So lieu trong tai lieu nay lay tu benchmark A/B chay that tren 3 clip (2 arm x 3 clip),
> raw JSON + anh overlay nam trong `runs/eval_audit/roi_ab/`.

## 1. Thay doi toa do `ai_service/roi_config.json`

Chi **mot diem** cua `trigger_zone` thay doi tren moi camera: diem trai tren (nam tren canh trai
cua `detection_roi`) duoc nang len; diem noi ben phai va toan bo cac diem con lai giu nguyen.
`detection_roi` **khong doi mot byte nao** (khong them/bot/khong dich diem).

| Camera | detection_roi | trigger_zone truoc | trigger_zone sau |
| --- | --- | --- | --- |
| CAM_IN_01 | **giu nguyen** (7 diem) | [0.23, 0.58] + 6 diem cu | [0.1982, 0.4258] + 6 diem cu |
| CAM_OUT_01 | **giu nguyen** (7 diem) | [0.19, 0.58] + 6 diem cu | [0.1893, 0.4603] + 6 diem cu |

Thiet ke khoang dem Pre-Read: diem trai moi giu khoang dem doc con lai = **30% chieu cao
`detection_roi`** (nam trong bien an toan 25%-35%), nen vung doc som van du de tracker tich phieu
truoc khi xe cham `trigger_zone`.

### Dien tich va khoang dem Pre-Read

| Camera | Dien tich ROI | trigger_zone truoc | trigger_zone sau | Tang dien tich | Pre-Read truoc -> sau | Giam Pre-Read |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| CAM_IN_01 | 0.5029 | 0.3457 | 0.3897 | **+12.73%** | 0.1572 -> 0.1133 | **-27.98%** |
| CAM_OUT_01 | 0.4946 | 0.3638 | 0.3945 | **+8.45%** | 0.1308 -> 0.1001 | **-23.48%** |

Khoang dem Pre-Read theo phuong doc tai tung hoanh do (%, so voi chieu cao ROI; px quy doi @1080p):

**CAM_IN_01**

| x (chuan hoa) | Pre-Read truoc | Pre-Read sau | Trigger nang len (px @1080p) |
| ---: | ---: | ---: | ---: |
| 0.30 | 46.4% | 30.5% | 145 |
| 0.40 | 43.7% | 31.3% | 114 |
| 0.50 | 36.5% | 27.5% | 82 |
| 0.60 | 22.3% | 16.7% | 51 |
| 0.70 | 8.1% | 6.0% | 19 |
| 0.74 | 2.4% | 1.7% | 6 |

**CAM_OUT_01**

| x (chuan hoa) | Pre-Read truoc | Pre-Read sau | Trigger nang len (px @1080p) |
| ---: | ---: | ---: | ---: |
| 0.22 | 44.2% | 30.2% | 122 |
| 0.30 | 42.6% | 30.8% | 102 |
| 0.40 | 40.5% | 31.5% | 78 |
| 0.50 | 31.2% | 25.1% | 54 |
| 0.60 | 17.2% | 13.8% | 29 |
| 0.70 | 3.2% | 2.6% | 5 |
| 0.74 | 0.3% | 0.3% | 0 |

## 2. Phuong phap benchmark A/B

- Chay **cung mot pipeline production** (`AlprPipeline`), cung weights `best_hue_gate.onnx`
  (SHA-256 `9a0b63db...e598f5`), cung stride=4, cung thu tu frame, chi khac `roi_config.json`:
  - `baseline`: cau hinh trigger_zone cu (copy nguyen trang),
  - `candidate`: cau hinh trigger_zone moi o muc 1.
- Script (da commit): `scripts/ai_experiments/roi_ab/roi_ab_design.py` (thiet ke + tinh buffer),
  `roi_ab_run.py` (chay 6 arm x clip), `roi_ab_compare.py` (bang delta-t),
  `roi_ab_overlays.py` (anh TRUOC/SAU); output ghi vao `runs/eval_audit/roi_ab/`.
- Moc thoi gian mo barie = `video_ts_sec` cua event ma pipeline phat (frame chot bien / UNVERIFIED).
- **Tai lap baseline**: 3 lan chay baseline cho ra dung tung event va dung `video_ts_sec` nhu
  `runs/eval_audit/unverified_review/{cam_in,cam_out,night_v2}.json` cua phien audit truoc
  (vi du CAM_IN: 7.2 / 35.6 / 50.0 / 80.4 / 85.8 s) -> phep do on dinh, so sanh cong bang.

## 3. Ket qua delta-t theo tung xe (am = mo som hon baseline)

### CAM_IN_01_Highlight_98s.mp4

| Bien so | t baseline (s) | t candidate (s) | delta-t (s) | votes truoc -> sau |
| --- | ---: | ---: | ---: | ---: |
| 75C06314 | 7.2 | 6.0 | **-1.2** | 4 -> 3 |
| 75A26747 | 50.0 | 49.4 | **-0.6** | 3 -> 2 |
| 75A38201 | 85.8 | 84.4 | **-1.4** | 4 -> 4 |

UNVERIFIED (khong tang):
- truoc t=35.6s (ung vien `75C10289`, votes=1) -> sau t=35.4s (ung vien `75C10289`, votes=1)
- truoc t=80.4s (ung vien `-`, votes=0) -> sau t=80.4s (ung vien `-`, votes=0)

### CAM_OUT_01_Highlight_146s.mp4

| Bien so | t baseline (s) | t candidate (s) | delta-t (s) | votes truoc -> sau |
| --- | ---: | ---: | ---: | ---: |
| 43H29790 | 26.2 | 25.8 | **-0.4** | 6 -> 5 |
| 51H15268 | 43.8 | 43.0 | **-0.8** | 4 -> 4 |
| 75H05705 | 67.0 | 66.4 | **-0.6** | 5 -> 4 |
| 75H00832 | 86.6 | 86.2 | **-0.4** | 4 -> 3 |
| 75A36245 | 103.2 | 102.8 | **-0.4** | 6 -> 5 |
| 51B31685 | 119.4 | 119.2 | **-0.2** | 3 -> 3 |
| 75B02051 | 125.0 | 124.8 | **-0.2** | 4 -> 4 |
| 75H05510 | 142.4 | 141.6 | **-0.8** | 8 -> 7 |

UNVERIFIED (khong tang):
- truoc t=7.8s (ung vien `-`, votes=0) -> sau t=7.2s (ung vien `-`, votes=0)

### night_gate_highlight_v2.mp4

| Bien so | t baseline (s) | t candidate (s) | delta-t (s) | votes truoc -> sau |
| --- | ---: | ---: | ---: | ---: |
| 75C06747 | 18.4 | 17.4 | **-1.0** | 3 -> 2 |

UNVERIFIED (khong tang):
- truoc t=34.0s (ung vien `79H16385`, votes=9) -> sau t=33.4s (ung vien `79H16385`, votes=9)

## 4. Tong hop kiem chung Definition of Done

| Tieu chi | Baseline | Candidate | Ket luan |
| --- | ---: | ---: | --- |
| Xe chot bien (unique_plates) | 12 | 12 | khong giam (PASS) |
| Tong event | 16 | 16 | khong tang bat thuong (PASS) |
| UNVERIFIED events | 4 | 4 | khong tang (PASS) |
| So xe mo barie som hon | - | 12/12 | som hon 100% (PASS) |
| So xe mo barie muon hon | - | 0 | khong co (PASS) |

- Khong co `unique_plates` nao bi mat; khong co bien moi la xuat hien.
- Khong co event moi nao khong tuong ung xe o baseline -> **khong tang false trigger**.
- UNVERIFIED giu nguyen 4 event, dung 4 track/4 ung vien nhu audit (chi dich thoi diem som hon).
- Thoi gian mo som trung binh: **-0.67 s/xe**.
- Unit test `ai_service/test_alpr.py::test_roi_zone_loading_and_polygon_membership` da cap nhat
  ky vong bien moi: diem neo (0.25, 0.50) cua CAM_OUT_01 gio thuoc `trigger_zone` (truoc la Pre-Read),
  con (0.25, 0.40) van la Pre-Read -> khoa hanh vi mo rong trong test suite.

## 5. Anh overlay TRUOC/SAU

- `runs/eval_audit/roi_ab/preview_<clip>_polygons.jpg` (sinh boi `roi_ab_design.py`): polygon `detection_roi` (xanh duong),
  `trigger_zone` cu (do) va moi (xanh la) tren frame that.
- `runs/eval_audit/roi_ab/ab_<clip>_<bien>.jpg`: cap frame luc chot bien - trai = baseline,
  phai = candidate, kem bbox bien, polygon va delta-t.
- `runs/eval_audit/roi_ab/ab_unverified_<clip>_t<ts>.jpg`: cap frame UNVERIFIED tuong ung.

## 6. Rollback

Khoi phuc 2 dong trong `ai_service/roi_config.json`:

    CAM_IN_01  trigger_zone[0]:  [0.1982, 0.4258]  ->  [0.23, 0.58]
    CAM_OUT_01 trigger_zone[0]: [0.1893, 0.4603]  ->  [0.19, 0.58]
