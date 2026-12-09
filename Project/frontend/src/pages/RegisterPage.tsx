import { zodResolver } from "@hookform/resolvers/zod";
import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useNavigate } from "react-router-dom";
import { z } from "zod";
import { Button } from "@/components/ui/Button";
import { FormField } from "@/components/ui/FormField";
import { Input } from "@/components/ui/Input";
import { api, ApiError } from "@/lib/api";
import { AUTH_QUERY_KEY } from "@/lib/auth";

const registerSchema = z.object({
  display_name: z.string().min(2, "Name must be at least 2 characters.").max(80),
  email: z.string().email("Enter a valid email address."),
  password: z.string().min(8, "Password must be at least 8 characters.").max(128),
});

type RegisterValues = z.infer<typeof registerSchema>;

export function RegisterPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterValues>({
    resolver: zodResolver(registerSchema),
  });

  async function onSubmit(values: RegisterValues) {
    setServerError(null);
    try {
      const user = await api.auth.register(values);
      queryClient.setQueryData(AUTH_QUERY_KEY, user);
      void navigate("/", { replace: true });
    } catch (err) {
      if (err instanceof ApiError) {
        setServerError(err.message);
      } else {
        setServerError("Unable to create account right now. Please try again.");
      }
    }
  }

  return (
    <div className="max-w-md">
      <h1 className="font-serif text-3xl font-medium text-fg">Create account</h1>
      <p className="mt-1.5 text-sm text-fg-secondary">
        Register to bid on lots and list items in the catalogue.
      </p>

      <form onSubmit={handleSubmit(onSubmit)} className="mt-6 flex flex-col gap-4" noValidate>
        {serverError ? (
          <div
            role="alert"
            className="rounded-[6px] border border-danger/30 bg-danger-subtle px-3 py-2 text-sm text-danger"
          >
            {serverError}
          </div>
        ) : null}

        <FormField label="Full name" htmlFor="reg-name" error={errors.display_name?.message}>
          <Input
            id="reg-name"
            type="text"
            autoComplete="name"
            hasError={Boolean(errors.display_name)}
            {...register("display_name")}
          />
        </FormField>

        <FormField label="Email" htmlFor="reg-email" error={errors.email?.message}>
          <Input
            id="reg-email"
            type="email"
            autoComplete="email"
            hasError={Boolean(errors.email)}
            {...register("email")}
          />
        </FormField>

        <FormField
          label="Password"
          htmlFor="reg-password"
          hint="Minimum 8 characters."
          error={errors.password?.message}
        >
          <Input
            id="reg-password"
            type="password"
            autoComplete="new-password"
            hasError={Boolean(errors.password)}
            {...register("password")}
          />
        </FormField>

        <div className="mt-2 flex items-center gap-4">
          <Button type="submit" disabled={isSubmitting}>
            {isSubmitting ? "Creating account..." : "Register"}
          </Button>
          <Link to="/login" className="text-sm text-fg-secondary hover:text-fg">
            Already registered? Sign in
          </Link>
        </div>
      </form>
    </div>
  );
}
