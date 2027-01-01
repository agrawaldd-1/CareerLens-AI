import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Upload, AlertTriangle, Play } from 'lucide-react';
import { analysesApi, jobsApi, resumesApi } from '../services/api';

export default function ResumeAnalyzerPage() {
  const navigate = useNavigate();
  const [resumes, setResumes] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [selectedResume, setSelectedResume] = useState(null);
  const [selectedJobId, setSelectedJobId] = useState('');
  const [uploading, setUploading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    resumesApi.list(1, 20).then((r) => {
      setResumes(r.data.items || []);
      if (r.data.items?.length) setSelectedResume(r.data.items[0]);
    });
    jobsApi.list(1, 20).then((j) => {
      setJobs(j.data.items || []);
      if (j.data.items?.length) setSelectedJobId(j.data.items[0].id);
    });
  }, []);

  const handleUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError('');
    setUploading(true);
    try {
      const res = await resumesApi.upload(file);
      setSelectedResume(res.data);
      setResumes((prev) => [res.data, ...prev]);
    } catch (err) {
      setError(err.response?.data?.detail || 'Resume upload failed.');
    } finally {
      setUploading(false);
    }
  };

  const handleAnalyze = async () => {
    if (!selectedResume || !selectedJobId) {
      setError('Select both a resume and a job description.');
      return;
    }
    setError('');
    setAnalyzing(true);
    try {
      const res = await analysesApi.analyze({
        resume_id: selectedResume.id,
        job_id: selectedJobId,
      });
      navigate(`/results/${res.data.id}`);
    } catch (err) {
      setError(err.response?.data?.detail || 'Analysis failed.');
    } finally {
      setAnalyzing(false);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <h1 className="text-2xl font-bold">Resume Analyzer</h1>
      {error && <div className="p-3 rounded-lg bg-red-50 text-red-700 text-sm">{error}</div>}

      <div className="grid lg:grid-cols-3 gap-6">
        <div className="space-y-4 p-6 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900">
          <h2 className="font-semibold">1. Upload Resume (PDF or DOCX)</h2>
          <label className="flex flex-col items-center justify-center border-2 border-dashed border-slate-300 dark:border-slate-700 rounded-xl p-6 cursor-pointer hover:border-brand-500">
            <Upload className="w-6 h-6 text-brand-600 mb-2" />
            <span className="text-sm font-medium">{uploading ? 'Uploading & Parsing...' : 'Choose PDF or DOCX'}</span>
            <input type="file" accept=".pdf,.docx" onChange={handleUpload} className="hidden" />
          </label>

          <div className="space-y-2">
            <label className="text-xs font-semibold uppercase text-slate-500">Saved Resumes</label>
            <select
              value={selectedResume?.id || ''}
              onChange={(e) => setSelectedResume(resumes.find((r) => r.id === e.target.value) || null)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
            >
              {resumes.map((r) => (
                <option key={r.id} value={r.id} className="dark:bg-slate-900">
                  {r.filename}
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-2">
            <label className="text-xs font-semibold uppercase text-slate-500">2. Target Job Description</label>
            <select
              value={selectedJobId}
              onChange={(e) => setSelectedJobId(e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
            >
              <option value="" className="dark:bg-slate-900">-- Select Job Description --</option>
              {jobs.map((j) => (
                <option key={j.id} value={j.id} className="dark:bg-slate-900">
                  {j.title}
                </option>
              ))}
            </select>
          </div>

          <button
            onClick={handleAnalyze}
            disabled={analyzing || !selectedResume || !selectedJobId}
            className="w-full flex items-center justify-center gap-2 py-2.5 rounded-lg bg-brand-600 text-white font-semibold hover:bg-brand-700 disabled:opacity-50"
          >
            <Play className="w-4 h-4" />
            {analyzing ? 'Running Matching Engine...' : 'Run Compatibility Analysis'}
          </button>
        </div>

        <div className="lg:col-span-2 p-6 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 space-y-4">
          <h2 className="font-semibold">Extracted Resume Intelligence</h2>
          {!selectedResume ? (
            <p className="text-sm text-slate-500">Upload or select a resume to inspect extracted sections, skills, and classification.</p>
          ) : (
            <div className="space-y-4">
              <div className="flex flex-wrap gap-3">
                <div className="px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 text-sm">
                  Category:{' '}
                  <strong>{selectedResume.predicted_category || 'Not classified (artifacts not loaded)'}</strong>
                </div>
                {selectedResume.classification_confidence != null && (
                  <div className="px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 text-sm">
                    Confidence: <strong>{(selectedResume.classification_confidence * 100).toFixed(1)}%</strong>
                  </div>
                )}
              </div>

              {selectedResume.low_confidence_warning && (
                <div className="flex items-center gap-2 p-3 rounded-lg bg-amber-50 text-amber-800 dark:bg-amber-950/40 dark:text-amber-200 text-xs">
                  <AlertTriangle className="w-4 h-4 shrink-0" />
                  Low classification confidence (&lt;35%). Raw softmax scores are not calibrated certainty; resume may span multiple domains.
                </div>
              )}

              {selectedResume.top_predictions?.length > 0 && (
                <div className="flex flex-wrap items-center gap-2 text-xs text-slate-600 dark:text-slate-300">
                  <span className="font-semibold">Top Predictions:</span>
                  {selectedResume.top_predictions.map((p) => (
                    <span key={p.category} className="px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800">
                      {p.category}: {(p.confidence * 100).toFixed(1)}%
                    </span>
                  ))}
                </div>
              )}

              <div>
                <h3 className="text-sm font-semibold mb-2">Extracted Skills ({selectedResume.extracted_skills.length})</h3>
                <div className="flex flex-wrap gap-2">
                  {selectedResume.extracted_skills.map((s) => (
                    <span key={s} className="px-2.5 py-1 rounded-full text-xs font-medium bg-brand-50 text-brand-700 dark:bg-brand-600/20 dark:text-brand-100">
                      {s}
                    </span>
                  ))}
                </div>
              </div>

              <div>
                <h3 className="text-sm font-semibold mb-2">Detected Sections ({Object.keys(selectedResume.sections || {}).length})</h3>
                <div className="max-h-64 overflow-y-auto p-3 rounded-lg bg-slate-50 dark:bg-slate-950 text-xs font-mono whitespace-pre-wrap">
                  {selectedResume.extracted_text}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
