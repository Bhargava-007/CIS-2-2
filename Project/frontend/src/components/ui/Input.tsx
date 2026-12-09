import { forwardRef, type InputHTMLAttributes } from "react";

export interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  hasError?: boolean;
}

export const Input = forwardRef<HTMLInputElement, InputProps>(
  ({ hasError = false, className = "", ...props }, ref) => {
    return (
      <input
        ref={ref}
        className={`h-10 w-full rounded-[6px] border bg-surface px-3 text-sm text-fg placeholder:text-fg-tertiary transition-colors duration-150 ease-out disabled:cursor-not-allowed disabled:bg-surface-sunken disabled:opacity-60 ${
          hasError ? "border-danger" : "border-border-strong hover:border-fg-secondary"
        } ${className}`}
        {...props}
      />
    );
  },
);
Input.displayName = "Input";
