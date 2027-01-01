import { useAuth } from '../context/AuthContext';

export default function ProfilePage() {
  const { user, logout } = useAuth();

  return (
    <div className="max-w-3xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <h1 className="text-2xl font-bold">Profile & Privacy</h1>
      <div className="p-6 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 space-y-3">
        <div>
          <div className="text-xs text-slate-500">Name</div>
          <div className="font-semibold">{user?.name}</div>
        </div>
        <div>
          <div className="text-xs text-slate-500">Email</div>
          <div className="font-semibold">{user?.email}</div>
        </div>
        <p className="text-xs text-slate-500 pt-2">
          CareerLens AI stores only extracted text and structured analysis metadata — original PDF/DOCX binaries are not retained on disk. You may delete individual resumes, job descriptions, or analyses at any time.
        </p>
        <button onClick={logout} className="px-4 py-2 rounded-lg border border-red-300 text-red-600 text-sm font-semibold hover:bg-red-50">
          Sign Out
        </button>
      </div>
    </div>
  );
}
