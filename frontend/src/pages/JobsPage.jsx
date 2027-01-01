import { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { Trash2 } from 'lucide-react';
import { jobsApi } from '../services/api';

export default function JobsPage() {
  const [jobs, setJobs] = useState([]);
  const [error, setError] = useState('');
  const { register, handleSubmit, reset, formState: { isSubmitting } } = useForm();

  const loadJobs = () => {
    jobsApi.list(1, 20).then((res) => setJobs(res.data.items || [])).catch(() => {});
  };

  useEffect(() => { loadJobs(); }, []);

  const onSubmit = async (data) => {
    setError('');
    try {
      await jobsApi.create({
        title: data.title,
        description: data.description,
        required_skills: data.required_skills.split(',').map((s) => s.trim()).filter(Boolean),
        preferred_skills: data.preferred_skills.split(',').map((s) => s.trim()).filter(Boolean),
        responsibilities: data.responsibilities || '',
        qualifications: data.qualifications || '',
      });
      reset();
      loadJobs();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to save job description.');
    }
  };

  const handleDelete = async (id) => {
    await jobsApi.remove(id);
    setJobs((prev) => prev.filter((j) => j.id !== id));
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 grid lg:grid-cols-2 gap-8">
      <div className="p-6 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 space-y-4">
        <h1 className="text-xl font-bold">Create Job Description</h1>
        {error && <div className="p-3 rounded-lg bg-red-50 text-red-700 text-sm">{error}</div>}
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-3">
          <input
            {...register('title', { required: true })}
            placeholder="Job Title (e.g., Machine Learning Engineer)"
            className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
          />
          <textarea
            {...register('description', { required: true })}
            rows={4}
            placeholder="Full job description..."
            className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
          />
          <input
            {...register('required_skills')}
            placeholder="Required skills (comma-separated: Python, PyTorch, FastAPI)"
            className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
          />
          <input
            {...register('preferred_skills')}
            placeholder="Preferred skills (comma-separated: Docker, AWS)"
            className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
          />
          <textarea
            {...register('responsibilities')}
            rows={2}
            placeholder="Key responsibilities (optional)"
            className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
          />
          <textarea
            {...register('qualifications')}
            rows={2}
            placeholder="Qualifications & education (optional)"
            className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
          />
          <button
            type="submit"
            disabled={isSubmitting}
            className="w-full py-2.5 rounded-lg bg-brand-600 text-white font-semibold hover:bg-brand-700 disabled:opacity-50"
          >
            {isSubmitting ? 'Saving...' : 'Save Job Description'}
          </button>
        </form>
      </div>

      <div className="space-y-4">
        <h2 className="text-xl font-bold">Saved Job Descriptions ({jobs.length})</h2>
        {jobs.length === 0 ? (
          <div className="p-6 rounded-xl border border-slate-200 dark:border-slate-800 text-sm text-slate-500">
            No job descriptions saved yet.
          </div>
        ) : (
          jobs.map((j) => (
            <div key={j.id} className="p-5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 space-y-2">
              <div className="flex items-start justify-between">
                <h3 className="font-bold">{j.title}</h3>
                <button onClick={() => handleDelete(j.id)} className="text-slate-400 hover:text-red-500" aria-label="Delete job">
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
              <p className="text-sm text-slate-600 dark:text-slate-300 line-clamp-2">{j.description}</p>
              <div className="flex flex-wrap gap-1.5">
                {j.required_skills.map((s) => (
                  <span key={s} className="px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-xs">{s}</span>
                ))}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
