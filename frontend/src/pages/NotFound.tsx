import { Link } from 'react-router-dom';
import { Button } from '@/components/ui/Button';

export function NotFound() {
  return (
    <div className="min-h-screen flex flex-col items-center justify-center px-4">
      <p className="text-6xl font-bold text-primary mb-4">404</p>
      <h1 className="text-2xl font-bold mb-2">Page not found</h1>
      <p className="text-gray-500 dark:text-gray-400 mb-8">
        The page you're looking for doesn't exist.
      </p>
      <Link to="/">
        <Button>Go home</Button>
      </Link>
    </div>
  );
}