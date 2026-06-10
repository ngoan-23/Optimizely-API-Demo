# Báo cáo: Khả năng API Optimizely & Ứng dụng AI trong triển khai Experiment

| Thuộc tính | Giá trị |
|---|---|
| Loại | Báo cáo kết quả tìm hiểu (PoC / demo) |
| Phạm vi demo | Web Experimentation — Experiment / Variation (custom JS & CSS) |
| Bối cảnh | Optimizely nói chung (nền tảng), demo nói riêng (experiment) |
| Trạng thái | Demo hoạt động được end-to-end — chưa production rollout |
| Phạm vi triển khai | **Từ bước tạo experiment** → cấu hình → sinh code → apply lên Optimizely |
| Hướng triển khai | **Ưu tiên tự tạo file `.md`** — luồng Excel tạm dừng phát triển thêm |
| Repo demo | Test API Optimizely |

---

## Tóm tắt điều hành (Executive Summary)

> **Kết luận chính:** Project hiện **triển khai được toàn bộ vòng đời experiment từ đầu** — không cần experiment có sẵn trên Optimizely UI. Chỉ cần một file `.md` mô tả Workflow + yêu cầu code, hệ thống tự **tạo experiment** (activation, audience, metric, variation) qua API, rồi **fetch DOM → AI sinh JS/CSS → apply** lên variation. Đây là bước tiến lớn so với pilot ban đầu (chỉ cập nhật code trên experiment đã tồn tại).

**Hai câu hỏi gốc — trả lời ngắn:**

| Câu hỏi | Trả lời |
|---|---|
| API Optimizely làm được những gì? | **Đã xác minh đầy đủ:** tạo experiment / page / audience, gắn metric, tạo variation, đọc & cập nhật JS/CSS, publish; kết hợp Playwright fetch DOM |
| AI có cải thiện thời gian làm không? | **Có** với task `.md` tự tạo (kéo file vào Cursor → Agent chạy hết); **chưa đủ tin cậy** với luồng Excel (xem mục 4.7) |

**So sánh pilot ban đầu vs hiện tại:**

| Giai đoạn | Phạm vi | Trạng thái |
|---|---|---|
| Pilot ban đầu | Chỉ **cập nhật** variation JS/CSS trên experiment **đã có** | Đã xong |
| **Cập nhật mới nhất** | **Tạo mới** experiment từ file `.md` → setup → prepare → apply | **Đã xác minh** (demo Balocco) |

> **Quyết định hướng triển khai:** Luồng **Excel → task → code** gặp **nhiều hạn chế về AI** (hiểu spec đa sheet/đa ngôn ngữ, map DOM phức tạp, sinh JS tương tác) — output chưa đạt mức dùng được ổn định. Vì vậy project **tạm thời không phát triển thêm** phần Excel; **chủ yếu theo hướng user tự tạo file tài liệu `.md`** (Luồng B). Script `excel_to_task.py` vẫn giữ trong repo nhưng **không phải ưu tiên** cho giai đoạn tiếp theo.

**Ước lượng thời gian (định tính) — luồng `.md` tự tạo:**

| Loại task | Thủ công | Với demo + AI (`.md`) |
|---|---|---|
| Đơn giản (CSS patch) | ~1 giờ | ~15–20 phút |
| Phức tạp (accordion JS) | ~3–4 giờ | ~45–90 phút |
| Từ Excel (luồng A) | — | **Không ước lượng** — tạm dừng phát triển do hạn chế AI |

---

## 1. Mục tiêu task gốc

Task ban đầu đặt ra hai câu hỏi cần báo cáo:

1. **API Optimizely làm được những gì?**
2. **Có thể áp dụng AI để cải thiện thời gian làm việc không?**

Project hiện tại **không chỉ là ý tưởng** mà là **demo chạy được end-to-end từ bước tạo experiment**, qua **file Markdown tự tạo**. Luồng Excel đã thử nghiệm nhưng **tạm dừng phát triển** do hạn chế AI. Đây là **demo trước (pilot)** trong bức tranh Optimizely rộng hơn.

---

## 1.1 Cập nhật tiến độ — triển khai từ tạo experiment (mới nhất)

