import type { MetricKey } from './metrics'

export type PageKey = 'overview' | 'sales' | 'orders' | 'suppliers'
export type DetailKey = Exclude<PageKey, 'overview'>

export const NAV: Record<PageKey, string> = {
  overview: 'Overview', sales: 'Sales & margin', orders: 'Orders & shipping', suppliers: 'Suppliers',
}

type DetailPage = {
  metrics: [MetricKey, MetricKey]
  extras: [MetricKey, MetricKey]
  filters: { field: string; label: string; all: string }[]
}

export const DETAIL: Record<DetailKey, DetailPage> = {
  sales: {
    metrics: ['revenue', 'margin'],
    extras: ['averageDiscount', 'lossOrders'],
    filters: [
      { field: 'category', label: 'Category', all: 'All categories' },
      { field: 'segment', label: 'Market segment', all: 'All segments' },
    ],
  },
  orders: {
    metrics: ['onTimeShipping', 'cancellations'],
    extras: ['shippingDaysLate', 'orderCount'],
    filters: [
      { field: 'carrier', label: 'Carrier', all: 'All carriers' },
      { field: 'mode', label: 'Shipping mode', all: 'All modes' },
      { field: 'country', label: 'Country', all: 'All countries' },
    ],
  },
  suppliers: {
    metrics: ['supplierOnTime', 'spend'],
    extras: ['supplierDaysLate', 'purchasesDue'],
    filters: [
      { field: 'region', label: 'Region', all: 'All regions' },
      { field: 'preferred', label: 'Preferred supplier', all: 'All suppliers' },
    ],
  },
}

export const pageOf = (metric: MetricKey) =>
  (Object.keys(DETAIL) as DetailKey[]).find((p) => DETAIL[p].metrics.includes(metric))!
export const href = (page: PageKey, month: string) => `#/${page}?month=${month}`
