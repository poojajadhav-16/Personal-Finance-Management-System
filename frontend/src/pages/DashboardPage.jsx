import React, { useEffect, useState } from 'react';
import {
  IndianRupee,
  TrendingDown,
  PiggyBank,
  AlertTriangle,
  Calendar,
  ArrowUpRight,
} from 'lucide-react';
import {
  PieChart,
  Pie,
  Cell,
  ResponsiveContainer,
  Tooltip,
  Legend,
} from 'recharts';
import { api } from '../api/client';
import { CATEGORY_COLORS, formatINR, formatMonthLabel } from '../utils/format';

export default function DashboardPage({ onNavigateToTransactions }) {
  const [selectedMonth, setSelectedMonth] = useState('');
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadSummary = async (month) => {
    setLoading(true);
    setError('');
    try {
      const data = await api.getDashboardSummary(month || undefined);
      setSummary(data);
      if (!month && data.month_year) {
        setSelectedMonth(data.month_year);
      }
    } catch (err) {
      setError(err.message || 'Failed to load dashboard');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSummary(selectedMonth);
  }, [selectedMonth]);

  if (loading && !summary) {
    return (
      <div className="flex h-64 items-center justify-center text-sm text-slate-500">
        Loading financial overview...
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-2xl border border-rose-200 bg-rose-50 p-6 text-sm text-rose-700">
        {error}
      </div>
    );
  }

  const savingsRate =
    summary.total_income > 0
      ? Math.round((summary.net_savings / summary.total_income) * 100)
      : 0;

  return (
    <div className="space-y-6">
      {/* Header Row */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold tracking-tight text-slate-900">
            Financial Overview
          </h2>
          <p className="text-sm text-slate-500">
            Real-time cashflow, category budget alerts, and anomaly insights
          </p>
        </div>

        <div className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-2 shadow-sm">
          <Calendar className="h-4 w-4 text-indigo-600" />
          <label htmlFor="month-select" className="text-xs font-semibold text-slate-500">
            Period:
          </label>
          <select
            id="month-select"
            value={selectedMonth || summary.month_year}
            onChange={(e) => setSelectedMonth(e.target.value)}
            className="bg-transparent text-sm font-semibold text-slate-800 outline-none"
          >
            {(summary.available_months || [summary.month_year]).map((ym) => (
              <option key={ym} value={ym}>
                {formatMonthLabel(ym)}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* 4 KPI Summary Cards */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Monthly Income
            </span>
            <div className="rounded-xl bg-emerald-50 p-2 text-emerald-600">
              <IndianRupee className="h-5 w-5" />
            </div>
          </div>
          <p className="mt-3 text-2xl font-bold text-slate-900">
            {formatINR(summary.total_income)}
          </p>
          <p className="mt-1 text-xs text-emerald-600">
            Credited in {formatMonthLabel(summary.month_year)}
          </p>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Total Expenses
            </span>
            <div className="rounded-xl bg-indigo-50 p-2 text-indigo-600">
              <TrendingDown className="h-5 w-5" />
            </div>
          </div>
          <p className="mt-3 text-2xl font-bold text-slate-900">
            {formatINR(summary.total_expense)}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Across {summary.category_breakdown.length} active categories
          </p>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Net Savings
            </span>
            <div className="rounded-xl bg-sky-50 p-2 text-sky-600">
              <PiggyBank className="h-5 w-5" />
            </div>
          </div>
          <p
            className={`mt-3 text-2xl font-bold ${
              summary.net_savings >= 0 ? 'text-slate-900' : 'text-rose-600'
            }`}
          >
            {formatINR(summary.net_savings)}
          </p>
          <p className="mt-1 text-xs text-sky-700">
            {savingsRate}% of monthly income retained
          </p>
        </div>

        <button
          type="button"
          onClick={onNavigateToTransactions}
          className={`rounded-2xl border p-5 text-left shadow-sm transition hover:shadow-md ${
            summary.anomaly_count > 0
              ? 'border-rose-200 bg-rose-50/60'
              : 'border-slate-200 bg-white'
          }`}
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-600">
              Anomaly Alerts
            </span>
            <div
              className={`rounded-xl p-2 ${
                summary.anomaly_count > 0
                  ? 'bg-rose-100 text-rose-600'
                  : 'bg-slate-100 text-slate-500'
              }`}
            >
              <AlertTriangle className="h-5 w-5" />
            </div>
          </div>
          <p
            className={`mt-3 text-2xl font-bold ${
              summary.anomaly_count > 0 ? 'text-rose-700' : 'text-slate-900'
            }`}
          >
            {summary.anomaly_count}
          </p>
          <p className="mt-1 inline-flex items-center gap-1 text-xs font-medium text-rose-700">
            <span>
              {summary.anomaly_count > 0
                ? 'Unusual spend flagged (Z > 2.0)'
                : 'No unusual spikes detected'}
            </span>
            <ArrowUpRight className="h-3.5 w-3.5" />
          </p>
        </button>
      </div>

      {/* Main Analytics Grid: Donut Chart + Budget Progress Bars */}
      <div className="grid gap-6 lg:grid-cols-12">
        {/* Category Donut Chart */}
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-5">
          <div className="mb-4">
            <h3 className="text-base font-bold text-slate-900">
              Category Expense Split
            </h3>
            <p className="text-xs text-slate-500">
              Interactive breakdown for {formatMonthLabel(summary.month_year)}
            </p>
          </div>

          {summary.category_breakdown.length === 0 ? (
            <div className="flex h-72 items-center justify-center text-sm text-slate-400">
              No expenses recorded for this month yet.
            </div>
          ) : (
            <div className="h-80 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={summary.category_breakdown}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="46%"
                    innerRadius={62}
                    outerRadius={98}
                    paddingAngle={3}
                  >
                    {summary.category_breakdown.map((entry) => (
                      <Cell
                        key={entry.name}
                        fill={CATEGORY_COLORS[entry.name] || '#64748b'}
                      />
                    ))}
                  </Pie>
                  <Tooltip
                    formatter={(val) => formatINR(val)}
                    contentStyle={{
                      borderRadius: '12px',
                      border: '1px solid #e2e8f0',
                      fontSize: '12px',
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: '12px' }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        {/* Category Budget Progress Bars */}
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-7">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-base font-bold text-slate-900">
                Category Budget Progress
              </h3>
              <p className="text-xs text-slate-500">
                Alerts highlight automatically at &ge;80% (amber) and &ge;100% (red)
              </p>
            </div>
            {summary.alerts.length > 0 && (
              <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-3 py-1 text-xs font-semibold text-amber-800">
                <AlertTriangle className="h-3.5 w-3.5" />
                {summary.alerts.length} Budget {summary.alerts.length === 1 ? 'Alert' : 'Alerts'}
              </span>
            )}
          </div>

          <div className="space-y-4">
            {summary.budget_progress.map((item) => {
              const barColor =
                item.status === 'exceeded'
                  ? 'bg-rose-500'
                  : item.status === 'warning'
                    ? 'bg-amber-500'
                    : 'bg-indigo-600';

              const badgeStyle =
                item.status === 'exceeded'
                  ? 'bg-rose-100 text-rose-700'
                  : item.status === 'warning'
                    ? 'bg-amber-100 text-amber-800'
                    : 'bg-slate-100 text-slate-600';

              return (
                <div key={item.category_id} className="space-y-1.5">
                  <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
                    <div className="flex items-center gap-2">
                      <span
                        className="h-2.5 w-2.5 rounded-full"
                        style={{
                          backgroundColor: CATEGORY_COLORS[item.category_name] || '#64748b',
                        }}
                      />
                      <span className="font-semibold text-slate-800">
                        {item.category_name}
                      </span>
                      <span className="text-xs text-slate-400">({item.type})</span>
                      {item.status === 'exceeded' && (
                        <span className="rounded-full bg-rose-100 px-2 py-0.5 text-[11px] font-semibold text-rose-700">
                          Over Budget
                        </span>
                      )}
                      {item.status === 'warning' && (
                        <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-semibold text-amber-800">
                          &ge;80% Used
                        </span>
                      )}
                    </div>

                    <div className="flex items-center gap-2 text-xs">
                      <span className="font-semibold text-slate-700">
                        {formatINR(item.spent)}
                      </span>
                      <span className="text-slate-400">
                        / {formatINR(item.limit_amount)}
                      </span>
                      <span className={`rounded-md px-1.5 py-0.5 font-semibold ${badgeStyle}`}>
                        {item.percentage}%
                      </span>
                    </div>
                  </div>

                  <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
                    <div
                      className={`h-full rounded-full transition-all duration-500 ${barColor}`}
                      style={{ width: `${Math.min(100, item.percentage)}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}