Bổ sung chính so với pilot ban đầu: project **không còn phụ thuộc** experiment có sẵn trên Optimizely. User có thể bắt đầu từ **experiment_id trống** trong file `.md`.

### Pipeline đầy đủ (đã chạy được)

```mermaid
flowchart LR
    MD[File tasks/*.md] --> SETUP[setup]
    SETUP --> E1[Tạo experiment]
    SETUP --> E2[Tạo / chọn page]
    SETUP --> E3[Tạo / chọn audience]
    SETUP --> E4[Gắn metric]
    SETUP --> E5[Tạo variation]
    SETUP --> META[artifacts/_meta/*.json]
    META --> PREP[prepare]
    PREP --> DOM[dom.html + element-map]
    DOM --> AI[AI sinh variation.js/css]
    AI --> APPLY[apply]
    APPLY --> OPT[Optimizely variation]
```

### Những gì đã làm được (xác minh trên Optimizely thật)

| # | Hạng mục | Chi tiết | Bằng chứng trong repo |
|---|---|---|---|
| 1 | **Lệnh `setup`** | `run_task.py <task.md> setup` — parse section Workflow, gọi API tạo/cấu hình experiment | `run_task.py`, `task_workflow.py` |
| 2 | **Tạo experiment** | POST `/experiments` — Original + Variation, traffic 50/50 | `balocco-recruit-task-1` → `5243165242818560` |
| 3 | **Tạo / chọn activation (page)** | `Mode: new` (POST `/pages`) hoặc `Mode: existing` (tìm theo tên) | `balocco-recruit-task` → page `5464993123008512` |
| 4 | **Tạo / chọn audience** | `Mode: new` (POST `/audiences`, Custom Javascript) hoặc `Mode: existing` | audience `6026325383708672` (SP 1080px未満) |
| 5 | **Gắn metric** | Overall Revenue tự động merge vào experiment | section `## 4. Create Metrics` |
| 6 | **Lưu ID không sửa task** | Ghi `experiment_id`, `variation_id`, `page_id`, `audience_id` vào `artifacts/_meta/` | `artifacts/_meta/balocco-recruit-task-1.json` |
| 7 | **Prepare + Apply** | Fetch DOM (Playwright), sinh code, PATCH variation JS/CSS | `artifacts/5243165242818560/5592536471830528/` |
| 8 | **Scope class chuẩn** | Mọi variation code dùng `otp-{experiment_id}` — tránh ảnh hưởng DOM gốc | `variation.js`, rule `optimizely-task.mdc` |
| 9 | **Nhiều variation** | Experiment có Variation #1 (accordion) + Variation #2 (line-clamp) | `balocco-recruit-task` — 2 variation IDs trong `_meta` |
| 10 | **Tài liệu & Cursor rule** | Hướng dẫn setup/sử dụng, TASK-WORKFLOW, Agent tự chạy workflow | `docs/`, `.cursor/rules/optimizely-task.mdc` |

### Định dạng file task mới (Workflow trong `.md`)

Mỗi task `.md` gồm **frontmatter** + **5 section Workflow** + **mô tả code**:

```yaml
---
optimizely_project_id: 26750200786
experiment_id:          # để trống → setup tạo mới
variation_id:           # để trống → setup tạo/chọn
publish: false
target_url: https://www.balocco.info/recruit/
device: SP
---
```

```markdown
# Workflow
## 1. Create Experiment       → Name
## 2. Configure Activation     → Mode: new|existing, Name, Target URL
## 3. Configure Audiences      → Mode: new|existing, Name, Type, Condition
## 4. Create Metrics           → Type: Overall Revenue
## 5. Create or Update Variations → Variation name

---
# Task: ...                    → Target, Requirements (cho AI sinh code)
```

### Kết quả demo Balocco (đã verify)

| Task | Experiment tạo ra | Variation | Hành vi code |
|---|---|---|---|
| `balocco-recruit-task-1` | `5243165242818560` | `5592536471830528` | Accordion section 5, scope `otp-5243165242818560` |
| `balocco-recruit-task` | `6638823294107648` | `#1` `6058126328201216`, `#2` `6229723525677056` | Accordion + line-clamp, activation/audience **mới** |

