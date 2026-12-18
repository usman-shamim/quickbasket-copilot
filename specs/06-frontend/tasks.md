# Tasks: Frontend (React + Vite)

- Plan: specs/06-frontend/plan.md

> Each task takes 30 minutes or less. Tick [x] only when the check passes.

- [x] 1 (F1): Scaffold React + Vite app in frontend/ with npm scripts and API base | Files: frontend/package.json, frontend/vite.config.js, frontend/index.html, frontend/src/main.jsx | Done when: `npm run build` works.
- [x] 2 (F2, F3, F4): Build API module and workspace state/chat/approval/desk logic | Files: frontend/src/api.js, frontend/src/App.jsx | Done when: chat, approval and desk data flows match the API contract.
- [x] 3 (F2 to F7): Build chat console, approval slip, staff desk, records tabs and design tokens/styles | Files: frontend/src/components/*.jsx, frontend/src/styles.css | Done when: all states render and build passes.
- [x] 4 (F5, F6, F7): Verify keyboard, focus, live regions, reduced motion, 320/375/1440 responsive layout | Files: frontend/src/styles.css, frontend/src/components/*.jsx | Done when: build passes and browser checks show no overflow.
- [x] 5 (F7): Write design system files and run design check script | Files: .commandcode/design/design-system.md, .commandcode/design/design-system.html | Done when: check passes with no FAIL inside scope.
- [x] 6 (F1, F4): Write frontend README, update root README and .gitignore | Files: frontend/README.md, README.md, .gitignore | Done when: docs match scripts and endpoints.
- [x] Last: Run `npm run build`, smoke the app against the API, tick tasks, set spec Done | Done when: build passes and tasks/spec agree.
