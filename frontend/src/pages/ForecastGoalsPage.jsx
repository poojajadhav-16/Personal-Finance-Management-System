import React, { useEffect, useState } from 'react';
import {
  TrendingUp,
  Target,
  Calculator,
  Plus,
  Trash2,
  Sparkles,
} from 'lucide-react';
import {
  LineChart,
  Line,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';
import { api } from '../api/client';
import { formatDateDMY, formatINR, formatMonthLabel } from '../utils/format';

export default function ForecastGoalsPage() {
  const [forecast, setForecast] = useState(null);
  const [goals, setGoals] = useState([]);
  const [loading, setLoading] = useState(true);

  // New Goal Form
  const [title, setTitle] = useState('');
  const [targetAmount, setTargetAmount] = useState('');
  const [currentSaved, setCurrentSaved] = useState('0');
  const [deadline, setDeadline] = useState('2027-12-31');
  const [returnRate, setReturnRate] = useState('10');

  // Interactive Compound Interest & SIP Simulator
  const [simTarget, setSimTarget] = useState(500000);
  const [simLumpSum, setSimLumpSum] = useState(50000);
  const [simYears, setSimYears] = useState(3);
  const [simRate, setSimRate] = useState(12);
  const [simResult, setSimResult] = useState(null);

  const loadAll = async () => {
    setLoading(true);
    try {
      const [fData, gData] = await Promise.all([api.getForecast(), api.getGoals()]);
      setForecast(fData);
      setGoals(gData);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  // Re-run simulation whenever simulator inputs change
  useEffect(() => {
    const timer = setTimeout(async () => {
      if (Number(simTarget) <= 0 || Number(simYears) <= 0) return;
      try {
        const res = await api.simulateGoal({
          target_amount: Number(simTarget),
          current_saved: Number(simLumpSum) || 0,
          years: Number(simYears),
          annual_return_rate: Number(simRate) || 0,
        });
        setSimResult(res);
      } catch {
        // Ignore transient validation input while editing
      }
    }, 150);
    return () => clearTimeout(timer);
  }, [simTarget, simLumpSum, simYears, simRate]);

  const handleAddGoal = async (e) => {
    e.preventDefault();
    if (!title.trim() || !targetAmount) return;
    const created = await api.createGoal({
      title: title.trim(),
      target_amount: Number(targetAmount),
      current_saved: Number(currentSaved) || 0,
      deadline,
      expected_return_rate: Number(returnRate) || 8,
    });
    setGoals((prev) => [...prev, created]);
    setTitle('');
    setTargetAmount('');
    setCurrentSaved('0');
  };

  const handleDeleteGoal = async (goalId) => {
    await api.deleteGoal(goalId);
    setGoals((prev) => prev.filter((g) => g.goal_id !== goalId));
  };

  const forecastChartData = React.useMemo(() => {
    if (!forecast?.history) return [];
    const points = forecast.history.map((pt) => ({
      label: formatMonthLabel(pt.month_year),
      actual: pt.actual,
      ema: pt.ema,
      predicted: null,
    }));
    if (forecast.next_month) {
      points.push({
        label: `${formatMonthLabel(forecast.next_month.month_year)} (Est.)`,
        actual: null,
        ema: forecast.next_month.predicted,
        predicted: forecast.next_month.predicted,
      });
    }
    return points;
  }, [forecast]);

  if (loading && !forecast) {
    return (
      <div className="flex h-64 items-center justify-center text-sm text-slate-500">
        Loading forecast and goal planner...
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold tracking-tight text-slate-900">
          EMA Expense Forecast &amp; Goal Planner
        </h2>
        <p className="text-sm text-slate-500">
          Exponential Moving Average (α = 0.4) expenditure prediction &amp; compound SIP modeling
        </p>
      </div>

      {/* EMA Expense Forecast Card */}
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-5 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-2.5">
            <div className="rounded-xl bg-indigo-50 p-2.5 text-indigo-600">
              <TrendingUp className="h-5 w-5" />
            </div>
            <div>
              <h3 className="text-base font-bold text-slate-900">
                Actual vs. EMA Expense Forecast (α = {forecast?.alpha ?? 0.4})
              </h3>
              <p className="text-xs text-slate-500">
                Formula: Fₜ₊₁ = α·Eₜ + (1 − α)·Fₜ across the last {forecast?.history?.length || 0} months
              </p>
            </div>
          </div>

          {forecast?.next_month && (
            <div className="rounded-2xl border border-indigo-200 bg-indigo-50 px-4 py-2.5">
              <p className="text-[11px] font-semibold uppercase tracking-wider text-indigo-600">
                Predicted Spend ({formatMonthLabel(forecast.next_month.month_year)})
              </p>
              <p className="text-xl font-bold text-indigo-900">
                {formatINR(forecast.next_month.predicted)}
              </p>
            </div>
          )}
        </div>

        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={forecastChartData} margin={{ top: 10, right: 20, left: 10, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="label" tick={{ fontSize: 12 }} />
              <YAxis
                tickFormatter={(v) => `₹${Math.round(v / 1000)}k`}
                tick={{ fontSize: 12 }}
              />
              <Tooltip
                formatter={(v) => (v !== null ? formatINR(v) : '—')}
                contentStyle={{ borderRadius: '12px', border: '1px solid #e2e8f0' }}
              />
              <Legend wrapperStyle={{ fontSize: '12px' }} />
              <Line
                type="monotone"
                dataKey="actual"
                name="Actual Monthly Spend"
                stroke="#0f172a"
                strokeWidth={2.5}
                dot={{ r: 5 }}
                connectNulls={false}
              />
              <Line
                type="monotone"
                dataKey="ema"
                name="EMA Forecast Trend (α = 0.4)"
                stroke="#4f46e5"
                strokeWidth={2.5}
                strokeDasharray="6 4"
                dot={{ r: 5, fill: '#4f46e5' }}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Goals + Interactive SIP Simulator Grid */}
      <div className="grid gap-6 lg:grid-cols-12">
        {/* Left: Financial Goals & Creator */}
        <div className="space-y-5 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-5">
          <div className="flex items-center gap-2">
            <Target className="h-5 w-5 text-emerald-600" />
            <h3 className="text-base font-bold text-slate-900">Active Financial Goals</h3>
          </div>

          <div className="space-y-4">
            {goals.map((goal) => (
              <div
                key={goal.goal_id}
                className="rounded-xl border border-slate-200 bg-slate-50/70 p-4"
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h4 className="font-bold text-slate-900">{goal.title}</h4>
                    <p className="text-xs text-slate-500">
                      Target by {formatDateDMY(goal.deadline)} &bull; {goal.expected_return_rate}% p.a.
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleDeleteGoal(goal.goal_id)}
                    className="rounded-lg p-1 text-slate-400 hover:bg-rose-100 hover:text-rose-600"
                    title="Delete goal"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>

                <div className="mt-3 flex items-center justify-between text-xs font-semibold">
                  <span className="text-slate-700">
                    {formatINR(goal.current_saved)} saved
                  </span>
                  <span className="text-slate-500">
                    Goal: {formatINR(goal.target_amount)} ({goal.progress_pct}%)
                  </span>
                </div>

                <div className="mt-1.5 h-2.5 w-full overflow-hidden rounded-full bg-slate-200">
                  <div
                    className="h-full rounded-full bg-emerald-500 transition-all"
                    style={{ width: `${goal.progress_pct}%` }}
                  />
                </div>

                <div className="mt-3 flex items-center justify-between rounded-lg bg-white px-3 py-2 text-xs">
                  <span className="text-slate-500">Required Monthly SIP:</span>
                  <span className="font-bold text-indigo-700">
                    {formatINR(goal.required_monthly_sip)} / mo
                  </span>
                </div>
              </div>
            ))}
          </div>

          {/* Create Goal Form */}
          <form onSubmit={handleAddGoal} className="space-y-3 border-t border-slate-200 pt-4">
            <p className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-slate-600">
              <Plus className="h-3.5 w-3.5" /> Add New Savings Goal
            </p>
            <input
              type="text"
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Goal Title (e.g., Europe Graduation Trip)"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500"
            />
            <div className="grid grid-cols-2 gap-2.5">
              <input
                type="number"
                required
                min="1000"
                value={targetAmount}
                onChange={(e) => setTargetAmount(e.target.value)}
                placeholder="Target ₹"
                className="rounded-xl border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500"
              />
              <input
                type="number"
                min="0"
                value={currentSaved}
                onChange={(e) => setCurrentSaved(e.target.value)}
                placeholder="Saved ₹"
                className="rounded-xl border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500"
              />
            </div>
            <div className="grid grid-cols-2 gap-2.5">
              <input
                type="date"
                required
                value={deadline}
                onChange={(e) => setDeadline(e.target.value)}
                className="rounded-xl border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500"
              />
              <input
                type="number"
                step="0.5"
                min="0"
                max="30"
                value={returnRate}
                onChange={(e) => setReturnRate(e.target.value)}
                placeholder="Return % p.a."
                className="rounded-xl border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500"
              />
            </div>
            <button
              type="submit"
              className="w-full rounded-xl bg-emerald-600 py-2.5 text-sm font-semibold text-white transition hover:bg-emerald-700"
            >
              Save Goal &amp; Calculate SIP
            </button>
          </form>
        </div>

        {/* Right: Interactive Compound Interest & SIP Simulator */}
        <div className="space-y-5 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-7">
          <div className="flex items-center gap-2">
            <Calculator className="h-5 w-5 text-indigo-600" />
            <div>
              <h3 className="text-base font-bold text-slate-900">
                Interactive SIP &amp; Compound Interest Simulator
              </h3>
              <p className="text-xs text-slate-500">
                Adjust Target Amount, Initial Savings, Horizon, and Expected Return %
              </p>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-4">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">
                Target Amount (₹)
              </label>
              <input
                type="number"
                min="1000"
                step="5000"
                value={simTarget}
                onChange={(e) => setSimTarget(Number(e.target.value))}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm font-semibold outline-none focus:border-indigo-500"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">
                Initial Saved (₹)
              </label>
              <input
                type="number"
                min="0"
                step="5000"
                value={simLumpSum}
                onChange={(e) => setSimLumpSum(Number(e.target.value))}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm font-semibold outline-none focus:border-indigo-500"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">
                Duration (Years)
              </label>
              <input
                type="number"
                min="1"
                max="30"
                value={simYears}
                onChange={(e) => setSimYears(Number(e.target.value))}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm font-semibold outline-none focus:border-indigo-500"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">
                Expected Return (%)
              </label>
              <input
                type="number"
                min="1"
                max="30"
                step="0.5"
                value={simRate}
                onChange={(e) => setSimRate(Number(e.target.value))}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm font-semibold outline-none focus:border-indigo-500"
              />
            </div>
          </div>

          {simResult && (
            <>
              <div className="grid gap-3 sm:grid-cols-3">
                <div className="rounded-xl border border-indigo-200 bg-indigo-50 p-3.5">
                  <p className="flex items-center gap-1 text-[11px] font-semibold uppercase text-indigo-600">
                    <Sparkles className="h-3.5 w-3.5" /> Required Monthly SIP
                  </p>
                  <p className="mt-1 text-xl font-bold text-indigo-900">
                    {formatINR(simResult.required_monthly_sip)}
                  </p>
                </div>
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
                  <p className="text-[11px] font-semibold uppercase text-slate-500">
                    Total Invested
                  </p>
                  <p className="mt-1 text-xl font-bold text-slate-900">
                    {formatINR(simResult.total_invested)}
                  </p>
                </div>
                <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3.5">
                  <p className="text-[11px] font-semibold uppercase text-emerald-700">
                    Compound Wealth Gain
                  </p>
                  <p className="mt-1 text-xl font-bold text-emerald-900">
                    +{formatINR(simResult.wealth_gained)}
                  </p>
                </div>
              </div>

              <div className="h-72 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart
                    data={simResult.timeline}
                    margin={{ top: 10, right: 20, left: 10, bottom: 5 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="label" tick={{ fontSize: 12 }} />
                    <YAxis
                      tickFormatter={(v) => `₹${Math.round(v / 1000)}k`}
                      tick={{ fontSize: 12 }}
                    />
                    <Tooltip
                      formatter={(v) => formatINR(v)}
                      contentStyle={{ borderRadius: '12px', border: '1px solid #e2e8f0' }}
                    />
                    <Legend wrapperStyle={{ fontSize: '12px' }} />
                    <Area
                      type="monotone"
                      dataKey="projected_value"
                      name="Projected Corpus"
                      stroke="#10b981"
                      fill="#d1fae5"
                      strokeWidth={2.5}
                    />
                    <Area
                      type="monotone"
                      dataKey="invested"
                      name="Total Principal Invested"
                      stroke="#6366f1"
                      fill="#e0e7ff"
                      strokeWidth={2}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
