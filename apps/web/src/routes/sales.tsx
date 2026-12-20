import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";

import type { CallBriefOut, SalesMode, SalesResponse } from "@/api/client";

interface ProspectForm {
  name: string;
  company: string;
  phone: string;
  industry: string;
  location: string;
}

const EMPTY_FORM: ProspectForm = {
  name: "",
  company: "",
  phone: "",
  industry: "",
  location: "",
};

export const Route = createFileRoute("/sales")({
  component: SalesDashboard,
});

function SalesDashboard() {
  const [mode, setMode] = useState<SalesMode>("assistant");
  const [form, setForm] = useState<ProspectForm>(EMPTY_FORM);
  const [response, setResponse] = useState<SalesResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    try {
      const res = await fetch("/api/sales/briefs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          prospects: [
            {
              name: form.name,
              company: form.company,
              phone: form.phone || null,
              industry: form.industry || null,
              location: form.location || null,
            },
          ],
          mode,
        }),
      });

      if (!res.ok) {
        throw new Error(`API error: ${res.status}`);
      }

      const data = await res.json();
      setResponse(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unknown error");
    } finally {
      setLoading(false);
    }
  };

  const handleSimulator = async (objectionType: string) => {
    setLoading(true);
    setError(null);

    try {
      const res = await fetch("/api/sales/simulator", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          objection_type: objectionType,
          prospect_name: form.name || "Prospect",
        }),
      });

      if (!res.ok) {
        throw new Error(`API error: ${res.status}`);
      }

      const data = await res.json();
      alert(
        `Objection: ${data.objection}\n\n` +
          Object.entries(data.laric_steps)
            .map(([step, tip]) => `${step}: ${tip}`)
            .join("\n\n") +
          `\n\n${data.practice_tip}`,
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unknown error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="mx-auto flex min-h-full max-w-4xl flex-col gap-6 p-8">
      <header>
        <p className="text-sm text-muted">LeverageAI Sales System</p>
        <h1 className="text-3xl font-semibold">Sales Agent Dashboard</h1>
        <p className="mt-2 text-muted">
          Generate call briefs, practice objection handling, and manage your outreach.
        </p>
      </header>

      <section className="rounded-lg border p-6">
        <h2 className="text-xl font-semibold">Mode</h2>
        <div className="mt-4 flex gap-4">
          <label className="flex items-center gap-2">
            <input
              type="radio"
              name="mode"
              value="assistant"
              checked={mode === "assistant"}
              onChange={() => setMode("assistant")}
            />
            <span>Assistant (you make calls)</span>
          </label>
          <label className="flex items-center gap-2">
            <input
              type="radio"
              name="mode"
              value="autonomous"
              checked={mode === "autonomous"}
              onChange={() => setMode("autonomous")}
            />
            <span>Autonomous (AI makes calls)</span>
          </label>
        </div>
        {mode === "autonomous" && (
          <p className="mt-2 text-sm text-amber-600">
            Autonomous mode requires telephony provider configuration (Twilio, etc.)
          </p>
        )}
      </section>

      <section className="rounded-lg border p-6">
        <h2 className="text-xl font-semibold">New Prospect</h2>
        <form onSubmit={handleSubmit} className="mt-4 flex flex-col gap-4">
          <div className="grid grid-cols-2 gap-4">
            <label className="flex flex-col gap-1">
              <span className="text-sm font-medium">Name *</span>
              <input
                type="text"
                required
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                className="rounded border px-3 py-2"
                placeholder="John Smith"
              />
            </label>
            <label className="flex flex-col gap-1">
              <span className="text-sm font-medium">Company *</span>
              <input
                type="text"
                required
                value={form.company}
                onChange={(e) => setForm({ ...form, company: e.target.value })}
                className="rounded border px-3 py-2"
                placeholder="Smith Roofing"
              />
            </label>
            <label className="flex flex-col gap-1">
              <span className="text-sm font-medium">Phone</span>
              <input
                type="tel"
                value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
                className="rounded border px-3 py-2"
                placeholder="(555) 123-4567"
              />
            </label>
            <label className="flex flex-col gap-1">
              <span className="text-sm font-medium">Industry</span>
              <input
                type="text"
                value={form.industry}
                onChange={(e) => setForm({ ...form, industry: e.target.value })}
                className="rounded border px-3 py-2"
                placeholder="Roofing"
              />
            </label>
            <label className="flex flex-col gap-1">
              <span className="text-sm font-medium">Location</span>
              <input
                type="text"
                value={form.location}
                onChange={(e) => setForm({ ...form, location: e.target.value })}
                className="rounded border px-3 py-2"
                placeholder="Medford, OR"
              />
            </label>
          </div>
          <button
            type="submit"
            disabled={loading}
            className="mt-2 rounded bg-blue-600 px-4 py-2 text-white disabled:opacity-50"
          >
            {loading ? "Generating..." : "Generate Call Brief"}
          </button>
        </form>
        {error && <p className="mt-2 text-sm text-red-600">{error}</p>}
      </section>

      {response && (
        <section className="rounded-lg border p-6">
          <h2 className="text-xl font-semibold">Call Brief</h2>
          {response.briefs.map((brief, i) => (
            <div key={i} className="mt-4 rounded bg-gray-50 p-4">
              <h3 className="font-semibold">
                {brief.prospect_name} — {brief.company}
              </h3>
              <p className="mt-2 text-sm">
                <span className="font-medium">Status:</span> {brief.qualification_status}
              </p>
              <div className="mt-3">
                <p className="text-sm font-medium">Cold Open:</p>
                <p className="mt-1 rounded border-l-4 border-blue-500 bg-white p-3 text-sm italic">
                  {brief.cold_open}
                </p>
              </div>
              <div className="mt-3">
                <p className="text-sm font-medium">60-Second Bridge Questions:</p>
                <ol className="mt-1 list-inside list-decimal text-sm">
                  {brief.bridge_questions.map((q, j) => (
                    <li key={j} className="py-1">
                      {q}
                    </li>
                  ))}
                </ol>
              </div>
              <p className="mt-3 text-sm">
                <span className="font-medium">Next action:</span> {brief.next_action}
              </p>
            </div>
          ))}
          <p className="mt-4 text-sm text-muted">{response.message}</p>
        </section>
      )}

      <section className="rounded-lg border p-6">
        <h2 className="text-xl font-semibold">Objection Handling Simulator</h2>
        <p className="mt-2 text-sm text-muted">
          Practice the LARIC framework for common objections:
        </p>
        <div className="mt-4 flex flex-wrap gap-2">
          {[
            { id: "need_to_think", label: "Need to think about it" },
            { id: "have_seo_company", label: "We have an SEO company" },
            { id: "talk_to_partner", label: "Talk to my partner" },
            { id: "send_info", label: "Send me info" },
            { id: "too_expensive", label: "Too expensive" },
          ].map((obj) => (
            <button
              key={obj.id}
              onClick={() => handleSimulator(obj.id)}
              disabled={loading}
              className="rounded border px-3 py-1 text-sm hover:bg-gray-100 disabled:opacity-50"
            >
              {obj.label}
            </button>
          ))}
        </div>
      </section>
    </main>
  );
}
