import { useEffect, useState } from 'react';
import { AlertCircle, CheckCircle2 } from 'lucide-react';
import { modelsApi } from '../services/api';

const ARCHITECTURES = [
  { id: 'logreg / svm', name: 'TF-IDF + Logistic Regression / Calibrated SVM', role: 'Traditional ML Baselines', details: '8,000-dim sublinear TF-IDF unigrams & bigrams with class weighting.' },
  { id: 'ann', name: 'PyTorch ANN', role: 'Custom Neural Network', details: 'Linear(8000→512) → ReLU → Dropout → Linear(512→256) → ReLU → Output with CrossEntropyLoss.' },
  { id: 'rnn / lstm / bilstm', name: 'Packed RNN / LSTM / Bidirectional LSTM', role: 'Sequential Models', details: 'Word2Vec-initialized 100d embeddings + packed sequences + masked mean pooling + gradient clipping.' },
  { id: 'distilbert', name: 'DistilBERT (distilbert-base-uncased)', role: 'Fine-Tuned Transformer', details: 'AdamW, linear warmup, mixed precision, dynamic padding.' },
  { id: 'sbert', name: 'Sentence-BERT (MiniLM / MPNet)', role: 'Semantic Matching', details: 'Tokenizer-aware chunking + cosine similarity evaluated on STSB val & test splits.' },
  { id: 'ner', name: 'Deterministic Skill Taxonomy & Regex Extractor', role: 'Entity Extraction (No Trained NER)', details: 'O*NET-aligned skill dictionary with alias normalization plus regex degree, certification, and experience extractors.' },
];

