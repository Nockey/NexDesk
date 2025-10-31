import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { Button } from '../components/ui/Button';
import { Input } from '../components/ui/Input';
import { Label } from '../components/ui/Label';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/Card';
import { Alert, AlertDescription } from '../components/ui/Alert';
import { useAuth } from '../lib/auth-context';
import { AlertCircle } from 'lucide-react';
import { toast } from 'sonner';

export function LoginPage() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsLoading(true);

    try {
      await login(email, password);
      toast.success('Login successful!');
      navigate('/dashboard');
    } catch (err) {
      toast.error('Invalid email or password. Try one of the demo accounts.');
    } finally {
      setIsLoading(false);
    }
  };

  const quickLogin = async (demoEmail) => {
    setEmail(demoEmail);
    setPassword('Test@123');
    setIsLoading(true);

    try {
      await login(demoEmail, 'Test@123');
      toast.success('Login successful!');
      navigate('/dashboard');
    } catch (err) {
      toast.error('Login failed. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-b from-background to-muted p-4">
      <div className="w-full max-w-md space-y-6">
        {/* Logo */}
        <div className="flex flex-col items-center gap-2">
          <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-primary">
            <span className="text-xl text-primary-foreground font-bold">N</span>
          </div>
          <h1 className="text-2xl font-bold">Welcome to NexDesk</h1>
          <p className="text-sm text-muted-foreground">Sign in to your account</p>
        </div>

        {/* Login Form */}
        <Card>
          <CardHeader>
            <CardTitle>Sign In</CardTitle>
            <CardDescription>Enter your credentials to access your account</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="email">Email</Label>
                <Input
                  id="email"
                  type="email"
                  placeholder="you@example.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  disabled={isLoading}
                />
              </div>
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <Label htmlFor="password">Password</Label>
                  <Link
                    to="/forgot-password"
                    className="text-sm text-primary hover:underline"
                  >
                    Forgot password?
                  </Link>
                </div>
                <Input
                  id="password"
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  disabled={isLoading}
                />
              </div>

              <Button type="submit" className="w-full" disabled={isLoading}>
                {isLoading ? 'Signing in...' : 'Sign In'}
              </Button>
            </form>
          </CardContent>
        </Card>

        {/* Quick Demo Login */}
        <Card>
          <CardHeader>
            <CardTitle>Quick Demo Login</CardTitle>
            <CardDescription>Try different roles instantly</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2">
            <Button
              variant="outline"
              className="w-full justify-start"
              onClick={() => quickLogin('customer@nexdesk.com')}
              disabled={isLoading}
            >
              <span className="mr-auto">Customer Account</span>
              <span className="text-xs text-muted-foreground">customer@nexdesk.com</span>
            </Button>
            <Button
              variant="outline"
              className="w-full justify-start"
              onClick={() => quickLogin('engineer@nexdesk.com')}
              disabled={isLoading}
            >
              <span className="mr-auto">Engineer Account</span>
              <span className="text-xs text-muted-foreground">engineer@nexdesk.com</span>
            </Button>
            <Button
              variant="outline"
              className="w-full justify-start"
              onClick={() => quickLogin('agent@nexdesk.com')}
              disabled={isLoading}
            >
              <span className="mr-auto">Agent Account</span>
              <span className="text-xs text-muted-foreground">agent@nexdesk.com</span>
            </Button>
            <Button
              variant="outline"
              className="w-full justify-start"
              onClick={() => quickLogin('manager@nexdesk.com')}
              disabled={isLoading}
            >
              <span className="mr-auto">Manager Account</span>
              <span className="text-xs text-muted-foreground">manager@nexdesk.com</span>
            </Button>
          </CardContent>
        </Card>

        <p className="text-center text-sm text-muted-foreground">
          <Link to="/" className="text-primary hover:underline">
            Back to Home
          </Link>
        </p>
      </div>
    </div>
  );
}
