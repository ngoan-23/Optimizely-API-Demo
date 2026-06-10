# Hướng dẫn Setup — Optimizely Task Automation

Tài liệu này hướng dẫn cài đặt môi trường để chạy công cụ tự động hóa task Optimizely (fetch DOM, sinh variation code, đẩy lên API).

---

## 1. Yêu cầu hệ thống

| Thành phần | Phiên bản tối thiểu |
|---|---|
| Python | 3.10 trở lên (khuyến nghị 3.11+) |
| macOS / Linux / Windows | Có quyền cài package Python |
| Kết nối mạng | Truy cập `api.optimizely.com` và URL trang đích |
| Tài khoản Optimizely | Web Experimentation, có quyền API |

**Tùy chọn (khuyến nghị):**

- [Cursor IDE](https://cursor.com) — để kéo file `.md` / `.xlsx` vào chat và để Agent tự chạy workflow
- Token API Optimizely — Personal Access Token

---

## 2. Clone / mở project

```bash
cd "/Volumes/DATA/works/Test API Optimizely"
```

Hoặc mở thư mục project trong Cursor: **File → Open Folder**.

---

## 3. Tạo virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate   # macOS / Linux
# .venv\Scripts\activate    # Windows
```

Mỗi lần mở terminal mới, cần `source .venv/bin/activate` trước khi chạy lệnh.

---

## 4. Cài dependencies Python

```bash
pip install -r requirements.txt
```

Các package chính:

| Package | Mục đích |
|---|---|
| `requests` | Gọi Optimizely REST API v2 |
| `playwright` | Fetch DOM trang đích (headless Chromium) |
| `openpyxl` | Đọc file Excel task spec |

---

## 5. Cài trình duyệt Playwright

Sau khi cài `playwright`, cần tải Chromium:

```bash
playwright install chromium
```

Lệnh `prepare` dùng Playwright để lấy HTML trang preview / target URL. Nếu bỏ qua bước này, `prepare` sẽ báo lỗi thiếu browser.

---

## 6. Cấu hình biến môi trường

### 6.1 Tạo file `.env`

```bash
cp .env.example .env
```

### 6.2 Điền token API

1. Đăng nhập [app.optimizely.com](https://app.optimizely.com)
2. Vào **Profile → API Access → Generate New Token**
3. Copy token vào `.env`:

```env
OPTIMIZELY_API_TOKEN=your_personal_access_token_here
```

> **Lưu ý bảo mật:** File `.env` đã nằm trong `.gitignore`. Không commit token lên git.

### 6.3 Biến tùy chọn

```env
# Project mặc định khi list experiments
OPTIMIZELY_PROJECT_ID=26750200786

# Dùng khi Excel không có experiment_id / variation_id
OPTIMIZELY_EXPERIMENT_ID=6532118247899136
OPTIMIZELY_VARIATION_ID=6390459791048704
```

| Biến | Bắt buộc | Mô tả |
|---|---|---|
| `OPTIMIZELY_API_TOKEN` | **Có** | Personal Access Token |
| `OPTIMIZELY_PROJECT_ID` | Không | Project ID để `list_projects.py` |
| `OPTIMIZELY_EXPERIMENT_ID` | Không* | Fallback khi convert Excel |
| `OPTIMIZELY_VARIATION_ID` | Không* | Fallback khi convert Excel |

\* Bắt buộc nếu sheet Excel không khai báo `experiment_id` / `variation_id`.

---

## 7. Kiểm tra cài đặt

### 7.1 Kiểm tra API token

```bash
python3 list_projects.py
```

Kết quả mong đợi: JSON danh sách project. Nếu lỗi `401`, kiểm tra lại token.

### 7.2 Liệt kê experiments trong project

```bash
python3 list_projects.py --project-id 26750200786
```

### 7.3 Xem chi tiết experiment + variations

```bash
python3 list_projects.py --experiment-id 6532118247899136
```

Ghi lại `experiment_id` và `variation_id` cần dùng cho task.

### 7.4 Thử prepare (tùy chọn)

```bash
python3 run_task.py tasks/balocco-recruit-task-1.md prepare
```

Thành công sẽ in:

```
PREPARE_OK artifacts/<experiment_id>/<variation_id>
DOM: .../dom.html
MAP: .../element-map.md
```

---

## 8. Cấu trúc thư mục sau setup

```
Test API Optimizely/
├── .env                    # Token & ID (không commit)
├── .env.example            # Mẫu cấu hình
├── .venv/                  # Virtual environment
├── tasks/                  # File import (.md, .xlsx) — nguồn task gốc
├── artifacts/              # Output prepare/setup (gitignored)
│   ├── _meta/              # ID experiment/variation sau setup
│   └── <experiment_id>/
│       └── <variation_id>/
│           ├── dom.html
│           ├── element-map.md
│           ├── variation.js
│           └── variation.css
├── docs/                   # Tài liệu
├── optimizely_client.py    # API client dùng chung
├── run_task.py             # Entry point chính
├── excel_to_task.py        # Excel → Markdown
└── list_projects.py        # Tra cứu project/experiment
```

---

## 9. Cấu hình Cursor (khuyến nghị)

Project đã có rule trong `.cursor/rules/`:

| Rule | Kích hoạt khi |
|---|---|
| `optimizely-excel.mdc` | Kéo file `tasks/**/*.xlsx` vào chat |
| `optimizely-task.mdc` | Kéo file `tasks/**/*.md` vào chat |

Mở project trong Cursor để Agent tự nhận rule và chạy workflow mà không cần gõ lệnh terminal thủ công.

---

## 10. Xử lý lỗi setup thường gặp

### `Error: OPTIMIZELY_API_TOKEN required`

- Chưa tạo `.env` hoặc token trống
- Chưa `source .venv/bin/activate` (nếu chạy ngoài Cursor)

### `playwright._impl._errors.Error: Executable doesn't exist`

```bash
playwright install chromium
```

### `API error (401)`

- Token hết hạn hoặc sai — tạo token mới trên Optimizely

### `API error (403)`

- Token không đủ quyền sửa experiment — kiểm tra quyền tài khoản

### `Variation X not found in experiment Y`

- Sai `variation_id` trong frontmatter task — dùng `list_projects.py --experiment-id ...` để tra cứu

### `No preview URL for variation`

- Variation chưa có share link / preview URL trên Optimizely — cấu hình preview trong UI hoặc thêm `target_url` vào frontmatter task

---

## 11. Bước tiếp theo

Sau khi setup xong, xem **[HUONG-DAN-SU-DUNG.md](./HUONG-DAN-SU-DUNG.md)** để biết cách tạo task và chạy workflow.
