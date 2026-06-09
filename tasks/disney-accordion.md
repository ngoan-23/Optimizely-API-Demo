---
experiment_id: 6532118247899136
variation_id: 6390459791048704
publish: false
source_excel: tasks/disney-accordion.xlsx
source_sheet: 1.要求仕様書画面イメージ
target_url: https://www.jcb.co.jp/promotion/ordercard/disneycard_jcb/
device: SP
product: ディズニー★JCBカード
page: ディズニーLP
---

# Task specification

> **Duyệt file này** trước khi tiếp tục. Khi đã OK, kéo file `.md` vào chat.

## 1. Tóm tắt task

**Mục tiêu:** Trên LP **ディズニー★JCBカード** (SP), thay đổi hành vi link
「**詳細はこちら**」từ chuyển trang ngoài sang **accordion inline**.
**Kết quả mong muốn:** Hiển thị nội dung chi tiết campaign (CP) ngay trên trang LP.

## 2. Trang đích (bối cảnh)

| Thuộc tính | Giá trị |
|---|---|
| URL | `https://www.jcb.co.jp/promotion/ordercard/disneycard_jcb/` |
| Tên trang | ディズニーLP |
| Sản phẩm / 商材 | ディズニー★JCBカード |
| Thiết bị | SP |
| Optimizely Page ID | `5154618729037824` |
| Optimizely Page name | ディズニー新LP |
| Audience | SP（1080px未満：screen） |
| Breakpoint | 1080px |
| URL match | Simple Match |

## 3. Vị trí trên trang

- **Khu vực:** Section「その他キャンペーン」`#other-campaign` (cuối LP, sau `#campaign-detail`, trước `#flow`)
- **Vị trí scroll:** Cuối LP, sau section campaign detail (`#campaign-detail`), trước section đăng ký (`#flow`)
- **Section ID gợi ý:** `#other-campaign` / class `.other-campaign`
- **Heading section:** 「その他キャンペーン」
- **Nội dung xung quanh:** Banner campaign (JCB MAGICAL…), block ngày「キャンペーン期間」, rồi link trigger

## 4. Element mục tiêu

| Thuộc tính | Chi tiết |
|---|---|
| Loại element | Link `<a>` — trigger có text hiển thị trên UI |
| Text hiển thị (trigger) | `詳細はこちら` |
| Selector gợi ý (ưu tiên) | `section.other-campaign a.other-campaign__link` |
| Selector dự phòng | `.other-campaign__detail .other-campaign__link` |
| Container cha | `.other-campaign__detail` trong `section.other-campaign` |
| Text phải khớp chính xác | `詳細はこちら` (loại bỏ whitespace khi so sánh JS) |
| Trạng thái Control | `<a href="..." target="_blank">` — external link |
| Element **không** sửa | `.campaign-detail__accordion`, `#campaign` CTA khác, link「詳しくはこのページの後半で」 |

## 5. Hành vi thay đổi

### Control (hiện tại)
- User click link/nút có text「詳細はこちら」 → chuyển sang trang chi tiết CP bên ngoài (external link, `target="_blank"`)

### Variation (sau khi apply)
- User click「詳細はこちら」 → **không** chuyển trang ngay; mở **accordion** ngay bên dưới để xem tóm tắt CP (banner, thời gian campaign, link sang trang chi tiết đầy đủ)

### Chi tiết implementation
- Chặn `event.preventDefault()` trên click trigger
- Gắn `role="button"`, `aria-expanded`, `aria-controls` cho accessibility
- Inject panel accordion ngay sau trigger (trong `.other-campaign__detail`)
- Panel chứa: alt text banner, clone block ngày campaign, link「キャンペーン詳細ページを見る」→ URL gốc của `<a>`
- Toggle class `is-accordion-open` trên `section.other-campaign` khi mở
- Chỉ chạy 1 lần (guard nếu đã có `.optimizely-campaign-accordion`)

## 6. Yêu cầu gốc từ Excel

- **(VI)** Khi click “Xem chi tiết tại đây”, accordion sẽ mở ra để có thể xác nhận nội dung chi tiết của campaign.
- **(JA)** 詳細はこちらをクリックするとアコーディオンが開いてCP詳細内容を確認することができる

## 7. Ghi chú bổ sung (sheet 施策)

- 詳しくはこちらを押下すると、各CPの詳細コンテンツに遷移

## 8. Thông tin Optimizely

| Key | Value |
|---|---|
| experiment_id | `6532118247899136` |
| variation_id | `6390459791048704` |
| publish | `false` |

## 9. Bước tiếp theo (sau khi duyệt)

1. Kéo file `.md` này vào chat
2. Cursor tự `prepare` → tạo `dom.html`, `element-map.md`
3. **Xác nhận** selector trong `element-map.md` + `dom.html` khớp mục 3–4 ở trên
4. Sinh `variation.js` / `variation.css` → `apply`

**Không apply** nếu element-map trỏ sang selector khác mục 4 mà không có lý do rõ ràng.
