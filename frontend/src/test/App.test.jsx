import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, it, expect, vi } from 'vitest';
import LandingPage from '../pages/LandingPage';
import LoginPage from '../pages/LoginPage';
import ModelLabPage from '../pages/ModelLabPage';
import { AuthProvider } from '../context/AuthContext';
import { ThemeProvider } from '../context/ThemeContext';

vi.mock('../services/api', () => ({
  authApi: { me: vi.fn().mockRejectedValue(new Error('unauth')), login: vi.fn(), register: vi.fn() },
  modelsApi: {
    status: vi.fn().mockResolvedValue({
      data: {
        artifacts_loaded: false,
        training_status: 'NOT_TRAINED',
        semantic_model: 'tfidf-cosine-fallback',
        available_classifiers: [],
        unavailable_reason: 'Run Colab notebook first.',
      },
    }),
    metrics: vi.fn().mockResolvedValue({ data: { classification: [] } }),
  },
}));

describe('CareerLens AI Frontend', () => {
  it('renders LandingPage with project title and disclaimer', () => {
    render(
      <MemoryRouter>
        <LandingPage />
      </MemoryRouter>
    );
    expect(screen.getByText(/Understand How Your Resume Aligns/i)).toBeInTheDocument();
    expect(screen.getByText(/not an automated hiring decision tool/i)).toBeInTheDocument();
  });

  it('renders LoginPage form fields', () => {
    render(
      <ThemeProvider>
        <AuthProvider>
          <MemoryRouter>
            <LoginPage />
          </MemoryRouter>
        </AuthProvider>
      </ThemeProvider>
    );
    expect(screen.getByText(/Sign in to CareerLens AI/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Sign In/i })).toBeInTheDocument();
  });

  it('renders ModelLabPage with honest NOT_TRAINED artifact status', async () => {
    render(
      <MemoryRouter>
        <ModelLabPage />
      </MemoryRouter>
    );
    expect(await screen.findByText(/NOT_TRAINED/i)).toBeInTheDocument();
    expect(screen.getByText(/tfidf-cosine-fallback/i)).toBeInTheDocument();
    expect(screen.getByText(/PyTorch ANN/i)).toBeInTheDocument();
  });
});
