# Hướng dẫn Sử dụng — Optimizely Task Automation

Tài liệu mô tả cách tạo task, chạy workflow prepare → sinh code → apply lên Optimizely.

> **Điều kiện tiên quyết:** Đã hoàn tất setup theo [HUONG-DAN-SETUP.md](./HUONG-DAN-SETUP.md).

---

## 1. Tổng quan workflow

Chi tiết định dạng file task: [TASK-WORKFLOW.md](./TASK-WORKFLOW.md).

Có **hai luồng** đầu vào; phần chung sau khi có `tasks/*.md`:

```mermaid
flowchart TD
    A[Tạo task .md] --> B{experiment_id trống?}
    B -->|Có| C[run_task.py setup]
    B -->|Không| D[run_task.py prepare]
    C --> D
    D --> E[Đọc dom.html + element-map.md]
    E --> F[Sinh variation.js / variation.css]
    F --> G[run_task.py apply]
    G --> H[Variation cập nhật trên Optimizely]
```

| Bước | Mô tả |
|---|---|
| **Setup** | Tạo/cấu hình experiment, activation, audience, metric, variation (theo section Workflow trong `.md`) |
| **Prepare** | Lấy code hiện tại từ API, fetch DOM trang đích, tạo element-map |
| **Sinh code** | Viết / chỉnh `variation.js` và `variation.css` theo yêu cầu task |
| **Apply** | Đẩy JS/CSS lên variation qua Optimizely API; publish nếu `publish: true` |

---

## 2. Cách dùng với Cursor (khuyến nghị)

### Luồng A — Từ file Excel

1. Đặt file `.xlsx` vào thư mục `tasks/`
2. **Kéo hoặc @ file `.xlsx`** vào chat Cursor
3. Agent tự chạy `excel_to_task.py` → tạo `tasks/<tên>.md`
4. **Dừng lại — duyệt file `.md`:**
   - Kiểm tra yêu cầu, `experiment_id`, `variation_id`, `target_url`, `device`
   - Sửa `.md` nếu cần
5. **Kéo hoặc @ file `.md`** vào chat (phiên mới hoặc tiếp tục)
6. Agent tự: `prepare` → đọc context → sinh code → `apply`

### Luồng B — Từ file Markdown tự viết

1. Tạo hoặc copy mẫu từ `tasks/example-task.md`
2. Điền frontmatter (`experiment_id`, `variation_id`, …)
3. **Kéo hoặc @ file `.md`** vào chat
4. Agent tự chạy toàn bộ workflow

> Với Cursor, **không cần** tự gõ lệnh terminal — Agent sẽ chạy giúp.

---

## 3. Cách dùng qua Terminal (thủ công)

### 3.1 Convert Excel → Markdown

```bash
source .venv/bin/activate
python3 excel_to_task.py tasks/disney-accordion.xlsx
```

Output: `tasks/disney-accordion.md` (cùng tên với Excel).

**Sheet Excel được đọc:**

| Sheet | Nội dung |
|---|---|
| `1.要求仕様書画面イメージ` | Yêu cầu chính |
| `2.3.6.要求仕様書` | URL, device, page ID, audience |
| `施策` | Meta (`experiment_id`, `variation_id`, URL, ghi chú) |

Duyệt file `.md` trước khi chạy bước tiếp.

### 3.2 Prepare — lấy DOM và context

```bash
python3 run_task.py tasks/example-task.md prepare
```

Tạo thư mục:

```
tasks/                          # File import (.md, .xlsx) — nguồn task gốc
artifacts/<experiment_id>/<variation_id>/
├── dom.html          # HTML trang đích
├── element-map.md    # Gợi ý selector
├── variation.js      # Code JS hiện tại (hoặc placeholder)
├── variation.css     # Code CSS hiện tại (hoặc placeholder)
└── target-url.txt    # URL fetch DOM (nếu có)
```

> `artifacts/` **không** chứa file `.md` task hay `.xlsx` — chỉ output kỹ thuật từ `prepare`.

