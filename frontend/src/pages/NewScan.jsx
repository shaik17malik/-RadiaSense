import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Card, Alert, useAsync, modLabel } from "../components/ui.jsx";
import { api } from "../services/api.js";

export default function NewScan({ fixed }) {
  const nav = useNavigate(); const input = useRef();
  const [modality, setModality] = useState(fixed || "chest_xray"); const [modelId, setModelId] = useState(""); const [patient, setPatient] = useState("");
  const [file, setFile] = useState(null); const [preview, setPreview] = useState(null); const [drag, setDrag] = useState(false);
  const [busy, setBusy] = useState(false); const [err, setErr] = useState(null);
  const [readiness, setReadiness] = useState(null);
  const [{ data: m }] = useAsync(api.models);
  useEffect(() => { if (fixed) setModality(fixed); setErr(null); }, [fixed]);
  const models = (m?.models || []).filter((x) => x.modality === modality);
  useEffect(() => { const a = models.find((x) => x.weights_present) || models[0]; setModelId(a?.id || ""); }, [modality, m]);
  const pick = (f) => { if (!f) return; setFile(f); setErr(null); setPreview(f.name.toLowerCase().endsWith(".dcm") ? null : URL.createObjectURL(f)); };
  const sel = models.find((x) => x.id === modelId);
  useEffect(() => {
    let active = true;
    if (!sel?.weights_present) {
      setReadiness({ modelId, ready: false, checking: false, message: null });
      return () => { active = false; };
    }
    setReadiness({ modelId, ready: false, checking: true, message: null });
    api.modelReadiness(modelId)
      .then((result) => { if (active) setReadiness({ ...result, modelId, checking: false }); })
      .catch((e) => { if (active) setReadiness({ modelId, ready: false, checking: false, message: e.message }); });
    return () => { active = false; };
  }, [modelId, sel?.weights_present]);
  const go = async () => {
    setErr(null); if (!file) return setErr({ message: "Choose an image first." });
    const fd = new FormData(); fd.append("file", file); fd.append("modality", modality); fd.append("model_id", modelId); fd.append("patient_ref", patient);
    setBusy(true);
    try { const r = await api.analyze(fd); nav(`/scan/${r.id}`); } catch (e) { setErr(e); } finally { setBusy(false); }
  };
  return (
    <div className="stack">
      <div className="page-head scan-page-head"><h1 className="scan-page-title">{fixed ? modLabel(fixed) + " Analysis" : "New Scan / AI Analysis"}</h1><span className="muted scan-subtitle">Upload an existing image. RadiaSense does not perform scans.</span></div>
      <div className="grid g2">
        <Card title="1. Image" className="scan-card">
          <div className={"dropzone upload-dropzone" + (drag ? " drag" : "")} role="button" tabIndex={0} aria-label="Choose an imaging file" onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); input.current.click(); } }} onClick={() => input.current.click()} onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)} onDrop={(e) => { e.preventDefault(); setDrag(false); pick(e.dataTransfer.files[0]); }}>
            {preview ? <img src={preview} alt="preview" style={{ maxWidth: "100%", maxHeight: 320, borderRadius: 8 }} /> : <><b>Drag & drop an image here</b><div className="muted scan-upload-format">JPG, PNG or DICOM (.dcm) · max 15 MB</div></>}
            <input ref={input} type="file" hidden accept=".jpg,.jpeg,.png,.dcm" onChange={(e) => pick(e.target.files[0])} />
          </div>
          <div className="upload-controls" style={{ marginTop: 12 }}><button className="btn ghost sm scan-browse" onClick={() => input.current.click()}>Browse Files</button></div>
          {file && <div className="selected-file tiny" style={{ marginTop: 8 }}>{file.name} · {(file.size / 1024).toFixed(0)} KB</div>}
        </Card>
        <Card title="2. Settings" className="scan-card scan-settings">
          <label>Patient Reference ID <span className="scan-label-note">(optional, pseudonymous — never a name)</span></label><input className="scan-input" value={patient} maxLength={40} onChange={(e) => setPatient(e.target.value)} placeholder="e.g. P-0042" />
          <label>Imaging Modality</label><select className="scan-select" value={modality} disabled={!!fixed} onChange={(e) => setModality(e.target.value)}><option value="chest_xray">Chest X-ray</option><option value="brain_mri">Brain MRI</option></select>
          <label>AI Model</label><select className="scan-select" value={modelId} onChange={(e) => setModelId(e.target.value)}>{models.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}</select>
          {sel && !sel.weights_present && <div className="scan-model-warning" style={{ marginTop: 12 }}><Alert kind="warn"><b>This model has no trained weights yet.</b> Analysis cannot run (RadiaSense never shows predictions from untrained models).<br />Expected checkpoint: {sel.weights_path}<br />Setup: {sel.setup}</Alert></div>}
          {sel?.weights_present && readiness?.modelId === modelId && readiness.checking && <div style={{ marginTop: 12 }}><Alert>Checking checkpoint compatibility with the backend…</Alert></div>}
          {sel?.weights_present && readiness?.modelId === modelId && !readiness.checking && !readiness.ready && <div style={{ marginTop: 12 }}><Alert kind="error"><b>Selected model is not ready.</b> {readiness.message || "The backend could not verify this checkpoint."}</Alert></div>}
          {err && <div style={{ marginTop: 12 }}><Alert kind="error">{err.message}</Alert></div>}
          <button className="btn scan-analyze" style={{ marginTop: 16 }} onClick={go} disabled={busy || !file || readiness?.modelId !== modelId || !readiness?.ready}>{busy ? <><span className="spinner" /> Analyzing…</> : "Analyze Scan"}</button>
          {busy && <div className="tiny" style={{ marginTop: 8 }}>Validating → preprocessing → inference → Grad-CAM. CPU analysis can take several seconds.</div>}
        </Card>
      </div>
    </div>
  );
}
