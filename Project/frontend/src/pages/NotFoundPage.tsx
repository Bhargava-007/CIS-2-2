import { Link } from "react-router-dom";
import { buttonClasses } from "@/components/ui/Button";

export function NotFoundPage() {
  return (
    <div className="max-w-lg py-8">
      <h1 className="font-serif text-3xl font-medium text-fg">Lot or page not found</h1>
      <p className="mt-2 text-sm text-fg-secondary">
        The address you requested does not match an active page or auction lot.
      </p>
      <div className="mt-6">
        <Link to="/" className={buttonClasses("secondary", "md")}>
          Return to catalogue
        </Link>
      </div>
    </div>
  );
}
