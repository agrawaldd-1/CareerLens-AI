import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Trash2, Search } from 'lucide-react';
import { analysesApi } from '../services/api';

export default function HistoryPage() {
  const [items, setItems] = useState([]);
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);

  const load = () => {
    analysesApi.list(page, 10, search).then((res) => {
      setItems(res.data.items || []);
      setTotal(res.data.total || 0);
    });
  };

  useEffect(() => { load(); }, [page, search]);

  const handleDelete = async (id) => {
    await analysesApi.remove(id);
    load();
  };

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-2xl font-bold">Analysis History ({total})</h1>
        <div className="relative">
          <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-400" />
          <input
            value={search}
            onChange={(e) => { setPage(1); setSearch(e.target.value); }}
            placeholder="Search job title..."
            className="pl-9 pr-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
          />
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 divide-y divide-slate-200 dark:divide-slate-800">
        {items.length === 0 ? (
          <div className="p-6 text-sm text-slate-500">No matching analyses found.</div>
        ) : (
          items.map((a) => (
            <div key={a.id} className="p-4 flex items-center justify-between gap-4">
              <Link to={`/results/${a.id}`} className="flex-1">
                <div className="font-semibold hover:text-brand-600">{a.jd_title}</div>
                <div className="text-xs text-slate-500">{a.resume_filename} · Score: {a.overall_compatibility_score}%</div>
              </Link>
              <button onClick={() => handleDelete(a.id)} className="text-slate-400 hover:text-red-500" aria-label="Delete analysis">
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
          ))
        )}
      </div>

      {total > 10 && (
        <div className="flex justify-center gap-2">
          <button disabled={page <= 1} onClick={() => setPage((p) => p - 1)} className="px-3 py-1 rounded border text-sm disabled:opacity-40">Prev</button>
          <span className="px-3 py-1 text-sm">Page {page}</span>
          <button disabled={page * 10 >= total} onClick={() => setPage((p) => p + 1)} className="px-3 py-1 rounded border text-sm disabled:opacity-40">Next</button>
        </div>
      )}
    </div>
  );
}
