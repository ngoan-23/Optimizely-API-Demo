# Element map (Excel text × DOM)

Dùng file này để xác định đúng element từ text Excel + DOM trước khi sinh code.

Target URL: `https://www.balocco.info/recruit/`

## Search terms (chỉ từ yêu cầu Excel)

- `otp-6638823294107648`
- `__tên-modifier`
- `__`
- `_v1`
- `バロッコの開発文化`
## Khớp trong DOM (xếp theo độ tin cậy)

### Match 1: `バロッコの開発文化` (score 15)
- Tag: `<span>バロッコの開発文化</span>`
- Snippet: `tion> <section class="content__wrapper lazy show"> <div class="inner"> <h2 class="content__head content__head--recruit josefin">Culture<span>バロッコの開発文化</span></h2> <p> 私たちは、ただ作るだけではなく、品質を保ちながら継続的に改善できる開発を大切にしています。<br> そのために、日々の開発の進め方や、チームでの関わり方にも共通の考え方があります。 </p> <h3`

### Match 2: `__` (score 10)
- Selector gợi ý: `.header__logo, p.header__logo`
- Tag: `<p class="header__logo">`
- Snippet: `emes/balocco/img/android-chrome-192x192.png"> </head> <body ontouchstart=""> <header class=""> <div class="inner"> <p class="header__logo"> <a href="/"> <img src="https://www.balocco.info/wp-content/themes/balocco/img/logo.svg" alt="Balocco"> </a> </p> <`

### Match 3: `__` (score 10)
- Selector gợi ý: `.content__catch, p.content__catch`
- Tag: `<p class="content__catch">`
- Snippet: `><a href="/">Top</a></li> <li>Recruit</li> </ul> <section class="content__wrapper lazy show"> <div class="inner"> <p class="content__catch"> 全国どこからでも働ける、成長できる環境づくり </p> <p> バロッコは、品質を大切にしながら、エンジニアが無理なく成長し続けられる環境づくりに取り組んでいます。<br> フルリモートと柔軟な働き方のもとで、全国の`

## Quy trình bắt buộc cho Cursor

1. **Đọc đề xuất + match list** — chọn element có text/selector khớp yêu cầu.
2. **Đọc `dom.html`** — xác nhận cấu trúc HTML quanh element đó.
3. **Chỉ sửa element đã xác định** — ghi rõ selector trong code.
4. Sinh `variation.js` / `variation.css`.

## Scope class (bắt buộc)

- Class cha: `otp-6638823294107648` (`otp-{experiment_id}`)
- JS: thêm `otp-6638823294107648` lên **block cha** đang chỉnh
- CSS: mọi selector phải bắt đầu từ `.otp-6638823294107648`
- Mục đích: tránh ảnh hưởng nội dung gốc hoặc vùng khác trên trang
