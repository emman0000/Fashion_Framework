# React + Vite

This template provides a minimal setup to get React working in Vite with HMR and some Oxlint rules.

Currently, two official plugins are available:

- [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react) uses [Oxc](https://oxc.rs)
- [@vitejs/plugin-react-swc](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react-swc) uses [SWC](https://swc.rs/)

## React Compiler

The React Compiler is not enabled on this template because of its impact on dev & build performances. To add it, see [this documentation](https://react.dev/learn/react-compiler/installation).

## Expanding the Oxlint configuration

If you are developing a production application, we recommend using TypeScript with type-aware lint rules enabled. Check out the [TS template](https://github.com/vitejs/vite/tree/main/packages/create-vite/template-react-ts) for information on how to integrate TypeScript and Oxlint's TypeScript related rules in your project.


## STOCKLINE frontend access gate

The frontend includes a lightweight login screen. Configure `VITE_STOCKLINE_USERNAME` and
`VITE_STOCKLINE_PASSWORD` in `frontend/.env.local` (copy from `.env.example`) for a local demo.
These Vite variables are bundled into browser code and are inspectable by users. This is only
a UI access gate, **not security**. Do not deploy confidential business data behind it as the
only protection. Real access control requires authentication enforced by the backend or hosting
layer; the backend was intentionally not changed in this frontend-only update.

The login persists only for the current browser tab via `sessionStorage`. Use the Log Out
control in the top bar to end that session.
