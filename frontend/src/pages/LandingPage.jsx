import { useNavigate } from 'react-router-dom';
import { Button } from '../components/ui/Button';
import { ArrowRight, CheckCircle, Shield, Zap } from 'lucide-react';
import { useAuth } from '../lib/auth-context';
import { useEffect } from 'react';

export function LandingPage() {
  const navigate = useNavigate();
  const { isAuthenticated } = useAuth();

  useEffect(() => {
    if (isAuthenticated) {
      navigate('/dashboard');
    }
  }, [isAuthenticated, navigate]);

  return (
    <div className="min-h-screen bg-gradient-to-b from-background to-muted">
      {/* Header */}
      <header className="border-b bg-background/95 backdrop-blur">
        <div className="container mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary">
              <span className="text-primary-foreground font-bold">N</span>
            </div>
            <span className="text-xl font-bold">NexDesk</span>
          </div>
          <div className="flex items-center gap-4">
            <Button variant="ghost" onClick={() => navigate('/login')}>
              Sign In
            </Button>
            <Button onClick={() => navigate('/login')}>
              Get Started
            </Button>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="container mx-auto px-4 py-24 text-center">
        <h1 className="text-5xl font-bold mb-6">
          Modern Help Desk for Modern Teams
        </h1>
        <p className="text-xl text-muted-foreground mb-8 max-w-2xl mx-auto">
          Streamline your support operations with powerful ticket management, 
          real-time collaboration, and comprehensive reporting.
        </p>
        <div className="flex items-center justify-center gap-4">
          <Button size="lg" onClick={() => navigate('/login')}>
            Get Started <ArrowRight className="ml-2 h-5 w-5" />
          </Button>
          <Button size="lg" variant="outline">
            Learn More
          </Button>
        </div>
      </section>

      {/* Features */}
      <section className="container mx-auto px-4 py-16">
        <div className="grid md:grid-cols-3 gap-8">
          <div className="bg-card p-8 rounded-lg border">
            <div className="h-12 w-12 rounded-lg bg-primary/10 flex items-center justify-center mb-4">
              <Zap className="h-6 w-6 text-primary" />
            </div>
            <h3 className="text-xl font-semibold mb-3">Lightning Fast</h3>
            <p className="text-muted-foreground">
              Respond to tickets instantly with our streamlined workflow and intelligent routing system.
            </p>
          </div>
          
          <div className="bg-card p-8 rounded-lg border">
            <div className="h-12 w-12 rounded-lg bg-primary/10 flex items-center justify-center mb-4">
              <Shield className="h-6 w-6 text-primary" />
            </div>
            <h3 className="text-xl font-semibold mb-3">Secure & Reliable</h3>
            <p className="text-muted-foreground">
              Enterprise-grade security with role-based access control and complete audit trails.
            </p>
          </div>
          
          <div className="bg-card p-8 rounded-lg border">
            <div className="h-12 w-12 rounded-lg bg-primary/10 flex items-center justify-center mb-4">
              <CheckCircle className="h-6 w-6 text-primary" />
            </div>
            <h3 className="text-xl font-semibold mb-3">SLA Management</h3>
            <p className="text-muted-foreground">
              Never miss a deadline with automated SLA tracking and intelligent priority management.
            </p>
          </div>
        </div>
      </section>

      {/* Demo Credentials */}
      <section className="container mx-auto px-4 py-16">
        <div className="bg-card p-8 rounded-lg border max-w-3xl mx-auto">
          <h2 className="text-2xl font-bold mb-4 text-center">Try Demo Accounts</h2>
          <p className="text-muted-foreground mb-6 text-center">
            Login with any of these demo accounts to explore role-based features
          </p>
          <div className="grid md:grid-cols-2 gap-4">
            <div className="border rounded p-4">
              <p className="text-sm text-muted-foreground">Customer</p>
              <code className="text-sm">customer@nexdesk.com</code>
            </div>
            <div className="border rounded p-4">
              <p className="text-sm text-muted-foreground">Engineer</p>
              <code className="text-sm">engineer@nexdesk.com</code>
            </div>
            <div className="border rounded p-4">
              <p className="text-sm text-muted-foreground">Agent</p>
              <code className="text-sm">agent@nexdesk.com</code>
            </div>
            <div className="border rounded p-4">
              <p className="text-sm text-muted-foreground">Manager</p>
              <code className="text-sm">manager@nexdesk.com</code>
            </div>
          </div>
          <p className="text-sm text-muted-foreground text-center mt-4">
            Password: Test@123
          </p>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t mt-16">
        <div className="container mx-auto px-4 py-8 text-center text-sm text-muted-foreground">
          <p>© 2025 NexDesk. All rights reserved.</p>
        </div>
      </footer>
    </div>
  );
}
