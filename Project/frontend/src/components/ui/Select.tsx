import * as SelectPrimitive from "@radix-ui/react-select";

export interface SelectOption {
  value: string;
  label: string;
}

export interface SelectProps {
  id?: string;
  value: string;
  onValueChange: (value: string) => void;
  options: SelectOption[];
  placeholder?: string;
  ariaLabel?: string;
  hasError?: boolean;
}

export function Select({
  id,
  value,
  onValueChange,
  options,
  placeholder = "Select an option",
  ariaLabel,
  hasError = false,
}: SelectProps) {
  return (
    <SelectPrimitive.Root value={value} onValueChange={onValueChange}>
      <SelectPrimitive.Trigger
        id={id}
        aria-label={ariaLabel}
        className={`inline-flex h-10 w-full items-center justify-between gap-2 rounded-[6px] border bg-surface px-3 text-sm text-fg transition-colors duration-150 ease-out cursor-pointer ${
          hasError ? "border-danger" : "border-border-strong hover:border-fg-secondary"
        }`}
      >
        <SelectPrimitive.Value placeholder={placeholder} />
        <SelectPrimitive.Icon aria-hidden="true" className="text-fg-secondary text-xs">
          ▾
        </SelectPrimitive.Icon>
      </SelectPrimitive.Trigger>
      <SelectPrimitive.Portal>
        <SelectPrimitive.Content
          position="popper"
          sideOffset={4}
          className="z-50 min-w-[var(--radix-select-trigger-width)] overflow-hidden rounded-[8px] border border-border bg-surface p-1 shadow-md"
        >
          <SelectPrimitive.Viewport>
            {options.map((opt) => (
              <SelectPrimitive.Item
                key={opt.value}
                value={opt.value}
                className="relative flex cursor-pointer select-none items-center rounded-[6px] px-3 py-2 text-sm text-fg outline-none data-[highlighted]:bg-surface-sunken data-[state=checked]:font-medium data-[state=checked]:text-accent"
              >
                <SelectPrimitive.ItemText>{opt.label}</SelectPrimitive.ItemText>
              </SelectPrimitive.Item>
            ))}
          </SelectPrimitive.Viewport>
        </SelectPrimitive.Content>
      </SelectPrimitive.Portal>
    </SelectPrimitive.Root>
  );
}
