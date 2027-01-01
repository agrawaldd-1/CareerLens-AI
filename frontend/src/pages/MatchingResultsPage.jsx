import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import { analysesApi } from '../services/api';

export default function MatchingResultsPage() {
  const { id } = useParams();
  const [analysis, setAnalysis] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    analysesApi
      .get(id)
      .then((res) => setAnalysis(res.data))
      .catch(() => setError('Could not load analysis results.'));
  }, [id]);

  if (error) return <div className="max-w-5xl mx-auto p-8 text-red-600">{error}</div>;
  if (!analysis) return <div className="max-w-5xl mx-auto p-8 text-slate-500">Loading analysis...</div>;

  const chartData = Object.entries(analysis.section_scores || {}).map(([name, score]) => ({
    name: name.replace(/_/g, ' '),
    score,
  }));

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="p-6 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="text-xs uppercase font-semibold text-slate-500">Document Compatibility Analysis</div>
          <h1 className="text-2xl font-bold mt-1">{analysis.jd_title}</h1>
          <p className="text-sm text-slate-500">Resume: {analysis.resume_filename}</p>
        </div>
        <div className="text-right">
          <div className="text-4xl font-extrabold text-brand-600">{analysis.overall_compatibility_score}%</div>
          <div className="text-xs text-slate-500">Skill Coverage: {analysis.skill_coverage_percent}%</div>
        </div>
      </div>

      <div className="p-6 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900">
        <h2 className="font-bold mb-4">Section-Wise Score Breakdown</h2>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData}>
              <XAxis dataKey="name" tick={{ fontSize: 12 }} />
              <YAxis domain={[0, 100]} />
              <Tooltip />
              <Bar dataKey="score" fill="#4f46e5" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="grid md:grid-cols-3 gap-4">
        <div className="p-5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 space-y-2">
          <h3 className="font-bold text-emerald-600">Matched Skills ({analysis.matched_skills.length})</h3>
          <div className="flex flex-wrap gap-1.5">
            {analysis.matched_skills.map((m) => (
              <span key={m.skill} className="px-2.5 py-1 rounded-full text-xs bg-emerald-50 text-emerald-700 dark:bg-emerald-900/30 dark:text-emerald-200">
                {m.skill}
              </span>
            ))}
          </div>
        </div>
        <div className="p-5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 space-y-2">
          <h3 className="font-bold text-amber-600">Related (Unverified) ({analysis.related_skills.length})</h3>
          <div className="flex flex-wrap gap-1.5">
            {analysis.related_skills.map((r) => (
              <span key={r.skill} className="px-2.5 py-1 rounded-full text-xs bg-amber-50 text-amber-700 dark:bg-amber-900/30 dark:text-amber-200">
                {r.skill}
              </span>
            ))}
          </div>
        </div>
        <div className="p-5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 space-y-2">
          <h3 className="font-bold text-rose-600">Missing Skills ({analysis.missing_skills.length})</h3>
          <div className="flex flex-wrap gap-1.5">
            {analysis.missing_skills.map((m) => (
              <span key={m.skill} className="px-2.5 py-1 rounded-full text-xs bg-rose-50 text-rose-700 dark:bg-rose-900/30 dark:text-rose-200">
                {m.skill}
              </span>
            ))}
          </div>
        </div>
      </div>

      <div className="p-6 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 space-y-3">
        <h2 className="font-bold">Actionable Recommendations</h2>
        {analysis.recommendations.map((rec, i) => (
          <div key={i} className="p-3 rounded-lg bg-slate-50 dark:bg-slate-950 text-sm">
            <div className="font-semibold capitalize">{rec.type.replace(/_/g, ' ')}</div>
            <p className="text-slate-600 dark:text-slate-300 mt-0.5">{rec.text}</p>
          </div>
        ))}
        <p className="text-xs text-slate-500 pt-2">{analysis.disclaimer}</p>
      </div>
    </div>
  );
}
