# QuickBasket Support Desk Frontend

React + Vite staff workspace for the QuickBasket Support Copilot. It talks only to the FastAPI backend.

## Run

Start the backend from the project root:

```bash
uv run uvicorn copilot.api:app --reload
```

Then start the frontend:

```bash
cd frontend
npm install
npm run dev
```

The dev server runs at `http://localhost:5173`. It reads the API base URL from `VITE_API_URL` and defaults to `http://localhost:8000`.

## Build

```bash
npm run build
npm run preview
```

## What the desk does

- Customer chat on the left sends `POST /chat` with the active thread ID. Refund requests appear as an amber approval slip and pause the composer until staff decide.
- Staff desk on the right shows waiting refunds, paid refunds, tickets and the log summary. Each waiting refund needs a staff reason before Approve refund or Reject refund calls `POST /approve`.
- New chat starts a fresh thread ID but leaves other threads waiting in the desk queue.
- Loading, empty, error and retry states are built for every desk view. Focus rings, keyboard tabs, live regions, 44px targets and reduced-motion rules are included.

## Notes

- `frontend/src/styles.css` is the source of truth for design tokens.
- Tests are covered by the backend pytest suite and the Vite production build; there is no separate frontend test runner.