> **Cách dùng thực tế:** Kéo file `.md` vào Cursor chat → Agent tự chạy `setup` (nếu ID trống) → `prepare` → sinh code → `apply`. User **không cần** tạo experiment thủ công trên Optimizely UI.

---

## 2. Optimizely nói chung — bức tranh tổng thể

Optimizely là nền tảng **thử nghiệm & tối ưu hóa**, không chỉ một REST API.

| Sản phẩm | Mô tả | Liên quan demo |
|---|---|---|
| Web Experimentation | A/B test, multivariate test (Visual Editor + Custom Code) | **Có — phạm vi demo** |
| Feature Experimentation | Feature flags, rollout theo audience | Chưa demo |
| Content Management (CMS) | Quản lý nội dung headless | Chưa demo |
| Personalization | Cá nhân hóa theo segment | Chưa demo |
| Analytics / Stats | Báo cáo kết quả experiment | Chưa tích hợp |

**Phạm vi demo trong bức tranh Optimizely:**

- Optimizely Platform gồm nhiều sản phẩm (Web Exp, Feature Exp, CMS, Personalization…)
- **Project demo** chỉ kết nối **Web Experimentation** qua REST API v2
- Luồng demo: **tạo experiment** (page, audience, metric, variation) → đọc DOM → sinh code → **ghi Variation JS & CSS**
- Đây là pilot cho phần **experiment**; các capability khác là hướng mở rộng sau

---

## 3. API Optimizely — Kết quả từ project demo

**API sử dụng:** Optimizely Web Experimentation REST API v2  
**Base URL:** `https://api.optimizely.com/v2`  
**Xác thực:** Personal Access Token (Bearer)

### 3.1 Đã triển khai và xác minh

| Khả năng | Thao tác API | Ứng dụng trong demo |
|---|---|---|
| Liệt kê project | GET /projects | Tra cứu project ID |
| Liệt kê experiment | GET /experiments?project_id= | Tra cứu experiment |
| Chi tiết experiment | GET /experiments/{id} | Đọc variations, actions, preview URL |
| **Tạo experiment** | POST /experiments | Bước `setup` — experiment mới (Original + Variation) |
| **Tạo page (activation)** | POST /pages | `setup` khi Workflow `Mode: new` |
| **Tạo audience** | POST /audiences | `setup` — Custom Javascript audience |
| Cập nhật experiment | PATCH /experiments/{id} | Gắn page, audience, metrics; thêm variation |
| Đọc code variation | Parse changes type custom_code, custom_css | Bước prepare — backup code cũ |
| Cập nhật variation | PATCH /experiments/{id} | Bước apply — đẩy JS/CSS mới |
| Publish | PATCH + ?action=publish | Tùy chọn publish: true |
| Preview URL | actions[].share_link | URL fetch DOM |
| **Dry-run setup** | `setup --dry-run` | Xem kế hoạch tạo experiment trước khi gọi API |
| **Resolve ID từ _meta** | `artifacts/_meta/{task}.json` | `prepare`/`apply` đọc ID khi frontmatter để trống |

### 3.1.1 Bảng ánh xạ Workflow → API (bước `setup`)

| Section trong `.md` | Mode | API / hành động |
|---|---|---|
| 1. Create Experiment | — | POST `/experiments` (Original 50% + Variation 50%) |
| 2. Configure Activation | `existing` | Tìm page theo `Name` trong project |
| 2. Configure Activation | `new` | POST `/pages` với `Name` + `Target URL` |
| 3. Configure Audiences | `existing` | Tìm audience theo `Name` |
| 3. Configure Audiences | `new` | POST `/audiences` (Custom Javascript + `Condition`) |
| 4. Create Metrics | — | Merge Overall Revenue vào experiment |
| 5. Create or Update Variations | — | Tìm/tạo variation theo `Variation name` |

### 3.2 Workflow — Hai luồng đầu vào (task)

Project hỗ trợ **hai cách** tạo task; phần chung sau khi có file `.md` là giống nhau.

> **Hướng ưu tiên hiện tại:** **Luồng B — tự tạo file `.md`** là luồng chính đang phát triển và demo. **Luồng A — Excel** vẫn có sẵn trong repo nhưng **tạm dừng mở rộng** do hạn chế AI khi sinh code từ spec Excel (chi tiết mục 4.7).

