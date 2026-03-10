import { useState } from 'react';
import { supabase } from '../lib/supabase';  // Adjust path if needed (from src/lib/supabase.ts)

export default function Login() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [isSignup, setIsSignup] = useState(false);  // Toggle between login/signup

  const handleAuth = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setLoading(true);

    let data, error;
    if (isSignup) {
      ({ data, error } = await supabase.auth.signUp({ email, password }));
      if (!error) {
        setSuccessMsg('Signup successful! Check your email to confirm.');
      }
    } else {
      ({ data, error } = await supabase.auth.signInWithPassword({ email, password }));
      if (!error) {
        setSuccessMsg('Login successful! Redirecting...');
        setTimeout(() => window.location.reload(), 2000);  // Reload to update session
      }
    }

    setLoading(false);
    if (error) {
      console.error('Auth error:', error.message);
      setErrorMsg(error.message);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 flex items-center justify-center">
      <div className="max-w-md w-full p-8 bg-gray-800 rounded-lg shadow-xl">
        <h2 className="text-2xl font-bold mb-6 text-white text-center">
          {isSignup ? 'Sign Up' : 'Login'} to ERNET Tender System
        </h2>

        {errorMsg && <p className="text-red-400 mb-4 text-center">{errorMsg}</p>}
        {successMsg && <p className="text-green-400 mb-4 text-center">{successMsg}</p>}

        <form onSubmit={handleAuth}>
          <div className="mb-4">
            <label className="block text-sm mb-2 text-gray-300">Email</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full px-4 py-3 bg-gray-700 border border-gray-600 rounded-lg text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500"
              placeholder="your@email.com"
              required
            />
          </div>

          <div className="mb-6">
            <label className="block text-sm mb-2 text-gray-300">Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-4 py-3 bg-gray-700 border border-gray-600 rounded-lg text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500"
              placeholder="********"
              required
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-3 bg-blue-600 hover:bg-blue-700 rounded-lg font-medium text-white transition-colors disabled:opacity-50"
          >
            {loading ? 'Processing...' : isSignup ? 'Sign Up' : 'Login'}
          </button>
        </form>

        <button
          onClick={() => setIsSignup(!isSignup)}
          className="mt-4 text-blue-400 hover:underline w-full text-center text-sm"
        >
          {isSignup ? 'Already have an account? Login' : 'Need an account? Sign Up'}
        </button>
      </div>
    </div>
  );
}