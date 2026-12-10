---
name: vue-component-review
description: Analyze Vue 3 component structure in client/src and report performance problems and code-reuse opportunities, ranked by impact with file and line references. Use when asked to review, audit, optimize or refactor Vue components, find duplicated markup, styles or logic, or check rendering performance. Read-only by default; does not edit .vue files.
---

# Vue Component Review

Analyze the Vue 3 frontend in `client/src` and report two things: where rendering or data flow is wasteful, and where code is duplicated and could be shared. This skill reports. It does not change code.

## Scope

- Default target: `client/src/views/*.vue`, `client/src/components/*.vue`, `client/src/App.vue`.
- If the user names a file or folder, limit the review to that.
- Skip `Backlog.vue` unless asked: it is not routed in `client/src/main.js`.
- Read the files you cite. Do not report from memory or from names alone.

## Editing rule

This repo's `CLAUDE.md` requires that any creation or significant change to a `.vue` file goes to the vue-expert agent. So this skill never edits `.vue` files. If the user asks for fixes after the report, hand the findings to vue-expert with file, line and the intended change. Non-`.vue` changes (such as a new composable in `client/src/composables/`) can be made directly.

## Procedure

1. **Inventory.** Glob the target `.vue` files. For each, note the approximate size and the role (view, component, modal, shell).
2. **Gather signals.** Use Grep with line numbers over the target files for the patterns in the checklists below. Read the matching regions, not whole files, unless a file is small.
3. **Verify each candidate** by reading the surrounding code. Drop anything that is intentional or already handled (for example, a `v-for` key that is a stable id).
4. **Rank** by impact: correctness or user-visible cost first, then rendering cost, then reuse. Keep only findings you can explain with a concrete example.
5. **Report** in the format at the end.

## Performance checklist

- **Expensive work in the template.** Function calls in `{{ }}` or `v-for` / `v-if` bindings that do filtering, sorting or formatting over large arrays. Move to a `computed`. Note that a `computed` caches, a method does not.
- **Methods used where computed belongs.** A method that derives data from reactive state and is called from the template on every render.
- **Unstable `v-for` keys.** `:key="index"` or a missing key on lists that can be reordered or filtered. Prefer `sku`, `id` or `month`, which this codebase already uses.
- **Deep watchers.** `watch(..., { deep: true })` on large arrays or objects where a targeted getter would do.
- **Large data held in reactive form.** Big raw datasets in `ref` when they are only read, not mutated. Note that `shallowRef` or a plain constant may be enough.
- **Repeated fetches.** The same endpoint called from several components or on every filter change without debounce or caching. Check `client/src/api.js` callers.
- **Missing cleanup.** `setInterval`, `setTimeout`, `addEventListener`, `matchMedia` listeners or `watch` set up in `onMounted` or `setup` with no matching teardown in `onBeforeUnmount` or `onUnmounted`.
- **Heavy inline SVG or charts recomputed.** Chart geometry recalculated in a method on each render instead of a computed.
- **`v-if` vs `v-show`.** `v-if` used to toggle something that flips often and is expensive to build, or `v-show` used on something that is rarely shown and expensive.
- **Route-level code splitting.** Views imported eagerly in `client/src/main.js` that could use `() => import(...)`. Report as a suggestion, since the bundle is small.
- **Watchers that could be computeds.** A `watch` that only assigns a value derived from other refs.

## Code reuse checklist

- **Duplicated markup.** The same block of template repeated in two or more files or twice in one file (for example a KPI card, a status badge, a table header with sort). Suggest a shared component with the props it would need.
- **Duplicated logic.** The same formatting, filtering, date handling or fetch-and-loading pattern in several components. Suggest a composable in `client/src/composables/`, following the module-level pattern used by `useFilters.js` and `useSidebar.js`.
- **Duplicated styles.** Identical or near-identical CSS rules in several `<style>` blocks. Check whether the rule already exists in the global block of `client/src/App.vue` or in `client/src/styles/tokens.css`.
- **Hard-coded values that have tokens.** Hex colors, radii or shadows in a view that match a variable in `tokens.css`. Note: chart series colors are intentionally kept as hex with a comment; do not flag those.
- **Hard-coded text.** User-visible strings not passed through `t()` from `useI18n`, in views that are otherwise translated. Mention the matching key in `client/src/locales/en.js` and `ja.js` if one exists.
- **Duplicate helpers.** Local copies of functions that already exist in another file, such as currency or percent formatting.

## Conventions to respect (do not flag these)

- Components use the Options-style `export default { setup() }` pattern in most files; `SidebarNav.vue` uses `<script setup>`. Both are accepted. Do not report the mix as a problem.
- Comments that explain non-obvious logic are required by project policy. Do not flag them as noise.
- No emojis in the UI.
- Chart series hex values under `.dashboard` and `Spending.vue` are deliberate.

## Output format

Start with a one-paragraph summary: how many files were reviewed and the number of findings per category.

Then a table or list of findings, most important first. Each finding has:

- **Where**: `path/to/File.vue:line`
- **Category**: `performance` or `reuse`
- **Impact**: `high`, `medium` or `low`, with a short reason
- **Finding**: what is wrong, with the actual code or a short quote
- **Suggestion**: the smallest change that fixes it, and which agent or file it touches (for example "new `client/src/composables/useCurrency.js`, then vue-expert for the views")

End with:

- Findings you checked and decided not to report, with the reason, if any were close calls.
- Any area you did not review, and why.

Do not pad the report. If the code is clean in a category, say so in one line.
