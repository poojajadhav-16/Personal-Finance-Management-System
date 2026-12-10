import React, { useState } from 'react';
import { AuthProvider, useAuth } from './context/AuthContext';
import Navbar from './components/Navbar';
import AuthPage from './pages/AuthPage';
import DashboardPage from './pages/DashboardPage';
import TransactionsPage from './pages/TransactionsPage';
import ForecastGoalsPage from './pages/ForecastGoalsPage';

function MainShell() {
  const { user, token } = useAuth();
  const [activeTab, setActiveTab] = useState('dashboard');

  if (!user || !token) {
    return <AuthPage />;
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <Navbar activeTab={activeTab} setActiveTab={setActiveTab} />
      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:py-8">
        {activeTab === 'dashboard' && (
          <DashboardPage onNavigateToTransactions={() => setActiveTab('transactions')} />
        )}
        {activeTab === 'transactions' && <TransactionsPage />}
        {activeTab === 'forecast' && <ForecastGoalsPage />}
      </main>
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <MainShell />
    </AuthProvider>
  );
}
