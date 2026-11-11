import React, { useState } from 'react';
import { useLocation, useNavigate, Link } from 'react-router-dom';
import { KeyRound, Lock, ArrowLeft, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { toast } from 'sonner';
import { apiClient, extractErrorMessage } from '@/api/client';

export function ResetPassword() {
  const location = useLocation();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  
  // Read the email passed from the ForgotPassword page
  const email = location.state?.email || '';

  const [otp, setOtp] = useState('');
  const [password, setPassword] = useState('');

  if (!email) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center p-4">
        <p className="mb-4 text-gray-600 dark:text-gray-400">Session expired. Please request a new code.</p>
        <Button onClick={() => navigate('/forgot-password')}>Go back</Button>
      </div>
    );
  }

  const handleSubmit = async (e: React.SyntheticEvent<HTMLFormElement>) => {
    e.preventDefault();
    setLoading(true);
    try {
      await apiClient.post('/auth/reset-password', { 
        email, 
        otp, 
        new_password: password 
      });
      toast.success('Password reset successfully! Please log in.');
      navigate('/login');
    } catch (err: any) {
      toast.error(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 dark:bg-zinc-950 p-4">
      <div className="max-w-md w-full bg-white dark:bg-zinc-900 rounded-2xl shadow-xl p-8">
        <Link to="/forgot-password" className="inline-flex items-center text-sm text-gray-500 hover:text-primary mb-6 transition-colors">
          <ArrowLeft className="w-4 h-4 mr-2" /> Resend code
        </Link>
        
        <h1 className="text-2xl font-bold mb-2 text-gray-900 dark:text-white">Check your email</h1>
        <p className="text-gray-500 mb-6 text-sm">
          We sent a code to <strong className="text-gray-900 dark:text-gray-200">{email}</strong>
        </p>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium mb-1 dark:text-gray-200">6-digit Code</label>
            <div className="relative">
              <KeyRound className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
              <Input 
                type="text" 
                placeholder="123456" 
                className="pl-10"
                value={otp}
                onChange={(e) => setOtp(e.target.value)}
                maxLength={6}
                required
              />
            </div>
          </div>
          <div>
            <label className="block text-sm font-medium mb-1 dark:text-gray-200">New Password</label>
            <div className="relative">
              <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
              <Input 
                type="password" 
                placeholder="••••••••" 
                className="pl-10"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                minLength={8}
              />
            </div>
          </div>
          <Button type="submit" className="w-full" disabled={loading}>
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Reset Password'}
          </Button>
        </form>
      </div>
    </div>
  );
}




// email and phone number for otp
// import { useState } from 'react';
// import { useSearchParams, useNavigate } from 'react-router-dom';
// import { apiClient } from '@/api/client';
// import { Button } from '@/components/ui/Button';
// import { Input } from '@/components/ui/Input';
// import { toast } from 'sonner';

// export function ResetPassword() {
//   const [searchParams] = useSearchParams();
//   const identifier = searchParams.get('identifier') || '';
//   const [otp, setOtp] = useState('');
//   const [newPassword, setNewPassword] = useState('');
//   const [loading, setLoading] = useState(false);
//   const navigate = useNavigate();

//   const handleSubmit: React.SubmitEventHandler<HTMLFormElement> = async (e) => {
//     e.preventDefault();
//     setLoading(true);
//     try {
//       await apiClient.post('/auth/reset-password', {
//         identifier,
//         otp,
//         new_password: newPassword,
//       });
//       toast.success('Password updated successfully! Please log in.');
//       navigate('/login');
//     } catch (err: any) {
//       toast.error(err.response?.data?.detail || 'Invalid or expired OTP.');
//     } finally {
//       setLoading(false);
//     }
//   };

//   return (
//     <div className="min-h-screen flex items-center justify-center p-4">
//       <form onSubmit={handleSubmit} className="w-full max-w-md space-y-4">
//         <h1 className="text-2xl font-bold">Reset Password</h1>
//         <p className="text-sm text-gray-500">
//           Enter the code sent to {identifier}.
//         </p>
//         <Input label="OTP Code" value={otp} onChange={(e) => setOtp(e.target.value)} required />
//         <Input
//           label="New Password"
//           type="password"
//           value={newPassword}
//           onChange={(e) => setNewPassword(e.target.value)}
//           required
//         />
//         <Button type="submit" loading={loading} className="w-full">
//           Reset Password
//         </Button>
//       </form>
//     </div>
//   );
// }