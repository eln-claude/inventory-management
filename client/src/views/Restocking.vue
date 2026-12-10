<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error && !recommendation" class="error">{{ error }}</div>
    <div v-else>
      <div class="card budget-card">
        <div class="budget-row">
          <label for="restock-budget" class="budget-label">{{ t('restocking.budgetSlider') }}</label>
          <span class="budget-amount">{{ money(effectiveBudget) }}</span>
        </div>
        <input
          id="restock-budget"
          v-model.number="budget"
          type="range"
          class="budget-slider"
          min="0"
          :max="sliderMax"
          :step="step"
          :aria-label="t('restocking.budgetSlider')"
        />
        <div class="budget-scale">
          <span>{{ money(0) }}</span>
          <span>{{ money(maxBudget) }}</span>
        </div>
      </div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.budget') }}</div>
          <div class="stat-value">{{ money(effectiveBudget) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.plannedSpend') }}</div>
          <div class="stat-value">{{ money(totalCost) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ money(remaining) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.leadTime') }}</div>
          <div class="stat-value">{{ t('restocking.days', { count: leadTimeDays }) }}</div>
        </div>
      </div>

      <div v-if="orderMessage" class="notice notice-success">
        {{ orderMessage }}
        <router-link to="/orders">{{ t('restocking.viewOrders') }}</router-link>
      </div>
      <div v-if="error" class="notice notice-error">{{ error }}</div>

      <div class="card">
        <div class="card-header recs-header">
          <h3 class="card-title">{{ t('restocking.recommendations') }} ({{ items.length }})</h3>
          <div class="recs-actions">
            <span v-if="refreshing" class="refreshing">{{ t('restocking.updating') }}</span>
            <button
              type="button"
              class="place-order-btn"
              :disabled="items.length === 0 || submitting || refreshing || pending"
              @click="placeOrder"
            >
              {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
            </button>
          </div>
        </div>

        <div v-if="items.length === 0" class="empty-state">{{ t('restocking.noItems') }}</div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.name') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th>{{ t('restocking.table.quantity') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.lineTotal') }}</th>
                <th>{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in items" :key="item.sku">
                <td><strong>{{ item.sku }}</strong></td>
                <td>{{ translateProductName(item.name) }}</td>
                <td>
                  <span :class="['badge', item.trend]">{{ t(`trends.${item.trend}`) }}</span>
                </td>
                <td>{{ item.quantity.toLocaleString() }}</td>
                <td>{{ money(item.unit_cost) }}</td>
                <td><strong>{{ money(item.line_total) }}</strong></td>
                <td>{{ t('restocking.days', { count: item.lead_time_days }) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'

const DEBOUNCE_MS = 250
const DEFAULT_BUDGET_RATIO = 0.4

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, translateProductName } = useI18n()

    const money = (amount) => formatCurrencyWithDecimals(amount, currentCurrency.value, 2)

    const loading = ref(true)
    const refreshing = ref(false)
    const pending = ref(false)
    const submitting = ref(false)
    const error = ref(null)
    const orderMessage = ref('')
    const maxBudget = ref(0)
    const budget = ref(0)
    const recommendation = ref(null)

    // The slider's last step may overshoot maxBudget; never use more than maxBudget
    const effectiveBudget = computed(() => Math.min(budget.value, maxBudget.value))
    const items = computed(() => (recommendation.value ? recommendation.value.items : []))
    const totalCost = computed(() => (recommendation.value ? recommendation.value.total_cost : 0))
    const remaining = computed(() => (recommendation.value ? recommendation.value.remaining : effectiveBudget.value))
    const leadTimeDays = computed(() => (recommendation.value ? recommendation.value.lead_time_days : 0))

    const step = computed(() => {
      if (maxBudget.value > 20000) return 100
      if (maxBudget.value > 2000) return 10
      return 1
    })

    const sliderMax = computed(() => Math.ceil(maxBudget.value / step.value) * step.value)

    let requestId = 0
    let debounceTimer = null

    const loadRecommendations = async () => {
      const current = ++requestId
      pending.value = false
      try {
        refreshing.value = true
        error.value = null
        const data = await api.getRestockRecommendations(effectiveBudget.value)
        // Ignore stale responses when the slider moved again
        if (current !== requestId) return
        recommendation.value = data
        // Submitted orders shrink the remaining need, so keep the slider range in sync
        maxBudget.value = data.max_budget
      } catch (err) {
        if (current !== requestId) return
        error.value = t('restocking.loadFailed') + ': ' + (err.response?.data?.detail || err.message)
        console.error('Restock recommendations error:', err)
      } finally {
        if (current === requestId) refreshing.value = false
      }
    }

    const init = async () => {
      try {
        loading.value = true
        const data = await api.getRestockRecommendations(0)
        maxBudget.value = data.max_budget
        const stepValue = step.value
        const initial = Math.round((data.max_budget * DEFAULT_BUDGET_RATIO) / stepValue) * stepValue
        recommendation.value = data
        if (initial > 0) {
          // The budget watcher fetches recommendations for the default budget
          budget.value = initial
        }
      } catch (err) {
        error.value = t('restocking.loadFailed') + ': ' + (err.response?.data?.detail || err.message)
        console.error('Restock init error:', err)
      } finally {
        loading.value = false
      }
    }

    // Only a slider move clears the confirmation; maxBudget shrinking after an order must not
    watch(budget, () => {
      orderMessage.value = ''
    })

    watch(effectiveBudget, () => {
      pending.value = true
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(loadRecommendations, DEBOUNCE_MS)
    })

    const placeOrder = async () => {
      if (items.value.length === 0 || submitting.value || pending.value || !recommendation.value) return
      try {
        submitting.value = true
        error.value = null
        orderMessage.value = ''
        const order = await api.placeRestockOrder({
          budget: recommendation.value.budget,
          items: items.value.map(item => ({ sku: item.sku, quantity: item.quantity }))
        })
        orderMessage.value = t('restocking.orderPlaced', { orderNumber: order.order_number })
        await loadRecommendations()
      } catch (err) {
        error.value = t('restocking.orderFailed') + ': ' + (err.response?.data?.detail || err.message)
        console.error('Place restock order error:', err)
      } finally {
        submitting.value = false
      }
    }

    onMounted(init)
    onBeforeUnmount(() => clearTimeout(debounceTimer))

    return {
      t,
      money,
      pending,
      effectiveBudget,
      sliderMax,
      translateProductName,
      loading,
      refreshing,
      submitting,
      error,
      orderMessage,
      maxBudget,
      budget,
      step,
      recommendation,
      items,
      totalCost,
      remaining,
      leadTimeDays,
      placeOrder
    }
  }
}
</script>

<style scoped>
.budget-card {
  margin-bottom: 1.5rem;
}

.budget-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 0.75rem;
}

.budget-label {
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.budget-amount {
  font-size: 1.5rem;
  font-weight: 700;
  color: var(--text-strong);
}

.budget-slider {
  width: 100%;
  accent-color: var(--text-strong);
}

.budget-scale {
  display: flex;
  justify-content: space-between;
  font-size: 0.813rem;
  color: var(--text-muted);
  margin-top: 0.25rem;
}

.notice {
  padding: 0.75rem 1rem;
  border-radius: 8px;
  margin-bottom: 1.25rem;
  font-size: 0.875rem;
}

.notice a {
  margin-left: 0.5rem;
  font-weight: 600;
  color: inherit;
  text-decoration: underline;
}

.notice-success {
  background: var(--green-bg);
  border: 1px solid var(--green-border);
  color: var(--green-text);
}

.notice-error {
  background: var(--red-soft);
  border: 1px solid var(--red-bg);
  color: var(--red-text);
}

.recs-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
}

.recs-actions {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.refreshing {
  font-size: 0.813rem;
  color: var(--text-muted);
}

.place-order-btn {
  padding: 0.5rem 1.25rem;
  background: var(--btn-primary-bg);
  color: white;
  border: none;
  border-radius: 6px;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s;
}

.place-order-btn:hover:not(:disabled) {
  background: var(--btn-primary-hover);
}

.place-order-btn:disabled {
  background: var(--btn-disabled-bg);
  cursor: not-allowed;
}

.empty-state {
  padding: 2rem 1rem;
  text-align: center;
  color: var(--text-muted);
}
</style>
