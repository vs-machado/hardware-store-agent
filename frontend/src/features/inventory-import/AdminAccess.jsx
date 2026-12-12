import { LockKeyhole } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

export function AdminAccess({ onContinue }) {
  function submit(event) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    onContinue(data.get("username"), data.get("password"));
  }

  return (
    <form onSubmit={submit} className="mx-auto grid max-w-sm gap-4 py-3">
      <LockKeyhole size={26} className="text-foreground" />
      <h2 id="step-title">Acesso de administrador</h2>
      <label
        htmlFor="admin-username"
        className="grid gap-1.5 text-sm font-medium"
      >
        Usuário
        <Input
          className="h-10 font-normal"
          id="admin-username"
          name="username"
          autoComplete="username"
          required
        />
      </label>
      <label
        htmlFor="admin-password"
        className="grid gap-1.5 text-sm font-medium"
      >
        Senha
        <Input
          className="h-10 font-normal"
          id="admin-password"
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
