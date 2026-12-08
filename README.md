# Frontend — Next.js + TypeScript

## Setup (from `frontend/`)
    npm install
    copy .env.local.example .env.local
    npm run dev

Open http://localhost:3000. The backend must be running on port 8000
(`uvicorn app.main:app --reload --port 8000` from `backend/`).

## Structure
    app/layout.tsx        sidebar shell, fonts, global CSS
    app/page.tsx          overview — field cross-section, live module status
    app/crop|disease|yield|price/page.tsx
    components/           Sidebar, FieldSection, Combobox, Field, Notice
    lib/api.ts            typed fetch wrappers, ApiError with FastAPI's detail
    types/predictions.ts  request/response interfaces mirroring the Pydantic schemas

## Notes
- Every page degrades gracefully: if a model isn't loaded the backend returns
  503 and the page shows what to do about it rather than crashing.
- The market price selects are filterable text inputs (datalist), because the
  market encoder holds thousands of names.
- Deploying to Vercel later: set NEXT_PUBLIC_API_URL to the deployed backend URL
  and add that origin to the CORS list in backend/app/main.py.
"# Agriculture-AI-Decision-Support" 
