import { ref, computed } from 'vue'

// Below this width the sidebar is always icons-only and the toggle is hidden.
// Matches the breakpoint in the sidebar CSS.
const COMPACT_QUERY = '(max-width: 1023px)'
const STORAGE_KEY = 'sidebar-collapsed'

// The user's own choice, persisted across reloads. Module-level so every
// component shares one state, like useFilters.js.
const savedChoice = localStorage.getItem(STORAGE_KEY) === 'true'
const userCollapsed = ref(savedChoice)

// Whether the viewport is currently narrow enough to force compact mode.
const mql = window.matchMedia(COMPACT_QUERY)
const isCompact = ref(mql.matches)
mql.addEventListener('change', (event) => {
  isCompact.value = event.matches
})

// Override rule: on narrow screens the sidebar is icons-only regardless of the
// saved choice. The saved choice itself is not changed, so widening the window
// restores the user's preference instead of losing it.
const collapsed = computed(() => isCompact.value || userCollapsed.value)

export function useSidebar() {
  const toggle = () => {
    // Toggling is ignored in compact mode because the button is hidden there.
    if (isCompact.value) return
    userCollapsed.value = !userCollapsed.value
    localStorage.setItem(STORAGE_KEY, String(userCollapsed.value))
  }

  return {
    collapsed,
    isCompact,
    toggle
  }
}
