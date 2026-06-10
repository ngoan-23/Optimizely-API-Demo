---
optimizely_project_id: 26750200786
experiment_id: 6600808700051456
variation_id: 6678955260903424
publish: false
---

# Workflow

## 1. Create Experiment

Name: Workflow MD Test

## 2. Configure Activation

Mode: new
Name: Workflow Test Page
Target URL: https://example.com/workflow-test

## 3. Configure Audiences

Mode: new
Name: Workflow SP Test
Type: Custom Javascript
Condition:
screen.width < 1080

## 4. Create Metrics

Type: Overall Revenue

## 5. Create or Update Variations

Variation name: Variation #1

---

# Task: Placeholder CSS test

Target:
- `body`

Changes:
- Add a visible border for testing

Constraints:
- Prefer CSS only

Success:
- Border visible on page
