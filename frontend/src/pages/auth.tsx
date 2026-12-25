import { Activity, ArrowRight } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { Button } from "../components/ui/button";
import { Feedback } from "../components/ui/status";
import { api, type User } from "../lib/api";
import { errorMessage } from "../lib/ui";

export function AuthPage({ mode, onSignedIn }: { mode: "login" | "register"; onSignedIn: (user: User) => void }) {
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const registering = mode === "register";

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setBusy(true);
    const fields = new FormData(event.currentTarget);
    try {
      onSignedIn(await api.authenticate(mode, String(fields.get("email")), String(fields.get("password"))));
    } catch (error) {
      setError(errorMessage(error));
    } finally {
      setBusy(false);
    }
  }

  return <main className="auth-shell">
    <section className="auth-brand">
      <div className="brand"><span className="brand-mark"><Activity size={21} /></span> Pulse</div>
      <div className="auth-copy">
        <Activity size={56} strokeWidth={1.35} />
        <h1>Know when your APIs need you.</h1>
        <p>Scheduled checks, incident history, and a status page for the people who rely on your service.</p>
      </div>
    </section>
    <section className="auth-form">
      <form onSubmit={submit}>
        <h2>{registering ? "Create your account" : "Sign in to Pulse"}</h2>
        <p>{registering ? "Set up your monitoring workspace." : "Open your monitoring workspace."}</p>
        <Feedback message={error} />
        <label>Email address<input name="email" type="email" autoComplete="email" required placeholder="you@example.com" /></label>
        <label>Password<input name="password" type="password" autoComplete={registering ? "new-password" : "current-password"}
          minLength={registering ? 12 : undefined} maxLength={128} required /></label>
        {registering && <small>Use at least 12 characters.</small>}
        <Button type="submit" disabled={busy}>{registering ? "Create account" : "Sign in"} <ArrowRight size={16} /></Button>
        <p>{registering ? "Already have an account?" : "New to Pulse?"} <Link to={registering ? "/login" : "/register"}>
          {registering ? "Sign in" : "Create an account"}</Link></p>
      </form>
    </section>
  </main>;
}
