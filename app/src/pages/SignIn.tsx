import { useState, type FormEvent } from "react";

import { useError } from "../contexts/ErrorContext";
import { useLoad } from "../contexts/LoadContext";
import { useUser } from "../contexts/UserContext";

export default function SignIn() {
  const { signIn } = useUser();
  const { error, setError } = useError();
  const { isLoading } = useLoad();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const submitting = isLoading("signIn");

  async function submitSignIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextUsername = username.trim();
    if (!nextUsername || !password) {
      setError("יש להזין שם משתמש וסיסמה.");
      return;
    }
    await signIn(nextUsername, password);
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-hamal-bg px-4 py-10 font-hebrew">
      <section className="w-full max-w-md rounded-2xl border border-hamal-border bg-hamal-panel p-8 shadow-2xl">
        <div className="flex items-center justify-between">
          <p className="text-xs font-semibold uppercase tracking-[0.3em] text-hamal-mid">
            חמ"ל שיטפונות
          </p>
          <span className="rounded-full bg-hamal-panelsoft px-3 py-1 text-xs font-bold text-hamal-text">
            ADVA
          </span>
        </div>
        <h1 className="mt-3 text-3xl font-semibold text-hamal-text">כניסת חמ"ל</h1>
        <p className="mt-2 text-sm text-hamal-muted">
          הכניסה מיועדת למפעילי החמ"ל בלבד (רמת הרשאה 0). חמ"לים אחרים אינם מורשים.
        </p>

        <form className="mt-8 space-y-5" onSubmit={submitSignIn}>
          <label className="block">
            <span className="mb-2 block text-sm font-medium text-hamal-text">שם משתמש</span>
            <input
              className="w-full rounded-lg border border-hamal-border bg-hamal-bg px-3 py-2 text-hamal-text outline-none focus:border-hamal-mid"
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              placeholder="שם משתמש"
              autoComplete="username"
            />
          </label>

          <label className="block">
            <span className="mb-2 block text-sm font-medium text-hamal-text">סיסמה</span>
            <input
              className="w-full rounded-lg border border-hamal-border bg-hamal-bg px-3 py-2 text-hamal-text outline-none focus:border-hamal-mid"
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="סיסמה"
              autoComplete="current-password"
            />
          </label>

          {error ? <p className="text-sm text-red-400">{error}</p> : null}

          <button
            className="w-full rounded-lg bg-hamal-mid px-4 py-2.5 font-semibold text-hamal-bg transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-60"
            type="submit"
            disabled={submitting}
          >
            {submitting ? "מתחבר..." : "כניסה"}
          </button>
        </form>
      </section>
    </main>
  );
}
