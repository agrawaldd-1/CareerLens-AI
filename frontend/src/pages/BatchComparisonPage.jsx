import { useEffect, useState } from 'react';
import { Download } from 'lucide-react';
import { analysesApi, jobsApi, resumesApi } from '../services/api';

export default function BatchComparisonPage() {
  const [resumes, setResumes] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [selectedIds, setSelectedIds] = useState([]);
  const [jobId, setJobId] = useState('');
  const [results, setResults] = useState([]);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    resumesApi.list(1, 20).then((r) => setResumes(r.data.items || []));
    jobsApi.list(1, 20).then((j) => {
      setJobs(j.data.items || []);
      if (j.data.items?.length) setJobId(j.data.items[0].id);
    });
  }, []);

  const toggleResume = (id) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : prev.length < 5 ? [...prev, id] : prev
    );
  };

  const runBatch = async () => {
    if (!selectedIds.length || !jobId) {
      setError('Select 1–5 resumes and a target job description.');
      return;
    }
    setError('');
    setRunning(true);
    try {
      const res = await analysesApi.analyzeBatch({ resume_ids: selectedIds, job_id: jobId });
      setResults(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Batch comparison failed.');
    } finally {
      setRunning(false);
    }
  };

  const exportCsv = () => {
    const header = 'Filename,CompatibilityScore,SkillCoverage,MatchedCount,MissingCount\n';
    const rows = results
      .map((r) => `"${r.resume_filename}",${r.overall_compatibility_score},${r.skill_coverage_percent},${r.matched_skills.length},${r.missing_skills.length}`)
      .join('\n');
    const blob = new Blob([header + rows], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'careerlens_batch_comparison.csv';
    a.click();
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Batch Document Comparison</h1>
        <p className="text-sm text-slate-500">Compare up to 5 resumes against a target job description using transparent score breakdowns.</p>
      </div>
      {error && <div className="p-3 rounded-lg bg-red-50 text-red-700 text-sm">{error}</div>}

      <div className="p-6 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 space-y-4">
        <select
          value={jobId}
          onChange={(e) => setJobId(e.target.value)}
          className="w-full max-w-md px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
        >
          {jobs.map((j) => (
            <option key={j.id} value={j.id} className="dark:bg-slate-900">{j.title}</option>
          ))}
        </select>

        <div className="flex flex-wrap gap-2">
          {resumes.map((r) => (
            <button
              key={r.id}
              onClick={() => toggleResume(r.id)}
              className={`px-3 py-1.5 rounded-lg text-sm border ${
                selectedIds.includes(r.id)
                  ? 'border-brand-600 bg-brand-50 text-brand-700 dark:bg-brand-600/20 dark:text-brand-100'
                  : 'border-slate-300 dark:border-slate-700'
              }`}
            >
              {r.filename}
            </button>
          ))}
        </div>

        <button
          onClick={runBatch}
          disabled={running}
          className="px-5 py-2.5 rounded-lg bg-brand-600 text-white text-sm font-semibold hover:bg-brand-700 disabled:opacity-50"
        >
          {running ? 'Comparing...' : `Compare Selected (${selectedIds.length}/5)`}
        </button>
      </div>

      {results.length > 0 && (
        <div className="p-6 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-bold">Comparison Results (Document Relevance Only)</h2>
            <button onClick={exportCsv} className="inline-flex items-center gap-1.5 text-sm font-medium text-brand-600">
              <Download className="w-4 h-4" /> Export CSV
            </button>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
                <tr>
                  <th className="py-2">Resume</th>
                  <th className="py-2">Overall Score</th>
                  <th className="py-2">Skill Coverage</th>
                  <th className="py-2">Matched</th>
                  <th className="py-2">Missing</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                {results.map((r) => (
                  <tr key={r.id}>
                    <td className="py-2.5 font-medium">{r.resume_filename}</td>
                    <td className="py-2.5 font-bold text-brand-600">{r.overall_compatibility_score}%</td>
                    <td className="py-2.5">{r.skill_coverage_percent}%</td>
                    <td className="py-2.5">{r.matched_skills.length}</td>
                    <td className="py-2.5">{r.missing_skills.length}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
