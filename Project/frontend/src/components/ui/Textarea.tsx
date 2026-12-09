import { forwardRef, type TextareaHTMLAttributes } from "react";

export interface TextareaProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  hasError?: boolean;
}

export const Textarea = forwardRef<HTMLTextAreaElement, TextareaProps>(
  ({ hasError = false, className = "", ...props }, ref) => {
    return (
      <textarea
        ref={ref}
        className={`min-h-24 w-full rounded-[6px] border bg-surface px-3 py-2 text-sm text-fg placeholder:text-fg-tertiary transition-colors duration-150 ease-out disabled:cursor-not-allowed disabled:bg-surface-sunken disabled:opacity-60 ${
          hasError ? "border-danger" : "border-border-strong hover:border-fg-secondary"
        } ${className}`}
        {...props}
      />
    );
  },
);
Textarea.displayName = "Textarea";
