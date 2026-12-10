import React, { useEffect, useMemo, useState } from 'react';
import {
  PlusCircle,
  Search,
  Download,
  Trash2,
  Sparkles,
  AlertTriangle,
  Filter,
} from 'lucide-react';
import { api } from '../api/client';
import { CATEGORY_COLORS, formatDateDMY, formatINR } from '../utils/format';

export default function TransactionsPage() {
  const [categories, setCategories] = useState([]);
  const [transactions, setTransactions] = useState([]);
  const [loading, setLoading] = useState(true);

  // Filters
  const [search, setSearch] = useState('');
  const [filterCat, setFilterCat] = useState('');
  const [filterType, setFilterType] = useState('');

  // Add form state
  const [txnType, setTxnType] = useState('Expense');
  const [description, setDescription] = useState('');
  const [amount, setAmount] = useState('');
  const [txnDate, setTxnDate] = useState('2026-12-10');
  const [categoryId, setCategoryId] = useState('');
  const [manualOverride, setManualOverride] = useState(false);
  const [predictionInfo, setPredictionInfo] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [banner, setBanner] = useState(null);

  const loadData = async () => {
    setLoading(true);
    try {
      const [cats, txns] = await Promise.all([api.getCategories(), api.getTransactions()]);
      setCategories(cats);
      setTransactions(txns);
      if (!categoryId && cats.length > 0) {
        setCategoryId(String(cats[0].category_id));
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  // Debounced live auto-categorization as user types description
  useEffect(() => {
    if (manualOverride || txnType === 'Income') return;
    const trimmed = description.trim();
    if (trimmed.length < 2) {
      setPredictionInfo(null);
      return;
    }

    const timer = setTimeout(async () => {
      try {
        const res = await api.predictCategory(trimmed);
        setCategoryId(String(res.category_id));
        setPredictionInfo(res);
      } catch {
        // Ignore transient prediction errors while typing
      }
    }, 180);

    return () => clearTimeout(timer);
  }, [description, manualOverride, txnType]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!description.trim() || !amount) return;
    setSubmitting(true);
    setBanner(null);

    try {
      const created = await api.createTransaction({
        amount: Number(amount),
        txn_type: txnType,
        description: description.trim(),
        txn_date: txnDate,
        category_id: categoryId ? Number(categoryId) : null,
      });

      setTransactions((prev) => [created, ...prev]);
      setDescription('');
      setAmount('');
      setManualOverride(false);
      setPredictionInfo(null);

      if (created.is_anomaly) {
        setBanner({
          type: 'anomaly',
          message: `Unusual Spend Flagged (Z > 2.0): "${created.description}" for ${formatINR(
            created.amount
          )} in ${created.category_name}. ${created.anomaly_reason}`,
        });
      } else {
        setBanner({
          type: 'success',
          message: `Added ${created.txn_type.toLowerCase()} "${created.description}" (${formatINR(
            created.amount
          )}) under ${created.category_name}.`,
        });
      }
    } catch (err) {
      setBanner({ type: 'error', message: err.message || 'Could not add transaction' });
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (txnId) => {
    try {
      await api.deleteTransaction(txnId);
      setTransactions((prev) => prev.filter((t) => t.txn_id !== txnId));
    } catch (err) {
      setBanner({ type: 'error', message: err.message });
    }
  };

  const filtered = useMemo(() => {
    return transactions.filter((t) => {
      if (search && !t.description.toLowerCase().includes(search.toLowerCase())) {
        return false;
      }
      if (filterCat && String(t.category_id) !== filterCat) return false;
      if (filterType && t.txn_type !== filterType) return false;
      return true;
    });
  }, [transactions, search, filterCat, filterType]);

  const exportCSV = () => {
    const header = ['Date (DD-MM-YYYY)', 'Description', 'Category', 'Type', 'Amount (INR)', 'Anomaly'];
    const rows = filtered.map((t) => [
      formatDateDMY(t.txn_date),
      `"${t.description.replace(/"/g, '""')}"`,
      t.category_name,
      t.txn_type,
      t.amount,
      t.is_anomaly ? 'YES (Z > 2.0)' : 'NO',
    ]);
    const csv = [header.join(','), ...rows.map((r) => r.join(','))].join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'pfms_transactions.csv';
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold tracking-tight text-slate-900">
            Smart Transaction Ledger
          </h2>
          <p className="text-sm text-slate-500">
            Hybrid auto-categorization as you type + live Z-score anomaly detection
          </p>
        </div>

        <button
          type="button"
          onClick={exportCSV}
          className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2 text-sm font-semibold text-slate-700 shadow-sm transition hover:bg-slate-50"
        >
          <Download className="h-4 w-4 text-indigo-600" />
          <span>Export CSV</span>
        </button>
      </div>

      {banner && (
        <div
          className={`flex items-start gap-3 rounded-2xl border p-4 text-sm ${
            banner.type === 'anomaly'
              ? 'border-rose-300 bg-rose-50 text-rose-800'
              : banner.type === 'error'
                ? 'border-rose-200 bg-rose-50 text-rose-700'
                : 'border-emerald-200 bg-emerald-50 text-emerald-800'
          }`}
        >
          {banner.type === 'anomaly' && (
            <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-rose-600" />
          )}
          <span className="font-medium">{banner.message}</span>
        </div>
      )}

      {/* Add Transaction Form */}
      <form
        onSubmit={handleSubmit}
        className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
      >
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <PlusCircle className="h-5 w-5 text-indigo-600" />
            <h3 className="text-base font-bold text-slate-900">Add New Transaction</h3>
          </div>

          <div className="flex rounded-xl bg-slate-100 p-1">
            {['Expense', 'Income'].map((typeOption) => (
              <button
                key={typeOption}
                type="button"
                onClick={() => {
                  setTxnType(typeOption);
                  if (typeOption === 'Income') {
                    const otherCat = categories.find((c) => c.name === 'Other');
                    if (otherCat) setCategoryId(String(otherCat.category_id));
                    setPredictionInfo(null);
                  } else {
                    setManualOverride(false);
                  }
                }}
                className={`rounded-lg px-4 py-1.5 text-xs font-semibold transition ${
                  txnType === typeOption
                    ? 'bg-white text-indigo-700 shadow-sm'
                    : 'text-slate-600'
                }`}
              >
                {typeOption}
              </button>
            ))}
          </div>
        </div>

        <div className="grid gap-4 md:grid-cols-12">
          <div className="md:col-span-5">
            <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-500">
              Description
            </label>
            <input
              type="text"
              required
              value={description}
              onChange={(e) => {
                setDescription(e.target.value);
                setManualOverride(false);
              }}
              placeholder="e.g., Zomato Dinner, Metro Pass, Zerodha SIP, Apollo Lab"
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm outline-none transition focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
            />
            {predictionInfo && txnType === 'Expense' && (
              <p className="mt-1.5 inline-flex items-center gap-1.5 rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-medium text-indigo-700">
                <Sparkles className="h-3.5 w-3.5" />
                <span>
                  Auto-matched: <strong>{predictionInfo.category_name}</strong> (
                  {predictionInfo.method === 'tier1_keyword'
                    ? 'Tier 1 Keyword'
                    : predictionInfo.method === 'tier2_nb'
                      ? `Tier 2 ML ${Math.round(predictionInfo.confidence * 100)}%`
                      : 'Default'}
                  )
                </span>
              </p>
            )}
          </div>

          <div className="md:col-span-2">
            <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-500">
              Amount (₹)
            </label>
            <input
              type="number"
              required
              min="1"
              step="0.01"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              placeholder="4800"
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm outline-none transition focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
            />
          </div>

          <div className="md:col-span-2">
            <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-500">
              Date
            </label>
            <input
              type="date"
              required
              value={txnDate}
              onChange={(e) => setTxnDate(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3 py-2.5 text-sm outline-none transition focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
            />
          </div>

          <div className="md:col-span-3">
            <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-500">
              Category
            </label>
            <div className="flex gap-2">
              <select
                value={categoryId}
                onChange={(e) => {
                  setCategoryId(e.target.value);
                  setManualOverride(true);
                }}
                className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm outline-none transition focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
              >
                {categories.map((cat) => (
                  <option key={cat.category_id} value={cat.category_id}>
                    {cat.name}
                  </option>
                ))}
              </select>

              <button
                type="submit"
                disabled={submitting}
                className="shrink-0 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700 disabled:opacity-60"
              >
                {submitting ? 'Saving...' : 'Add'}
              </button>
            </div>
          </div>
        </div>
      </form>

      {/* Filter & Ledger Table */}
      <div className="rounded-2xl border border-slate-200 bg-white shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 p-4">
          <div className="relative min-w-[240px] flex-1">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search merchant or description..."
              className="w-full rounded-xl border border-slate-200 py-2 pl-9 pr-3 text-sm outline-none focus:border-indigo-500"
            />
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Filter className="h-4 w-4 text-slate-400" />
            <select
              value={filterCat}
              onChange={(e) => setFilterCat(e.target.value)}
              className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-700 outline-none"
            >
              <option value="">All Categories</option>
              {categories.map((c) => (
                <option key={c.category_id} value={c.category_id}>
                  {c.name}
                </option>
              ))}
            </select>

            <select
              value={filterType}
              onChange={(e) => setFilterType(e.target.value)}
              className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-700 outline-none"
            >
              <option value="">All Types</option>
              <option value="Expense">Expense</option>
              <option value="Income">Income</option>
            </select>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
              <tr>
                <th className="px-5 py-3.5">Date</th>
                <th className="px-5 py-3.5">Description</th>
                <th className="px-5 py-3.5">Category</th>
                <th className="px-5 py-3.5 text-right">Amount</th>
                <th className="px-5 py-3.5 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={5} className="px-5 py-10 text-center text-slate-400">
                    Loading transactions...
                  </td>
                </tr>
              ) : filtered.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-5 py-10 text-center text-slate-400">
                    No transactions match the current filter.
                  </td>
                </tr>
              ) : (
                filtered.map((txn) => (
                  <tr
                    key={txn.txn_id}
                    className={txn.is_anomaly ? 'bg-rose-50/60' : 'hover:bg-slate-50/70'}
                  >
                    <td className="whitespace-nowrap px-5 py-3.5 font-medium text-slate-600">
                      {formatDateDMY(txn.txn_date)}
                    </td>
                    <td className="px-5 py-3.5">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-semibold text-slate-800">
                          {txn.description}
                        </span>
                        {txn.is_anomaly && (
                          <span
                            title={txn.anomaly_reason}
                            className="inline-flex items-center gap-1 rounded-full bg-rose-100 px-2.5 py-0.5 text-xs font-semibold text-rose-700"
                          >
                            <AlertTriangle className="h-3.5 w-3.5" />
                            <span>
                              Unusual Spend ({txn.z_score ? `Z = ${txn.z_score}` : 'Z > 2.0'})
                            </span>
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="whitespace-nowrap px-5 py-3.5">
                      <span className="inline-flex items-center gap-1.5 rounded-full bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-700">
                        <span
                          className="h-2 w-2 rounded-full"
                          style={{
                            backgroundColor:
                              CATEGORY_COLORS[txn.category_name] || '#64748b',
                          }}
                        />
                        {txn.category_name}
                      </span>
                    </td>
                    <td
                      className={`whitespace-nowrap px-5 py-3.5 text-right font-bold ${
                        txn.txn_type === 'Income' ? 'text-emerald-600' : 'text-slate-900'
                      }`}
                    >
                      {txn.txn_type === 'Income' ? '+' : '-'}
                      {formatINR(txn.amount)}
                    </td>
                    <td className="whitespace-nowrap px-5 py-3.5 text-right">
                      <button
                        type="button"
                        onClick={() => handleDelete(txn.txn_id)}
                        title="Delete transaction"
                        className="rounded-lg p-1.5 text-slate-400 transition hover:bg-rose-100 hover:text-rose-600"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