**Phần chung — pipeline triển khai đầy đủ (sau khi có `tasks/*.md`):**

| Bước | Lệnh / thành phần | Mô tả | Bắt buộc khi |
|---|---|---|---|
| 0 | `run_task.py setup` | Tạo experiment, page, audience, metric, variation | `experiment_id` trống |
| 1 | `run_task.py prepare` | API đọc experiment + Playwright fetch DOM | Luôn (cần ID) |
| 2 | `dom_matcher.py` | Sinh `element-map.md` — gợi ý selector | Tự động trong prepare |
| 3 | AI Agent | Sinh `variation.js` / `variation.css`, scope `otp-{experiment_id}` | Sau prepare |
| 4 | `run_task.py apply` | PATCH custom_code + custom_css lên variation | Sau sinh code |
| 5 | Preview Optimizely | Kiểm tra hành vi trên trang thật | QA thủ công |

> **Điểm mới:** Bước 0 (`setup`) cho phép bắt đầu **không cần experiment có sẵn** — đây là khả năng chính được bổ sung và xác minh trong giai đoạn hiện tại.

---

**Luồng A — Từ file Excel (2 bước, có checkpoint duyệt) — ⏸ tạm dừng phát triển**

| Bước | Ai làm | Hành động |
|---|---|---|
| A1 | User | Kéo file `.xlsx` vào Cursor chat |
| A2 | Agent + script | `excel_to_task.py` → tạo `tasks/<tên>.md` |
| A3 | User | **Duyệt / sửa** file `.md` (experiment_id, URL, yêu cầu…) |
| A4 | User | Kéo file `.md` đã duyệt vào chat |
| A5 | Agent | setup (nếu cần) → prepare → sinh code → apply (rule `optimizely-task`) |

> Luồng A **không** chạy prepare/apply ngay trong cùng phiên kéo `.xlsx` — bắt buộc dừng để user kiểm tra spec.
>
> **Trạng thái:** Script convert Excel → `.md` chạy ổn, nhưng **bước AI sinh code từ spec Excel kém tin cậy**. Project **không phát triển thêm** template Excel, rule `optimizely-excel`, hay cải tiến AI cho luồng này trong giai đoạn hiện tại. Nếu cần dùng Excel, khuyến nghị convert sang `.md` rồi **chỉnh tay spec** trước khi chạy workflow — coi như Luồng B.

---

**Luồng B — User tự tạo file Markdown (1 bước, không qua Excel) — ✅ hướng chính**

| Bước | Ai làm | Hành động |
|---|---|---|
| B1 | User | Tự viết hoặc copy mẫu `tasks/balocco-recruit-task.md` |
| B2 | User | Điền frontmatter + section Workflow; để trống ID nếu tạo experiment mới |
| B3 | User | Viết nội dung task: Target, Requirements, Constraints |
| B4 | User | Kéo file `.md` vào Cursor chat |
| B5 | Agent | `setup` (nếu cần) → prepare → sinh code → apply (rule `optimizely-task`) |

> Luồng B **bỏ qua** convert Excel — đây là **hướng triển khai chính** của project: spec rõ ràng, kiểm soát được từ đầu, AI cho kết quả **ổn định hơn** so với đọc trực tiếp từ Excel. Toàn bộ demo trong repo (`balocco-recruit-task*`) đều theo luồng này.

---

**So sánh nhanh hai luồng:**

| | Luồng A (Excel) | Luồng B (tự tạo .md) |
|---|---|---|
| Trạng thái phát triển | ⏸ **Tạm dừng** — không mở rộng thêm | ✅ **Hướng chính** — đang phát triển & demo |
| Nguồn task | File `.xlsx` (spec dự án) | User viết trực tiếp |
| Bước convert | Có (`excel_to_task.py`) | Không |
| Chất lượng AI sinh code | **Thấp** — nhiều hạn chế | **Khá hơn** — spec gọn, ngữ cảnh rõ |
| Checkpoint duyệt | Có — sau convert, trước prepare | Tùy user — có thể kéo `.md` ngay khi đã viết xong |
| Rule Cursor | `optimizely-excel` → rồi `optimizely-task` | Chỉ `optimizely-task` |
| Demo trong project | Không có demo mới | `balocco-recruit-task*` (toàn bộ) |

