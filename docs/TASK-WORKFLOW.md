# Task Workflow

Mỗi task được mô tả bằng một file Markdown (`.md`) trong thư mục `tasks/` (file import).

Output kỹ thuật từ `prepare` nằm trong `artifacts/` — **không** copy file `.md` hay `.xlsx` vào đó.

## Configuration

Phần đầu file chứa cấu hình YAML frontmatter:

```yaml
---
optimizely_project_id: 26750200786
experiment_id:
variation_id:
publish: false
---
```

### Quy tắc

| Trường | Mô tả |
|---|---|
| `optimizely_project_id` | Project Optimizely sẽ thao tác. Có thể lấy từ `.env` nếu bỏ trống. |
| `experiment_id` | Có giá trị → dùng experiment hiện có. Để trống → tạo mới khi chạy `setup`. |
| `variation_id` | Có giá trị → cập nhật variation hiện có. Để trống → tạo/chọn variation khi `setup`. |
| `publish` | Mặc định `false`. Chỉ publish khi `true` (ở bước `apply` hoặc `setup` nếu không cần sinh code). |

---

## Workflow trong file Markdown

Sau frontmatter, mô tả các bước cấu hình experiment:

```markdown
# Workflow

## 1. Create Experiment

Name: Tên experiment

## 2. Configure Activation

Mode: existing
Name: Tên Page/Activation có sẵn

# hoặc tạo mới:
# Mode: new
# Name: Tên Activation mới
# Target URL: https://example.com/page

## 3. Configure Audiences

Mode: existing
Name: Tên Audience có sẵn

# hoặc tạo mới:
# Mode: new
# Name: SP（1080px未満）
# Type: Custom Javascript
# Condition:
# screen.width < 1080

## 4. Create Metrics

Type: Overall Revenue

## 5. Create or Update Variations

Variation name: Variation #1

---

# Task: Mô tả thay đổi code

Target:
- `.selector`

Changes:
- ...
```

Phần sau dấu `---` (hoặc heading `# Task:`) là yêu cầu sinh `variation.js` / `variation.css`.

### Quy tắc scope class (JS / CSS)

- Class cha: `otp-{experiment_id}` (ví dụ `otp-6638823294107648`)
- **JS:** thêm class này lên block cha đang chỉnh
- **CSS:** mọi selector bắt đầu từ `.otp-{experiment_id}`
- Class phụ: `.otp-{experiment_id}__tên-modifier` (accordion, clamp, …)

Tránh style/selector global để không ảnh hưởng nội dung gốc hoặc vùng khác.

---

## Các bước thực thi

| Bước | Lệnh | Mô tả |
|---|---|---|
| 1–5 (cấu hình) | `python3 run_task.py <file.md> setup` | Tạo/cập nhật experiment, activation, audience, metric, variation |
| Prepare | `python3 run_task.py <file.md> prepare` | Lấy DOM + code hiện tại |
| Sinh code | (Agent / thủ công) | Viết `variation.js` / `variation.css` |
| Apply | `python3 run_task.py <file.md> apply` | Đẩy code lên Optimizely; publish nếu `publish: true` |

Sau `setup`, script ghi `experiment_id` và `variation_id` vào `artifacts/_meta/<tên-task>.json`.

**Quan trọng:** File trong `tasks/` là **read-only** khi chạy workflow — không tự sửa frontmatter. Bạn có thể điền ID thủ công trong `.md` nếu muốn, hoặc để trống và dùng `_meta` sau `setup`.

### Publish

- `publish: false` → chỉ lưu thay đổi, không publish.
- `publish: true` → publish experiment ở bước `apply` (hoặc `setup` nếu chỉ cấu hình, không cần code).

---

## Ví dụ nhanh

**Experiment mới (chưa có ID):**

```yaml
---
optimizely_project_id: 26750200786
experiment_id:
variation_id:
publish: false
---
```

1. Điền workflow sections (activation, audience, …)
2. `run_task.py tasks/my-task.md setup`
3. Agent: `prepare` → sinh code → `apply`

**Experiment đã có:**

Giữ `experiment_id` / `variation_id` trong frontmatter, có thể bỏ qua `setup` và chạy thẳng `prepare` → `apply`.
