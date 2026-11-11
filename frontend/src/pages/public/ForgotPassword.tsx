import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { Mail, ArrowLeft, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { toast } from 'sonner';
import { apiClient, extractErrorMessage } from '@/api/client';

export function ForgotPassword() {
  const [email, setEmail] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  // ✅ Use SyntheticEvent to avoid the React 19 deprecation warning
  const handleSubmit = async (e: React.SyntheticEvent<HTMLFormElement>) => {
    e.preventDefault(); 
    
    if (!email) {
      toast.error('Please enter your email address');
      return; 
    }

    setLoading(true);
    try {
      console.log("📡 Sending request to backend for:", email); 
      await apiClient.post('/auth/forgot-password', { email });
      
      toast.success('If your email is registered, a reset code has been sent.');
      navigate('/reset-password', { state: { email } });
    } catch (err: any) {
      console.error("❌ Forgot password error:", err); 
      toast.error(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 dark:bg-zinc-950 p-4">
      <div className="max-w-md w-full bg-white dark:bg-zinc-900 rounded-2xl shadow-xl p-8">
        <Link to="/login" className="inline-flex items-center text-sm text-gray-500 hover:text-primary mb-6 transition-colors">
          <ArrowLeft className="w-4 h-4 mr-2" /> Back to Login
        </Link>
        
        <h1 className="text-2xl font-bold mb-2 text-gray-900 dark:text-white">Forgot Password</h1>
        <p className="text-gray-500 mb-6 text-sm">Enter your email address and we'll send you a 6-digit code to reset your password.</p>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium mb-1 dark:text-gray-200">Email Address</label>
            <div className="relative">
              <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
              <Input 
                type="email" 
                placeholder="name@example.com" 
                className="pl-10"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>
          </div>
          <Button type="submit" className="w-full" disabled={loading}>
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Send Reset Code'}
          </Button>
        </form>
      </div>
    </div>
  );
}




//  Email and phone number for otp
// import { useState } from 'react';
// import { useNavigate } from 'react-router-dom';
// import { apiClient } from '@/api/client';
// import { Button } from '@/components/ui/Button';
// import { Input } from '@/components/ui/Input';
// import { toast } from 'sonner';

// export function ForgotPassword() {
//   const [identifier, setIdentifier] = useState('');
//   const [loading, setLoading] = useState(false);
//   const navigate = useNavigate();

//   const handleSubmit: React.SubmitEventHandler<HTMLFormElement> = async (e) => {
//     e.preventDefault();
//     setLoading(true);
//     try {
//       await apiClient.post('/auth/forgot-password', { identifier });
//       toast.success('If an account exists, an OTP has been sent.');
//       navigate(`/reset-password?identifier=${encodeURIComponent(identifier)}`);
//     } catch (err: any) {
//       toast.error(err.response?.data?.detail || 'Something went wrong.');
//     } finally {
//       setLoading(false);
//     }
//   };

//   return (
//     <div className="min-h-screen flex items-center justify-center p-4">
//       <form onSubmit={handleSubmit} className="w-full max-w-md space-y-4">
//         <h1 className="text-2xl font-bold">Forgot Password</h1>
//         <p className="text-sm text-gray-500">
//           Enter your email or phone number and we'll send you a reset code.
//         </p>
//         <Input
//           label="Email or Phone Number"
//           value={identifier}
//           onChange={(e) => setIdentifier(e.target.value)}
//           required
//         />
//         <Button type="submit" loading={loading} className="w-full">
//           Send Reset Code
//         </Button>
//       </form>
//     </div>
//   );
// }