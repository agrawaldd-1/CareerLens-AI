import { useEffect, useState } from 'react';
import { AlertCircle, CheckCircle2 } from 'lucide-react';
import { modelsApi } from '../services/api';

const ARCHITECTURES = [
  { name: 'TF-IDF + Logistic Regression / Linear SVM', role: 'Traditional ML Baselines', details: '8,000-dim sublinear TF-IDF unigrams & bigrams with class weighting.' },
  { name: 'PyTorch ANN', role: 'Custom Neural Network', details: 'Linear(8000→512) → ReLU → Dropout → Linear(512→256) → ReLU → Output with CrossEntropyLoss.' },
  { name: 'RNN / LSTM / Bidirectional LSTM', role: 'Sequential Models', details: 'Word2Vec-initialized 100d embeddings + BiLSTM + masked mean pooling + gradient clipping.' },
  { name: 'DistilBERT (distilbert-base-uncased)', role: 'Fine-Tuned Transformer', details: 'AdamW, linear warmup, mixed precision, dynamic padding.' },
  { name: 'Sentence-BERT (MiniLM / MPNet)', role: 'Semantic Matching', details: 'Tokenizer-aware chunking + normalized cosine similarity evaluated on STSB & Resume-JD benchmark.' },
];

export default function ModelLabPage() {
  const [status, setStatus] = useState(null);
  const [metrics, setMetrics] = useState(null);

  useEffect(() => {
    modelsApi.status().then((r) => setStatus(r.data)).catch(() => {});
    modelsApi.metrics().then((r) => setMetrics(r.data)).catch(() => {});
  }, []);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Model Laboratory</h1>
        <p className="text-sm text-slate-500">Verified artifact readiness, model architectures, and Colab evaluation metrics.</p>
      </div>

      {status && (
        <div className={`p-4 rounded-xl border flex items-start gap-3 ${
          status.artifacts_loaded
            ? 'border-emerald-200 bg-emerald-50 text-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-200'
            : 'border-amber-200 bg-amber-50 text-amber-900 dark:bg-amber-950/40 dark:text-amber-200'
        }`}>
          {status.artifacts_loaded ? <CheckCircle2 className="w-5 h-5 mt-0.5" /> : <AlertCircle className="w-5 h-5 mt-0.5" />}
          <div className="text-sm">
            <div className="font-bold">
              Training Artifacts Status: {status.artifacts_loaded ? `LOADED (${status.model_version})` : 'NOT YET LOADED'}
            </div>
            {!status.artifacts_loaded && (
              <p className="mt-1">
                {status.unavailable_reason || 'Run notebooks/CareerLens_AI.ipynb in Google Colab and extract careerlens_artifacts.zip into backend/artifacts/.'}
              </p>
            )}
          </div>
        </div>
      )}

      <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
        {ARCHITECTURES.map((a) => (
          <div key={a.name} className="p-5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 space-y-2">
            <div className="text-xs font-semibold uppercase text-brand-600">{a.role}</div>
            <h3 className="font-bold">{a.name}</h3>
            <p className="text-sm text-slate-600 dark:text-slate-300">{a.details}</p>
          </div>
        ))}
      </div>

      {metrics?.classification?.length > 0 && (
        <div className="p-6 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 space-y-3">
          <h2 className="font-bold">Verified Classification Metrics (From Colab Export)</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
                <tr>
                  <th className="py-2">Model</th>
                  <th className="py-2">Val Accuracy</th>
                  <th className="py-2">Val Macro F1</th>
                  <th className="py-2">Val Weighted F1</th>
                  <th className="py-2">Size (MB)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                {metrics.classification.map((m) => (
                  <tr key={m.model}>
                    <td className="py-2 font-medium">{m.model}</td>
                    <td className="py-2">{m.val_accuracy}</td>
                    <td className="py-2">{m.val_macro_f1}</td>
                    <td className="py-2">{m.val_weighted_f1}</td>
                    <td className="py-2">{m.size_mb}</td>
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
