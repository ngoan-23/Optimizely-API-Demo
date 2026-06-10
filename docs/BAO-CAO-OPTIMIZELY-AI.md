# Báo cáo: Khả năng API Optimizely & Ứng dụng AI trong triển khai Experiment

| Thuộc tính | Giá trị |
|---|---|
| Loại | Báo cáo kết quả tìm hiểu (PoC / demo) |
| Phạm vi demo | Web Experimentation — Experiment / Variation (custom JS & CSS) |
| Bối cảnh | Optimizely nói chung (nền tảng), demo nói riêng (experiment) |
| Trạng thái | Demo hoạt động được — chưa production rollout |
| Repo demo | Test API Optimizely |

---

## Tóm tắt điều hành (Executive Summary)

> **Kết luận chính:** Optimizely REST API v2 **đủ khả năng** tự động hóa vòng đời variation code (đọc → chỉnh → ghi) trên Web Experimentation. Kết hợp **Python automation + AI Agent (Cursor)** **có thể rút ngắn đáng kể** thời gian triển khai — project hiện tại là **bằng chứng khả thi (feasibility demo)**, tập trung phần **experiment** như bước pilot trước khi mở rộng sang các sản phẩm Optimizely khác.

**Hai câu hỏi gốc — trả lời ngắn:**

| Câu hỏi | Trả lời |
|---|---|
| API Optimizely làm được những gì? | Đã xác minh: list project/experiment, đọc & cập nhật variation JS/CSS, publish; kết hợp Playwright fetch DOM |
| AI có cải thiện thời gian làm không? | **Có về quy trình** — giảm thao tác UI/terminal; **chưa tốt về chất lượng output** khi làm từ Excel (xem mục 4.7) |

> **Nhận xét quan trọng:** Với luồng **Excel → task → code**, do **hạn chế AI của Cursor** (hiểu spec đa ngôn ngữ, map DOM phức tạp, sinh JS tương tác), **kết quả mong muốn chưa đạt mức tốt**. Cần **thử nghiệm các nền tảng AI khác** (Claude, GPT, Gemini, v.v.) trên cùng bộ task để so sánh và chọn giải pháp phù hợp hơn.

**Ước lượng thời gian (định tính):**

| Loại task | Thủ công | Với demo + AI |
|---|---|---|
| Đơn giản (CSS patch) | ~1 giờ | ~15–20 phút |
| Phức tạp (accordion JS) | ~3–4 giờ | ~45–90 phút |

---

## 1. Mục tiêu task gốc

Task ban đầu đặt ra hai câu hỏi cần báo cáo:

1. **API Optimizely làm được những gì?**
2. **Có thể áp dụng AI để cải thiện thời gian làm việc không?**

Project hiện tại **không chỉ là ý tưởng** mà là **demo chạy được end-to-end**, tập trung luồng **experiment / variation** (chỉnh code A/B test trên website). Đây là **demo trước (pilot)** trong bức tranh Optimizely rộng hơn.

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
- Luồng demo: API → đọc/ghi **Variation JS & CSS**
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
| Đọc code variation | Parse changes type custom_code, custom_css | Bước prepare — backup code cũ |
| Cập nhật variation | PATCH /experiments/{id} | Bước apply — đẩy JS/CSS mới |
| Publish | PATCH + ?action=publish | Tùy chọn publish: true |
| Preview URL | actions[].share_link | URL fetch DOM |

### 3.2 Workflow — Hai luồng đầu vào (task)

Project hỗ trợ **hai cách** tạo task; phần chung sau khi có file `.md` là giống nhau.

**Phần chung (sau khi đã có `tasks/*.md`):**

1. **Prepare** — API đọc experiment + Playwright fetch DOM trang đích
2. **Element-map** — gợi ý selector khớp yêu cầu
3. **Sinh code** — variation.js / variation.css (AI)
4. **Apply** — PATCH variation lên Optimizely API
5. **Kiểm tra** — preview trên Optimizely

---

**Luồng A — Từ file Excel (2 bước, có checkpoint duyệt)**