### 3.3 Ba ví dụ demo trong project

| Task | Luồng | Độ phức tạp | Mô tả |
|---|---|---|---|
| `balocco-recruit-task-1` | **B — tự tạo .md + setup** | Cao | **Tạo experiment mới** qua API + accordion JS trên trang Balocco |
| `balocco-recruit-task` | **B — setup đầy đủ** | Cao | Tạo activation/audience mới + accordion (experiment `6638823294107648`) |
| `balocco-recruit-otp-scope-update` | **B — experiment có sẵn** | Trung bình | Refactor scope class `otp-{experiment_id}` — không chạy setup |

### 3.4 API có thể làm — chưa triển khai trong demo

| Khả năng | Ghi chú |
|---|---|
| Archive / xóa experiment | Có endpoint — chưa tích hợp |
| Quản lý event, goal tùy chỉnh | Có endpoint — demo chỉ dùng Overall Revenue |
| Đọc stats / reporting | Reporting API — chưa dùng |
| Traffic allocation | Có trong payload — chưa expose qua task file |
| Visual Editor changes | Nhiều change.type — demo chỉ dùng custom_code + custom_css |
| Feature flags | API/SDK khác — ngoài Web Exp v2 |

### 3.5 Giới hạn thực tế

| Giới hạn | Ảnh hưởng |
|---|---|
| API thay thế toàn bộ custom_code / custom_css | Cần backup trước apply |
| Cần preview URL hoặc target_url | Không có URL → không fetch DOM |
| DOM qua Playwright | Trang chặn bot / timeout → cần URL thay thế |
| Quyền token | 403 nếu không có quyền sửa experiment |
| Không có AI endpoint của Optimizely | AI nằm ở lớp tooling bên ngoài, không phải API Optimizely |
| Chất lượng AI phụ thuộc nền tảng | Cursor chưa đủ tốt cho task Excel phức tạp — cần benchmark AI khác |

---

## 4. Áp dụng AI — Có cải thiện thời gian làm việc?

### Kết luận

> **Có — với file `.md` tự tạo.** Script Python xử lý API/DOM; AI Agent (Cursor) đọc spec, chọn selector, sinh code, chạy lệnh. User chỉ cần **kéo file `.md` vào chat** — không cần thành thạo API hay terminal.
>
> **Không đủ tin cậy — với luồng Excel.** Do hạn chế AI, project **tạm dừng phát triển** luồng Excel; **chủ yếu theo hướng tự tạo tài liệu `.md`** (mục 4.7).

### Phân vai Script vs AI

| Bước | Script (Python) | AI (Cursor) |
|---|---|---|
| Excel → Markdown (Luồng A) | excel_to_task.py | Chỉnh spec sau convert |
| Tự tạo task .md (Luồng B) | — | User viết spec; có thể nhờ AI gợi ý nội dung task |
| **Setup experiment** | task_workflow.py + run_task.py setup | Agent tự chạy khi ID trống |
| Gọi Optimizely API | optimizely_client.py | Agent tự chạy, user không cần nhớ endpoint |
| Fetch DOM | Playwright | — |
| Gợi ý selector | dom_matcher.py | Đọc dom.html + element-map, chọn selector đúng |
| Sinh variation.js / .css | — | **Core AI** — viết code theo task + DOM |
| Chạy terminal | run_task.py | Agent tự chạy setup → prepare → apply |
| Checkpoint duyệt | — | User duyệt .md sau convert Excel |

### Workflow AI (Cursor rules) — đủ 2 case

| Case | File đầu vào | Rule | Hành vi Agent |
|---|---|---|---|
| **A — Excel** | `.xlsx` | `optimizely-excel` | Convert → tạo `.md` → **dừng**, chờ user duyệt |
| **A → tiếp** | `.md` (sau duyệt) | `optimizely-task` | setup (nếu cần) → prepare → sinh code → apply |
| **B — Tự tạo .md** | `.md` (user viết) | `optimizely-task` | setup (nếu cần) → prepare → sinh code → apply |

**Case B — chi tiết thao tác user (hướng chính):**

1. Tạo file trong `tasks/`, copy mẫu `tasks/balocco-recruit-task.md`
2. Frontmatter — **để trống ID** nếu tạo experiment mới:

