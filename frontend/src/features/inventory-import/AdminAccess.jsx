import { LockKeyhole } from "lucide-react";
import { Button } from "../../shared/ui/Button.jsx";

export function AdminAccess({ onContinue }) {
  function submit(event) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    onContinue(data.get("username"), data.get("password"));
  }

  return (
    <form onSubmit={submit} className="mx-auto grid max-w-sm gap-4 py-3">
      <LockKeyhole size={26} className="text-accent" />
      <h2 id="step-title">Acesso de administrador</h2>
      <label className="grid gap-1.5 text-sm font-medium">
        Usuário
        <input
          className="rounded-md border border-line px-3 py-2.5 text-base font-normal"
          name="username"
          autoComplete="username"
          required
        />
      </label>
      <label className="grid gap-1.5 text-sm font-medium">
        Senha
        <input
          className="rounded-md border border-line px-3 py-2.5 text-base font-normal"
          name="password"
          type="password"
          autoComplete="current-password"
          required
        />
      </label>
      <Button type="submit" className="mt-1">
        Continuar
      </Button>
    </form>
  );
}