| Bước | Ai làm | Hành động |
|---|---|---|
| A1 | User | Kéo file `.xlsx` vào Cursor chat |
| A2 | Agent + script | `excel_to_task.py` → tạo `tasks/<tên>.md` |
| A3 | User | **Duyệt / sửa** file `.md` (experiment_id, URL, yêu cầu…) |
| A4 | User | Kéo file `.md` đã duyệt vào chat |
| A5 | Agent | prepare → sinh code → apply (rule `optimizely-task`) |

> Luồng A **không** chạy prepare/apply ngay trong cùng phiên kéo `.xlsx` — bắt buộc dừng để user kiểm tra spec.

---

**Luồng B — User tự tạo file Markdown (1 bước, không qua Excel)**

| Bước | Ai làm | Hành động |
|---|---|---|
| B1 | User | Tự viết hoặc copy mẫu `tasks/example-task.md` |
| B2 | User | Điền frontmatter: `experiment_id`, `variation_id`, `publish` (và tùy chọn `target_url`, `device`) |
| B3 | User | Viết nội dung task: Target, Changes, Constraints, Success |
| B4 | User | Kéo file `.md` vào Cursor chat |
| B5 | Agent | prepare → sinh code → apply ngay (rule `optimizely-task`) |

> Luồng B **bỏ qua** convert Excel — phù hợp khi yêu cầu đã rõ, task đơn giản, hoặc user muốn kiểm soát spec từ đầu.

---

**So sánh nhanh hai luồng:**

| | Luồng A (Excel) | Luồng B (tự tạo .md) |
|---|---|---|
| Nguồn task | File `.xlsx` (spec dự án) | User viết trực tiếp |
| Bước convert | Có (`excel_to_task.py`) | Không |
| Checkpoint duyệt | Có — sau convert, trước prepare | Tùy user — có thể kéo `.md` ngay khi đã viết xong |
| Rule Cursor | `optimizely-excel` → rồi `optimizely-task` | Chỉ `optimizely-task` |
| Demo trong project | `disney-accordion` | `example-task` |

### 3.3 Hai ví dụ demo trong project

| Task | Luồng | Độ phức tạp | Mô tả |
|---|---|---|---|
| example-task | **B — tự tạo .md** | Thấp | Đổi background CTA bằng CSS — demo luồng cơ bản |
| disney-accordion | **A — từ Excel** | Cao | Accordion inline từ spec Excel tiếng Nhật — demo spec → code tương tác |

### 3.4 API có thể làm — chưa triển khai trong demo

| Khả năng | Ghi chú |
|---|---|
| Tạo / archive experiment | CRUD experiment — chưa cần cho pilot |
| Quản lý audience, page, event | Có endpoint — chưa tích hợp |
| Đọc stats / reporting | Reporting API — chưa dùng |
| Traffic allocation | Có trong payload — chưa expose |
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

> **Có.** Script Python xử lý API/DOM/Excel; AI Agent (Cursor) xử lý đọc spec, chọn selector, sinh code, chạy lệnh. User chỉ cần **kéo file task vào chat** — không cần thành thạo API hay terminal.

### Phân vai Script vs AI

| Bước | Script (Python) | AI (Cursor) |
|---|---|---|
| Excel → Markdown (Luồng A) | excel_to_task.py | Chỉnh spec sau convert |
| Tự tạo task .md (Luồng B) | — | User viết spec; có thể nhờ AI gợi ý nội dung task |
| Gọi Optimizely API | optimizely_client.py | Agent tự chạy, user không cần nhớ endpoint |
| Fetch DOM | Playwright | — |
| Gợi ý selector | dom_matcher.py | Đọc dom.html + element-map, chọn selector đúng |
| Sinh variation.js / .css | — | **Core AI** — viết code theo task + DOM |
| Chạy terminal | run_task.py | Agent tự chạy prepare → apply |
| Checkpoint duyệt | — | User duyệt .md sau convert Excel |

### Workflow AI (Cursor rules) — đủ 2 case