```yaml
---
optimizely_project_id: 26750200786
experiment_id:
variation_id:
publish: false
target_url: https://example.com/page/
device: SP
---
```

3. Điền section **Workflow** (5 bước) + mô tả Target / Requirements
4. Kéo hoặc @ file vào chat → Agent tự `setup` → `prepare` → sinh code → `apply`

### AI giúp nhiều nhất ở đâu

1. Đọc spec đa ngôn ngữ (JA/VI) → implementation plan
2. Chọn selector khi DOM có nhiều candidate
3. Sinh boilerplate (accordion, ARIA, event handler, guard chạy 1 lần)
4. Giảm lỗi vận hành — đúng thứ tự prepare → code → apply

### AI không thay thế hoàn toàn

| Vẫn cần con người | Lý do |
|---|---|
| Duyệt task .md sau Excel | Tránh sai experiment_id, URL, yêu cầu |
| QA trên preview thật | AI không thấy rendered UI |
| Quyết định publish | publish: true ảnh hưởng production |
| Review code phức tạp | Edge case mobile, tracking |

### 4.7 Nhận xét: Luồng Excel & hạn chế AI — tạm dừng phát triển

Demo với task từ **file Excel** (luồng A) cho thấy **nhiều hạn chế về AI** khiến luồng này **không phù hợp** để tiếp tục đầu tư phát triển ở giai đoạn hiện tại:

| Khía cạnh | Đánh giá |
|---|---|
| Convert Excel → Markdown (`excel_to_task.py`) | **Ổn** — script Python xử lý ổn định, spec có cấu trúc |
| Prepare / Apply qua API | **Ổn** — luồng kỹ thuật chạy end-to-end |
| AI Cursor sinh code từ spec Excel | **Chưa tốt** — output chưa khớp kỳ vọng nghiệp vụ, cần chỉnh tay nhiều |

**Nguyên nhân chính (theo quan sát trong demo):**

1. **Spec Excel phức tạp** — đa sheet, đa ngôn ngữ (JA/VI), nhiều ngữ cảnh trang (section, device, audience)
2. **Hạn chế AI Cursor** — khó giữ ngữ cảnh dài; chọn selector / logic JS chưa chính xác; cần chỉnh tay nhiều sau khi sinh code
3. **Không có feedback vòng lặp trực quan** — AI không “nhìn” được preview render thật trên LP
4. **Mất thông tin khi convert** — Excel → `.md` không đủ để AI hiểu đúng ý đồ thiết kế mà không cần user sửa lại spec

**Kết luận:** Automation (Python + API) **đã chứng minh được**; riêng phần **AI sinh code trực tiếp từ Excel** với Cursor **chưa đủ tin cậy** để rollout. Do đó project **tạm thời không phát triển thêm** luồng Excel — không mở rộng template, không ưu tiên cải thiện rule `optimizely-excel`.

**Hướng triển khai thay thế (đang áp dụng):**

| Thay vì | Làm gì |
|---|---|
| Kéo `.xlsx` → AI sinh code ngay | User **tự tạo / chỉnh tay** file `.md` — spec gọn, rõ Target/Requirements |
| Phát triển thêm `excel_to_task.py` | Giữ script hiện có; **không** ưu tiên template Excel mới |
| Benchmark AI cho Excel | **Hoãn** — chỉ xem xét lại khi có nhu cầu nghiệp vụ rõ và AI platform khác đủ tốt |

**So sánh thực tế hai luồng với AI:**

| Tiêu chí | Luồng A (Excel) | Luồng B (tự tạo `.md`) |
|---|---|---|
| Độ tin cậy AI sinh code | Thấp | Khá — đủ dùng cho PoC |
| Số vòng chỉnh tay sau AI | Nhiều | Ít hơn đáng kể |
| Phù hợp production | Chưa | Có tiềm năng (kèm QA người) |
| Ưu tiên phát triển tiếp | **Không** | **Có** |

---

## 5. Kiến trúc demo (tóm tắt)

**Hai điểm vào (rẽ nhánh):**

- **Nhánh A (⏸ tạm dừng):** User kéo `.xlsx` → `excel_to_task.py` → `tasks/*.md` → user duyệt → kéo `.md` — hạn chế AI, không phát triển thêm
- **Nhánh B (✅ chính):** User tự tạo `tasks/*.md` → kéo `.md` — hướng triển khai ưu tiên