### 3.3 Sinh / chỉnh code variation

Mở và chỉnh sửa:

- `artifacts/.../variation.js`
- `artifacts/.../variation.css`

**Trước khi code**, đọc:

1. File task trong `tasks/` — yêu cầu chi tiết
2. `element-map.md` — selector đề xuất + lý do
3. `dom.html` — xác nhận cấu trúc HTML thực tế

Chọn **đúng một element** mục tiêu. Comment đầu file nên ghi rõ target selector.

**Scope class (bắt buộc):** `otp-{experiment_id}`

| | Quy tắc |
|---|---|
| JS | Thêm `otp-{experiment_id}` lên block cha đang chỉnh |
| CSS | Mọi selector bắt đầu từ `.otp-{experiment_id}` |
| Mục đích | Tránh ảnh hưởng nội dung gốc hoặc vùng khác trên trang |

Ví dụ experiment `6638823294107648` → class `otp-6638823294107648`.

### 3.4 Apply — đẩy lên Optimizely

```bash
python3 run_task.py tasks/example-task.md apply
```

Kiểm tra trước khi apply thật (không ghi API):

```bash
python3 run_task.py tasks/example-task.md apply --dry-run
```

In payload JSON mà không gọi PATCH.

---

## 4. Định dạng file task Markdown

Xem đầy đủ: [TASK-WORKFLOW.md](./TASK-WORKFLOW.md).

### 4.1 Frontmatter

```yaml
---
optimizely_project_id: 26750200786
experiment_id:
variation_id:
publish: false
---
```

| Trường | Bắt buộc | Mô tả |
|---|---|---|
| `optimizely_project_id` | Có* | Project Optimizely (*hoặc trong `.env`) |
| `experiment_id` | Không | Để trống → `setup` tạo experiment mới |
| `variation_id` | Không | Để trống → `setup` tạo/chọn variation |
| `publish` | Không | `true` = apply + publish experiment; mặc định `false` |
| `target_url` | Không | URL fetch DOM (nếu khác preview URL của variation) |
| `device` | Không | `SP` / `MOBILE` = viewport mobile; mặc định desktop |

File cần có section **Workflow** (activation, audience, metric, variation) trước phần mô tả task code.

### 4.2 Nội dung task (ví dụ đơn giản)

Xem `tasks/example-task.md`:

```markdown
# Task: Update Contact CTA

Target:
- `.contact .btn span`

Changes:
- Background: rgb(0, 255, 17)
- Text: Keep existing

Constraints:
- Only modify the Contact CTA.
- Prefer CSS patch.

Success:
- CTA displays correctly on desktop and mobile.
```

### 4.3 Task từ Excel (chi tiết hơn)

Xem `tasks/disney-accordion.md` — có đầy đủ section: tóm tắt, trang đích, vị trí DOM, element, hành vi, ràng buộc.

---

## 5. Tra cứu ID Optimizely

```bash
# Danh sách project
python3 list_projects.py

# Experiments trong project
python3 list_projects.py --project-id <PROJECT_ID>

# Chi tiết experiment + tất cả variations
python3 list_projects.py --experiment-id <EXPERIMENT_ID>
```

Copy `experiment_id` và `variation_id` vào frontmatter task.

---

## 6. Các lệnh tham chiếu nhanh

| Lệnh | Mục đích |
|---|---|
| `python3 excel_to_task.py <file.xlsx>` | Excel → Markdown |
| `python3 run_task.py <file.md> setup` | Cấu hình experiment trên Optimizely |
| `python3 run_task.py <file.md> setup --dry-run` | Xem kế hoạch setup, không ghi API |
| `python3 run_task.py <file.md> prepare` | Fetch DOM + tạo artifacts |
| `python3 run_task.py <file.md> apply` | Đẩy variation.js/css lên API |
| `python3 run_task.py <file.md> apply --dry-run` | Xem payload, không ghi API |
| `python3 list_projects.py` | List projects |
| `python3 prepare_context.py <file.md>` | Wrapper cũ của `prepare` |
| `python3 apply_variation.py <file.md>` | Wrapper cũ của `apply` |

