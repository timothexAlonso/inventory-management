<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div class="card">
      <div class="budget-row">
        <label for="budget-slider" class="budget-label">{{ t('restocking.budget') }}</label>
        <input
          id="budget-slider"
          v-model.number="budget"
          type="range"
          :min="BUDGET_MIN"
          :max="BUDGET_MAX"
          :step="BUDGET_STEP"
          class="budget-slider"
        />
        <span class="budget-value">{{ formatMoney(budget) }}</span>
      </div>
    </div>

    <div v-if="message" :class="['notice', message.type]">{{ message.text }}</div>

    <div class="card">
      <div class="card-header">
        <h3 class="card-title">{{ t('restocking.recommendations') }} ({{ items.length }})</h3>
      </div>

      <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
      <div v-else-if="error" class="error">{{ error }}</div>
      <div v-else-if="items.length === 0" class="empty">{{ t('restocking.noRecommendations') }}</div>
      <template v-else>
        <div class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.select') }}</th>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.category') }}</th>
                <th class="num">{{ t('restocking.table.onHand') }}</th>
                <th class="num">{{ t('restocking.table.forecast') }}</th>
                <th class="num">{{ t('restocking.table.gap') }}</th>
                <th class="num">{{ t('restocking.table.quantity') }}</th>
                <th class="num">{{ t('restocking.table.unitCost') }}</th>
                <th class="num">{{ t('restocking.table.lineCost') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in items" :key="item.sku">
                <td>
                  <input
                    type="checkbox"
                    :checked="!!selected[item.sku]"
                    :disabled="!selected[item.sku] && item.unit_cost > remaining"
                    @change="toggle(item, $event.target.checked)"
                  />
                </td>
                <td><strong>{{ item.sku }}</strong></td>
                <td>{{ item.item_name }}</td>
                <td>{{ item.category }}</td>
                <td class="num">{{ item.quantity_on_hand }}</td>
                <td class="num">{{ item.forecasted_demand }}</td>
                <td class="num">{{ item.gap }}</td>
                <td class="num">
                  <input
                    type="number"
                    class="qty-input"
                    min="1"
                    :max="item.recommended_quantity"
                    :value="quantities[item.sku]"
                    @change="setQuantity(item, $event)"
                  />
                </td>
                <td class="num">{{ formatMoney(item.unit_cost) }}</td>
                <td class="num">{{ formatMoney(item.unit_cost * quantities[item.sku]) }}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="summary">
          <div class="summary-line">
            <span>{{ t('restocking.selectedTotal') }}</span>
            <strong>{{ formatMoney(selectedTotal) }}</strong>
          </div>
          <div class="summary-line">
            <span>{{ t('restocking.remaining') }}</span>
            <strong>{{ formatMoney(remaining) }}</strong>
          </div>
          <div v-if="selectedLines.length === 0" class="hint">{{ t('restocking.selectAtLeastOne') }}</div>
          <button class="btn btn-primary" :disabled="selectedLines.length === 0 || placing || loading" @click="placeOrder">
            {{ placing ? t('restocking.placing') : t('restocking.placeOrder') }}
          </button>
        </div>
      </template>
    </div>
  </div>
</template>

<script>
import { ref, reactive, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'

const BUDGET_MIN = 0
const BUDGET_MAX = 20000
const BUDGET_STEP = 100
const DEBOUNCE_MS = 400

export default {
  name: 'Restocking',
  setup() {
    const { t, currentLocale, currentCurrency } = useI18n()

    const budget = ref(5000)
    const items = ref([])
    const selected = reactive({}) // sku -> boolean
    const quantities = reactive({}) // sku -> current quantity
    const loading = ref(true)
    const placing = ref(false)
    const error = ref(null)
    const message = ref(null)

    const localeTag = computed(() => (currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'))

    const formatMoney = (value) =>
      new Intl.NumberFormat(localeTag.value, {
        style: 'currency',
        currency: currentCurrency.value,
        maximumFractionDigits: 0
      }).format(Number(value) || 0)

    const formatDate = (value) => {
      const d = new Date(value)
      if (isNaN(d.getTime())) return String(value ?? '')
      return d.toLocaleDateString(localeTag.value, { year: 'numeric', month: 'short', day: 'numeric' })
    }

    // Selected total: sum of unit_cost * current quantity for checked rows only.
    const selectedTotal = computed(() =>
      items.value.reduce(
        (sum, i) => (selected[i.sku] ? sum + i.unit_cost * quantities[i.sku] : sum),
        0
      )
    )
    const remaining = computed(() => budget.value - selectedTotal.value)
    const selectedLines = computed(() =>
      items.value.filter(i => selected[i.sku]).map(i => ({ sku: i.sku, quantity: quantities[i.sku] }))
    )

    // Budget rule: the selected total must never exceed the budget.
    // - Quantity edits are clamped to [1, recommended_quantity] and further reduced
    //   so that the other selected lines plus this line still fit in the budget
    //   (never below 1).
    // - An unselected row can only be checked if one unit fits in the remaining budget
    //   (checkbox is disabled otherwise); its quantity is then reduced to fit.
    const maxAffordable = (item) => {
      const others = selectedTotal.value - (selected[item.sku] ? item.unit_cost * quantities[item.sku] : 0)
      const fit = Math.floor((budget.value - others) / item.unit_cost)
      return Math.max(1, Math.min(item.recommended_quantity, fit))
    }

    const setQuantity = (item, event) => {
      let q = Math.floor(Number(event.target.value))
      if (!Number.isFinite(q)) q = quantities[item.sku]
      q = Math.max(1, Math.min(item.recommended_quantity, q))
      if (selected[item.sku]) {
        const capped = Math.min(q, maxAffordable(item))
        if (capped < q) message.value = { type: 'warning', text: t('restocking.cappedByBudget') }
        q = capped
      }
      quantities[item.sku] = q
      event.target.value = q // keep the DOM in sync if the value was clamped
    }

    const toggle = (item, checked) => {
      if (checked) {
        if (item.unit_cost > remaining.value) return
        quantities[item.sku] = Math.min(quantities[item.sku], maxAffordable(item))
      }
      selected[item.sku] = checked
    }

    const resetSelection = () => {
      for (const k of Object.keys(selected)) delete selected[k]
      for (const k of Object.keys(quantities)) delete quantities[k]
    }

    // Monotonic request id so a slow, stale response cannot overwrite a newer one.
    let requestId = 0
    const loadRecommendations = async () => {
      const id = ++requestId
      loading.value = true
      error.value = null
      try {
        const res = await api.getRestockRecommendations(budget.value)
        if (id !== requestId) return
        items.value = Array.isArray(res?.items) ? res.items : []
        resetSelection()
        // Default: every recommended item selected at its recommended quantity.
        items.value.forEach(i => {
          selected[i.sku] = true
          quantities[i.sku] = i.recommended_quantity
        })
      } catch (err) {
        if (id !== requestId) return
        error.value = 'Failed to load recommendations: ' + err.message
        items.value = []
      } finally {
        if (id === requestId) loading.value = false
      }
    }

    // Debounce slider changes so dragging doesn't fire a request per step.
    let timer = null
    watch(budget, () => {
      // Mark the list as pending right away, not when the debounced request starts.
      // Otherwise, during the debounce window the old rows stay selectable and
      // "Place order" stays enabled, so the submitted total could exceed the new budget.
      loading.value = true
      clearTimeout(timer)
      timer = setTimeout(loadRecommendations, DEBOUNCE_MS)
    })
    onBeforeUnmount(() => clearTimeout(timer))

    const placeOrder = async () => {
      if (selectedLines.value.length === 0 || placing.value) return
      placing.value = true
      message.value = null
      try {
        const order = await api.placeRestockOrder(selectedLines.value)
        message.value = {
          type: 'success',
          text: t('restocking.orderPlaced', {
            orderNumber: order.order_number,
            date: formatDate(order.expected_delivery)
          })
        }
        resetSelection()
        await loadRecommendations()
      } catch (err) {
        message.value = { type: 'danger', text: t('restocking.orderFailed') }
      } finally {
        placing.value = false
      }
    }

    onMounted(loadRecommendations)

    return {
      t, budget, items, selected, quantities, loading, placing, error, message,
      selectedTotal, remaining, selectedLines,
      formatMoney, toggle, setQuantity, placeOrder,
      BUDGET_MIN, BUDGET_MAX, BUDGET_STEP
    }
  }
}
</script>

<style scoped>
.budget-row {
  display: flex;
  align-items: center;
  gap: 1rem;
}
.budget-label { font-weight: 600; color: var(--text-strong); }
.budget-slider { flex: 1; }
.budget-value { font-weight: 700; color: var(--text-strong); min-width: 6rem; text-align: right; }
.num { text-align: right; }
.qty-input {
  width: 5rem;
  padding: 0.25rem 0.5rem;
  border: 1px solid var(--border);
  border-radius: 6px;
  text-align: right;
}
.empty { padding: 2rem; text-align: center; color: var(--text-muted); }
.summary {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 0.5rem;
  padding: 1rem 1.5rem;
  border-top: 1px solid var(--border);
}
.summary-line { display: flex; gap: 1rem; color: var(--text-muted); }
.summary-line strong { color: var(--text-strong); min-width: 6rem; text-align: right; }
.hint { color: var(--text-muted); font-size: 0.875rem; }
/* .btn-primary is provided by the App.vue global .btn/.btn-primary classes */
.notice {
  padding: 0.75rem 1rem;
  border-radius: 8px;
  margin-bottom: 1rem;
  border: 1px solid;
}
.notice.success { background: var(--success-soft); border-color: var(--success); color: var(--success-text); }
.notice.warning { background: var(--warning-soft); border-color: var(--warning); color: var(--warning-text); }
.notice.danger { background: var(--danger-soft); border-color: var(--danger); color: var(--danger-text); }
</style>