**Phần chung sau khi có `.md`:**

1. **User** — kéo file `.md` vào Cursor chat
2. **Cursor Agent** (rule `optimizely-task`) — setup nếu cần, chọn selector, sinh JS/CSS, chạy CLI
3. **Python scripts** — `run_task.py` (setup / prepare / apply), `task_workflow.py`, `dom_matcher.py`
4. **optimizely_client.py** — GET/POST/PATCH experiments, pages, audiences; extract/apply custom code
5. **Hai đích:**
   - Optimizely API (api.optimizely.com)
   - Playwright (fetch dom.html)

**Tasks** (`tasks/`) chứa file import (.md, .xlsx). **Artifacts** gồm:
- `artifacts/_meta/{task}.json` — ID sau `setup`
- `artifacts/{experiment_id}/{variation_id}/` — dom.html, element-map.md, variation.js, variation.css

---

## 6. Demo experiment — Ba mức minh họa

### Demo 1 — Tạo experiment mới qua API (balocco-recruit-task-1)

Case minh họa **toàn bộ vòng đời từ experiment chưa tồn tại** — đây là bổ sung quan trọng so với pilot ban đầu (chỉ cập nhật variation trên experiment có sẵn).

**Đầu vào:** `tasks/balocco-recruit-task-1.md` — `experiment_id` và `variation_id` **để trống** trong frontmatter.

**Section Workflow (rút gọn):**

```markdown
## 1. Create Experiment
Name: Test API (Create Experiment - 1)

## 2. Configure Activation
Name: 採用ページ          # Mode: existing — dùng page có sẵn

## 3. Configure Audiences
Name: SP（1080px未満）    # Mode: existing — audience có sẵn

## 4. Create Metrics
Type: Overall Revenue

## 5. Create or Update Variations
Variation name: Variation #1
```

**Luồng thực thi:**

```mermaid
sequenceDiagram
    participant U as User / Agent
    participant S as run_task.py setup
    participant API as Optimizely API
    participant M as artifacts/_meta/

    U->>S: setup balocco-recruit-task-1.md
    S->>API: POST /experiments (Original + Variation #1)
    S->>API: PATCH gắn page, audience, metrics
    S->>M: ghi experiment_id, variation_id
    U->>S: prepare
    S->>API: GET experiment + Playwright fetch DOM
    U->>U: AI sinh variation.js (accordion)
    U->>S: apply
    S->>API: PATCH custom_code + custom_css
```

**Kết quả đã xác minh** (`artifacts/_meta/balocco-recruit-task-1.json`):

| Trường | Giá trị |
|---|---|
| experiment_id | `5243165242818560` |
| variation_id | `5592536471830528` |
| page_id | `5464993123008512` (採用ページ) |
| audience_id | `6026325383708672` (SP 1080px未満) |
| status | `not_started` |

**Code sinh ra:** accordion trên section thứ 5, scope class `otp-5243165242818560` — xem `artifacts/5243165242818560/5592536471830528/variation.js`.

**Thông điệp:** API Optimizely **đủ khả năng tạo experiment mới** từ file Markdown mô tả Workflow — không cần thao tác thủ công trên UI Optimizely cho bước khởi tạo.

---

### Demo 2 — Setup đầy đủ (activation + audience mới) — balocco-recruit-task

