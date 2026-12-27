import {
  FormEvent,
  useEffect,
  useRef,
  useState,
  useSyncExternalStore,
} from "react";
import { UserRound, X } from "lucide-react";
import { api, sessionToken, signOut } from "@/lib/api";
import { home } from "@/messages/home";
import { useLanguage } from "../shared/language-switcher";
import { Input } from "../ui/input";
import { Button } from "../ui/button";

function subscribe(update: () => void) {
  window.addEventListener("jan-session", update);
  return () => window.removeEventListener("jan-session", update);
}

export function Account() {
  const modal = useRef<HTMLDialogElement>(null);
  const copy = home[useLanguage().lang];
  const token = useSyncExternalStore(subscribe, sessionToken, () => null);
  const [register, setRegister] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!token) return;
    const expires = Number(sessionStorage.getItem("jan-expiry"));
    const timer = setTimeout(signOut, expires - Date.now());
    return () => clearTimeout(timer);
  }, [token]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setError("");
    try {
      await api.auth.login(
        String(form.get("username")).trim(),
        String(form.get("password")),
        register,
      );
      modal.current?.close();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unable to sign in");
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <button
        className="action"
        onClick={() => (token ? signOut() : modal.current?.showModal())}
      >
        <UserRound size={17} />
        {token ? copy.signOut : copy.signIn}
      </button>
      <dialog
        ref={modal}
        aria-labelledby="account-title"
        lang="en"
        className="m-auto w-[min(92%,400px)] rounded-2xl p-7 shadow-xl backdrop:bg-slate-950/40"
        onClose={() => {
          modal.current?.querySelector("form")?.reset();
          setRegister(false);
          setError("");
        }}
      >
        <div className="mb-6 flex items-center justify-between">
          <h2 className="text-2xl font-bold" id="account-title">
            {register ? "Create an account" : "Sign in to Jan Setu"}
          </h2>
          <button aria-label="Close" onClick={() => modal.current?.close()}>
            <X size={20} />
          </button>
        </div>
        <form onSubmit={submit} className="space-y-4">
          <Input
            name="username"
            autoComplete="username"
            required
            label={register ? "Email" : "Email or phone"}
            type={register ? "email" : "text"}
          />
          <Input
            name="password"
            required
            label="Password"
            type="password"
            minLength={register ? 8 : undefined}
            autoComplete={register ? "new-password" : "current-password"}
          />
          {error && (
            <p role="alert" className="text-sm text-red-700">
              {error}
            </p>
          )}
          <Button loading={busy} className="w-full">
            {register ? "Create account" : "Sign in"}
          </Button>
          <button
            disabled={busy}
            type="button"
            className="w-full text-sm text-teal-800 hover:underline"
            onClick={() => {
              setRegister(!register);
              setError("");
            }}
          >
            {register ? "Already registered? Sign in" : "Create an account"}
          </button>
        </form>
      </dialog>
    </>
  );
}
