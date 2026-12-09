import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { AppShell } from "@/components/layout/AppShell";
import { ToastProvider } from "@/components/ui/Toast";
import { StyleguidePage } from "@/pages/StyleguidePage";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 10_000,
      refetchOnWindowFocus: false,
    },
  },
});

function PlaceholderPage({ title }: { title: string }) {
  return (
    <div>
      <h1 className="font-serif text-3xl font-medium text-fg">{title}</h1>
      <p className="mt-2 text-sm text-fg-secondary">Catalogue pages arrive in Phase 7.</p>
    </div>
  );
}

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ToastProvider>
        <BrowserRouter>
          <Routes>
            <Route element={<AppShell />}>
              <Route path="/" element={<PlaceholderPage title="Current catalogue" />} />
              <Route path="/sell" element={<PlaceholderPage title="List an item" />} />
              <Route path="/activity" element={<PlaceholderPage title="My activity" />} />
              <Route path="/login" element={<PlaceholderPage title="Sign in" />} />
              <Route path="/register" element={<PlaceholderPage title="Register" />} />
              {import.meta.env.DEV ? (
                <Route path="/styleguide" element={<StyleguidePage />} />
              ) : null}
              <Route path="*" element={<PlaceholderPage title="Page not found" />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </ToastProvider>
    </QueryClientProvider>
  );
}

export default App;