export default function ModelLabPage() {
  const [status, setStatus] = useState(null);
  const [metrics, setMetrics] = useState(null);

  useEffect(() => {
    modelsApi.status().then((r) => setStatus(r.data)).catch(() => {});
    modelsApi.metrics().then((r) => setMetrics(r.data)).catch(() => {});
  }, []);

  const championClassifier = status?.champion_models?.classification;
  const activeSemantic = status?.semantic_model || status?.champion_models?.semantic_matching;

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
          <div className="text-sm space-y-1">
            <div className="font-bold">
              Training Status: {status.training_status || 'NOT_TRAINED'}
              {status.is_smoke_artifact && ' (Smoke Run — Not Final Full-Training Results)'}
              {' · '}Artifacts: {status.artifacts_loaded ? `LOADED (v${status.model_version})` : 'NOT YET LOADED'}
            </div>
            <div>
              Profile: <strong>{status.serving_profile || 'full'}</strong>
              {' · '}Runtime: <strong>{status.runtime_engine || 'none'}</strong>
              {' · '}Precision: <strong>{status.quantization_precision || 'none'}</strong>
              {status.model_variant && status.model_variant !== 'untrained' && (
                <> {' · '}Variant: <strong>{status.model_variant}</strong></>
              )}
            </div>
            <div>
              Active Semantic Model: <strong>{activeSemantic || 'tfidf-cosine-fallback'}</strong>
              {championClassifier && <> · Selected Champion: <strong>{championClassifier}</strong></>}
            </div>
            {status.available_classifiers?.length > 0 && (
              <div>Available Inference Selectors: <strong>{status.available_classifiers.join(', ')}</strong></div>
            )}
            {status.evaluated_models?.length > 0 && (
              <div>Evaluated Research Models: <strong>{status.evaluated_models.join(', ')}</strong></div>
            )}
            {!status.artifacts_loaded && (
              <p className="pt-1">
                {status.unavailable_reason || 'Run notebooks/CareerLens_AI.ipynb in Google Colab and extract the artifact ZIP into backend/artifacts/.'}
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

      {metrics?.quantization && (
        <div className="p-5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 space-y-3">
          <h2 className="font-bold">
            ONNX {(metrics.quantization.precision || 'UINT8').toUpperCase()} Optimization Summary ({metrics.quantization.model_variant || metrics.model_variant || 'distilbert-onnx-uint8-standard'})
          </h2>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3 text-sm">
            <div>Original Safetensors: <strong>{metrics.quantization.original_safetensors_mb} MB</strong></div>
            <div>{(metrics.quantization.precision || 'uint8').toUpperCase()} ONNX: <strong>{metrics.quantization.uint8_onnx_mb ?? metrics.quantization.int8_onnx_mb} MB</strong> ({metrics.quantization.compression_ratio}x)</div>
            <div>Quantization: <strong>{metrics.quantization.method || 'dynamic_per_tensor_uint8_matmul_gemm_only'}</strong></div>
            <div>FP32 ONNX: <strong>{metrics.quantization.fp32_onnx_mb} MB</strong></div>
          </div>
          {metrics.quantization.validation && (
            <div className="text-xs text-slate-600 dark:text-slate-300 pt-1">
              Optimized Validation ({metrics.quantization.validation.samples} samples): Accuracy <strong>{(metrics.quantization.validation.accuracy * 100).toFixed(2)}%</strong> · Macro F1 <strong>{(metrics.quantization.validation.macro_f1 * 100).toFixed(2)}%</strong> · Weighted F1 <strong>{(metrics.quantization.validation.weighted_f1 * 100).toFixed(2)}%</strong> · FP32 Agreement <strong>{(metrics.quantization.validation.agreement_with_fp32 * 100).toFixed(2)}%</strong> · Gate: <strong>{metrics.quantization.validation.quality_gate}</strong>
            </div>
          )}
          {metrics.quantization.held_out_test && (
            <div className="text-xs text-slate-600 dark:text-slate-300">
              Optimized Held-Out Test ({metrics.quantization.held_out_test.samples} samples): Accuracy <strong>{(metrics.quantization.held_out_test.accuracy * 100).toFixed(2)}%</strong> · Macro F1 <strong>{(metrics.quantization.held_out_test.macro_f1 * 100).toFixed(2)}%</strong> · Weighted F1 <strong>{(metrics.quantization.held_out_test.weighted_f1 * 100).toFixed(2)}%</strong> · FP32 Agreement <strong>{(metrics.quantization.held_out_test.agreement_with_fp32 * 100).toFixed(2)}%</strong> · Gate: <strong>{metrics.quantization.held_out_test.quality_gate}</strong>
            </div>
          )}
        </div>
      )}

      {metrics?.champion_test_metrics && (
        <div className="p-5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900">
          <h2 className="font-bold mb-2">Held-Out Champion Test Metrics ({metrics.champion_test_metrics.classifier_id})</h2>
          <div className="flex flex-wrap gap-6 text-sm">
            <div>Test Accuracy: <strong>{metrics.champion_test_metrics.test_accuracy}</strong></div>
            <div>Test Macro F1: <strong>{metrics.champion_test_metrics.test_macro_f1}</strong></div>
            <div>Test Weighted F1: <strong>{metrics.champion_test_metrics.test_weighted_f1}</strong></div>
          </div>
        </div>
      )}

      {metrics?.classification?.length > 0 && (
        <div className="p-6 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 space-y-3">
          <h2 className="font-bold">Verified Validation Metrics (From Colab Export)</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
                <tr>
                  <th className="py-2">ID</th>
                  <th className="py-2">Model</th>
                  <th className="py-2">Val Accuracy</th>
                  <th className="py-2">Val Macro F1</th>
                  <th className="py-2">Val Weighted F1</th>
                  <th className="py-2">Train Time (s)</th>
                  <th className="py-2">Latency (ms)</th>
                  <th className="py-2">Size (MB)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                {metrics.classification.map((m) => (
                  <tr key={m.classifier_id || m.model}>
                    <td className="py-2 font-mono text-xs">{m.classifier_id || '-'}</td>
                    <td className="py-2 font-medium">{m.model}</td>
                    <td className="py-2">{m.val_accuracy}</td>
                    <td className="py-2">{m.val_macro_f1}</td>
                    <td className="py-2">{m.val_weighted_f1}</td>
                    <td className="py-2">{m.train_time_sec ?? '-'}</td>
                    <td className="py-2">{m.infer_time_ms_per_sample ?? '-'}</td>
                    <td className="py-2">{m.size_mb}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {metrics?.semantic_matching?.length > 0 && (
        <div className="p-6 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 space-y-3">
          <h2 className="font-bold">Verified SBERT Benchmark (STSB General Similarity — Not Resume–JD Accuracy)</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
                <tr>
                  <th className="py-2">Model</th>
                  <th className="py-2">Val Pearson</th>
                  <th className="py-2">Val Spearman</th>
                  <th className="py-2">Latency (ms/text)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                {metrics.semantic_matching.map((s) => (
                  <tr key={s.model}>
                    <td className="py-2 font-medium">{s.model}</td>
                    <td className="py-2">{s.val_pearson}</td>
                    <td className="py-2">{s.val_spearman}</td>
                    <td className="py-2">{s.latency_ms_per_text}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {metrics.stsb_test_metrics && (
            <div className="text-xs text-slate-500 pt-1">
              Held-out STSB Test ({metrics.stsb_test_metrics.model}): Pearson <strong>{metrics.stsb_test_metrics.test_pearson}</strong> · Spearman <strong>{metrics.stsb_test_metrics.test_spearman}</strong>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