| Case | File đầu vào | Rule | Hành vi Agent |
|---|---|---|---|
| **A — Excel** | `.xlsx` | `optimizely-excel` | Convert → tạo `.md` → **dừng**, chờ user duyệt |
| **A → tiếp** | `.md` (sau duyệt) | `optimizely-task` | prepare → sinh code → apply |
| **B — Tự tạo .md** | `.md` (user viết) | `optimizely-task` | prepare → sinh code → apply **ngay** |

**Case B — chi tiết thao tác user:**

1. Tạo file trong `tasks/`, ví dụ `tasks/my-cta-task.md`
2. Frontmatter tối thiểu:

```
---
experiment_id: <id>
variation_id: <id>
publish: false
---
```

3. Mô tả Target / Changes / Constraints trong body
4. Kéo hoặc @ file vào chat — **không cần** file Excel, **không cần** chạy `excel_to_task.py`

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

### 4.7 Nhận xét: Luồng Excel & hạn chế AI Cursor

Demo với task từ **file Excel** (ví dụ `disney-accordion`) cho thấy:

| Khía cạnh | Đánh giá |
|---|---|
| Convert Excel → Markdown (`excel_to_task.py`) | **Ổn** — script Python xử lý ổn định, spec có cấu trúc |
| Prepare / Apply qua API | **Ổn** — luồng kỹ thuật chạy end-to-end |
| AI Cursor sinh code từ spec Excel | **Chưa tốt** — output chưa khớp kỳ vọng nghiệp vụ |

**Nguyên nhân chính (theo quan sát trong demo):**

1. **Spec Excel phức tạp** — đa sheet, đa ngôn ngữ (JA/VI), nhiều ngữ cảnh trang (section, device, audience)
2. **Hạn chế AI Cursor** — khó giữ ngữ cảnh dài; chọn selector / logic JS chưa chính xác; cần chỉnh tay nhiều sau khi sinh code
3. **Không có feedback vòng lặp trực quan** — AI không “nhìn” được preview render thật trên LP

**Kết luận:** Automation (Python + API) **đã chứng minh được**; phần **AI sinh code từ Excel** với Cursor **chưa đủ tin cậy** để coi là kết quả cuối. Đây là điểm cần cải thiện trước khi rollout team.

**Hướng xử lý đề xuất:**

- Giữ nguyên pipeline Python (convert, prepare, apply) — **không phụ thuộc AI**
- Chạy **cùng một task Excel** qua nhiều AI khác nhau và so sánh:
  - Chất lượng hiểu spec (JA/VI)
  - Độ chính xác selector / DOM mapping
  - Code JS/CSS sinh ra — có chạy đúng hành vi mong muốn không
  - Số vòng chỉnh tay sau khi AI sinh code
- Ghi nhận kết quả benchmark vào báo cáo follow-up

---

## 5. Kiến trúc demo (tóm tắt)

**Hai điểm vào (rẽ nhánh):**

- **Nhánh A:** User kéo `.xlsx` → `excel_to_task.py` → `tasks/*.md` → user duyệt → kéo `.md`
- **Nhánh B:** User tự tạo `tasks/*.md` → kéo `.md` (không qua Excel)

**Phần chung sau khi có `.md`:**

1. **User** — kéo file `.md` vào Cursor chat
2. **Cursor Agent** (rule `optimizely-task`) — chọn selector, sinh JS/CSS, chạy CLI
3. **Python scripts** — `run_task.py` (prepare / apply), `dom_matcher.py`
4. **optimizely_client.py** — GET/PATCH experiments, extract/apply custom code
5. **Hai đích:**
   - Optimizely API (api.optimizely.com)
   - Playwright (fetch dom.html)

**Tasks** (`tasks/`) chứa file import (.md, .xlsx). **Artifacts** (`artifacts/{experiment_id}/{variation_id}/`) chỉ chứa output kỹ thuật từ prepare — dom.html, element-map.md, variation.js, variation.css (không copy task .md/.xlsx).

---

## 6. Demo experiment — Hai mức minh họa

### Demo 1 — CSS patch (example-task) — Luồng B: tự tạo .md

