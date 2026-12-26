

## Learned: learn how make professional production grade website with mi (2026-12-21 21:32)
# Professional Production-Grade Website Architecture
## Principles: Minimalism, Performance, and Maintainability

To build a professional, production-grade website with minimal bloat, you must prioritize **semantic clarity**, **performance efficiency**, and **developer ergonomics**. The following patterns and rules serve as the core memory for the 'website' brain.

---

## 1. Core Architectural Patterns

### The "Single Source of Truth" Layout
Avoid complex component hierarchies or heavy frameworks if unnecessary. Use a flat, semantic structure.
*   **Pattern:** `header` → `main` → `footer`
*   **Rule:** All content must reside inside `<main>`. Do not nest navigation or footers inside other elements.
*   **Benefit:** Improves accessibility (keyboard navigation), SEO, and reduces DOM depth.

### The Utility-First CSS Approach
Abandon heavy CSS frameworks (like Bootstrap) unless specific enterprise needs exist.
*   **Pattern:** CSS Custom Properties (Variables) + Utility Classes.
*   **Rule:** Define design tokens (colors, spacing, typography) in a central `:root`.
*   **Benefit:** Consistent theming, reduced file size, and faster iteration.

### Separation of Concerns (Loose Coupling)
*   **HTML:** Only structure and semantics.
*   **CSS:** Only visual styling.
*   **JS:** Only logic/interactivity.
*   **Rule:** Never put business logic in HTML comments or inline styles.

---

## 2. Performance & Bloat Reduction Rules

### Critical Rendering Path Optimization
*   **Inline Critical CSS:** Move styles needed for above-the-fold content into the `<head>`. Defer the rest to `defer` or `preload`.
*   **Resource Hints:**
    *   Use `<link rel="preload">` for above-the-fold assets.
    *   Use `<link rel="prefetch">` for expected next-page assets.
    *   Use `<link rel="dns-prefetch">` for third-party CDNs.
*   **Rule:** No heavy JavaScript blocking the main thread on initial page load.

### Image & Asset Strategy
*   **Modern Formats:** Mandate **WebP** or **AVIF** with **fallback** images (PNG/SVG).
*   **Responsive Images:** Implement `srcset` and `sizes` attributes.
    *   *Example:* `src="img/photo-400.jpg" srcset="img/photo-400.jpg 400w, img/photo-800.jpg 800w, img/photo-1200.jpg 1200w"`
*   **Lazy Loading:** Apply `loading="lazy"` to all images below the fold.

### Code Minimization (Non-Negotiable)
*   **Minify:** Always minify CSS, JS, and HTML for production builds.
*   **Gzip/Brotli:** Server-side compression must be enabled.
*   **Rule:** Before deployment, run a linter (e.g., Prettier) and formatter (e.g., ESLint) to ensure no whitespace or syntax errors exist.

---

## 3. Semantic HTML & Accessibility (a11y)

### Semantic Tags
*   **Rule:** Use native HTML5 elements exclusively.
    *   `nav` for navigation, `main` for primary content, `article` for independent content, `section` for thematic grouping, `aside` for supplementary content.
    *   Avoid `<div>` unless absolutely necessary for layout (e.g., CSS Grid/Flexbox containers).

### ARIA & Screen Readers
*   **Rule:** ARIA attributes (`role`, `aria-label`, `aria-live`) are only used when native HTML cannot express the state or semantics.
*   **Focus Management:** Ensure logical tab order. Use `tabindex="0"` only when necessary (e.g., for buttons inside modals), never for reordering flow.

### Content Contrast & Readability
*   **Rule:** Ensure WCAG AA contrast ratios (4.5:1 for normal text).
*   **Typography:** Use system fonts stacks (`system-ui, -apple-system, ...`) to reduce render-blocking network requests. Avoid custom font loading unless critical for branding, using `font-display: swap`.

---

## 4. Development Workflow Patterns

### Build System
*   **Pattern:** Use a modular build tool (Vite, Webpack, or Rollup) to manage dependencies.
*   **Rule:** Dependencies must be tree-shakeable. Avoid side-effect-heavy libraries.

### Version Control & Branching
*   **Git Flow:**
    *   `main`: Production-ready code.
    *   `develop`: Integration branch.
    *   `feature/*`: New features (e.g., `feature/new-login-page`).
    *   `hotfix/*`: Urgent production fixes.
*   **Rule:** Never push directly to `main`. Require Pull Requests (PRs) with automated testing.

### Testing Strategy
*   **Unit Tests:** Test logic and utility functions (Jest/Vitest).
*   **E2E Tests:** Test critical user journeys (Playwright/Cypress).
*   **Rule:** CI pipeline must fail if test coverage drops or tests fail.

---

## 5. Security Best Practices

### Content Security Policy (CSP)
*   **Rule:** Define a strict CSP header to prevent XSS attacks.
    *   *Header:* `Content-Security-Policy: default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.example.com; ...`
*   **Exception:** Only allow `unsafe-inline` if absolutely necessary for legacy JS; otherwise, use integrity hashes.

### Dependency Scanning
*   **Pattern:** Run automated security scans on every PR.
*   **Tools:** Snyk, Dependabot, or `npm audit`.
*   **Rule:** No dependency with known CVEs (Common Vulnerabilities and Exposures) goes to production.

### Input Sanitization
*   **Rule:** Never trust user input. Use parameterized queries for databases and sanitized output for HTML rendering.

---

## 6. Maintenance & Scalability

### Documentation
*   **Rule:** Maintain a `README.md` in every major module.
*   **API Docs:** Use tools like Swagger (OpenAPI) or Redoc if exposing an API.

### Monitoring & Observability
*   **Logging:** Use structured JSON logging (e.g., Winston, Pino). Avoid verbose console logs in production.
*   **Monitoring:** Integrate tools like Sentry (errors), New Relic/RUM (performance), or Google Analytics 4 (behavior).
*   **Rule:** All critical paths should have error tracking enabled.

### Backup & Disaster Recovery
*   **Rule:** Implement automated daily backups for all user data.
*   **Rule:** Document the restoration procedure for any data loss scenario.