> `run_task.py` **chỉ nhận file `.md`**. Không chạy trực tiếp với `.xlsx`.

---

## 7. Quy tắc khi sinh variation code

1. **Đọc context trước** — không đoán selector khi chưa xem `element-map.md` và `dom.html`
2. **Ưu tiên CSS** khi task cho phép (patch style đơn giản)
3. **Phạm vi hẹp** — chỉ sửa element được chỉ định, không ảnh hưởng element khác
4. **Comment đầu file** — ghi target selector trong `variation.js` / `variation.css`
5. **Một lần chạy** — với JS inject DOM, dùng guard class/id để tránh chạy lặp
6. **Accessibility** — accordion/interaction cần `aria-*`, `role` khi phù hợp

---

## 8. `publish: true` vs `false`

| Giá trị | Hành vi |
|---|---|
| `false` (mặc định) | PATCH experiment — cập nhật variation, **không** publish |
| `true` | PATCH + `action=publish` — publish experiment sau khi cập nhật |

Khuyến nghị: giữ `publish: false` khi dev/test; chỉ bật `true` khi đã verify trên preview.

---

## 9. Kiểm tra sau apply

1. Mở **preview link** của variation trên Optimizely UI
2. Xác nhận thay đổi trên desktop và mobile (nếu task có `device: SP`)
3. Kiểm tra Console — không có lỗi JS
4. So sánh với tiêu chí **Success** trong task

---

## 10. Xử lý sự cố

| Triệu chứng | Nguyên nhân / Cách xử lý |
|---|---|
| `variation.js và variation.css đều trống` | Chưa sinh code hoặc chỉ có comment — thêm code thực |
| Element-map trỏ sai selector | Sửa file `.md` trong `tasks/`, chạy lại `prepare`; hoặc chỉnh code theo DOM thực tế |
| DOM fetch timeout | Thêm `target_url` ổn định hơn; kiểm tra mạng |
| Thay đổi không hiện trên preview | Cache browser; kiểm tra đúng variation_id |
| Apply OK nhưng mất code cũ | Tool **thay thế** toàn bộ `custom_code` / `custom_css` — backup trước nếu cần |

---

## 11. Ví dụ end-to-end

### Ví dụ 1 — Task CSS đơn giản

```bash
# 1. Dùng sẵn tasks/example-task.md
python3 run_task.py tasks/example-task.md prepare

# 2. Sửa artifacts/.../variation.css (đổi background CTA)
# 3. Apply
python3 run_task.py tasks/example-task.md apply
```

### Ví dụ 2 — Task từ Excel (accordion)

```bash
# 1. Convert
python3 excel_to_task.py tasks/disney-accordion.xlsx

# 2. Duyệt tasks/disney-accordion.md

# 3. Prepare
python3 run_task.py tasks/disney-accordion.md prepare

# 4. Sinh variation.js (accordion logic) + variation.css
# 5. Apply
python3 run_task.py tasks/disney-accordion.md apply
```

### Ví dụ 3 — Chỉ dùng Cursor

1. Kéo `tasks/disney-accordion.xlsx` → duyệt `.md` được tạo
2. Kéo `tasks/disney-accordion.md` → Agent xử lý hết

---

## 12. File mẫu trong project

| File | Mô tả |
|---|---|
| `tasks/example-task.md` | Task đơn giản — đổi màu CTA |
| `tasks/disney-accordion.md` | Task phức tạp — accordion từ Excel |
| `tasks/example-task.xlsx` | Mẫu Excel (nếu có) |
| `.env.example` | Mẫu cấu hình môi trường |

---

## 13. Tài liệu liên quan

- [HUONG-DAN-SETUP.md](./HUONG-DAN-SETUP.md) — Cài đặt môi trường
- [Optimizely REST API](https://docs.developers.optimizely.com/web-experimentation/docs/rest-api-getting-started)
- Rule Cursor: `.cursor/rules/optimizely-task.mdc`, `optimizely-excel.mdc`
