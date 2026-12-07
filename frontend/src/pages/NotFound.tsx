import { Link } from "react-router-dom";

export function NotFound() {
  return (
    <div className="empty">
      Nie ma takiej strony. <Link to="/">Wróć na start</Link>
    </div>
  );
}
