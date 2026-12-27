import React, { useEffect, useState } from 'react'
import { api } from '../lib/api'
import { AttentionHeatmap, KnowledgeGraphSVG, LineChart } from '../components/Charts'

function readFileAsBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onerror = () => reject(new Error('Could not read the selected file.'))
    reader.onload = () => {
      if (typeof reader.result !== 'string') {
        reject(new Error('Could not encode the selected file.'))
        return
      }
      resolve(reader.result.slice(reader.result.indexOf(',') + 1))
    }
    reader.readAsDataURL(file)
  })
}

/* -------------------- OVERVIEW -------------------- */
export function OverviewPage({ onNavigate }: { onNavigate: (id: string) => void }) {
  const [data, setData] = useState<any>(null)
  const [err, setErr] = useState('')

  useEffect(() => {
    api('/api/v1/overview').then(setData).catch((e) => setErr(e.message))
  }, [])

  if (err) return <div className="alert">{err}</div>
  if (!data) return <div className="dim">Loading AstraOS telemetry...</div>

  const c = data.counts || {}
  const kpis = [
    { label: 'AI Models', value: c.models, foot: `${c.model_versions} versions`, nav: 'models', color: 'var(--cyan)' },
    { label: 'Training Runs', value: c.training_experiments, foot: `${c.datasets} datasets`, nav: 'training', color: 'var(--indigo)' },
    { label: 'RAG Documents', value: c.documents, foot: `${c.embeddings} indexed chunks`, nav: 'rag', color: 'var(--emerald)' },
    { label: 'Autonomous Agents', value: c.agents, foot: `${c.workflows} workflows run`, nav: 'agents', color: 'var(--amber)' },
    { label: 'Security Scans', value: c.security_scans, foot: `${c.vulnerabilities} findings logged`, nav: 'security', color: 'var(--rose)' },
    { label: 'APIs Registered', value: c.apis, foot: 'REST / GraphQL / gRPC', nav: 'apis', color: 'var(--cyan)' },
    { label: 'Evaluations', value: c.evaluations, foot: 'RAGAS & LLM-as-Judge', nav: 'evaluation', color: 'var(--emerald)' },
    { label: 'Deployments', value: c.deployments, foot: 'Docker & Minikube', nav: 'cloud', color: 'var(--indigo)' },
  ]

  return (
    <div className="stack">
      <div className="card" style={{ background: 'linear-gradient(120deg, #0d1a33, #0b1224)' }}>
        <div className="row" style={{ justifyContent: 'space-between' }}>
          <div>
            <div className="row mb-3">
              <span className="badge badge-cyan">v{data.version}</span>
              <span className="badge badge-green">Zero-Budget Local Mode</span>
              <span className="badge badge-indigo">15 Modules • 22 Entities</span>
            </div>
            <h2 style={{ margin: '0 0 6px', fontSize: 21 }}>AstraOS — Autonomous Enterprise AI Operating System</h2>
            <p className="dim" style={{ margin: 0, maxWidth: 740 }}>
              Unified control plane for Model Studio, Training Lab (SFT/LoRA/QLoRA/DPO/GRPO), Local Inference,
              Context &amp; AI Memory, Hybrid GraphRAG, Multi-Agent Orchestration (LangGraph/MCP/A2A), API Management,
              Cloud &amp; Distributed Labs, Observability, Evaluation, OWASP Security, and IAM/RBAC.
            </p>
          </div>
          <div className="row">
            <button className="btn btn-primary" onClick={() => onNavigate('agents')}>Launch Agent Studio</button>
            <button className="btn" onClick={() => onNavigate('security')}>Run Security Scan</button>
          </div>
        </div>
      </div>

      <div className="grid grid-4">
        {kpis.map((k) => (
          <div key={k.label} className="metric-card" style={{ cursor: 'pointer' }} onClick={() => onNavigate(k.nav)}>
            <div className="metric-label">{k.label}</div>
            <div className="metric-value" style={{ color: k.color }}>{k.value ?? 0}</div>
            <div className="metric-foot">{k.foot}</div>
          </div>
        ))}
      </div>

      <div className="grid grid-2">
        <div className="card">
          <div className="card-title">Runtime Integrations Status</div>
          <table>
            <thead><tr><th>Service</th><th>State</th><th>Active Mode</th></tr></thead>
            <tbody>
              <tr>
                <td>Ollama Local LLM</td>
                <td><span className={`badge ${data.services.ollama.available ? 'badge-green' : 'badge-amber'}`}>{data.services.ollama.available ? 'connected' : 'fallback'}</span></td>
                <td className="dim">{data.services.ollama.available ? `${data.services.ollama.models.length} models` : 'Built-in AstraOS synthesizer'}</td>
              </tr>
              <tr>
                <td>Qdrant Vector DB</td>
                <td><span className={`badge ${data.services.qdrant.available ? 'badge-green' : 'badge-amber'}`}>{data.services.qdrant.available ? 'connected' : 'fallback'}</span></td>
                <td className="dim">{data.services.qdrant.available ? data.services.qdrant.url : 'Local BM25 + TF-IDF Hybrid RRF'}</td>
              </tr>
              <tr>
                <td>Primary Relational DB</td>
                <td><span className="badge badge-green">active</span></td>
                <td className="dim">SQLAlchemy 22-entity schema (PostgreSQL ready)</td>
              </tr>
              <tr>
                <td>Prometheus &amp; OTel</td>
                <td><span className="badge badge-green">live</span></td>
                <td className="dim">/metrics &amp; span collector enabled</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div className="card">
          <div className="card-title">Quick Launch Laboratories</div>
          <div className="grid grid-2">
            {[
              ['models', 'Model Studio', 'GPT, BERT, ViT, MoE, Mamba, DDPM, VAE, GAN, JEPA'],
              ['training', 'Training Lab', 'LoRA, QLoRA, SFT, DPO, GRPO, Distillation'],
              ['rag', 'Enterprise RAG', 'Upload, Hybrid Search, GraphRAG & Citations'],
              ['iam', 'IAM & RBAC', 'JWT, OAuth2/OIDC Discovery & Keycloak Realm'],
            ].map(([id, title, sub]) => (
              <div key={id} onClick={() => onNavigate(id)} style={{ padding: 12, borderRadius: 10, border: '1px solid var(--border)', background: '#091020', cursor: 'pointer' }}>
                <div style={{ fontWeight: 600, color: 'var(--cyan)' }}>{title}</div>
                <div className="dim" style={{ fontSize: 11.5, marginTop: 4 }}>{sub}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}

/* -------------------- MODULE 1: AI MODEL STUDIO -------------------- */
export function ModelStudioPage() {
  const [models, setModels] = useState<any[]>([])
  const [catalog, setCatalog] = useState<any[]>([])
  const [arch, setArch] = useState('gpt')
  const [text, setText] = useState('AstraOS unifies autonomous AI agents and RAG pipelines')
  const [tokRes, setTokRes] = useState<any>(null)
  const [expRes, setExpRes] = useState<any>(null)
  const [err, setErr] = useState('')

  useEffect(() => {
    api('/api/v1/models').then(setModels).catch((e) => setErr(e.message))
    api('/api/v1/models/experiments/catalog').then(setCatalog).catch(() => {})
  }, [])

  const runTok = async () => {
    setErr('')
    try { setTokRes(await api('/api/v1/models/tokenize', { method: 'POST', body: JSON.stringify({ text, d_model: 16 }) })) }
    catch (e: any) { setErr(e.message) }
  }

  const runExp = async () => {
    setErr('')
    try { setExpRes(await api('/api/v1/models/experiments/run', { method: 'POST', body: JSON.stringify({ architecture: arch, text, d_model: 32 }) })) }
    catch (e: any) { setErr(e.message) }
  }

  return (
    <div className="stack">
      {err && <div className="alert">{err}</div>}
      <div className="grid grid-2">
        <div className="card">
          <div className="card-title">Architecture Experiment Lab <span className="badge badge-cyan">NumPy + Sklearn</span></div>
          <div className="field">
            <label>Architecture</label>
            <select className="select" value={arch} onChange={(e) => setArch(e.target.value)}>
              {catalog.map((c) => <option key={c.id} value={c.id}>{c.name} ({c.category})</option>)}
            </select>
          </div>
          <div className="field">
            <label>Input Prompt / Sequence</label>
            <input className="input" value={text} onChange={(e) => setText(e.target.value)} />
          </div>
          <div className="row">
            <button className="btn btn-primary" onClick={runExp}>Run Architecture Lab</button>
            <button className="btn" onClick={runTok}>Tokenize &amp; Attention Heatmap</button>
          </div>
        </div>

        <div className="card">
          <div className="card-title">Registered Model Catalog ({models.length})</div>
          <div className="table-wrap" style={{ maxHeight: 220, overflowY: 'auto' }}>
            <table>
              <thead><tr><th>Model</th><th>Category</th><th>Provider</th><th>Status</th></tr></thead>
              <tbody>
                {models.map((m) => (
                  <tr key={m.id}>
                    <td className="mono">{m.name}</td>
                    <td><span className="badge">{m.category}</span></td>
                    <td className="dim">{m.provider}</td>
                    <td><span className={`badge ${m.status === 'ready' ? 'badge-green' : 'badge-amber'}`}>{m.status}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {tokRes && (
        <div className="card">
          <div className="card-title">Tokenizer &amp; Scaled Dot-Product Attention ({tokRes.token_count} tokens)</div>
          <div className="row mb-3">
            {tokRes.tokens.map((t: string, i: number) => (
              <span key={i} className="badge badge-indigo mono">{t} #{tokRes.token_ids[i]}</span>
            ))}
          </div>
          <AttentionHeatmap matrix={tokRes.attention_matrix} labels={tokRes.tokens} />
        </div>
      )}

      {expRes && (
        <div className="card">
          <div className="card-title">{expRes.architecture} <span className="badge badge-green">Executed</span></div>
          {expRes.summary && <p className="dim" style={{ marginTop: 0 }}>{expRes.summary}</p>}
          {expRes.causal_attention && <AttentionHeatmap matrix={expRes.causal_attention} labels={expRes.tokens} />}
          {expRes.bidirectional_attention_sample && <AttentionHeatmap matrix={expRes.bidirectional_attention_sample} labels={expRes.masked_tokens} />}
          <div className="code-block mt-3">{JSON.stringify(expRes, null, 2)}</div>
        </div>
      )}
    </div>
  )
}

/* -------------------- MODULE 2: TRAINING LAB -------------------- */
export function TrainingLabPage() {
  const [exps, setExps] = useState<any[]>([])
  const [datasets, setDatasets] = useState<any[]>([])
  const [method, setMethod] = useState('LoRA')
  const [name, setName] = useState('Enterprise Adapter Run')
  const [rank, setRank] = useState(8)
  const [epochs, setEpochs] = useState(12)
  const [latest, setLatest] = useState<any>(null)
  const [err, setErr] = useState('')

  const refresh = () => {
    api('/api/v1/training/experiments').then(setExps).catch((e) => setErr(e.message))
    api('/api/v1/training/datasets').then(setDatasets).catch(() => {})
  }
  useEffect(() => { refresh() }, [])

  const launch = async () => {
    setErr('')
    try {
      const res = await api('/api/v1/training/run', { method: 'POST', body: JSON.stringify({ name, method, rank, epochs }) })
      setLatest(res)
      refresh()
    } catch (e: any) { setErr(e.message) }
  }

  const genSynth = async () => {
    try {
      await api('/api/v1/training/datasets/generate', { method: 'POST', body: JSON.stringify({ name: `synthetic-${Date.now()}`, domain: 'cybersecurity', count: 5 }) })
      refresh()
    } catch (e: any) { setErr(e.message) }
  }

  return (
    <div className="stack">
      {err && <div className="alert">{err}</div>}
      <div className="grid grid-2">
        <div className="card">
          <div className="card-title">Launch Fine-Tuning / Alignment Experiment</div>
          <div className="field"><label>Experiment Name</label><input className="input" value={name} onChange={(e) => setName(e.target.value)} /></div>
          <div className="grid grid-3">
            <div className="field">
              <label>Method</label>
              <select className="select" value={method} onChange={(e) => setMethod(e.target.value)}>
                {['SFT', 'LoRA', 'QLoRA', 'DPO', 'GRPO', 'RLHF', 'RLVR', 'DISTILLATION'].map((m) => <option key={m}>{m}</option>)}
              </select>
            </div>
            <div className="field"><label>LoRA Rank</label><input className="input" type="number" value={rank} onChange={(e) => setRank(Number(e.target.value))} /></div>
            <div className="field"><label>Steps/Epochs</label><input className="input" type="number" value={epochs} onChange={(e) => setEpochs(Number(e.target.value))} /></div>
          </div>
          <div className="row">
            <button className="btn btn-primary" onClick={launch}>Run Training Lab</button>
            <button className="btn" onClick={genSynth}>Generate Synthetic Dataset</button>
          </div>
        </div>

        <div className="card">
          <div className="card-title">Loss Convergence Curve {latest && <span className="badge badge-cyan">{latest.method}</span>}</div>
          <LineChart data={(latest?.loss_curve) || (exps[0]?.loss_curve) || []} valueKey="loss" color="#818cf8" />
          {latest && <div className="dim mt-2">{latest.summary}</div>}
        </div>
      </div>

      <div className="grid grid-2">
        <div className="card">
          <div className="card-title">Experiment History ({exps.length})</div>
          <div className="table-wrap">
            <table>
              <thead><tr><th>Name</th><th>Method</th><th>Metrics</th></tr></thead>
              <tbody>
                {exps.map((e) => (
                  <tr key={e.id}>
                    <td>{e.name}</td>
                    <td><span className="badge badge-indigo">{e.method}</span></td>
                    <td className="mono dim">{JSON.stringify(e.metrics).slice(0, 90)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="card">
          <div className="card-title">Datasets ({datasets.length})</div>
          <div className="table-wrap">
            <table>
              <thead><tr><th>Name</th><th>Domain</th><th>Samples</th></tr></thead>
              <tbody>
                {datasets.map((d) => (
                  <tr key={d.id}><td className="mono">{d.name}</td><td><span className="badge">{d.domain}</span></td><td>{d.sample_count}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  )
}

/* -------------------- MODULE 3: INFERENCE ENGINE -------------------- */
export function InferencePage() {
  const [prompt, setPrompt] = useState('How does LoRA and RAG work together in AstraOS?')
  const [model, setModel] = useState('auto')
  const [backend, setBackend] = useState<'auto' | 'ollama' | 'vllm' | 'transformers' | 'transformers-speculative'>('auto')
  const [draftModel, setDraftModel] = useState('')
  const [reasoningMode, setReasoningMode] = useState<'standard' | 'cot' | 'test-time-scaling' | 'rlm'>('standard')
  const [numCandidates, setNumCandidates] = useState(3)
  const [maxSubtasks, setMaxSubtasks] = useState(4)
  const [quantization, setQuantization] = useState<'none' | '4bit' | '8bit'>('none')
  const [kvCacheImpl, setKvCacheImpl] = useState<'dynamic' | 'static' | 'offloaded'>('dynamic')
  const [useCache, setUseCache] = useState(true)
  const [reply, setReply] = useState<any>(null)
  const [paramsB, setParamsB] = useState(7)
  const [seqLen, setSeqLen] = useState(4096)
  const [numCtx, setNumCtx] = useState(4096)
  const [maxTokens, setMaxTokens] = useState(512)
  const [quant, setQuant] = useState<any>(null)
  const [visionImage, setVisionImage] = useState<File | null>(null)
  const [visionPrompt, setVisionPrompt] = useState('Describe this image.')
  const [visionModel, setVisionModel] = useState('llava')
  const [visionReply, setVisionReply] = useState<any>(null)
  const [audioFile, setAudioFile] = useState<File | null>(null)
  const [whisperModel, setWhisperModel] = useState('openai/whisper-tiny')
  const [transcription, setTranscription] = useState<any>(null)
  const [multimodalError, setMultimodalError] = useState('')
  const [multimodalBusy, setMultimodalBusy] = useState(false)

  const run = async () => {
    const res = await api('/api/v1/inference/generate', {
      method: 'POST',
      body: JSON.stringify({
        prompt, model, use_cache: useCache, backend, num_ctx: numCtx, max_tokens: maxTokens,
        draft_model: draftModel, reasoning_mode: reasoningMode, num_candidates: numCandidates,
        max_subtasks: maxSubtasks,
        quantization: backend === 'transformers' || backend === 'transformers-speculative' ? quantization : 'none',
        kv_cache_impl: kvCacheImpl,
      }),
    })
    setReply(res)
  }
  const calc = async () => {
    const res = await api('/api/v1/inference/quantization-estimate', { method: 'POST', body: JSON.stringify({ params_billions: paramsB, seq_len: seqLen }) })
    setQuant(res)
  }
  const analyzeImage = async () => {
    if (!visionImage) return
    setMultimodalError('')
    setMultimodalBusy(true)
    try {
      const image_base64 = await readFileAsBase64(visionImage)
      setVisionReply(await api('/api/v1/inference/vision', {
        method: 'POST',
        body: JSON.stringify({ prompt: visionPrompt, model: visionModel, image_base64 }),
      }))
    } catch (e: any) {
      setMultimodalError(e.message)
    } finally {
      setMultimodalBusy(false)
    }
  }
  const transcribeAudio = async () => {
    if (!audioFile) return
    setMultimodalError('')
    setMultimodalBusy(true)
    try {
      const audio_base64 = await readFileAsBase64(audioFile)
      setTranscription(await api('/api/v1/inference/transcribe', {
        method: 'POST',
        body: JSON.stringify({ model: whisperModel, audio_base64 }),
      }))
    } catch (e: any) {
      setMultimodalError(e.message)
    } finally {
      setMultimodalBusy(false)
    }
  }
  useEffect(() => { calc() }, [])

  return (
    <div className="stack">
      <div className="grid grid-2">
        <div className="card">
          <div className="card-title">Local Inference Router &amp; Cache</div>
          <div className="field">
            <label>Local Engine</label>
            <select className="select" value={backend} onChange={(e) => setBackend(e.target.value as 'auto' | 'ollama' | 'vllm' | 'transformers' | 'transformers-speculative')}>
              <option value="auto">Auto (Ollama if running)</option>
              <option value="ollama">Ollama (local only)</option>
              <option value="vllm">vLLM (local only)</option>
              <option value="transformers">Transformers (local checkpoint)</option>
              <option value="transformers-speculative">Transformers speculative (local cache only)</option>
            </select>
          </div>
          <div className="field">
            <label>{backend === 'transformers' || backend === 'transformers-speculative' ? 'Target Model (already downloaded locally)' : 'Model (auto or installed model ID/tag)'}</label>
            <input className="input" value={model} onChange={(e) => setModel(e.target.value)} placeholder={backend === 'transformers' || backend === 'transformers-speculative' ? 'Local model path or cached Hugging Face model ID' : 'auto / llama3.2:3b / quantized model tag'} />
          </div>
          {backend === 'transformers-speculative' && (
            <div className="field">
              <label>Draft Model (already downloaded locally)</label>
              <input className="input" value={draftModel} onChange={(e) => setDraftModel(e.target.value)} placeholder="Local model path or cached Hugging Face model ID" />
            </div>
          )}
          <div className="field">
            <label>Reasoning Strategy (TTS/RLM require explicit local Ollama or vLLM)</label>
            <select className="select" value={reasoningMode} onChange={(e) => setReasoningMode(e.target.value as 'standard' | 'cot' | 'test-time-scaling' | 'rlm')}>
              <option value="standard">Standard</option>
              <option value="cot">Chain-of-thought prompt</option>
              <option value="test-time-scaling">Test-time scaling (multiple local samples)</option>
              <option value="rlm">RLM-style (bounded local decomposition)</option>
            </select>
          </div>
          <div className="field"><label>Prompt</label><textarea className="textarea" value={prompt} onChange={(e) => setPrompt(e.target.value)} /></div>
          <div className="grid grid-2">
            <div className="field"><label>Context Window (Ollama KV cache / local input limit)</label><input className="input" type="number" min="256" max="131072" value={numCtx} onChange={(e) => setNumCtx(Number(e.target.value))} /></div>
            <div className="field"><label>Max Output Tokens</label><input className="input" type="number" min="1" max="32768" value={maxTokens} onChange={(e) => setMaxTokens(Number(e.target.value))} /></div>
          </div>
          {reasoningMode === 'test-time-scaling' && (
            <div className="field"><label>Local Samples (2-8)</label><input className="input" type="number" min="2" max="8" value={numCandidates} onChange={(e) => setNumCandidates(Number(e.target.value))} /></div>
          )}
          {reasoningMode === 'rlm' && (
            <div className="field"><label>Maximum Recursive Subtasks (1-6)</label><input className="input" type="number" min="1" max="6" value={maxSubtasks} onChange={(e) => setMaxSubtasks(Number(e.target.value))} /></div>
          )}
          {(backend === 'transformers' || backend === 'transformers-speculative') && (
            <div className="grid grid-2">
              <div className="field">
                <label>Local Inference Quantization (CUDA + bitsandbytes)</label>
                <select className="select" value={quantization} onChange={(e) => setQuantization(e.target.value as 'none' | '4bit' | '8bit')}>
                  <option value="none">None</option><option value="4bit">4-bit NF4</option><option value="8bit">8-bit</option>
                </select>
              </div>
              <div className="field">
                <label>KV Cache Strategy</label>
                <select className="select" value={kvCacheImpl} onChange={(e) => setKvCacheImpl(e.target.value as 'dynamic' | 'static' | 'offloaded')}>
                  <option value="dynamic">Dynamic</option><option value="static">Static</option><option value="offloaded">Offloaded to CPU</option>
                </select>
              </div>
            </div>
          )}
          <div className="row">
            <button className="btn btn-primary" onClick={run}>Generate Response</button>
            <label className="row dim" style={{ fontSize: 12 }}>
              <input type="checkbox" checked={useCache} onChange={(e) => setUseCache(e.target.checked)} /> Semantic Cache
            </label>
          </div>
          {reply && (
            <div className="mt-3">
              <div className="row mb-3">
                <span className="badge badge-cyan">{reply.model}</span>
                <span className="badge badge-green">{reply.backend}</span>
                <span className="badge">{reply.latency_ms} ms</span>
                {reply.candidates_considered && <span className="badge badge-indigo">{reply.candidates_considered} local samples - consensus {reply.consensus_score}</span>}
                {reply.local_model_calls && <span className="badge badge-indigo">{reply.local_model_calls} local RLM calls</span>}
                {reply.cache_hit && <span className="badge badge-amber">CACHE HIT ({reply.cache_type})</span>}
                <span className="badge badge-indigo">Cost: $0.00</span>
              </div>
              <div className="code-block">{reply.response}</div>
            </div>
          )}
        </div>

        <div className="card">
          <div className="card-title">Quantization &amp; KV Cache VRAM Estimator</div>
          <div className="dim mb-3">Inference stays local. For quantized inference, choose an already-installed quantized model tag; this estimator does not quantize model weights.</div>
          <div className="grid grid-2">
            <div className="field"><label>Params (Billions)</label><input className="input" type="number" value={paramsB} onChange={(e) => setParamsB(Number(e.target.value))} /></div>
            <div className="field"><label>Context Length</label><input className="input" type="number" value={seqLen} onChange={(e) => setSeqLen(Number(e.target.value))} /></div>
          </div>
          <button className="btn mb-3" onClick={calc}>Recalculate VRAM</button>
          {quant && (
            <table>
              <thead><tr><th>Format</th><th>Weights GB</th><th>KV Cache GB</th><th>Total GB</th></tr></thead>
              <tbody>
                {quant.formats.map((f: any) => (
                  <tr key={f.format}>
                    <td className="mono">{f.format}</td>
                    <td>{f.weights_vram_gb}</td>
                    <td>{f.kv_cache_fp16_gb}</td>
                    <td style={{ color: 'var(--cyan)', fontWeight: 600 }}>{f.total_vram_gb}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
      <div className="card">
        <div className="card-title">Local Multimodal AI <span className="badge badge-green">No paid APIs</span></div>
        <p className="dim">Images go only to your loopback Ollama vision model. WAV transcription uses a locally cached Transformers Whisper checkpoint; models are never downloaded automatically.</p>
        {multimodalError && <div className="alert">{multimodalError}</div>}
        <div className="grid grid-2">
          <div className="card">
            <div className="card-title">Image Understanding · Ollama Vision</div>
            <div className="field">
              <label>Installed Ollama Vision Model</label>
              <input className="input" value={visionModel} onChange={(e) => setVisionModel(e.target.value)} placeholder="llava or qwen2.5vl:3b" />
            </div>
            <div className="field">
              <label>Image (PNG, JPEG, WebP · max 8 MiB)</label>
              <input className="input" type="file" accept="image/png,image/jpeg,image/webp" onChange={(e) => setVisionImage(e.target.files?.[0] ?? null)} />
            </div>
            <div className="field">
              <label>Question about the image</label>
              <textarea className="textarea" value={visionPrompt} onChange={(e) => setVisionPrompt(e.target.value)} />
            </div>
            <button className="btn btn-primary" disabled={!visionImage || multimodalBusy} onClick={analyzeImage}>
              {multimodalBusy ? 'Processing…' : 'Analyze Image Locally'}
            </button>
            {visionReply && <div className="mt-3"><span className="badge badge-cyan">{visionReply.model}</span><div className="code-block mt-2">{visionReply.response}</div></div>}
          </div>
          <div className="card">
            <div className="card-title">Audio Transcription · Local Whisper</div>
            <div className="field">
              <label>Whisper checkpoint (already cached or local directory)</label>
              <input className="input" value={whisperModel} onChange={(e) => setWhisperModel(e.target.value)} />
            </div>
            <div className="field">
              <label>PCM WAV audio · max 8 MiB, 10 minutes</label>
              <input className="input" type="file" accept=".wav,audio/wav" onChange={(e) => setAudioFile(e.target.files?.[0] ?? null)} />
            </div>
            <button className="btn btn-primary" disabled={!audioFile || multimodalBusy} onClick={transcribeAudio}>
              {multimodalBusy ? 'Processing…' : 'Transcribe Audio Locally'}
            </button>
            {transcription && <div className="mt-3"><span className="badge badge-cyan">{transcription.model}</span><div className="code-block mt-2">{transcription.transcript}</div></div>}
          </div>
        </div>
      </div>
    </div>
  )
}

/* -------------------- MODULE 4: CONTEXT & MEMORY -------------------- */
export function MemoryPage() {
  const [memories, setMemories] = useState<any[]>([])
  const [mType, setMType] = useState('semantic')
  const [key, setKey] = useState('')
  const [content, setContent] = useState('')
  const [prompt, setPrompt] = useState('Please kindly explain in order to understand how basically AstraOS really manages memory.')
  const [compressed, setCompressed] = useState<any>(null)
  const [ctxRes, setCtxRes] = useState<any>(null)

  const refresh = () => api('/api/v1/memory').then(setMemories).catch(() => {})
  useEffect(() => { refresh() }, [])

  const saveMem = async () => {
    if (!content.trim()) return
    await api('/api/v1/memory', { method: 'POST', body: JSON.stringify({ memory_type: mType, key: key || 'note', content, importance: 0.8 }) })
    setKey(''); setContent(''); refresh()
  }
  const doCompress = async () => {
    setCompressed(await api('/api/v1/memory/compress', { method: 'POST', body: JSON.stringify({ prompt }) }))
  }
  const doAnalyze = async () => {
    const items = memories.map((m) => `${m.key}: ${m.content}`)
    setCtxRes(await api('/api/v1/memory/context-analyze', { method: 'POST', body: JSON.stringify({ items, max_window_tokens: 256 }) }))
  }

  return (
    <div className="stack">
      <div className="grid grid-2">
        <div className="card">
          <div className="card-title">Add Persistent AI Memory</div>
          <div className="grid grid-2">
            <div className="field">
              <label>Memory Tier</label>
              <select className="select" value={mType} onChange={(e) => setMType(e.target.value)}>
                <option value="short_term">Short-Term</option>
                <option value="long_term">Long-Term</option>
                <option value="episodic">Episodic</option>
                <option value="semantic">Semantic</option>
              </select>
            </div>
            <div className="field"><label>Key</label><input className="input" value={key} onChange={(e) => setKey(e.target.value)} placeholder="architecture_rule" /></div>
          </div>
          <div className="field"><label>Memory Content</label><textarea className="textarea" value={content} onChange={(e) => setContent(e.target.value)} /></div>
          <div className="row">
            <button className="btn btn-primary" onClick={saveMem}>Save Memory</button>
            <button className="btn" onClick={doAnalyze}>Analyze Context Rot</button>
          </div>
        </div>

        <div className="card">
          <div className="card-title">Prompt Compression &amp; Token Pruning</div>
          <div className="field"><label>Raw Prompt</label><textarea className="textarea" value={prompt} onChange={(e) => setPrompt(e.target.value)} /></div>
          <button className="btn btn-primary" onClick={doCompress}>Compress Prompt</button>
          {compressed && (
            <div className="mt-3">
              <div className="row mb-3">
                <span className="badge">Before: {compressed.original_tokens} tok</span>
                <span className="badge badge-green">After: {compressed.compressed_tokens} tok</span>
                <span className="badge badge-cyan">Saved: {compressed.compression_ratio_pct}%</span>
              </div>
              <div className="code-block">{compressed.compressed_prompt}</div>
            </div>
          )}
        </div>
      </div>

      {ctxRes && (
        <div className="card">
          <div className="card-title">Context Window Utilization &amp; Rot Risk <span className={`badge ${ctxRes.context_rot_risk === 'low' ? 'badge-green' : 'badge-amber'}`}>{ctxRes.context_rot_risk}</span></div>
          <div className="dim">Tokens: {ctxRes.total_tokens} / {ctxRes.max_window_tokens} ({ctxRes.utilization_pct}%) • Needs compaction: {String(ctxRes.needs_compaction)}</div>
          <LineChart data={ctxRes.position_retention} valueKey="retention_score" color="#34d399" height={120} />
        </div>
      )}

      <div className="card">
        <div className="card-title">Stored Memories ({memories.length})</div>
        <table>
          <thead><tr><th>Tier</th><th>Key</th><th>Content</th><th>Importance</th></tr></thead>
          <tbody>
            {memories.map((m) => (
              <tr key={m.id}>
                <td><span className="badge badge-indigo">{m.memory_type}</span></td>
                <td className="mono">{m.key}</td>
                <td className="dim">{m.content}</td>
                <td>{m.importance}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

/* -------------------- MODULE 5: ENTERPRISE RAG -------------------- */
export function RAGPage() {
  const [docs, setDocs] = useState<any[]>([])
  const [query, setQuery] = useState('How does hybrid retrieval and GraphRAG work?')
  const [mode, setMode] = useState('hybrid')
  const [res, setRes] = useState<any>(null)
  const [graph, setGraph] = useState<any>({ nodes: [], edges: [] })
  const [title, setTitle] = useState('')
  const [body, setBody] = useState('')

  const refresh = () => {
    api('/api/v1/rag/documents').then(setDocs).catch(() => {})
    api('/api/v1/rag/graph').then(setGraph).catch(() => {})
  }
  useEffect(() => { refresh() }, [])

  const runSearch = async () => {
    setRes(await api('/api/v1/rag/query', { method: 'POST', body: JSON.stringify({ query, mode, top_k: 4 }) }))
  }
  const ingest = async () => {
    if (!title.trim() || !body.trim()) return
    await api('/api/v1/rag/documents', { method: 'POST', body: JSON.stringify({ title, content: body }) })
    setTitle(''); setBody(''); refresh()
  }

  return (
    <div className="stack">
      <div className="grid grid-2">
        <div className="card">
          <div className="card-title">Hybrid RAG Query (BM25 + Vector RRF + Rerank)</div>
          <div className="field"><label>Question</label><input className="input" value={query} onChange={(e) => setQuery(e.target.value)} /></div>
          <div className="row">
            <select className="select" style={{ width: 170 }} value={mode} onChange={(e) => setMode(e.target.value)}>
              <option value="hybrid">Hybrid (RRF + Rerank)</option>
              <option value="vector">Vector (TF-IDF Cosine)</option>
              <option value="bm25">Lexical (BM25)</option>
            </select>
            <button className="btn btn-primary" onClick={runSearch}>Search &amp; Cite</button>
          </div>
          {res && (
            <div className="mt-3">
              <div className="alert alert-info">{res.answer}</div>
              {res.results.map((r: any, idx: number) => (
                <div key={idx} style={{ padding: 10, border: '1px solid var(--border)', borderRadius: 8, marginBottom: 8, background: '#080f1e' }}>
                  <div className="row" style={{ justifyContent: 'space-between' }}>
                    <strong style={{ color: 'var(--cyan)' }}>{r.title}</strong>
                    <span className="badge mono">score {r.score} | bm25 {r.bm25_score} | vec {r.vector_score}</span>
                  </div>
                  <div className="dim mt-2" style={{ fontSize: 12 }}>{r.chunk_text}</div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card">
          <div className="card-title">GraphRAG Entity Knowledge Graph</div>
          <KnowledgeGraphSVG nodes={graph.nodes} edges={graph.edges} />
          <div className="card-title mt-4">Ingest Document</div>
          <div className="field"><label>Title</label><input className="input" value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Internal Policy Doc" /></div>
          <div className="field"><label>Content</label><textarea className="textarea" value={body} onChange={(e) => setBody(e.target.value)} /></div>
          <button className="btn btn-primary" onClick={ingest}>Chunk &amp; Index Document</button>
        </div>
      </div>

      <div className="card">
        <div className="card-title">Indexed Knowledge Base ({docs.length} documents)</div>
        <table>
          <thead><tr><th>Title</th><th>Source</th><th>Chunks</th><th>Preview</th></tr></thead>
          <tbody>
            {docs.map((d) => (
              <tr key={d.id}><td>{d.title}</td><td className="mono dim">{d.source}</td><td>{d.chunk_count}</td><td className="dim">{d.preview}...</td></tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
