import { Link } from 'react-router-dom';
import { ChevronLeft } from 'lucide-react';

export function Privacy() {
  return (
    <div className="max-w-3xl mx-auto px-4 py-8 space-y-6">
      <Link to="/" className="flex items-center text-sm text-gray-500 hover:text-primary">
        <ChevronLeft className="w-4 h-4 mr-1" /> Back to Home
      </Link>
      <h1 className="text-3xl font-bold">Privacy Policy</h1>
      <p className="text-gray-500">Last updated: {new Date().toLocaleDateString()}</p>
      
      <div className="prose dark:prose-invert">
        <h2>1. Data Protection (NDPA)</h2>
        <p>We comply with the Nigeria Data Protection Act. Your phone number and location...</p>
      </div>
    </div>
  );
}