- **Luồng:** Workflow với `Mode: new` cho activation và audience → `setup` → prepare → apply
- **Experiment:** `6638823294107648` — tên *Test API (Create Experiment)*
- **Mục đích:** Chứng minh tạo **page mới** và **audience Custom Javascript** qua API
- **Thay đổi:** Accordion (Variation #1) + line-clamp (Variation #2) trên trang Balocco recruit
- **Scope class:** `otp-6638823294107648`

---

### Demo 3 — Cập nhật experiment có sẵn — balocco-recruit-otp-scope-update

- **Luồng:** Frontmatter đã có `experiment_id` → **bỏ qua setup** → prepare → refactor code → apply
- **Mục đích:** Chứng minh luồng **chỉ chỉnh code** khi experiment đã tồn tại
- **Thay đổi:** Đổi class cũ (`balocco-v1-section`, …) sang chuẩn `otp-{experiment_id}`
- **Thông điệp:** Hai mode vận hành song song — tạo mới (`setup`) và cập nhật (`prepare` + `apply`)

---

## 7. Trả lời trực tiếp cho task gốc

### Câu 1: API Optimizely làm được những gì?

**Trong phạm vi Web Experimentation đã demo — triển khai từ đầu:**

| Giai đoạn | Khả năng | Trạng thái |
|---|---|---|
| **Khởi tạo** | Tạo experiment, page, audience, gắn metric, tạo variation | ✅ `setup` |
| **Chuẩn bị** | Đọc experiment, fetch DOM (Playwright), sinh element-map | ✅ `prepare` |
| **Triển khai code** | Ghi variation JS/CSS, tùy chọn publish | ✅ `apply` |
| **Quản lý ID** | Lưu ID vào `artifacts/_meta/` — không sửa file task | ✅ |

**Không cần** tạo experiment thủ công trên Optimizely UI nếu dùng luồng `.md` + `setup`.

**Ngoài phạm vi demo:** events tùy chỉnh, stats/reporting, feature flags — có trong nền tảng Optimizely nhưng chưa tích hợp.

### Câu 2: AI có cải thiện thời gian làm không?

**Có — với luồng tự tạo file `.md`:** giảm thao tác lặp trên UI Optimizely và terminal; AI sinh code **đủ dùng cho PoC** khi spec rõ ràng (demo `balocco-recruit-task*`).

**Chưa đủ — với luồng Excel:** AI Cursor gặp **nhiều hạn chế** khi đọc spec Excel (đa sheet, đa ngôn ngữ, DOM phức tạp) — output **chưa tốt**, cần chỉnh tay nhiều vòng. Vì vậy **luồng Excel tạm dừng phát triển**; project **chủ yếu theo hướng user tự tạo tài liệu `.md`**.

Project là **feasibility demo**, chưa phải sản phẩm production hoàn chỉnh.

---

## 8. Khuyến nghị bước tiếp

**Ưu tiên — luồng tự tạo `.md`:**

- [ ] **Cao** — Chuẩn hóa template task `.md` (Workflow + Target/Requirements) — mở rộng mẫu `balocco-recruit-task*`
- [ ] **Cao** — Đo thời gian thực trên 5–10 task `.md` production để có số liệu ROI
- [ ] **Cao** — Thêm bước review / diff trước apply (code cũ vs mới)
- [ ] **Trung bình** — Checklist QA tự động (lint JS, screenshot diff)
- [ ] **Trung bình** — Hỗ trợ nhiều variation trong một task `.md`

**Tạm hoãn — luồng Excel:**

- [ ] ~~Mở rộng `excel_to_task.py` cho thêm template Excel~~ — **không ưu tiên** do hạn chế AI
- [ ] ~~Benchmark AI khác trên task Excel~~ — **hoãn**; chỉ xem xét khi có yêu cầu nghiệp vụ rõ

**Khác:**

- [ ] **Thấp** — Khảo sát Feature Experimentation API / Reporting API

---

## 9. Tài liệu kỹ thuật liên quan (trong repo)

| Tài liệu | Nội dung |
|---|---|
| docs/HUONG-DAN-SETUP.md | Cài đặt môi trường |
| docs/HUONG-DAN-SU-DUNG.md | Hướng dẫn vận hành |
| docs/TASK-WORKFLOW.md | Đặc tả định dạng task + Workflow |
| tasks/balocco-recruit-task-1.md | Demo **tạo experiment mới** — setup + accordion |
| tasks/balocco-recruit-task.md | Demo setup đầy đủ (activation/audience mới) |
| tasks/balocco-recruit-otp-scope-update.md | Demo cập nhật code experiment có sẵn |

---

## 10. Tóm tắt một dòng

> Project **triển khai end-to-end từ bước tạo experiment** (setup → prepare → AI sinh code → apply) qua file `.md` tự tạo — đã xác minh trên Optimizely thật (demo Balocco). Luồng Excel tạm dừng do hạn chế AI. Hướng chính: **Markdown-first**, không cần thao tác UI Optimizely cho bước khởi tạo.
