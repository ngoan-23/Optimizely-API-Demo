---
optimizely_project_id: 26750200786
experiment_id: 6638823294107648
variation_id: 6058126328201216
publish: false
target_url: https://www.balocco.info/recruit/
device: SP
experiment_name: Test API (Create Experiment)
variation_id_v2: 6229723525677056
---

# Task: Cập nhật scope class `otp-{experiment_id}`

Experiment **Test API (Create Experiment)** đã có code variation nhưng cần refactor theo quy tắc scope class hiện tại.

## Thông tin Optimizely

| Key | Value |
|---|---|
| experiment_id | `6638823294107648` |
| experiment_name | Test API (Create Experiment) |
| scope_class | `otp-6638823294107648` |
| Variation #1 id | `6058126328201216` |
| Variation #2 id | `6229723525677056` |

> **Không chạy `setup`** — experiment và variations đã tồn tại. Chỉ `prepare` → sửa code → `apply`.

---

## Quy tắc scope class (bắt buộc)

| | Quy tắc |
|---|---|
| Class cha | `otp-6638823294107648` |
| JS | `var ROOT = "otp-6638823294107648"` — thêm `ROOT` lên **block cha** đang chỉnh |
| CSS | Mọi selector bắt đầu từ `.otp-6638823294107648` |
| Class phụ | `ROOT + "__tên-modifier"` — ví dụ `otp-6638823294107648__accordion-head` |
| Guard JS | `window["__" + ROOT + "_v1"]` / `_v2` theo từng variation |

### Class cũ cần thay thế (nếu còn)

| Cũ | Mới |
|---|---|
| `balocco-v1-section` | `otp-6638823294107648` (trên section cha) |
| `balocco-v2-section` | `otp-6638823294107648` (trên section cha) |
| `balocco-accordion-head` | `otp-6638823294107648__accordion-head` |
| `balocco-accordion-panel` | `otp-6638823294107648__accordion-panel` |
| `balocco-clamp-text` | `otp-6638823294107648__clamp-text` |
| `is-expanded` | `otp-6638823294107648__is-expanded` |

Không dùng selector global (`h3.content__subhead`, `p.mgnb2`, …) nếu không nằm dưới `.otp-6638823294107648`.

---

## Variation #1 (`6058126328201216`)

### Target

Section `content__wrapper` thứ **5** trên trang recruit.

### Hành vi (giữ nguyên)

- Accordion: mỗi `h3.content__subhead` + `ul.list-disc.mgnb2` liền kề.
- Mặc định đóng; click header toggle.
- Chỉ đổi presentation, không đổi nội dung.

### Output

- `artifacts/6638823294107648/6058126328201216/variation.js`
- `artifacts/6638823294107648/6058126328201216/variation.css`

---

## Variation #2 (`6229723525677056`)

### Target

Section `content__wrapper` thứ **4** (Culture — バロッコの開発文化).

### Hành vi (giữ nguyên)

- Mỗi `p.mgnb2`: hiển thị 2 dòng + `...`, click mở/đóng.
- Chỉ đổi presentation, không đổi nội dung.

### Output

- `artifacts/6638823294107648/6229723525677056/variation.js`
- `artifacts/6638823294107648/6229723525677056/variation.css`

---

## Bước thực hiện (Agent)

1. `python3 run_task.py tasks/balocco-recruit-otp-scope-update.md prepare`
2. Đọc `tasks/balocco-recruit-otp-scope-update.md`, `element-map.md` (section Scope class), `dom.html`
3. Sinh / cập nhật `variation.js` + `variation.css` cho **cả 2 variations** theo bảng class trên
4. `apply` Variation #1: `python3 run_task.py tasks/balocco-recruit-otp-scope-update.md apply`
5. `apply` Variation #2: dùng `apply_bundle` với `variation_id=6229723525677056` và bundle tương ứng

## Success

- Mọi block cha có class `otp-6638823294107648`
- CSS chỉ scope dưới `.otp-6638823294107648`
- Không còn class `balocco-*` trong code
- Hành vi accordion / clamp vẫn đúng trên preview Optimizely
