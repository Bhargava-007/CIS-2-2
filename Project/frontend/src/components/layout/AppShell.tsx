import { type FormEvent, useState } from "react";
import { Link, Outlet, useNavigate, useSearchParams } from "react-router-dom";
import { Button, buttonClasses } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Popover } from "@/components/ui/Popover";
import { useCurrentUser, useLogout } from "@/lib/auth";

export function AppShell() {
  const { data: user } = useCurrentUser();
  const logout = useLogout();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [searchQuery, setSearchQuery] = useState(searchParams.get("q") ?? "");

  function handleSearchSubmit(e: FormEvent) {
    e.preventDefault();
    const trimmed = searchQuery.trim();
    if (trimmed) {
      void navigate(`/?q=${encodeURIComponent(trimmed)}`);
    } else {
      void navigate("/");
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-bg text-fg">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-[6px] focus:bg-accent focus:px-3 focus:py-2 focus:text-sm focus:font-medium focus:text-on-accent"
      >
        Skip to content
      </a>
      <header className="border-b border-border bg-surface">
        <div className="mx-auto flex max-w-[1200px] flex-wrap items-center justify-between gap-4 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-6">
            <Link
              to="/"
              className="font-serif text-2xl font-medium tracking-tight text-fg no-underline"
            >
              Gavel
            </Link>
            <nav aria-label="Primary" className="flex items-center gap-5 text-sm">
              <Link to="/" className="text-fg-secondary transition-colors hover:text-fg">
                Browse
              </Link>
              <Link to="/sell" className="text-fg-secondary transition-colors hover:text-fg">
                Sell
              </Link>
            </nav>
          </div>

          <form
            onSubmit={handleSearchSubmit}
            role="search"
            className="order-3 flex w-full items-center gap-2 sm:order-2 sm:w-auto sm:min-w-72"
          >
            <label htmlFor="header-search" className="sr-only">
              Search lots
            </label>
            <Input
              id="header-search"
              type="search"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search watches, cameras, furniture..."
              className="h-9"
            />
            <Button type="submit" variant="secondary" size="sm">
              Search
            </Button>
          </form>

          <div className="order-2 flex items-center gap-3 sm:order-3">
            {user ? (
              <Popover
                trigger={
                  <Button variant="secondary" size="sm">
                    {user.display_name}
                  </Button>
                }
              >
                <div className="flex flex-col gap-1">
                  <div className="border-b border-border px-2 py-1.5 text-xs text-fg-secondary">
                    {user.email}
                  </div>
                  <Link
                    to="/activity"
                    className="rounded-[6px] px-2 py-1.5 text-sm text-fg hover:bg-surface-sunken"
                  >
                    My activity
                  </Link>
                  <Link
                    to="/sell"
                    className="rounded-[6px] px-2 py-1.5 text-sm text-fg hover:bg-surface-sunken"
                  >
                    List an item
                  </Link>
                  <button
                    type="button"
                    onClick={() => logout.mutate()}
                    className="rounded-[6px] px-2 py-1.5 text-left text-sm text-danger hover:bg-danger-subtle cursor-pointer"
                  >
                    Sign out
                  </button>
                </div>
              </Popover>
            ) : (
              <>
                <Link to="/login" className={buttonClasses("ghost", "sm")}>
                  Sign in
                </Link>
                <Link to="/register" className={buttonClasses("primary", "sm")}>
                  Register
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      <main id="main-content" className="mx-auto w-full max-w-[1200px] flex-1 px-4 py-8 sm:px-6">
        <Outlet />
      </main>

      <footer className="border-t border-border bg-surface">
        <div className="mx-auto flex max-w-[1200px] flex-wrap items-center justify-between gap-4 px-4 py-5 text-xs text-fg-tertiary sm:px-6">
          <span>Gavel — Online Auction House</span>
          <span>All prices in INR. Server time is authoritative for lot closing.</span>
        </div>
      </footer>
    </div>
  );
}
