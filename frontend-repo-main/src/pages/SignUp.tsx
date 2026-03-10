// Add inside the same component or separate Signup page
const handleSignup = async (e: React.FormEvent) => {
  e.preventDefault();
  setErrorMsg(null);
  setLoading(true);

  const { data, error } = await supabase.auth.signUp({
    email,
    password,
    // Optional: add more user metadata
    options: {
      emailRedirectTo: window.location.origin + '/', // where to redirect after confirmation
    },
  });

  setLoading(false);

  if (error) {
    console.error('Signup error:', error.message);
    setErrorMsg(error.message);
  } else if (data.user) {
    setSuccessMsg('Signup successful! Check your email to confirm your account.');
    // Do NOT redirect yet — user must confirm email first
  } else {
    setErrorMsg('Something went wrong.');
  }
};

<button
  onClick={() => {/* switch to signup mode or call handleSignup */}}
  className="mt-4 text-blue-400 hover:underline"
>
  Don't have an account? Sign up
</button>