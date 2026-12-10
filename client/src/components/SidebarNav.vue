<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useI18n } from '../composables/useI18n'
import { useSidebar } from '../composables/useSidebar'

const { t } = useI18n()
const { collapsed, isCompact, toggle } = useSidebar()
const route = useRoute()

const items = [
  { to: '/', key: 'overview', icon: 'overview' },
  { to: '/inventory', key: 'inventory', icon: 'inventory' },
  { to: '/orders', key: 'orders', icon: 'orders' },
  { to: '/spending', key: 'finance', icon: 'finance' },
  { to: '/demand', key: 'demandForecast', icon: 'demand' },
  { to: '/reports', key: 'reports', icon: 'reports' },
  { to: '/restocking', key: 'restocking', icon: 'restocking' }
]

const links = computed(() =>
  items.map(item => ({
    ...item,
    label: t(`nav.${item.key}`),
    active: route.path === item.to
  }))
)
</script>

<template>
  <aside class="sidebar" :class="{ 'is-collapsed': collapsed }">
    <div v-show="!collapsed" class="logo-block">
      <h1 class="company">{{ t('nav.companyName') }}</h1>
      <span class="subtitle">{{ t('nav.subtitle') }}</span>
    </div>

    <nav :aria-label="t('nav.primary')" class="nav">
      <ul class="nav-list">
        <li v-for="link in links" :key="link.to">
          <router-link
            :to="link.to"
            class="nav-link"
            :class="{ 'is-active': link.active }"
            :aria-label="link.label"
          >
            <svg
              class="icon"
              viewBox="0 0 24 24"
              width="24"
              height="24"
              fill="none"
              stroke="currentColor"
              stroke-width="1.8"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <template v-if="link.icon === 'overview'">
                <rect x="3" y="3" width="7" height="7" rx="1" />
                <rect x="14" y="3" width="7" height="7" rx="1" />
                <rect x="3" y="14" width="7" height="7" rx="1" />
                <rect x="14" y="14" width="7" height="7" rx="1" />
              </template>
              <template v-else-if="link.icon === 'inventory'">
                <path d="M21 8 12 3 3 8v8l9 5 9-5V8Z" />
                <path d="m3 8 9 5 9-5" />
                <path d="M12 13v8" />
              </template>
              <template v-else-if="link.icon === 'orders'">
                <rect x="5" y="4" width="14" height="17" rx="2" />
                <path d="M9 4V3h6v1" />
                <path d="M9 10h6M9 14h6M9 18h4" />
              </template>
              <template v-else-if="link.icon === 'finance'">
                <ellipse cx="12" cy="6" rx="8" ry="3" />
                <path d="M4 6v6c0 1.7 3.6 3 8 3s8-1.3 8-3V6" />
                <path d="M4 12v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6" />
              </template>
              <template v-else-if="link.icon === 'demand'">
                <path d="m3 17 6-6 4 4 8-8" />
                <path d="M15 7h6v6" />
              </template>
              <template v-else-if="link.icon === 'reports'">
                <path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8l-5-5Z" />
                <path d="M14 3v5h5" />
                <path d="M9 13h6M9 17h6" />
              </template>
              <template v-else>
                <path d="M20 11a8 8 0 0 0-14.5-4.5L4 8" />
                <path d="M4 3v5h5" />
                <path d="M4 13a8 8 0 0 0 14.5 4.5L20 16" />
                <path d="M20 21v-5h-5" />
              </template>
            </svg>
            <span class="label">{{ link.label }}</span>
            <span v-if="collapsed" class="tooltip" role="tooltip" aria-hidden="true">{{ link.label }}</span>
          </router-link>
        </li>
      </ul>
    </nav>

    <button
      v-if="!isCompact"
      type="button"
      class="toggle"
      :aria-expanded="!collapsed"
      :aria-label="collapsed ? t('nav.expand') : t('nav.collapse')"
      @click="toggle"
    >
      <svg
        class="icon toggle-icon"
        viewBox="0 0 24 24"
        width="24"
        height="24"
        fill="none"
        stroke="currentColor"
        stroke-width="1.8"
        stroke-linecap="round"
        stroke-linejoin="round"
        aria-hidden="true"
      >
        <path d="m11 7-5 5 5 5" />
        <path d="m18 7-5 5 5 5" />
      </svg>
      <span class="label">{{ collapsed ? t('nav.expand') : t('nav.collapse') }}</span>
    </button>
  </aside>
