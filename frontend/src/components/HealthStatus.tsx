import React, { useEffect, useState } from 'react';
import { checkBackendHealth, HealthCheckResponse } from '../services/api';
import { Activity, CheckCircle2, XCircle, RefreshCw } from 'lucide-react';

export const HealthStatus: React.FC = () => {
  const [health, setHealth] = useState<HealthCheckResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const fetchHealth = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await checkBackendHealth();
      setHealth(data);
    } catch (err: any) {
      setError(err.message || 'Failed to connect to backend server');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchHealth();
  }, []);

  return (
    <div className="flex items-center gap-3 bg-slate-900/80 border border-slate-800 rounded-xl px-4 py-3 shadow-lg backdrop-blur-md">
      <div className="flex items-center justify-center p-2 rounded-lg bg-slate-800 text-slate-300">
        <Activity className="w-5 h-5 text-brand-500" />
      </div>
      <div className="flex-1">
        <div className="text-xs uppercase tracking-wider text-slate-400 font-semibold">FastAPI Service</div>
        <div className="flex items-center gap-2 text-sm font-medium">
          {loading ? (
            <span className="text-slate-400 flex items-center gap-1.5">
              <RefreshCw className="w-3.5 h-3.5 animate-spin" /> Connecting...
            </span>
          ) : error ? (
            <span className="text-rose-400 flex items-center gap-1.5">
              <XCircle className="w-4 h-4" /> Offline
            </span>
          ) : (
            <span className="text-emerald-400 flex items-center gap-1.5">
              <CheckCircle2 className="w-4 h-4" /> Online ({health?.version})
            </span>
          )}
        </div>
      </div>
      <button
        onClick={fetchHealth}
        disabled={loading}
        title="Refresh Status"
        className="p-1.5 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition-colors disabled:opacity-50"
      >
        <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
      </button>
    </div>
  );
};
