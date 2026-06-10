# Element map (Excel text × DOM)

Dùng file này để xác định đúng element từ text Excel + DOM trước khi sinh code.

Target URL: `https://www.balocco.info/recruit/`

## Search terms (chỉ từ yêu cầu Excel)

- `content__subhead`
- `list-disc mgnb2`
- `mgnb2`
- `採用ページ`
## Khớp trong DOM (xếp theo độ tin cậy)

### Match 1: `content__subhead` (score 15)
- Selector gợi ý: `.content__subhead, h3.content__subhead`
- Tag: `<h3 class="content__subhead">`
- Snippet: `/h2> <p> 私たちは、ただ作るだけではなく、品質を保ちながら継続的に改善できる開発を大切にしています。<br> そのために、日々の開発の進め方や、チームでの関わり方にも共通の考え方があります。 </p> <h3 class="content__subhead">品質を大切にする</h3> <p class="mgnb2"> コーディング規約の遵守、コードレビュー、テスト実施、静的解析などを通じて、品質を担保する開発を行っています。<br> 属人的になりすぎない、再現性のある開発体制を重視しています。`

### Match 2: `content__subhead` (score 15)
- Selector gợi ý: `.content__subhead, h3.content__subhead`
- Tag: `<h3 class="content__subhead">`
- Snippet: `<p class="mgnb2"> コーディング規約の遵守、コードレビュー、テスト実施、静的解析などを通じて、品質を担保する開発を行っています。<br> 属人的になりすぎない、再現性のある開発体制を重視しています。 </p> <h3 class="content__subhead">短いサイクルで改善する</h3> <p class="mgnb2"> 短い単位で開発と振り返りを重ねながら、チームで認識を揃えて進めています。<br> 見積りや進捗確認、週次の振り返りを通じて、改善し続ける進め方を実践しています。 </p>`

### Match 3: `mgnb2` (score 15)
- Selector gợi ý: `.mgnb2, p.mgnb2`
- Tag: `<p class="mgnb2">`
- Snippet: `ら継続的に改善できる開発を大切にしています。<br> そのために、日々の開発の進め方や、チームでの関わり方にも共通の考え方があります。 </p> <h3 class="content__subhead">品質を大切にする</h3> <p class="mgnb2"> コーディング規約の遵守、コードレビュー、テスト実施、静的解析などを通じて、品質を担保する開発を行っています。<br> 属人的になりすぎない、再現性のある開発体制を重視しています。 </p> <h3 class="content__subhea`

### Match 4: `mgnb2` (score 15)
- Selector gợi ý: `.mgnb2, p.mgnb2`
- Tag: `<p class="mgnb2">`
- Snippet: `、静的解析などを通じて、品質を担保する開発を行っています。<br> 属人的になりすぎない、再現性のある開発体制を重視しています。 </p> <h3 class="content__subhead">短いサイクルで改善する</h3> <p class="mgnb2"> 短い単位で開発と振り返りを重ねながら、チームで認識を揃えて進めています。<br> 見積りや進捗確認、週次の振り返りを通じて、改善し続ける進め方を実践しています。 </p> <h3 class="content__subhead">テストと改善`

### Match 5: `list-disc mgnb2` (score 5)
- Selector gợi ý: `.list-disc, .mgnb2, ul.list-disc`
- Tag: `<ul class="list-disc mgnb2">`
- Snippet: `t__head--recruit josefin">Support Systems for Engineers<span>エンジニアを支える制度・取り組み</span></h2> <h3 class="content__subhead">柔軟に働ける制度</h3> <ul class="list-disc mgnb2"> <li>フルリモート勤務可</li> <li>フレックスタイム制（コアタイム 10:00〜14:00）</li> <li>制度上コアタイムを設けていますが、実質的に柔軟に稼働している社員も多数います</li> <li>リモートワークに`

### Match 6: `list-disc mgnb2` (score 5)
- Selector gợi ý: `.list-disc, .mgnb2, ul.list-disc`
- Tag: `<ul class="list-disc mgnb2">`
- Snippet: `ムを設けていますが、実質的に柔軟に稼働している社員も多数います</li> <li>リモートワークに必要なPCの貸与あり</li> </ul> <h3 class="content__subhead">働き続けやすい環境</h3> <ul class="list-disc mgnb2"> <li>年間休日120日以上</li> <li>完全週休2日制（土・日）</li> <li>祝日休暇</li> <li>5日以上の連続休暇取得可能</li> <li>有給休暇の取得を積極的に推奨</li>`

## Quy trình bắt buộc cho Cursor

1. **Đọc đề xuất + match list** — chọn element có text/selector khớp yêu cầu.
2. **Đọc `dom.html`** — xác nhận cấu trúc HTML quanh element đó.
3. **Chỉ sửa element đã xác định** — ghi rõ selector trong code.
4. Sinh `variation.js` / `variation.css`.

## Scope class (bắt buộc)

- Class cha: `otp-5243165242818560` (`otp-{experiment_id}`)
- JS: thêm `otp-5243165242818560` lên **block cha** đang chỉnh
- CSS: mọi selector phải bắt đầu từ `.otp-5243165242818560`
- Mục đích: tránh ảnh hưởng nội dung gốc hoặc vùng khác trên trang