</template>

<style scoped>
.sidebar {
  position: fixed;
  top: 0;
  left: 0;
  bottom: 0;
  z-index: 100;
  width: var(--sidebar-w);
  background: var(--slate-900);
  color: var(--slate-400);
  font-family: var(--font-ui);
  display: flex;
  flex-direction: column;
  padding: 1rem 0.75rem;
  transition: width var(--transition-layout);
}

.sidebar.is-collapsed {
  width: var(--sidebar-w-collapsed);
}

.logo-block {
  padding: 0.5rem 0.75rem 1.25rem;
  min-height: 4.25rem;
  overflow: hidden;
}

.company {
  font-size: 1.125rem;
  font-weight: 700;
  line-height: 1.25;
  color: var(--slate-100);
  letter-spacing: -0.02em;
  overflow-wrap: anywhere;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.subtitle {
  display: block;
  margin-top: 0.25rem;
  font-size: 0.75rem;
  color: var(--slate-400);
  overflow-wrap: anywhere;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.nav {
  flex: 1;
  overflow-y: auto;
}

.nav-list {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.nav-link,
.toggle {
  position: relative;
  display: flex;
  align-items: center;
  gap: 0.75rem;
  width: 100%;
  padding: 0.625rem 0.75rem;
  border: 0;
  border-radius: var(--radius-md);
  background: transparent;
  color: var(--slate-400);
  font: inherit;
  font-size: 0.938rem;
  font-weight: 500;
  text-align: left;
  text-decoration: none;
  cursor: pointer;
  transition: background-color 0.15s ease, color 0.15s ease;
}

.nav-link:hover,
.toggle:hover {
  background: rgba(148, 163, 184, 0.12);
  color: var(--slate-100);
}

.nav-link.is-active {
  background: rgba(96, 165, 250, 0.14);
  color: var(--accent-on-dark);
}

.nav-link.is-active::before {
  content: '';
  position: absolute;
  left: 0;
  top: 0.5rem;
  bottom: 0.5rem;
  width: 3px;
  border-radius: 0 3px 3px 0;
  background: var(--accent-on-dark);
}

.nav-link:focus-visible,
.toggle:focus-visible {
  outline: 2px solid var(--accent-on-dark);
  outline-offset: 2px;
}

.icon {
  flex-shrink: 0;
}

.label {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.toggle {
  margin-top: 0.75rem;
  border-top: 1px solid rgba(148, 163, 184, 0.16);
  border-radius: var(--radius-md);
}

.toggle-icon {
  transition: transform var(--transition-layout);
}

.is-collapsed .toggle-icon {
  transform: rotate(180deg);
}

/* Collapsed: icons only, label visually hidden, tooltip on hover/focus */
.is-collapsed .nav-link,
.is-collapsed .toggle {
  justify-content: center;
  padding-left: 0;
  padding-right: 0;
}

.is-collapsed .label {
  position: absolute;
  width: 1px;
  height: 1px;
  margin: -1px;
  padding: 0;
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
}

.tooltip {
  position: absolute;
  left: calc(100% + 0.75rem);
  top: 50%;
  transform: translateY(-50%);
  padding: 0.375rem 0.625rem;
  border-radius: var(--radius-sm);
  background: var(--slate-800);
  color: var(--slate-100);
  box-shadow: var(--shadow-pop);
  font-size: 0.813rem;
  font-weight: 500;
  white-space: nowrap;
  pointer-events: none;
  opacity: 0;
  visibility: hidden;
  transition: opacity 0.12s ease;
}

.nav-link:hover .tooltip,
.nav-link:focus-visible .tooltip {
  opacity: 1;
  visibility: visible;
}

/* Tooltips must escape the scroll container's clipping */
.is-collapsed .nav {
  overflow: visible;
}

@media (prefers-reduced-motion: reduce) {
  .sidebar,
  .toggle-icon,
  .nav-link,
  .toggle,
  .tooltip {
    transition: none;
  }
}
</style>
