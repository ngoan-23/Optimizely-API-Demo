# Hướng dẫn Sử dụng — Optimizely Task Automation

Tài liệu mô tả cách tạo task, chạy workflow **setup** (nếu cần) → **prepare** → sinh code → **apply** lên Optimizely.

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
    C --> C1[Ghi ID vào artifacts/_meta/]
    C1 --> D
    D --> E[Đọc dom.html + element-map.md]
    E --> F[Sinh variation.js / variation.css]
    F --> G[run_task.py apply]
    G --> H[Variation cập nhật trên Optimizely]
```

| Bước | Mô tả |
|---|---|
| **Setup** | Tạo/cấu hình experiment, activation (page), audience, metric, variation — theo section **Workflow** trong `.md` |
| **Prepare** | Lấy code hiện tại từ API, fetch DOM trang đích, tạo element-map |
| **Sinh code** | Viết / chỉnh `variation.js` và `variation.css` theo yêu cầu task |
| **Apply** | Đẩy JS/CSS lên variation qua Optimizely API; publish nếu `publish: true` |

> **Lưu ý:** Sau `setup`, `experiment_id` và `variation_id` được ghi vào `artifacts/_meta/<tên-task>.json`. File `tasks/*.md` **không bị sửa** — `prepare` / `apply` tự đọc ID từ `_meta` khi frontmatter để trống.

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

1. Tạo hoặc copy mẫu từ `tasks/balocco-recruit-task.md` hoặc `tasks/workflow-test-new.md`
2. Điền frontmatter và section **Workflow** (xem mục 4)
3. Để trống `experiment_id` / `variation_id` nếu muốn tạo experiment mới
4. **Kéo hoặc @ file `.md`** vào chat
5. Agent tự: `setup` (nếu cần) → `prepare` → sinh code → `apply`

> Với Cursor, **không cần** tự gõ lệnh terminal — Agent sẽ chạy giúp.

---

## 3. Cách dùng qua Terminal (thủ công)

### 3.0 Setup — tạo experiment mới (khi chưa có ID)

Chạy khi `experiment_id` hoặc `variation_id` trong frontmatter **để trống** và file có section **Workflow**:

```bash
python3 run_task.py tasks/balocco-recruit-task-1.md setup
```

Xem kế hoạch trước khi gọi API:

```bash
python3 run_task.py tasks/balocco-recruit-task-1.md setup --dry-run
```

Kết quả thành công:

```
SETUP_OK
experiment_id=5243165242818560
variation_id=5592536471830528
meta=artifacts/_meta/balocco-recruit-task-1.json
```

Script sẽ (tùy cấu hình Workflow):

| Section Workflow | Hành động API |
|---|---|
| 1. Create Experiment | POST `/experiments` — tạo experiment mới (Original + Variation #1) |
| 2. Configure Activation | Dùng page có sẵn (`Mode: existing`) hoặc tạo page mới (`Mode: new`) |
| 3. Configure Audiences | Dùng audience có sẵn hoặc tạo Custom Javascript audience |
| 4. Create Metrics | Gắn metric Overall Revenue |
| 5. Create or Update Variations | Chọn/tạo variation theo tên trong Workflow |

### 3.1 Convert Excel → Markdown

```bash
source .venv/bin/activate
python3 excel_to_task.py tasks/my-spec.xlsx
```

Output: `tasks/my-spec.md` (cùng tên với Excel).

**Sheet Excel được đọc:**

| Sheet | Nội dung |
|---|---|
| `1.要求仕様書画面イメージ` | Yêu cầu chính |
| `2.3.6.要求仕様書` | URL, device, page ID, audience |
| `施策` | Meta (`experiment_id`, `variation_id`, URL, ghi chú) |

Duyệt file `.md` trước khi chạy bước tiếp.

### 3.2 Prepare — lấy DOM và context

```bash
python3 run_task.py tasks/balocco-recruit-task-1.md prepare
```

Tạo thư mục:

```
tasks/                          # File import (.md, .xlsx) — nguồn task gốc
artifacts/
├── _meta/
│   └── balocco-recruit-task-1.json   # ID sau setup (experiment_id, variation_id, …)
└── <experiment_id>/<variation_id>/
    ├── dom.html          # HTML trang đích
    ├── element-map.md    # Gợi ý selector
    ├── variation.js      # Code JS hiện tại (hoặc placeholder)
    ├── variation.css     # Code CSS hiện tại (hoặc placeholder)
    └── target-url.txt    # URL fetch DOM (nếu có)
```

> `artifacts/` **không** chứa file `.md` task hay `.xlsx` — chỉ output kỹ thuật từ `prepare` / `setup`.
> `artifacts/_meta/` — ID experiment/variation sau `setup` (file `tasks/` **không bị sửa**).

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
python3 run_task.py tasks/balocco-recruit-task-1.md apply
```

Kiểm tra trước khi apply thật (không ghi API):

```bash
python3 run_task.py tasks/balocco-recruit-task-1.md apply --dry-run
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
target_url: https://www.balocco.info/recruit/
device: SP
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

### 4.2 Section Workflow (tạo experiment mới)

Xem `tasks/balocco-recruit-task.md` — mẫu đầy đủ với activation/audience **mới**:

```markdown
# Workflow

## 1. Create Experiment

Name: Test API (Create Experiment - 1)

## 2. Configure Activation

Mode: new
Name: 採用ページ
Target URL: https://www.balocco.info/recruit/

## 3. Configure Audiences

Mode: new
Name: SP（1080px未満）
Type: Custom Javascript
Condition:
screen.width < 1080

## 4. Create Metrics

Type: Overall Revenue

## 5. Create or Update Variations

Variation name: Variation #1

---

# Task: Balocco Recruit Page
...
```

Dùng `Mode: existing` + `Name: ...` khi page/audience đã có sẵn trên Optimizely (xem `tasks/balocco-recruit-task-1.md`).

### 4.3 Nội dung task (phần code)

Phần sau dấu `---` hoặc heading `# Task:` mô tả thay đổi JS/CSS. Ví dụ accordion trong `tasks/balocco-recruit-task-1.md`:

```markdown
## Variation #1

### Target

The 5th `section.content__wrapper` on the page.

### Requirements

- For each `<h3 class="content__subhead">`, convert it into an accordion header.
- All accordions collapsed by default.
```

### 4.4 Task từ Excel (chi tiết hơn)

`excel_to_task.py` tự sinh section Workflow + nội dung task. Sau convert, duyệt file `.md` trước khi chạy `setup` / `prepare`.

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

Có hai cách dùng ID:

| Cách | Khi nào dùng |
|---|---|
| Để trống frontmatter + chạy `setup` | Tạo experiment mới — ID lưu vào `artifacts/_meta/` |
| Điền `experiment_id` / `variation_id` trong frontmatter | Experiment đã có — bỏ qua `setup`, chạy thẳng `prepare` → `apply` |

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

### Ví dụ 1 — Tạo experiment mới + accordion (Balocco)

```bash
# 1. File tasks/balocco-recruit-task-1.md — experiment_id để trống
python3 run_task.py tasks/balocco-recruit-task-1.md setup
# → experiment_id=5243165242818560, meta trong artifacts/_meta/

python3 run_task.py tasks/balocco-recruit-task-1.md prepare

# 2. Sinh variation.js (accordion) + variation.css với scope otp-5243165242818560
# 3. Apply
python3 run_task.py tasks/balocco-recruit-task-1.md apply
```

### Ví dụ 2 — Experiment đã có — chỉ cập nhật code

```bash
# tasks/balocco-recruit-otp-scope-update.md — đã có experiment_id trong frontmatter
python3 run_task.py tasks/balocco-recruit-otp-scope-update.md prepare
# Sửa variation.js / variation.css
python3 run_task.py tasks/balocco-recruit-otp-scope-update.md apply
```

### Ví dụ 3 — Task từ Excel

```bash
python3 excel_to_task.py tasks/my-spec.xlsx
# Duyệt tasks/my-spec.md
python3 run_task.py tasks/my-spec.md setup    # nếu chưa có ID
python3 run_task.py tasks/my-spec.md prepare
# Sinh code → apply
python3 run_task.py tasks/my-spec.md apply
```

### Ví dụ 4 — Chỉ dùng Cursor

1. Kéo `tasks/balocco-recruit-task-1.md` → Agent tự `setup` → `prepare` → sinh code → `apply`
2. Hoặc kéo `.xlsx` → duyệt `.md` → kéo lại `.md` để chạy workflow

---

## 12. File mẫu trong project

| File | Mô tả |
|---|---|
| `tasks/balocco-recruit-task.md` | Workflow đầy đủ — tạo activation/audience mới |
| `tasks/balocco-recruit-task-1.md` | Tạo experiment mới — dùng page/audience có sẵn |
| `tasks/balocco-recruit-otp-scope-update.md` | Cập nhật code trên experiment đã có |
| `tasks/workflow-test-new.md` | Mẫu Workflow tối giản (placeholder) |
| `docs/TASK-WORKFLOW.md` | Đặc tả định dạng task |
| `.env.example` | Mẫu cấu hình môi trường |

---

## 13. Tài liệu liên quan

- [HUONG-DAN-SETUP.md](./HUONG-DAN-SETUP.md) — Cài đặt môi trường
- [TASK-WORKFLOW.md](./TASK-WORKFLOW.md) — Đặc tả định dạng task + Workflow
- [BAO-CAO-OPTIMIZELY-AI.md](./BAO-CAO-OPTIMIZELY-AI.md) — Báo cáo kết quả PoC
- [Optimizely REST API](https://docs.developers.optimizely.com/web-experimentation/docs/rest-api-getting-started)
- Rule Cursor: `.cursor/rules/optimizely-task.mdc`, `optimizely-excel.mdc`
