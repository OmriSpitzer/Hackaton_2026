import { useState } from "react";

import { useError } from "../contexts/ErrorContext.jsx";
import { useLoad } from "../contexts/LoadContext.jsx";
import { useUser } from "../contexts/UserContext.jsx";

export default function SignIn() {
  const { signIn } = useUser();
  const { error, setError } = useError();
  const { isLoading } = useLoad();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const submitting = isLoading("signIn");

  async function submitSignIn(event) {
    event.preventDefault();
    const nextUsername = username.trim();
    if (!nextUsername || !password) {
      setError("Enter the username and password.");
      return;
    }
    await signIn(nextUsername, password);
  }

  return (
    <main className="flex min-h-screen items-center justify-center px-4 py-10">
      <section className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-8 shadow-lg">
        <p className="text-sm font-semibold uppercase tracking-[0.2em] text-sky-800">Official client</p>
        <h1 className="mt-2 text-3xl font-semibold text-slate-900">Adva</h1>
        <p className="mt-2 text-sm text-slate-600">
          Sign in with the official username and password to open the workspace.
        </p>

        <form className="mt-8 space-y-5" onSubmit={submitSignIn}>
          <label className="block">
            <span className="mb-2 block text-sm font-medium text-slate-700">Username</span>
            <input
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-slate-900 outline-none focus:border-sky-700"
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              placeholder="Username"
              autoComplete="username"
            />
          </label>

          <label className="block">
            <span className="mb-2 block text-sm font-medium text-slate-700">Password</span>
            <input
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-slate-900 outline-none focus:border-sky-700"
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="Password"
              autoComplete="current-password"
            />
          </label>

          {error ? <p className="text-sm text-red-700">{error}</p> : null}

          <button
            className="w-full rounded-lg bg-sky-800 px-4 py-2.5 font-medium text-white hover:bg-sky-900 disabled:cursor-not-allowed disabled:bg-slate-400"
            type="submit"
            disabled={submitting}
          >
            {submitting ? "Signing in..." : "Sign in"}
          </button>
        </form>
      </section>
    </main>
  );
}
