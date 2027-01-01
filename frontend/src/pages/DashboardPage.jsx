import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { FileText, BarChart3, Briefcase, ArrowRight } from 'lucide-react';
import { analysesApi, jobsApi, resumesApi } from '../services/api';

export default function DashboardPage() {
  const [stats, setStats] = useState({ resumes: 0, jobs: 0, analyses: 0, avgScore: 0 });
  const [recent, setRecent] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([resumesApi.list(1, 5), jobsApi.list(1, 5), analysesApi.list(1, 5)])
      .then(([rRes, jRes, aRes]) => {
        const items = aRes.data.items || [];
        const avg = items.length
          ? items.reduce((acc, x) => acc + x.overall_compatibility_score, 0) / items.length
          : 0;
        setStats({
          resumes: rRes.data.total || 0,
          jobs: jRes.data.total || 0,
          analyses: aRes.data.total || 0,
          avgScore: Number(avg.toFixed(1)),
        });
        setRecent(items);
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="max-w-7xl mx-auto p-8 text-slate-500">Loading dashboard...</div>;
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Dashboard</h1>
          <p className="text-sm text-slate-500">Overview of your uploaded resumes, saved JDs, and compatibility analyses.</p>
        </div>
        <div className="flex gap-3">
          <Link to="/analyzer" className="px-4 py-2 rounded-lg bg-brand-600 text-white text-sm font-semibold hover:bg-brand-700">
            Upload Resume
          </Link>
          <Link to="/jobs" className="px-4 py-2 rounded-lg border border-slate-300 dark:border-slate-700 text-sm font-semibold">
            Add Job Description
          </Link>
        </div>
      </div>

      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: 'Total Resumes', value: stats.resumes, icon: FileText },
          { label: 'Saved Job Descriptions', value: stats.jobs, icon: Briefcase },
          { label: 'Total Analyses', value: stats.analyses, icon: BarChart3 },
          { label: 'Avg Compatibility Score', value: `${stats.avgScore}%`, icon: BarChart3 },
        ].map((c) => (
          <div key={c.label} className="p-5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900">
            <div className="flex items-center justify-between text-slate-500 text-sm">
              <span>{c.label}</span>
              <c.icon className="w-4 h-4 text-brand-600" />
            </div>
            <div className="text-2xl font-bold mt-2">{c.value}</div>
          </div>
        ))}
      </div>

      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="font-bold text-lg">Recent Analyses</h2>
          <Link to="/history" className="text-sm text-brand-600 flex items-center gap-1 hover:underline">
            View all <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
        {recent.length === 0 ? (
          <p className="text-sm text-slate-500">No analyses yet. Upload a resume and match it against a job description.</p>
        ) : (
          <div className="divide-y divide-slate-200 dark:divide-slate-800">
            {recent.map((a) => (
              <Link key={a.id} to={`/results/${a.id}`} className="py-3 flex items-center justify-between hover:bg-slate-50 dark:hover:bg-slate-800/50 px-2 rounded-lg">
                <div>
                  <div className="font-medium">{a.jd_title}</div>
                  <div className="text-xs text-slate-500">{a.resume_filename}</div>
                </div>
                <div className="text-sm font-bold text-brand-600">{a.overall_compatibility_score}%</div>
              </Link>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
