import { Card } from '../components/ui'

export default function About() {
  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <h1 className="text-2xl font-bold">About This Project</h1>

      <Card title="Overview">
        <p className="text-sm leading-relaxed text-slate-300">
          DA-DCC-IDS is a <strong>trustworthy open-set IoT intrusion detection</strong>{' '}
          prototype. Unlike conventional IDS that are forced to classify every flow
          into a known attack class, this system can recognize when traffic is{' '}
          <em>unfamiliar</em> and refuse to guess — making three-way decisions:
        </p>
        <ul className="mt-3 space-y-2 text-sm">
          <li className="flex gap-2">
            <span className="font-semibold text-emerald-400">LABEL</span>
            <span className="text-slate-400">— confident prediction of a known class</span>
          </li>
          <li className="flex gap-2">
            <span className="font-semibold text-amber-400">ABSTAIN</span>
            <span className="text-slate-400">— looks familiar but classification confidence is too low</span>
          </li>
          <li className="flex gap-2">
            <span className="font-semibold text-rose-400">REJECT</span>
            <span className="text-slate-400">— out-of-distribution score below threshold; likely an unknown attack</span>
          </li>
        </ul>
      </Card>

      <Card title="Methodology">
        <div className="space-y-3 text-sm text-slate-300">
          <div>
            <div className="font-semibold text-violet-300">1. Closed-set classifier</div>
            <p className="text-slate-400">
              LightGBM multiclass classifier trained on 7 known classes
              (normal, backdoor, injection, password, ddos, ransomware, dos)
              using 40 preprocessed network-flow features — 99.6% accuracy.
            </p>
          </div>
          <div>
            <div className="font-semibold text-violet-300">2. Open-set detection (3 signals)</div>
            <p className="text-slate-400">
              A combined OOD score from Maximum Softmax Probability, per-class
              Mahalanobis distance, and KNN distance — achieving AUROC 0.962
              and ~88% rejection of unseen attack types (xss, scanning, mitm).
            </p>
          </div>
          <div>
            <div className="font-semibold text-violet-300">3. Three-way decision</div>
            <p className="text-slate-400">
              OOD score gates REJECT; classification confidence gates ABSTAIN;
              everything else is LABELed with an explanation.
            </p>
          </div>
        </div>
      </Card>

      <Card title="Technology Stack">
        <div className="grid grid-cols-2 gap-3 text-sm md:grid-cols-3">
          {[
            ['Backend', 'Python · FastAPI'],
            ['ML', 'LightGBM · scikit-learn'],
            ['Database', 'SQLite'],
            ['Frontend', 'React · TypeScript'],
            ['Styling', 'Tailwind CSS'],
            ['Charts', 'Recharts'],
          ].map(([k, v]) => (
            <div key={k} className="rounded-lg border border-slate-800 p-3">
              <div className="text-xs text-slate-500">{k}</div>
              <div className="mt-1 font-medium">{v}</div>
            </div>
          ))}
        </div>
      </Card>

      <Card title="Known Limitations">
        <ul className="list-inside list-disc space-y-1.5 text-sm text-slate-400">
          <li>Simplified OOD detection (3 signals vs. 7 in the reference research)</li>
          <li>Single LightGBM model — no ensemble stacking</li>
          <li>Global Gaussian for Mahalanobis — no per-device modeling</li>
          <li>Single dataset (TON_IoT) — no cross-dataset evaluation</li>
          <li>CSV batch upload only — no real-time packet capture</li>
          <li>Local prototype — not production-scale</li>
        </ul>
      </Card>

      <p className="text-center text-xs text-slate-600">
        Final-Year Engineering Prototype · DA-DCC-IDS · December 2026
      </p>
    </div>
  )
}
