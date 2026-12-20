import { Card, Badge, Alert, useAsync, fmt, modLabel } from "../components/ui.jsx";
import { api } from "../services/api.js";

export default function Models() {
  const [{ data, error }] = useAsync(api.models);
  if (error) return <Alert kind="error">{error.message}</Alert>; if (!data) return <div className="muted">Loading…</div>;
  return (
    <div className="stack"><div className="page-head"><h1>AI Model Performance</h1><span className="muted">Only real, measured values appear here. “Not Evaluated” means no evaluation has been run.</span></div>
      <Card title="Classification models"><div className="table-wrap"><table><thead><tr><th>Model</th><th>Modality</th><th>Dataset</th><th>Weights</th><th>Accuracy</th><th>Precision</th><th>Recall</th><th>F1</th><th>AUROC</th><th>Latency</th><th>Dice</th><th>IoU</th><th>BLEU-4</th></tr></thead><tbody>
        {data.models.map((m) => { const x = m.metrics || {}; return <tr key={m.id}><td>{m.name}</td><td>{modLabel(m.modality)}</td><td>{m.dataset}</td><td><Badge kind={m.weights_present ? "green" : "amber"}>{m.status.replace("_", " ")}</Badge>{x.quick_mode && <Badge kind="red">quick-mode</Badge>}</td>
          {["accuracy", "precision", "recall", "f1", "auroc"].map((k) => <td key={k}>{fmt(x[k])}</td>)}<td>{x.avg_latency_ms ? x.avg_latency_ms + " ms" : "Not Evaluated"}</td><td>Not Evaluated</td><td>Not Evaluated</td><td>Not Evaluated</td></tr>; })}</tbody></table></div>
        <p className="tiny">PDF targets (accuracy 85–90%, Dice &gt; 0.95, BLEU-4 &gt; 0.41) are goals, not results.</p></Card>
      {data.models.filter((m) => m.metrics?.confusion_matrix).map((m) => <Card key={m.id} title={"Confusion matrix — " + m.name}><div className="table-wrap"><table><thead><tr><th>true \ pred</th>{m.metrics.labels.map((l) => <th key={l}>{l}</th>)}</tr></thead><tbody>{m.metrics.confusion_matrix.map((row, i) => <tr key={i}><td><b>{m.metrics.labels[i]}</b></td>{row.map((v, j) => <td key={j}>{v}</td>)}</tr>)}</tbody></table></div></Card>)}
      {data.models.filter((m) => m.metrics?.history?.length).map((m) => <Card key={m.id} title={"Training / validation loss — " + m.name}><div className="tiny">{m.metrics.history.map((h) => `epoch ${h.epoch}: train ${h.train_loss.toFixed(3)} · val ${h.val_loss.toFixed(3)}`).join("   |   ")}</div></Card>)}
      <Card title="Advanced / planned modules"><div className="table-wrap"><table><tbody>{data.planned.map((p) => <tr key={p.id}><td><b>{p.name}</b></td><td><Badge kind="amber">{p.status.replace("_", " ")}</Badge></td><td className="tiny">{p.note}</td></tr>)}</tbody></table></div></Card></div>
  );
}
