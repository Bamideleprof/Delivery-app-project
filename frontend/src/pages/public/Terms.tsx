import { Link } from 'react-router-dom';
import { ChevronLeft } from 'lucide-react';

export function Terms() {
  return (
    <div className="max-w-3xl mx-auto px-4 py-8 space-y-6">
      <Link to="/" className="flex items-center text-sm text-gray-500 hover:text-primary">
        <ChevronLeft className="w-4 h-4 mr-1" /> Back to Home
      </Link>
      <h1 className="text-3xl font-bold">Terms of Service</h1>
      <p className="text-gray-500">Last updated: {new Date().toLocaleDateString()}</p>
      
      <div className="prose dark:prose-invert">
        <h2>1. Acceptance of Terms</h2>
        <p>By using this platform, you agree to these terms...</p>
        
        <h2>2. Delivery Services</h2>
        <p>We act as a marketplace connecting buyers and riders in Ekiti State...</p>

        <h2>3. Payments and Commissions</h2>
        <p>We take a percentage of every completed delivery...</p>
      </div>
    </div>
  );
}