- **Luồng:** User tự viết `tasks/example-task.md` → kéo vào chat → Agent prepare → apply
- **Mục đích:** Chứng minh luồng **không cần Excel** — từ spec tay → API
- **Thay đổi:** Background CTA `.contact .btn span`
- **Kết quả:** variation.css nhỏ, không cần JS
- **Thông điệp:** Case phù hợp khi yêu cầu rõ ràng; automation + AI hoạt động tốt hơn so với luồng Excel phức tạp

### Demo 2 — Accordion từ Excel (disney-accordion) — Luồng A: Excel

- **Luồng:** Kéo `.xlsx` → convert → duyệt `.md` → kéo `.md` → prepare → apply
- **Mục đích:** Chứng minh Excel (JA) → spec MD → DOM → JS → API
- **Bối cảnh:** LP JCB Disney, mobile (SP), section その他キャンペーン
- **Hành vi mong muốn:** Link 詳細はこちら → accordion inline, không chuyển trang
- **Kết quả thực tế:** Luồng kỹ thuật chạy được; **code/hành vi cuối từ AI Cursor chưa đạt mong muốn**
- **Thông điệp:** Đây là case **stress test** cho AI — spec dài, đa ngôn ngữ, logic JS; cần thử AI khác để đánh giá lại

---

## 7. Trả lời trực tiếp cho task gốc

### Câu 1: API Optimizely làm được những gì?

**Trong phạm vi Web Experimentation đã demo:**

- **Đọc** experiment, variation, code JS/CSS hiện tại, preview URL
- **Ghi** variation mới (custom JS + CSS), tùy chọn publish
- **Kết hợp** tooling ngoài (Playwright) để lấy DOM — API không tự fetch trang

**Ngoài phạm vi demo:** audience, pages, events, stats, feature flags — có trong nền tảng Optimizely nhưng chưa tích hợp.

### Câu 2: AI có cải thiện thời gian làm không?

**Có về mặt quy trình** — giảm thao tác lặp trên UI Optimizely và terminal.

**Chưa đủ về chất lượng output** khi làm từ **file Excel** với **AI Cursor hiện tại**: kết quả mong muốn (đặc biệt task phức tạp như accordion) **chưa tốt**, cần chỉnh tay hoặc thử lại nhiều vòng.

**Bước tiếp theo hợp lý:** Thử nghiệm **các AI khác** trên cùng task Excel để so sánh chất lượng trước khi kết luận AI nào phù hợp cho giai đoạn production.

Project là **feasibility demo**, chưa phải sản phẩm production hoàn chỉnh.

---

## 8. Khuyến nghị bước tiếp

- [ ] **Cao** — **Benchmark AI khác** (Claude, GPT, Gemini, …) trên cùng task Excel; so sánh chất lượng code và số vòng chỉnh tay
- [ ] **Cao** — Đo thời gian thực trên 5–10 task production để có số liệu ROI
- [ ] **Cao** — Thêm bước review / diff trước apply (code cũ vs mới)
- [ ] **Trung bình** — Mở rộng excel_to_task.py cho thêm template Excel
- [ ] **Trung bình** — Checklist QA tự động (lint JS, screenshot diff)
- [ ] **Thấp** — Khảo sát Feature Experimentation API / Reporting API

---

## 9. Tài liệu kỹ thuật liên quan (trong repo)

| Tài liệu | Nội dung |
|---|---|
| docs/HUONG-DAN-SETUP.md | Cài đặt môi trường |
| docs/HUONG-DAN-SU-DUNG.md | Hướng dẫn vận hành |
| tasks/example-task.md | Demo **Luồng B** — user tự tạo .md, task CSS đơn giản |
| tasks/disney-accordion.md | Demo **Luồng A** — convert từ Excel, task accordion phức tạp |

---

## 10. Tóm tắt một dòng

> Optimizely API đủ mạnh để tự động hóa vòng đời variation code trên Web Experimentation. AI (Cursor) giúp rút ngắn quy trình nhưng **chưa cho chất lượng tốt với task từ Excel** — cần thử nghiệm AI khác. Project là demo pilot cho phần experiment, mở đường mở rộng sang các capability Optimizely khác.
