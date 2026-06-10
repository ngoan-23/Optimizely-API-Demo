---
optimizely_project_id: 26750200786
experiment_id:
variation_id:
publish: false
target_url: https://www.balocco.info/recruit/
device: SP
---

# Workflow

## 1. Create Experiment

Name: Test API (Create Experiment - 1)

## 2. Configure Activation

Name: 採用ページ

## 3. Configure Audiences

Name: SP（1080px未満）

## 4. Create Metrics

Type: Overall Revenue

## 5. Create or Update Variations

Variation name: Variation #1

---

# Task: Balocco Recruit Page

## Variation #1

### Target

The 5th `section.content__wrapper` on the page.

### Requirements

- For each `<h3 class="content__subhead">`, convert it into an accordion header.
- The accordion content is the corresponding `<ul class="list-disc mgnb2">` immediately following that `h3`.
- All accordions collapsed by default.
- Click/tap header toggles expand/collapse.
- Keep all existing content and ordering unchanged.

## Variation #2

### Target

The 4th `section.content__wrapper` on the page.

### Requirements

- For each `<p class="mgnb2">`, display only the first two lines.
- Content exceeding two lines hidden with `...`.
- Click/tap expands full content; tap again collapses if feasible.
- Keep original content unchanged; only modify presentation.
