import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { AppShell } from "@/components/layout/AppShell";
import { ErrorBoundary } from "@/components/layout/ErrorBoundary";
import { ToastProvider } from "@/components/ui/Toast";
import { ActivityPage } from "@/pages/ActivityPage";
import { AuctionDetailPage } from "@/pages/AuctionDetailPage";
import { BrowsePage } from "@/pages/BrowsePage";
import { CreateListingPage } from "@/pages/CreateListingPage";
import { LoginPage } from "@/pages/LoginPage";
import { NotFoundPage } from "@/pages/NotFoundPage";
import { RegisterPage } from "@/pages/RegisterPage";
import { StyleguidePage } from "@/pages/StyleguidePage";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 10_000,
      refetchOnWindowFocus: false,
    },
  },
});

export function App() {
  return (
    <ErrorBoundary>
      <QueryClientProvider client={queryClient}>
        <ToastProvider>
          <BrowserRouter>
            <Routes>
              <Route element={<AppShell />}>
                <Route path="/" element={<BrowsePage />} />
                <Route path="/auctions/:id" element={<AuctionDetailPage />} />
                <Route path="/sell" element={<CreateListingPage />} />
                <Route path="/activity" element={<ActivityPage />} />
                <Route path="/login" element={<LoginPage />} />
                <Route path="/register" element={<RegisterPage />} />
                {import.meta.env.DEV ? (
                  <Route path="/styleguide" element={<StyleguidePage />} />
                ) : null}
                <Route path="*" element={<NotFoundPage />} />
              </Route>
            </Routes>
          </BrowserRouter>
        </ToastProvider>
      </QueryClientProvider>
    </ErrorBoundary>
  );
}

export default App;
