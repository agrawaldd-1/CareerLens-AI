import { Link } from 'react-router-dom';
import { ArrowRight, BrainCircuit, CheckCircle2, FileSearch, Layers, ShieldCheck } from 'lucide-react';

const MODELS = [
  { name: 'PyTorch ANN', desc: 'Custom MLP over TF-IDF features with Dropout, Adam & class weighting.' },
  { name: 'Bidirectional LSTM', desc: 'Word2Vec-initialized sequential encoder with masked mean pooling.' },
  { name: 'DistilBERT', desc: 'Fine-tuned Transformer classifier using AdamW, warmup & mixed precision.' },
  { name: 'Sentence-BERT', desc: 'Tokenizer-aware semantic similarity (all-MiniLM-L6-v2 / all-mpnet-base-v2).' },
];

export default function LandingPage() {
  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-14 space-y-20">
      <section className="text-center max-w-3xl mx-auto space-y-6">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-semibold bg-brand-50 text-brand-700 dark:bg-brand-600/20 dark:text-brand-100">
          <BrainCircuit className="w-4 h-4" />
          Deep Learning Resume Intelligence & Semantic Matching
        </div>
        <h1 className="text-4xl sm:text-5xl font-extrabold tracking-tight text-slate-900 dark:text-white">
          Understand How Your Resume Aligns With Target Roles
        </h1>
        <p className="text-lg text-slate-600 dark:text-slate-300">
          CareerLens AI combines PyTorch neural networks, Transformer fine-tuning, hybrid NER, and
          Sentence-BERT semantic matching to surface skill gaps, evidence snippets, and actionable improvements.
        </p>
        <div className="flex flex-wrap justify-center gap-4 pt-2">
          <Link
            to="/register"
            className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-brand-600 text-white font-semibold hover:bg-brand-700 transition"
          >
            Start Analyzing <ArrowRight className="w-4 h-4" />
          </Link>
          <Link
            to="/models"
            className="inline-flex items-center gap-2 px-6 py-3 rounded-xl border border-slate-300 dark:border-slate-700 font-semibold hover:bg-slate-100 dark:hover:bg-slate-900 transition"
          >
            Explore Model Lab
          </Link>
        </div>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Disclaimer: CareerLens AI is a resume improvement assistant, not an automated hiring decision tool.
        </p>
      </section>

      <section className="grid md:grid-cols-3 gap-6">
        {[
          {
            icon: FileSearch,
            title: 'PDF & DOCX Section Parsing',
            body: 'Magic-byte validated upload, PII-aware preprocessing, and automatic section segmentation.',
          },
          {
            icon: Layers,
            title: '4-Tier Skill Gap Analysis',
            body: 'Distinguishes exact matches, semantic matches, related-but-unverified skills, and missing skills.',
          },
          {
            icon: ShieldCheck,
            title: 'Verified Artifact Pipeline',
            body: 'SHA-256 manifest verification for Colab-trained checkpoints with transparent readiness reporting.',
          },
        ].map((f) => (
          <div key={f.title} className="p-6 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 space-y-3">
            <f.icon className="w-7 h-7 text-brand-600" />
            <h3 className="font-bold text-lg">{f.title}</h3>
            <p className="text-sm text-slate-600 dark:text-slate-300">{f.body}</p>
          </div>
        ))}
      </section>

      <section className="space-y-6">
        <h2 className="text-2xl font-bold text-center">Deep Learning & NLP Stack</h2>
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {MODELS.map((m) => (
            <div key={m.name} className="p-5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 space-y-2">
              <div className="flex items-center gap-2 font-semibold text-brand-600">
                <CheckCircle2 className="w-4 h-4" />
                {m.name}
              </div>
              <p className="text-sm text-slate-600 dark:text-slate-300">{m.desc}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
