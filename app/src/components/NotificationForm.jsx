import { useState } from "react";

import { useError } from "../contexts/ErrorContext.jsx";
import { useLoad } from "../contexts/LoadContext.jsx";

const severityOptions = ["Low", "Medium", "High", "Critical"];

const emptyForm = {
  title: "",
  area: "",
  severity: "High",
  message: "",
};

export default function NotificationForm({ onSubmit }) {
  const { clearError } = useError();
  const { isLoading } = useLoad();
  const [form, setForm] = useState(emptyForm);
  const [formError, setFormError] = useState("");
  const submitting = isLoading("submitNotification");

  function updateField(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  async function submitNotification(event) {
    event.preventDefault();
    if (!form.title.trim() || !form.area.trim() || !form.message.trim()) {
      setFormError("Title, area, and message are required.");
      return;
    }
    setFormError("");
    clearError();
    const submitted = await onSubmit({
      title: form.title.trim(),
      area: form.area.trim(),
      severity: form.severity,
      message: form.message.trim(),
    });
    if (submitted) {
      setForm(emptyForm);
    }
  }

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
      <h2 className="text-lg font-semibold text-slate-900">New notification</h2>
      <p className="mt-1 text-sm text-slate-600">Compose a flood notification for official bodies.</p>

      <form className="mt-6 space-y-4" onSubmit={submitNotification}>
        <label className="block">
          <span className="mb-2 block text-sm font-medium text-slate-700">Title</span>
          <input
            className="w-full rounded-lg border border-slate-300 px-3 py-2 outline-none focus:border-sky-700"
            value={form.title}
            onChange={(event) => updateField("title", event.target.value)}
          />
        </label>

        <label className="block">
          <span className="mb-2 block text-sm font-medium text-slate-700">Area</span>
          <input
            className="w-full rounded-lg border border-slate-300 px-3 py-2 outline-none focus:border-sky-700"
            value={form.area}
            onChange={(event) => updateField("area", event.target.value)}
          />
        </label>

        <label className="block">
          <span className="mb-2 block text-sm font-medium text-slate-700">Severity</span>
          <select
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 outline-none focus:border-sky-700"
            value={form.severity}
            onChange={(event) => updateField("severity", event.target.value)}
          >
            {severityOptions.map((severity) => (
              <option key={severity} value={severity}>
                {severity}
              </option>
            ))}
          </select>
        </label>

        <label className="block">
          <span className="mb-2 block text-sm font-medium text-slate-700">Message</span>
          <textarea
            className="min-h-28 w-full rounded-lg border border-slate-300 px-3 py-2 outline-none focus:border-sky-700"
            value={form.message}
            onChange={(event) => updateField("message", event.target.value)}
          />
        </label>

        {formError ? <p className="text-sm text-red-700">{formError}</p> : null}

        <button
          className="w-full rounded-lg bg-sky-800 px-4 py-2.5 font-medium text-white hover:bg-sky-900 disabled:cursor-not-allowed disabled:bg-slate-400"
          type="submit"
          disabled={submitting}
        >
          {submitting ? "Submitting..." : "Submit notification"}
        </button>
      </form>
    </section>
  );
}
