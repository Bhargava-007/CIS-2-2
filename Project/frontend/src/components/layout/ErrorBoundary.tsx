import { Component, type ErrorInfo, type ReactNode } from "react";
import { Button } from "@/components/ui/Button";

interface Props {
  children: ReactNode;
}

interface State {
  hasError: boolean;
}

export class ErrorBoundary extends Component<Props, State> {
  public state: State = { hasError: false };

  public static getDerivedStateFromError(): State {
    return { hasError: true };
  }

  public componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("Unhandled UI error:", error, info);
  }

  public render() {
    if (this.state.hasError) {
      return (
        <div className="mx-auto max-w-[1200px] px-4 py-16 sm:px-6">
          <h1 className="font-serif text-3xl font-medium text-fg">Something went wrong</h1>
          <p className="mt-2 text-sm text-fg-secondary">
            An unexpected error interrupted this view. Reload the page to try again.
          </p>
          <div className="mt-6">
            <Button onClick={() => window.location.reload()}>Reload page</Button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
