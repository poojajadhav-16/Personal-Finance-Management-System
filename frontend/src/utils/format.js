export function formatINR(value, decimals = 0) {
  const num = Number(value) || 0;
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(num);
}

export function formatDateDMY(isoDate) {
  if (!isoDate) return '';
  const parts = isoDate.split('-');
  if (parts.length !== 3) return isoDate;
  return `${parts[2]}-${parts[1]}-${parts[0]}`;
}

export function formatMonthLabel(ym) {
  if (!ym || !ym.includes('-')) return ym || '';
  const [year, month] = ym.split('-').map(Number);
  const date = new Date(year, month - 1, 1);
  return date.toLocaleDateString('en-IN', { month: 'short', year: 'numeric' });
}

export const CATEGORY_COLORS = {
  Food: '#f97316',
  Travel: '#0ea5e9',
  Education: '#8b5cf6',
  'Health Checkup': '#ec4899',
  Investment: '#10b981',
  Shopping: '#f59e0b',
  Other: '#64748b',
};
