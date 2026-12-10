import { formatCurrencyWithDecimals } from './currency'

// Fields that used a bare toLocaleString()/raw number showed up to 3 decimals with no trailing zeros
// (e.g. "$89.5", "$725"). Derive that decimal count so the USD output stays identical, while the
// shared helper does the conversion and formatting (JPY is always rounded to whole yen).
export function formatCurrencyAuto(amount, currency = 'USD') {
  const rounded = Math.round(amount * 1000) / 1000
  const fraction = String(rounded).split('.')[1]
  return formatCurrencyWithDecimals(amount, currency, fraction ? fraction.length : 0)
}
