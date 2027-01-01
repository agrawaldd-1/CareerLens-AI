import { Link, useLocation } from 'react-router-dom';
import { BrainCircuit, LogOut, Moon, Sun, Menu, X } from 'lucide-react';
import { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';

const NAV_LINKS = [
  { to: '/dashboard', label: 'Dashboard' },
  { to: '/analyzer', label: 'Resume Analyzer' },
  { to: '/jobs', label: 'Job Descriptions' },
  { to: '/batch', label: 'Batch Compare' },
  { to: '/models', label: 'Model Lab' },
  { to: '/history', label: 'History' },
];

export default function Navbar() {
  const { user, logout } = useAuth();
  const { dark, toggleTheme } = useTheme();
  const { pathname } = useLocation();
  const [open, setOpen] = useState(false);

  return (
    <header className="sticky top-0 z-40 border-b border-slate-200 dark:border-slate-800 bg-white/85 dark:bg-slate-950/85 backdrop-blur">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
        <Link to="/" className="flex items-center gap-2 font-bold text-lg text-slate-900 dark:text-white">
          <BrainCircuit className="w-6 h-6 text-brand-600" />
          <span>CareerLens AI</span>
        </Link>

        {user && (
          <nav className="hidden md:flex items-center gap-1">
            {NAV_LINKS.map((l) => (
              <Link
                key={l.to}
                to={l.to}
                className={`px-3 py-1.5 rounded-lg text-sm font-medium transition ${
                  pathname === l.to
                    ? 'bg-brand-50 text-brand-700 dark:bg-brand-600/20 dark:text-brand-100'
                    : 'text-slate-600 hover:text-slate-900 dark:text-slate-300 dark:hover:text-white'
                }`}
              >
                {l.label}
              </Link>
            ))}
          </nav>
        )}

        <div className="flex items-center gap-2">
          <button
            onClick={toggleTheme}
            aria-label="Toggle theme"
            className="p-2 rounded-lg border border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-900"
          >
            {dark ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
          </button>

          {user ? (
            <>
              <Link
                to="/profile"
                className="hidden sm:inline-flex text-sm font-medium px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-200"
              >
                {user.name}
              </Link>
              <button
                onClick={logout}
                aria-label="Logout"
                className="p-2 rounded-lg text-slate-600 hover:text-red-600 dark:text-slate-300"
              >
                <LogOut className="w-4 h-4" />
              </button>
              <button
                onClick={() => setOpen((o) => !o)}
                className="md:hidden p-2 rounded-lg text-slate-600 dark:text-slate-300"
                aria-label="Toggle menu"
              >
                {open ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
              </button>
            </>
          ) : (
            <div className="flex items-center gap-2">
              <Link to="/login" className="text-sm font-medium px-3 py-1.5 text-slate-700 dark:text-slate-200">
                Sign in
              </Link>
              <Link
                to="/register"
                className="text-sm font-medium px-4 py-1.5 rounded-lg bg-brand-600 text-white hover:bg-brand-700"
              >
                Get Started
              </Link>
            </div>
          )}
        </div>
      </div>

      {user && open && (
        <div className="md:hidden border-t border-slate-200 dark:border-slate-800 px-4 py-3 space-y-1 bg-white dark:bg-slate-950">
          {NAV_LINKS.map((l) => (
            <Link
              key={l.to}
              to={l.to}
              onClick={() => setOpen(false)}
              className="block px-3 py-2 rounded-lg text-sm font-medium text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-900"
            >
              {l.label}
            </Link>
          ))}
        </div>
      )}
    </header>
  );
}
