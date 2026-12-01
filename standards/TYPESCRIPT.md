# Standard: TypeScript & Frontend Engineering (React, Vite, ESLint)

## 1. Tooling & Architecture
- **Language**: TypeScript 5.x with strict mode enabled (`"strict": true` in `tsconfig.json`).
- **Framework**: React / Next.js / Vite.
- **Linting & Formatting**: ESLint (with `@typescript-eslint`), Prettier.
- **Testing**: Vitest / Jest, React Testing Library.

## 2. Component Design & Best Practices
- **Functional Components**: Use standard functional components with explicit props interfaces. Avoid `React.FC` when defining standard props.
- **Type Safety**:
  - Forbid `any` type annotations; use `unknown` with type guards or generics when types are dynamic.
  - Export types/interfaces alongside components or in dedicated `types/` modules.
- **State Management**:
  - Keep state localized to the lowest possible component tree node.
  - Use custom hooks to isolate business logic, API requests, and side effects from presentation components.

## 3. Modern Web Platform Standards (`GoogleChrome/modern-web-guidance`)
- Before writing HTML, CSS, or client-side DOM/UI code (dialogs, popovers, tooltips, tables, forms, scroll animations, dark mode, INP performance), consult **Modern Web Guidance** so agents use native platform capabilities instead of bloated JS or legacy polyfills:
  ```bash
  npx -y modern-web-guidance@latest search "<2-5 word query>"
  npx -y modern-web-guidance@latest retrieve "<guide-id>"
  ```
- Prefer native Baseline browser features (`<dialog>`, Popover API, Anchor Positioning, CSS Container Queries, `oklch()`, View Transitions, `:user-invalid`, `scheduler.yield`) with lightweight fallbacks.
- Install globally for coding agents when working on frontend projects:
  ```bash
  npx -y modern-web-guidance@latest install
  ```

## 4. Localization (i18n) Usage
- Never write raw strings in JSX/TSX elements.
- Use established hooks (e.g. `const { t } = useTranslation();`) for all rendered text:
  ```tsx
  // Good:
  <button onClick={handleSave}>{t("common.save")}</button>

  // Forbidden:
  <button onClick={handleSave}>Save</button>
  ```
- Ensure dynamic variables use interpolation: `t("greeting.hello", { name: user.name })`.

## 5. Verification Checklist
Before committing TypeScript / Web UI code:
```bash
npm run lint # or npx eslint .
npm run type-check # or npx tsc --noEmit
npm run test # or npx vitest run
make web-audit # or npx -y modern-web-guidance@latest legacy-scan .
```
